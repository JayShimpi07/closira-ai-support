"""
escalation_agent.py — Escalation detection agent.

Analyses each customer message through multiple detection layers:
1. Fast keyword-based sentiment check (offline)
2. Conversation-state heuristics (unanswered count, etc.)
3. LLM-based escalation analysis (when needed)

Produces a structured EscalationResult and logs events to disk.
"""

from __future__ import annotations

import json
import re
from typing import Optional

from app.config import gemini_config, app_config
from app.logger import get_logger, log_escalation
from app.models import (
    EscalationLogEntry,
    EscalationReason,
    EscalationResult,
)
from app.prompts import get_escalation_system_prompt
from app.services.gemini_client import generate_response
from app.utils.conversation_memory import ConversationMemory
from app.utils.sentiment import detect_sentiment_keywords, is_escalation_sentiment

logger = get_logger("escalation_agent")

# ---------------------------------------------------------------------------
# Keyword-based escalation triggers (fast pre-filter)
# ---------------------------------------------------------------------------

_ESCALATION_KEYWORDS: dict[str, EscalationReason] = {
    # Complaints
    "complaint": EscalationReason.COMPLAINT,
    "complain": EscalationReason.COMPLAINT,
    "unhappy": EscalationReason.COMPLAINT,
    "disappointed": EscalationReason.COMPLAINT,
    "dissatisfied": EscalationReason.COMPLAINT,
    # Medical
    "side effect": EscalationReason.MEDICAL_QUESTION,
    "allergic": EscalationReason.MEDICAL_QUESTION,
    "allergy": EscalationReason.MEDICAL_QUESTION,
    "pregnant": EscalationReason.MEDICAL_QUESTION,
    "medication": EscalationReason.MEDICAL_QUESTION,
    "medical": EscalationReason.MEDICAL_QUESTION,
    "health condition": EscalationReason.MEDICAL_QUESTION,
    "contraindication": EscalationReason.MEDICAL_QUESTION,
    # Pricing negotiation
    "discount": EscalationReason.PRICING_NEGOTIATION,
    "cheaper": EscalationReason.PRICING_NEGOTIATION,
    "negotiate": EscalationReason.PRICING_NEGOTIATION,
    "price match": EscalationReason.PRICING_NEGOTIATION,
    "too expensive": EscalationReason.PRICING_NEGOTIATION,
    # Human request
    "speak to someone": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    "talk to a human": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    "real person": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    "speak to a manager": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    "human agent": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    "speak to a person": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    # Safety / adverse reactions
    "adverse reaction": EscalationReason.ADVERSE_REACTION,
    "swelling": EscalationReason.ADVERSE_REACTION,
    "infection": EscalationReason.ADVERSE_REACTION,
    "emergency": EscalationReason.SAFETY_CONCERN,
    # Legal
    "solicitor": EscalationReason.LEGAL_INQUIRY,
    "lawyer": EscalationReason.LEGAL_INQUIRY,
    "legal action": EscalationReason.LEGAL_INQUIRY,
    "sue": EscalationReason.LEGAL_INQUIRY,
}


