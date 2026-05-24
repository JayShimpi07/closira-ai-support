"""
confidence.py — Confidence scoring for FAQ responses.

Combines keyword-based SOP matching with the LLM's self-reported
confidence to produce a final score used for escalation decisions.
"""

from __future__ import annotations

from app.config import app_config
from app.logger import get_logger
from app.utils.sop_loader import search_sop

logger = get_logger("confidence")


def compute_confidence(
    user_query: str,
    llm_confidence: float,
    *,
    keyword_weight: float = 0.4,
    llm_weight: float = 0.6,
) -> float:
    """Compute a blended confidence score.

    The final score is a weighted combination of:
    - **Keyword match score** (does the SOP contain relevant data?)
    - **LLM self-reported confidence** (how sure was the model?)

    Args:
        user_query:      The customer's original question.
        llm_confidence:  Confidence value (0–1) reported by the LLM.
        keyword_weight:  Weight for the keyword component (default 0.4).
        llm_weight:      Weight for the LLM component (default 0.6).

    Returns:
        A float between 0.0 and 1.0.
    """
    keyword_score = _keyword_match_score(user_query)
    blended = (keyword_weight * keyword_score) + (llm_weight * llm_confidence)
    final = round(min(max(blended, 0.0), 1.0), 3)

    logger.debug(
        "Confidence — keyword=%.2f  llm=%.2f  blended=%.3f",
        keyword_score,
        llm_confidence,
        final,
    )
    return final


def should_escalate(confidence: float) -> bool:
    """Return True if the confidence score is below the escalation threshold."""
    threshold = app_config.confidence_threshold
    result = confidence < threshold
    if result:
        logger.info(
            "Low confidence detected (%.3f < %.2f) — recommending escalation",
            confidence,
            threshold,
        )
    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _keyword_match_score(query: str) -> float:
    """Score 0–1 based on how many SOP sections match the query keywords.

    Uses a simple heuristic:
    - 0.0  → no matches at all
    - 0.5  → partial match (1 section)
    - 0.8  → good match (2 sections)
    - 1.0  → strong match (3+ sections)
    """
    # Split query into meaningful words (skip very short ones)
    words = [w.lower().strip("?.,!") for w in query.split() if len(w) > 2]

    if not words:
        return 0.0

    total_matches = 0
    for word in words:
        results = search_sop(word)
        total_matches += len(results)

    if total_matches == 0:
        return 0.0
    elif total_matches == 1:
        return 0.5
    elif total_matches == 2:
        return 0.8
    else:
        return 1.0
