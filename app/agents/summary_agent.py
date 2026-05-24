"""
summary_agent.py — Conversation summary generator.

Produces a structured, human-readable summary of the entire
support conversation for the clinic team's review.
"""

from __future__ import annotations

from app.config import gemini_config
from app.logger import get_logger
from app.models import ConversationSummary
from app.prompts import get_summary_system_prompt
from app.services.gemini_client import generate_response
from app.utils.conversation_memory import ConversationMemory

logger = get_logger("summary_agent")


class SummaryAgent:
    """Generates structured post-conversation summaries.

    Analyses the full conversation transcript and produces a
    ``ConversationSummary`` with intent, lead data, escalation
    info, SOP gaps, and recommended next actions.
    """

    def __init__(self) -> None:
        self._system_prompt = get_summary_system_prompt()

    def summarise(self, memory: ConversationMemory) -> tuple[str, ConversationSummary]:
        """Generate a structured summary of the conversation.

        Args:
            memory: The full conversation memory.

        Returns:
            A tuple of (formatted_markdown_summary, ConversationSummary_model).
        """
        logger.info("Generating conversation summary — session=%s", memory.state.session_id)

        transcript = memory.get_transcript()

        # Build context with metadata
        context_parts = [
            f"## Conversation Transcript\n\n{transcript}",
        ]

        if memory.lead_data:
            context_parts.append(
                f"\n\n## Lead Data Collected\n{_format_dict(memory.lead_data)}"
            )

        if memory.is_escalated:
            context_parts.append(
                f"\n\n## Escalation\nReason: {memory.state.escalation_reason}"
            )

        if memory.sop_gaps:
            context_parts.append(
                f"\n\n## SOP Gaps\n" + "\n".join(f"- {g}" for g in memory.sop_gaps)
            )

        context = "\n".join(context_parts)

        messages = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": context},
        ]

        markdown_summary = generate_response(
            messages=messages,
            temperature=0.3,
            max_tokens=gemini_config.max_tokens,
        )

        # Build the structured model
        summary_model = ConversationSummary(
            session_id=memory.state.session_id,
            customer_intent=_extract_intent(markdown_summary),
            important_details=_extract_list(markdown_summary, "Important Details"),
            lead_qualification=memory.lead_data,
            escalation_reason=(
                memory.state.escalation_reason.value
                if memory.state.escalation_reason
                else None
            ),
            sop_gaps=memory.sop_gaps,
            recommended_action=_extract_field(markdown_summary, "Recommended Next Action"),
        )

        logger.info("Summary generated successfully")
        return markdown_summary, summary_model


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _format_dict(d: dict) -> str:
    """Format a dict as a bullet list."""
    return "\n".join(f"- **{k}**: {v}" for k, v in d.items())


def _extract_intent(markdown: str) -> str:
    """Extract the customer intent line from the summary."""
    for line in markdown.split("\n"):
        if "Customer Intent" in line:
            return line.split(":", 1)[-1].strip().strip("*")
    return "Not determined"


def _extract_field(markdown: str, field_name: str) -> str:
    """Extract a named field from the summary."""
    for line in markdown.split("\n"):
        if field_name in line:
            return line.split(":", 1)[-1].strip().strip("*")
    return ""


def _extract_list(markdown: str, section_name: str) -> list[str]:
    """Extract a bullet list from a named section."""
    lines = markdown.split("\n")
    in_section = False
    items: list[str] = []

    for line in lines:
        if section_name in line:
            in_section = True
            continue
        if in_section:
            stripped = line.strip()
            if stripped.startswith("- "):
                items.append(stripped[2:])
            elif stripped and not stripped.startswith("-"):
                break  # Reached next section

    return items