class EscalationAgent:
    """Multi-layered escalation detection engine.

    Layer 1: Keyword scan (instant, no API call)
    Layer 2: Conversation heuristics (unanswered count, prior flags)
    Layer 3: LLM-based analysis (nuanced understanding)
    """

    def __init__(self) -> None:
        self._system_prompt = get_escalation_system_prompt()

    def evaluate(
        self,
        user_message: str,
        memory: ConversationMemory,
        *,
        faq_answerable: bool = True,
        faq_confidence: float = 1.0,
    ) -> EscalationResult:
        """Run all escalation detection layers on a customer message.

        Args:
            user_message:    The customer's latest message.
            memory:          Conversation memory.
            faq_answerable:  Whether the FAQ agent could answer the question.
            faq_confidence:  Confidence score from the FAQ agent.

        Returns:
            An ``EscalationResult`` with the decision and reasoning.
        """
        logger.info("Escalation check — message: %s", user_message[:80])

        # ── Layer 1: keyword scan ──
        keyword_result = self._keyword_scan(user_message)
        if keyword_result:
            self._log_and_flag(keyword_result, user_message, memory)
            return keyword_result

        # ── Layer 2: conversation heuristics ──
        heuristic_result = self._heuristic_check(
            memory, faq_answerable, faq_confidence
        )
        if heuristic_result:
            self._log_and_flag(heuristic_result, user_message, memory)
            return heuristic_result

        # ── Layer 3: sentiment check ──
        sentiment = detect_sentiment_keywords(user_message)
        if is_escalation_sentiment(sentiment):
            result = EscalationResult(
                escalate=True,
                reason=EscalationReason.ANGRY_SENTIMENT,
                confidence=0.75,
                details=f"Keyword sentiment detected: {sentiment.value}",
            )
            self._log_and_flag(result, user_message, memory)
            return result

        # ── Layer 4: LLM analysis (for nuanced cases) ──
        llm_result = self._llm_analysis(user_message, memory)
        if llm_result and llm_result.escalate:
            self._log_and_flag(llm_result, user_message, memory)
            return llm_result

        logger.info("No escalation needed")
        return EscalationResult(
            escalate=False, confidence=faq_confidence, details="No escalation triggers detected"
        )

    # ------------------------------------------------------------------
    # Layer 1: Keyword-based detection
    # ------------------------------------------------------------------

    def _keyword_scan(self, message: str) -> Optional[EscalationResult]:
        """Check message against known escalation keyword patterns."""
        lower = message.lower()
        for keyword, reason in _ESCALATION_KEYWORDS.items():
            if keyword in lower:
                logger.info("Keyword escalation trigger: '%s' → %s", keyword, reason.value)
                return EscalationResult(
                    escalate=True,
                    reason=reason,
                    confidence=0.9,
                    details=f"Keyword trigger: '{keyword}'",
                )
        return None

    # ------------------------------------------------------------------
    # Layer 2: Conversation heuristics
    # ------------------------------------------------------------------

    def _heuristic_check(
        self,
        memory: ConversationMemory,
        faq_answerable: bool,
        faq_confidence: float,
    ) -> Optional[EscalationResult]:
        """Check conversation-level heuristics for escalation."""

        # Unanswered question threshold
        if memory.unanswered_count >= app_config.max_unanswered_before_escalation:
            return EscalationResult(
                escalate=True,
                reason=EscalationReason.UNANSWERED_QUESTIONS,
                confidence=0.85,
                details=f"Unanswered count ({memory.unanswered_count}) exceeds threshold",
            )

        # Low confidence from FAQ agent
        if not faq_answerable or faq_confidence < app_config.confidence_threshold:
            return EscalationResult(
                escalate=True,
                reason=EscalationReason.LOW_CONFIDENCE,
                confidence=faq_confidence,
                details=f"FAQ confidence too low ({faq_confidence:.2f})",
            )

        return None

    # ------------------------------------------------------------------
    # Layer 3: LLM-based analysis
    # ------------------------------------------------------------------

    def _llm_analysis(
        self, user_message: str, memory: ConversationMemory
    ) -> Optional[EscalationResult]:
        """Use the LLM for nuanced escalation detection."""
        try:
            messages = [
                {"role": "system", "content": self._system_prompt},
                {"role": "user", "content": f"Analyse this customer message:\n\n\"{user_message}\""},
            ]

            raw = generate_response(
                messages=messages,
                temperature=0.1,  # Very deterministic for safety
                max_tokens=256,
            )

            return self._parse_llm_response(raw)

        except Exception as exc:
            logger.error("LLM escalation analysis failed: %s", exc)
            # Fail-safe: do NOT escalate on LLM failure (keyword layer already ran)
            return None

    def _parse_llm_response(self, raw: str) -> Optional[EscalationResult]:
        """Parse the structured JSON from the LLM escalation response."""
        try:
            json_match = re.search(r"\{[^{}]*\"escalate\"[^{}]*\}", raw, re.DOTALL)
            if not json_match:
                return None

            data = json.loads(json_match.group())
            escalate = data.get("escalate", False)

            if not escalate:
                return EscalationResult(
                    escalate=False,
                    confidence=float(data.get("confidence", 0.8)),
                    details=data.get("details", "LLM determined no escalation needed"),
                )

            reason_str = data.get("reason", "").lower().replace(" ", "_")
            reason = self._map_reason(reason_str)

            return EscalationResult(
                escalate=True,
                reason=reason,
                confidence=float(data.get("confidence", 0.7)),
                details=data.get("details", ""),
            )
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("Failed to parse LLM escalation JSON: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _map_reason(reason_str: str) -> EscalationReason:
        """Map a string reason to the EscalationReason enum."""
        mapping = {
            "complaint": EscalationReason.COMPLAINT,
            "medical_question": EscalationReason.MEDICAL_QUESTION,
            "pricing_negotiation": EscalationReason.PRICING_NEGOTIATION,
            "explicit_human_request": EscalationReason.EXPLICIT_HUMAN_REQUEST,
            "safety_concern": EscalationReason.SAFETY_CONCERN,
            "adverse_reaction": EscalationReason.ADVERSE_REACTION,
            "legal_inquiry": EscalationReason.LEGAL_INQUIRY,
            "angry_sentiment": EscalationReason.ANGRY_SENTIMENT,
            "low_confidence": EscalationReason.LOW_CONFIDENCE,
            "unanswered_questions": EscalationReason.UNANSWERED_QUESTIONS,
        }
        return mapping.get(reason_str, EscalationReason.COMPLAINT)

    def _log_and_flag(
        self,
        result: EscalationResult,
        trigger_message: str,
        memory: ConversationMemory,
    ) -> None:
        """Log the escalation event and flag the conversation."""
        if result.escalate and result.reason:
            entry = EscalationLogEntry(
                session_id=memory.state.session_id,
                reason=result.reason,
                trigger_message=trigger_message,
                confidence=result.confidence,
                details=result.details,
            )
            log_escalation(entry)
            memory.mark_escalated(result.reason.value)
