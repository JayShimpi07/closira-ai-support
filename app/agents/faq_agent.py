"""
faq_agent.py — FAQ answering agent.

Answers customer questions using ONLY the SOP knowledge base.
Implements confidence scoring and honest "I don't know" responses
when information is not available.
"""

from __future__ import annotations

import json
import re
from typing import Optional

from app.config import gemini_config
from app.logger import get_logger
from app.models import FAQResponse
from app.prompts import get_faq_system_prompt
from app.services.gemini_client import generate_response, get_rule_based_fallback
from app.utils.confidence import compute_confidence, should_escalate
from app.utils.conversation_memory import ConversationMemory
from app.utils.sop_loader import get_sop_text

logger = get_logger("faq_agent")


class FAQAgent:
    """Handles customer FAQ queries grounded in the SOP.

    The agent constructs a system prompt containing the full SOP,
    sends the conversation history to the LLM, and parses the
    response to extract an answer and a confidence score.
    """

    def __init__(self) -> None:
        self._sop_text = get_sop_text()
        self._system_prompt = get_faq_system_prompt(self._sop_text)

    def answer(self, user_message: str, memory: ConversationMemory) -> FAQResponse:
        """Generate an SOP-grounded answer to the customer's question.

        Args:
            user_message: The latest customer message.
            memory:       The conversation memory (for context).

        Returns:
            A ``FAQResponse`` with the answer, confidence, and source info.
        """
        logger.info("FAQ agent processing: %s", user_message[:80])

        messages = memory.get_openai_messages(self._system_prompt)
        messages.append({"role": "user", "content": user_message})

        # Also request a confidence self-assessment
        messages.append({
            "role": "user",
            "content": (
                "After your answer, on a NEW line, output ONLY a JSON object: "
                '{"confidence": <0.0-1.0>, "source_field": "<SOP section or null>", '
                '"is_answerable": <true/false>}'
            ),
        })

        try:
            raw_content = generate_response(
                messages=messages,
                temperature=gemini_config.temperature,
                max_tokens=gemini_config.max_tokens,
            )
        except Exception as exc:
            logger.error("FAQ agent API call failed: %s. Using rule-based fallback.", exc)
            fallback_text = get_rule_based_fallback(user_message)
            is_answerable = "I'm sorry, I'm having trouble" not in fallback_text
            confidence = 0.9 if is_answerable else 0.2
            source_field = "services" if ("Botox" in fallback_text or "Fillers" in fallback_text or "Chemical" in fallback_text or "Microneedling" in fallback_text) else "faq"
            raw_content = f"{fallback_text}\n{{\"confidence\": {confidence}, \"source_field\": \"{source_field}\", \"is_answerable\": {str(is_answerable).lower()}}}"

        return self._parse_response(raw_content, user_message)

    def _parse_response(self, raw: str, user_query: str) -> FAQResponse:
        """Parse the LLM output into a structured FAQResponse.

        Extracts the human-readable answer and the JSON metadata block.
        Falls back gracefully if the JSON block is missing.
        """
        # Try to extract JSON metadata from the response
        json_match = re.search(
            r"\{[^{}]*\"confidence\"[^{}]*\}", raw, re.DOTALL
        )

        answer_text = raw
        llm_confidence = 0.5
        source_field: Optional[str] = None
        is_answerable = True

        if json_match:
            # Remove the JSON block from the displayed answer
            answer_text = raw[: json_match.start()].strip()
            try:
                meta = json.loads(json_match.group())
                llm_confidence = float(meta.get("confidence", 0.5))
                source_field = meta.get("source_field")
                is_answerable = meta.get("is_answerable", True)
            except (json.JSONDecodeError, ValueError) as exc:
                logger.warning("Failed to parse FAQ metadata: %s", exc)

        # Compute blended confidence
        final_confidence = compute_confidence(user_query, llm_confidence)

        # Override is_answerable if confidence is very low
        if should_escalate(final_confidence):
            is_answerable = False

        faq_response = FAQResponse(
            answer=answer_text,
            confidence=final_confidence,
            source_field=source_field,
            is_answerable=is_answerable,
        )

        logger.info(
            "FAQ response — answerable=%s confidence=%.3f source=%s",
            is_answerable,
            final_confidence,
            source_field,
        )
        return faq_response
