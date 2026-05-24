"""
conversation_memory.py — In-memory conversation history management.

Stores messages per session, supports serialisation for prompt
injection, and tracks metadata used by the workflow engine.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from app.logger import get_logger
from app.models import ConversationState, Message, ConversationStage

logger = get_logger("memory")


class ConversationMemory:
    """Manages the mutable state of a single support conversation.

    Wraps a ``ConversationState`` model and exposes convenience methods
    for adding messages, tracking unanswered questions, and building
    the message list expected by the OpenAI Chat Completions API.
    """

    def __init__(self, session_id: str) -> None:
        self.state = ConversationState(session_id=session_id)
        logger.info("New conversation memory created — session=%s", session_id)

    # ------------------------------------------------------------------
    # Message management
    # ------------------------------------------------------------------

    def add_message(self, role: str, content: str) -> None:
        """Append a message to the conversation history.

        Args:
            role:    One of ``"user"``, ``"assistant"``, ``"system"``.
            content: The message text.
        """
        msg = Message(role=role, content=content, timestamp=datetime.utcnow())
        self.state.messages.append(msg)
        logger.debug("Message added — role=%s len=%d", role, len(content))

    def get_openai_messages(
        self,
        system_prompt: str,
        *,
        max_history: int = 20,
    ) -> list[dict[str, str]]:
        """Build the messages list for an OpenAI API call.

        Includes the system prompt followed by the most recent
        ``max_history`` messages in chronological order.

        Args:
            system_prompt: The system-level instruction for the model.
            max_history:   Max number of conversation turns to include.

        Returns:
            List of dicts with ``role`` and ``content`` keys.
        """
        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt}
        ]

        recent = self.state.messages[-max_history:]
        for msg in recent:
            messages.append({"role": msg.role, "content": msg.content})

        return messages

    # ------------------------------------------------------------------
    # Stage management
    # ------------------------------------------------------------------

    def set_stage(self, stage: ConversationStage) -> None:
        """Update the current conversation stage."""
        old_stage = self.state.stage
        self.state.stage = stage
        logger.info("Stage transition: %s → %s", old_stage.value, stage.value)

    @property
    def stage(self) -> ConversationStage:
        return self.state.stage

    # ------------------------------------------------------------------
    # Unanswered tracking
    # ------------------------------------------------------------------

    def increment_unanswered(self) -> int:
        """Increment and return the unanswered question counter."""
        self.state.unanswered_count += 1
        logger.debug("Unanswered count: %d", self.state.unanswered_count)
        return self.state.unanswered_count

    def reset_unanswered(self) -> None:
        """Reset the unanswered counter (after a successful answer)."""
        self.state.unanswered_count = 0

    @property
    def unanswered_count(self) -> int:
        return self.state.unanswered_count

    # ------------------------------------------------------------------
    # Lead data
    # ------------------------------------------------------------------

    def update_lead_data(self, data: dict[str, Any]) -> None:
        """Merge new lead qualification data into the state."""
        self.state.lead_data.update(
            {k: v for k, v in data.items() if v is not None}
        )
        logger.debug("Lead data updated: %s", self.state.lead_data)

    @property
    def lead_data(self) -> dict[str, Any]:
        return self.state.lead_data

    # ------------------------------------------------------------------
    # Escalation
    # ------------------------------------------------------------------

    def mark_escalated(self, reason: Optional[str] = None) -> None:
        """Flag the conversation as escalated."""
        self.state.is_escalated = True
        if reason:
            from app.models import EscalationReason
            try:
                self.state.escalation_reason = EscalationReason(reason)
            except ValueError:
                logger.warning("Unknown escalation reason: %s", reason)
        logger.warning("Conversation escalated — reason=%s", reason)

    @property
    def is_escalated(self) -> bool:
        return self.state.is_escalated

    # ------------------------------------------------------------------
    # SOP gaps
    # ------------------------------------------------------------------

    def add_sop_gap(self, gap: str) -> None:
        """Record a question the SOP could not answer."""
        if gap not in self.state.sop_gaps:
            self.state.sop_gaps.append(gap)
            logger.info("SOP gap recorded: %s", gap)

    @property
    def sop_gaps(self) -> list[str]:
        return self.state.sop_gaps

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def get_transcript(self) -> str:
        """Return a human-readable transcript of the conversation."""
        lines: list[str] = []
        for msg in self.state.messages:
            ts = msg.timestamp.strftime("%H:%M:%S")
            role_label = msg.role.upper()
            lines.append(f"[{ts}] {role_label}: {msg.content}")
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        """Serialise the full state to a dictionary."""
        return self.state.model_dump(mode="json")
