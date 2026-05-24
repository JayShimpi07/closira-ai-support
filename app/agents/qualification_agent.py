"""
qualification_agent.py — Lead qualification agent.

Guides the customer through structured qualification questions
and extracts structured lead data from their responses.
"""

from __future__ import annotations

import json
import re
from typing import Optional

from app.config import gemini_config
from app.logger import get_logger
from app.models import QualificationData
from app.prompts import get_qualification_system_prompt
from app.services.gemini_client import generate_response
from app.utils.conversation_memory import ConversationMemory
from app.utils.sop_loader import get_sop_text

logger = get_logger("qualification_agent")


class QualificationAgent:
    """Collects structured lead information through natural conversation.

    Asks up to three qualification questions and parses the customer's
    responses into a ``QualificationData`` model.
    """

    def __init__(self) -> None:
        self._sop_text = get_sop_text()
        self._system_prompt = get_qualification_system_prompt(self._sop_text)

    def qualify(
        self,
        user_message: str,
        memory: ConversationMemory,
    ) -> tuple[str, QualificationData]:
        """Process a customer message during the qualification phase.

        Args:
            user_message: The customer's latest message.
            memory:       Conversation memory for context.

        Returns:
            A tuple of (assistant_reply, qualification_data).
        """
        logger.info("Qualification agent processing: %s", user_message[:80])

        messages = memory.get_openai_messages(self._system_prompt)
        messages.append({"role": "user", "content": user_message})

        try:
            raw_content = generate_response(
                messages=messages,
                temperature=gemini_config.temperature,
                max_tokens=gemini_config.max_tokens,
            )
            reply, qual_data = self._parse_response(raw_content)
        except Exception as exc:
            logger.error("Qualification agent API call failed: %s. Using rule-based fallback.", exc)
            qual_data = QualificationData()
            
            # Basic fallback heuristic to extract info from user message
            msg_lower = user_message.lower()
            if "botox" in msg_lower:
                qual_data.treatment_interest = "Botox"
            elif "filler" in msg_lower:
                qual_data.treatment_interest = "Dermal Fillers"
            elif "peel" in msg_lower:
                qual_data.treatment_interest = "Chemical Peels"
            elif "needle" in msg_lower:
                qual_data.treatment_interest = "Microneedling"
                
            if "yes" in msg_lower or "returning" in msg_lower:
                qual_data.is_returning_client = True
            elif "no" in msg_lower or "first" in msg_lower:
                qual_data.is_returning_client = False

            # Update memory temporarily inside fallback to build correct initial prompt for next question
            lead_update = qual_data.model_dump(exclude_none=True, exclude={"qualification_complete"})
            memory.update_lead_data(lead_update)
            
            reply = self.build_initial_prompt(memory)

        logger.info(
            "Qualification — complete=%s data=%s",
            qual_data.qualification_complete,
            qual_data.model_dump(exclude_none=True),
        )

        return reply, qual_data

    def _parse_response(
        self, raw: str
    ) -> tuple[str, QualificationData]:
        """Extract the reply text and qualification JSON from the LLM output."""

        # Try to find JSON block
        json_match = re.search(
            r"```json\s*(\{.*?\})\s*```",
            raw,
            re.DOTALL,
        )

        # Fallback: look for bare JSON object
        if not json_match:
            json_match = re.search(
                r"\{[^{}]*\"qualification_complete\"[^{}]*\}",
                raw,
                re.DOTALL,
            )

        reply = raw
        qual_data = QualificationData()

        if json_match:
            json_str = json_match.group(1) if json_match.lastindex else json_match.group()
            # Remove JSON from displayed reply
            reply = raw[: json_match.start()].strip()
            if not reply:
                reply = raw[json_match.end() :].strip()

            try:
                data = json.loads(json_str)
                qual_data = QualificationData(
                    treatment_interest=data.get("treatment_interest"),
                    is_returning_client=data.get("is_returning_client"),
                    preferred_date=data.get("preferred_date"),
                    additional_notes=data.get("additional_notes"),
                    qualification_complete=data.get("qualification_complete", False),
                )
            except (json.JSONDecodeError, ValueError) as exc:
                logger.warning("Failed to parse qualification JSON: %s", exc)

        return reply, qual_data

    def build_initial_prompt(self, memory: ConversationMemory) -> str:
        """Generate the first qualification question based on context.

        Checks what information has already been collected and asks
        the next relevant question.
        """
        existing = memory.lead_data
        if not existing.get("treatment_interest"):
            return (
                "That's great! To help me assist you better, could you tell me "
                "what type of treatment you're interested in?"
            )
        elif existing.get("is_returning_client") is None:
            return "Have you visited Bloom Aesthetics before?"
        elif not existing.get("preferred_date"):
            return "What day or time would work best for you?"
        else:
            return (
                "Thank you — I have all the information I need! "
                "Let me put together a summary for the team."
            )
