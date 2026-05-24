"""
config.py — Centralised configuration management.

Loads environment variables from .env and exposes typed configuration
objects used throughout the application. All secrets and tunables live here.
"""

from __future__ import annotations

import os
from pathlib import Path
from dataclasses import dataclass, field

from dotenv import load_dotenv  # pyrefly: ignore[missing-import]

# ---------------------------------------------------------------------------
# Load .env from project root
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class GeminiConfig:
    """Settings for the Gemini API client."""

    api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.0-flash"))
    temperature: float = field(
        default_factory=lambda: float(os.getenv("GEMINI_TEMPERATURE", "0.2"))
    )
    max_tokens: int = field(
        default_factory=lambda: int(os.getenv("GEMINI_MAX_TOKENS", "1024"))
    )

    def validate(self) -> None:
        """Raise if the configuration is incomplete."""
        if not self.api_key or self.api_key.startswith("your_key"):
            raise EnvironmentError(
                "GEMINI_API_KEY is missing or still set to the placeholder. "
                "Copy .env.example → .env and add your real key."
            )


@dataclass(frozen=True)
class AppConfig:
    """Application-wide settings."""

    sop_path: Path = field(
        default_factory=lambda: _PROJECT_ROOT / os.getenv("SOP_PATH", "data/sop.json")
    )
    escalation_log_path: Path = field(
        default_factory=lambda: _PROJECT_ROOT
        / os.getenv("ESCALATION_LOG_PATH", "logs/escalation_logs.json")
    )
    confidence_threshold: float = field(
        default_factory=lambda: float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))
    )
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").upper()
    )
    max_unanswered_before_escalation: int = 2


# ---------------------------------------------------------------------------
# Singleton instances
# ---------------------------------------------------------------------------
gemini_config = GeminiConfig()
app_config = AppConfig()
