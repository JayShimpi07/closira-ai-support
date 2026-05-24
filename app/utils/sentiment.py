"""
sentiment.py — Lightweight sentiment analysis.

Provides both a fast keyword-based fallback and an LLM-powered
sentiment classifier.  The keyword detector runs first as a
pre-filter; the LLM is only called when a more nuanced reading
is needed.
"""

from __future__ import annotations

import json
import re
from typing import Optional

from app.logger import get_logger
from app.models import Sentiment

logger = get_logger("sentiment")

# ---------------------------------------------------------------------------
# Keyword-based detection (fast, offline)
# ---------------------------------------------------------------------------

_ANGRY_KEYWORDS: set[str] = {
    "angry", "furious", "outraged", "disgusted", "unacceptable",
    "terrible", "awful", "worst", "scam", "fraud", "sue", "solicitor",
    "lawyer", "legal", "report", "complaint", "complain", "ridiculous",
    "pathetic", "rubbish", "useless", "incompetent", "appalling",
    "disgraceful", "rip off", "ripoff", "demand", "refund",
}

_NEGATIVE_KEYWORDS: set[str] = {
    "unhappy", "disappointed", "frustrated", "annoyed", "upset",
    "concerned", "worried", "dissatisfied", "not happy", "not satisfied",
    "problem", "issue", "wrong", "bad", "poor", "unsatisfied",
}

_POSITIVE_KEYWORDS: set[str] = {
    "thank", "thanks", "great", "wonderful", "excellent", "amazing",
    "love", "happy", "pleased", "appreciate", "perfect", "fantastic",
    "brilliant", "lovely",
}


def detect_sentiment_keywords(text: str) -> Sentiment:
    """Fast keyword-based sentiment detection.

    Args:
        text: The customer message to analyse.

    Returns:
        A ``Sentiment`` enum value.
    """
    lower = text.lower()
    words = set(re.findall(r"\b\w+\b", lower))

    if words & _ANGRY_KEYWORDS:
        return Sentiment.ANGRY
    if words & _NEGATIVE_KEYWORDS:
        return Sentiment.NEGATIVE
    if words & _POSITIVE_KEYWORDS:
        return Sentiment.POSITIVE
    return Sentiment.NEUTRAL


def parse_llm_sentiment(raw_response: str) -> tuple[Sentiment, float]:
    """Parse the LLM's JSON sentiment response.

    Args:
        raw_response: Raw text from the LLM (expected to contain a JSON block).

    Returns:
        Tuple of (sentiment, confidence).
    """
    try:
        # Extract JSON from potential markdown code blocks
        json_match = re.search(r"\{[^}]+\}", raw_response, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            sentiment_str = data.get("sentiment", "neutral").lower()
            confidence = float(data.get("confidence", 0.5))

            sentiment_map = {
                "positive": Sentiment.POSITIVE,
                "neutral": Sentiment.NEUTRAL,
                "negative": Sentiment.NEGATIVE,
                "angry": Sentiment.ANGRY,
            }
            sentiment = sentiment_map.get(sentiment_str, Sentiment.NEUTRAL)
            return sentiment, confidence
    except (json.JSONDecodeError, ValueError, AttributeError) as exc:
        logger.warning("Failed to parse LLM sentiment response: %s", exc)

    return Sentiment.NEUTRAL, 0.5


def is_escalation_sentiment(sentiment: Sentiment) -> bool:
    """Return True if the sentiment warrants escalation consideration."""
    return sentiment in (Sentiment.ANGRY, Sentiment.NEGATIVE)
