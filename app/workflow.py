"""
workflow.py — Orchestrates the full AI customer support workflow.

Manages the lifecycle of a support conversation through four stages:
  1. FAQ Answering
  2. Lead Qualification
  3. Escalation Detection
  4. Conversation Summary

Each incoming message is routed through the appropriate agents
based on the current conversation stage and escalation signals.
"""

from __future__ import annotations

import uuid
from typing import Optional

from app.agents.escalation_agent import EscalationAgent
from app.agents.faq_agent import FAQAgent
from app.agents.qualification_agent import QualificationAgent
from app.agents.summary_agent import SummaryAgent
from app.config import gemini_config
from app.logger import get_logger
from app.models import ConversationStage, EscalationResult, FAQResponse
from app.utils.conversation_memory import ConversationMemory

logger = get_logger("workflow")


class SupportWorkflow:
    """End-to-end AI support workflow engine.

    Coordinates all four agents and manages conversation state
    transitions.  Designed to be consumed by the CLI (``main.py``)
    or any other interface.

    Usage::

        wf = SupportWorkflow()
        greeting = wf.start()
        while True:
            response = wf.process(user_input)
            if wf.is_ended:
                break
    """

    def __init__(self) -> None:
        gemini_config.validate()
        self._session_id = uuid.uuid4().hex[:12]

        # Agents
        self._faq_agent = FAQAgent()
        self._qualification_agent = QualificationAgent()
        self._escalation_agent = EscalationAgent()
        self._summary_agent = SummaryAgent()

        # State
        self._memory = ConversationMemory(self._session_id)
        self._qualification_turns = 0
        self._max_qualification_turns = 4

        logger.info("Workflow initialised — session=%s", self._session_id)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def session_id(self) -> str:
        return self._session_id

    @property
    def is_ended(self) -> bool:
        return self._memory.stage == ConversationStage.ENDED

    @property
    def is_escalated(self) -> bool:
        return self._memory.is_escalated

    def start(self) -> str:
        """Return the opening greeting and set the initial stage."""
        greeting = (
            "👋 Hello! Welcome to **Bloom Aesthetics Clinic**.\n\n"
            "I'm Bloom, your virtual assistant. I can help you with:\n"
            "• Information about our treatments and pricing\n"
            "• Booking appointments\n"
            "• Answering questions about our clinic\n\n"
            "How can I help you today?"
        )
        self._memory.add_message("assistant", greeting)
        self._memory.set_stage(ConversationStage.FAQ)
        return greeting

    def process(self, user_message: str) -> str:
        """Process a single user message through the workflow.

        Routes the message to the appropriate agent(s) based on the
        current conversation stage.

        Args:
            user_message: The customer's input.

        Returns:
            The assistant's response string.
        """
        user_message = user_message.strip()
        if not user_message:
            return "I didn't catch that — could you please repeat your question?"

        self._memory.add_message("user", user_message)

        # Check for exit commands
        if user_message.lower() in {"quit", "exit", "bye", "goodbye", "end"}:
            return self._end_conversation()

        # Check for summary request
        if user_message.lower() in {"summary", "/summary"}:
            return self._generate_summary()

        stage = self._memory.stage

        if stage == ConversationStage.FAQ:
            return self._handle_faq(user_message)
        elif stage == ConversationStage.QUALIFICATION:
            return self._handle_qualification(user_message)
        elif stage == ConversationStage.ESCALATION:
            return self._handle_post_escalation(user_message)
        else:
            return self._handle_faq(user_message)

    def generate_summary(self) -> str:
        """Public API to generate the conversation summary."""
        return self._generate_summary()

    # ------------------------------------------------------------------
    # Stage handlers
    # ------------------------------------------------------------------

    def _handle_faq(self, user_message: str) -> str:
        """Handle a message in the FAQ stage.

        1. Run escalation detection
        2. If no escalation, run FAQ agent
        3. After FAQ, potentially transition to qualification
        """
        # ── Step 1: Escalation pre-check ──
        # Run FAQ first to get confidence, then check escalation
        faq_response: Optional[FAQResponse] = None
        try:
            faq_response = self._faq_agent.answer(user_message, self._memory)
        except Exception as exc:
            logger.error("FAQ agent error: %s", exc)
            faq_response = FAQResponse(
                answer="I apologise, but I'm having a moment of difficulty. Could you please rephrase your question?",
                confidence=0.3,
                is_answerable=False,
            )

        # ── Step 2: Escalation check ──
        escalation_result = self._escalation_agent.evaluate(
            user_message,
            self._memory,
            faq_answerable=faq_response.is_answerable,
            faq_confidence=faq_response.confidence,
        )

        if escalation_result.escalate:
            return self._handle_escalation(escalation_result, user_message)

        # ── Step 3: Deliver FAQ answer ──
        if not faq_response.is_answerable:
            self._memory.increment_unanswered()
            self._memory.add_sop_gap(user_message)
            response = (
                "I'm sorry, I don't have specific information about that in our records. "
                "Let me connect you with a team member who can help you with this. "
                "Would you like me to do that, or do you have another question I can assist with?"
            )
        else:
            self._memory.reset_unanswered()
            response = faq_response.answer

        self._memory.add_message("assistant", response)

        # ── Step 4: Check if we should transition to qualification ──
        msg_count = len([m for m in self._memory.state.messages if m.role == "user"])
        if msg_count >= 2 and not self._memory.is_escalated:
            # Transition to qualification after a couple of FAQ turns
            self._memory.set_stage(ConversationStage.QUALIFICATION)
            qual_prompt = self._qualification_agent.build_initial_prompt(self._memory)
            response += f"\n\n{qual_prompt}"
            self._memory.add_message("assistant", qual_prompt)

        return response

    def _handle_qualification(self, user_message: str) -> str:
        """Handle a message in the qualification stage."""

        # Still check for escalation
        escalation_result = self._escalation_agent.evaluate(
            user_message, self._memory
        )
        if escalation_result.escalate:
            return self._handle_escalation(escalation_result, user_message)

        try:
            reply, qual_data = self._qualification_agent.qualify(
                user_message, self._memory
            )
        except Exception as exc:
            logger.error("Qualification agent error: %s", exc)
            reply = "Thank you for that information!"
            from app.models import QualificationData
            qual_data = QualificationData()

        # Update lead data
        lead_update = qual_data.model_dump(exclude_none=True, exclude={"qualification_complete"})
        self._memory.update_lead_data(lead_update)

        self._memory.add_message("assistant", reply)
        self._qualification_turns += 1

        # Check if qualification is complete
        if qual_data.qualification_complete or self._qualification_turns >= self._max_qualification_turns:
            self._memory.set_stage(ConversationStage.SUMMARY)
            summary_text = self._generate_summary()
            return f"{reply}\n\n{summary_text}"

        return reply

    def _handle_escalation(
        self, result: EscalationResult, trigger_message: str
    ) -> str:
        """Handle an escalation event."""
        self._memory.set_stage(ConversationStage.ESCALATION)

        reason_display = result.reason.value.replace("_", " ") if result.reason else "your concern"

        response = (
            f"I understand this is about {reason_display}, and I want to make sure "
            f"you get the best possible help.\n\n"
            f"🔄 **I'm connecting you with a team member** who can assist you directly.\n\n"
            f"In the meantime, is there anything else I can help you with from our "
            f"general information?"
        )

        self._memory.add_message("assistant", response)

        # Log the escalation details for the CLI to display
        logger.warning(
            "ESCALATION — reason=%s confidence=%.2f details=%s",
            result.reason,
            result.confidence,
            result.details,
        )

        return response

    def _handle_post_escalation(self, user_message: str) -> str:
        """Handle messages after escalation has been triggered."""
        # Try to answer simple FAQ questions even after escalation
        try:
            faq_response = self._faq_agent.answer(user_message, self._memory)
            if faq_response.is_answerable and faq_response.confidence > 0.7:
                self._memory.add_message("assistant", faq_response.answer)
                return faq_response.answer
        except Exception:
            pass

        response = (
            "A team member will be with you shortly to help with your earlier concern. "
            "In the meantime, I can answer general questions about our services and "
            "clinic hours if that would be helpful!"
        )
        self._memory.add_message("assistant", response)
        return response

    # ------------------------------------------------------------------
    # Summary & exit
    # ------------------------------------------------------------------

    def _generate_summary(self) -> str:
        """Generate and return the conversation summary."""
        try:
            markdown_summary, summary_model = self._summary_agent.summarise(self._memory)
            self._memory.set_stage(ConversationStage.ENDED)
            return f"\n{'='*60}\n📋 CONVERSATION SUMMARY\n{'='*60}\n\n{markdown_summary}"
        except Exception as exc:
            logger.error("Summary generation failed: %s", exc)
            return self._fallback_summary()

    def _fallback_summary(self) -> str:
        """Generate a basic summary without the LLM if it fails."""
        self._memory.set_stage(ConversationStage.ENDED)
        parts = [
            f"\n{'='*60}",
            "📋 CONVERSATION SUMMARY (Fallback)",
            f"{'='*60}\n",
            f"**Session ID:** {self._session_id}",
            f"**Messages exchanged:** {len(self._memory.state.messages)}",
            f"**Escalated:** {'Yes — ' + (self._memory.state.escalation_reason.value if self._memory.state.escalation_reason else 'unknown') if self._memory.is_escalated else 'No'}",
        ]

        if self._memory.lead_data:
            parts.append("\n**Lead Data:**")
            for k, v in self._memory.lead_data.items():
                parts.append(f"  - {k}: {v}")

        if self._memory.sop_gaps:
            parts.append("\n**SOP Gaps:**")
            for gap in self._memory.sop_gaps:
                parts.append(f"  - {gap}")

        return "\n".join(parts)

    def _end_conversation(self) -> str:
        """Gracefully end the conversation with a summary."""
        farewell = (
            "Thank you for contacting Bloom Aesthetics Clinic! "
            "We look forward to seeing you. Have a lovely day! 🌸"
        )
        self._memory.add_message("assistant", farewell)

        summary = self._generate_summary()
        return f"{farewell}\n{summary}"
