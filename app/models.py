"""
models.py — Domain models for the Closira AI Support system.

Uses Pydantic v2 for strict validation and JSON serialisation
of all structured data flowing through the workflow.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field  # pyrefly: ignore[missing-import]


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ConversationStage(str, Enum):
    """Tracks the current phase of the support workflow."""

    GREETING = "greeting"
    FAQ = "faq"
    QUALIFICATION = "qualification"
    ESCALATION = "escalation"
    SUMMARY = "summary"
    ENDED = "ended"


class EscalationReason(str, Enum):
    """Canonical reasons for escalating a conversation."""

    COMPLAINT = "complaint"
    MEDICAL_QUESTION = "medical_question"
    PRICING_NEGOTIATION = "pricing_negotiation"
    UNANSWERED_QUESTIONS = "unanswered_questions"
    EXPLICIT_HUMAN_REQUEST = "explicit_human_request"
    SAFETY_CONCERN = "safety_concern"
    ADVERSE_REACTION = "adverse_reaction"
    LEGAL_INQUIRY = "legal_inquiry"
    LOW_CONFIDENCE = "low_confidence"
    ANGRY_SENTIMENT = "angry_sentiment"


class Sentiment(str, Enum):
    """Simple sentiment classification."""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    ANGRY = "angry"


# ---------------------------------------------------------------------------
# Message & Conversation
# ---------------------------------------------------------------------------

class Message(BaseModel):
    """A single turn in the conversation."""

    role: str  # "user", "assistant", "system"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ConversationState(BaseModel):
    """Mutable state tracked across the full conversation lifecycle."""

    session_id: str
    stage: ConversationStage = ConversationStage.GREETING
    messages: list[Message] = Field(default_factory=list)
    unanswered_count: int = 0
    is_escalated: bool = False
    escalation_reason: Optional[EscalationReason] = None
    lead_data: dict[str, Any] = Field(default_factory=dict)
    sop_gaps: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Agent Response Models
# ---------------------------------------------------------------------------

class FAQResponse(BaseModel):
    """Structured output from the FAQ agent."""

    answer: str
    confidence: float = Field(ge=0.0, le=1.0)
    source_field: Optional[str] = None  # Which SOP section was used
    is_answerable: bool = True


class QualificationData(BaseModel):
    """Structured lead qualification information."""

    treatment_interest: Optional[str] = None
    is_returning_client: Optional[bool] = None
    preferred_date: Optional[str] = None
    additional_notes: Optional[str] = None
    qualification_complete: bool = False


class EscalationResult(BaseModel):
    """Structured output from the escalation detector."""

    escalate: bool
    reason: Optional[EscalationReason] = None
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    details: Optional[str] = None


class EscalationLogEntry(BaseModel):
    """A single entry written to escalation_logs.json."""

    session_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    reason: EscalationReason
    trigger_message: str
    confidence: float
    details: Optional[str] = None


class ConversationSummary(BaseModel):
    """Final summary produced at the end of a conversation."""

    session_id: str
    customer_intent: str
    important_details: list[str] = Field(default_factory=list)
    lead_qualification: dict[str, Any] = Field(default_factory=dict)
    escalation_reason: Optional[str] = None
    sop_gaps: list[str] = Field(default_factory=list)
    recommended_action: str = ""
    generated_at: datetime = Field(default_factory=datetime.utcnow)
