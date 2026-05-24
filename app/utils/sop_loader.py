"""
sop_loader.py — Load and search the SOP knowledge base.

Provides functions to load the SOP JSON, retrieve full text for
prompt injection, and perform targeted keyword lookups.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from app.config import app_config
from app.logger import get_logger

logger = get_logger("sop_loader")

# ---------------------------------------------------------------------------
# Module-level cache
# ---------------------------------------------------------------------------
_sop_cache: Optional[dict[str, Any]] = None


def load_sop(path: Optional[Path] = None) -> dict[str, Any]:
    """Load and cache the SOP knowledge base from disk.

    Args:
        path: Override path to the SOP JSON file.
              Defaults to ``app_config.sop_path``.

    Returns:
        Parsed SOP dictionary.

    Raises:
        FileNotFoundError: If the SOP file does not exist.
        json.JSONDecodeError: If the file contains invalid JSON.
    """
    global _sop_cache

    if _sop_cache is not None:
        return _sop_cache

    sop_path = path or app_config.sop_path

    if not sop_path.exists():
        raise FileNotFoundError(f"SOP file not found at {sop_path}")

    with open(sop_path, "r", encoding="utf-8") as f:
        _sop_cache = json.load(f)

    logger.info("SOP loaded successfully from %s", sop_path)
    return _sop_cache


def get_sop_text() -> str:
    """Return the full SOP as a formatted JSON string for prompt injection."""
    sop = load_sop()
    return json.dumps(sop, indent=2, ensure_ascii=False)


def search_sop(query: str) -> list[dict[str, Any]]:
    """Perform a simple keyword search across the SOP.

    Searches service names, FAQ questions/answers, and top-level fields.
    Returns a list of matching items with their source section.

    Args:
        query: The search term (case-insensitive).

    Returns:
        List of dicts with ``section``, ``key``, and ``value`` fields.
    """
    sop = load_sop()
    query_lower = query.lower()
    results: list[dict[str, Any]] = []

    # Search services
    services = sop.get("services", {})
    for name, details in services.items():
        searchable = f"{name} {json.dumps(details)}".lower()
        if query_lower in searchable:
            results.append({
                "section": "services",
                "key": name,
                "value": details,
            })

    # Search FAQs
    faqs = sop.get("faq", [])
    for faq in faqs:
        searchable = f"{faq.get('question', '')} {faq.get('answer', '')}".lower()
        if query_lower in searchable:
            results.append({
                "section": "faq",
                "key": faq.get("question", ""),
                "value": faq.get("answer", ""),
            })

    # Search top-level string fields
    for key, value in sop.items():
        if isinstance(value, str) and query_lower in value.lower():
            results.append({
                "section": "general",
                "key": key,
                "value": value,
            })

    # Search booking info
    booking = sop.get("booking", {})
    if isinstance(booking, dict):
        searchable = json.dumps(booking).lower()
        if query_lower in searchable:
            results.append({
                "section": "booking",
                "key": "booking",
                "value": booking,
            })

    logger.debug("SOP search for '%s' returned %d result(s)", query, len(results))
    return results


def get_service_names() -> list[str]:
    """Return a list of all service names from the SOP."""
    sop = load_sop()
    return list(sop.get("services", {}).keys())


def get_escalation_rules() -> list[str]:
    """Return the list of escalation rules from the SOP."""
    sop = load_sop()
    return sop.get("escalation_rules", [])


def clear_cache() -> None:
    """Clear the SOP cache (useful for testing)."""
    global _sop_cache
    _sop_cache = None
