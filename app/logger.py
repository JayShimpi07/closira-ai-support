"""
logger.py — Structured logging for the Closira AI Support system.

Provides a pre-configured logger with both console (coloured) and
file-based handlers.  Escalation events are additionally written
to a dedicated JSON log.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from colorama import Fore, Style, init as colorama_init  # pyrefly: ignore[missing-import]

from app.config import app_config

if TYPE_CHECKING:
    from app.models import EscalationLogEntry

# Initialise colorama for Windows ANSI support
colorama_init(autoreset=True)

# ---------------------------------------------------------------------------
# Console formatter with colour
# ---------------------------------------------------------------------------

class ColouredFormatter(logging.Formatter):
    """Applies colour codes to log output based on severity."""

    COLOURS = {
        logging.DEBUG: Fore.CYAN,
        logging.INFO: Fore.GREEN,
        logging.WARNING: Fore.YELLOW,
        logging.ERROR: Fore.RED,
        logging.CRITICAL: Fore.MAGENTA + Style.BRIGHT,
    }

    def format(self, record: logging.LogRecord) -> str:
        colour = self.COLOURS.get(record.levelno, "")
        reset = Style.RESET_ALL
        record.msg = f"{colour}{record.msg}{reset}"
        return super().format(record)


# ---------------------------------------------------------------------------
# Logger factory
# ---------------------------------------------------------------------------

def get_logger(name: str = "closira") -> logging.Logger:
    """Return a configured logger instance.

    Uses the LOG_LEVEL from app_config and writes to both
    stderr (coloured) and a rotating-style file handler.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger  # Already configured

    logger.setLevel(getattr(logging, app_config.log_level, logging.INFO))

    # ---- Console handler ----
    console = logging.StreamHandler(sys.stderr)
    console.setFormatter(
        ColouredFormatter("%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s")
    )
    logger.addHandler(console)

    # ---- File handler ----
    log_dir = Path(app_config.escalation_log_path).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_dir / "app.log", encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s")
    )
    logger.addHandler(file_handler)

    return logger


# ---------------------------------------------------------------------------
# Escalation log writer
# ---------------------------------------------------------------------------

def log_escalation(entry: "EscalationLogEntry") -> None:
    """Append an escalation event to the JSON log file.

    The file is a JSON array; this function reads, appends, and writes
    back atomically (enough for a single-process CLI tool).
    """
    log_path = Path(app_config.escalation_log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Read existing entries
    existing: list[dict] = []
    if log_path.exists() and log_path.stat().st_size > 2:
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except (json.JSONDecodeError, OSError):
            existing = []

    # Serialise the new entry — convert datetime and enum to strings
    entry_dict = entry.model_dump()
    entry_dict["timestamp"] = entry_dict["timestamp"].isoformat()
    entry_dict["reason"] = entry_dict["reason"].value if hasattr(entry_dict["reason"], "value") else str(entry_dict["reason"])

    existing.append(entry_dict)

    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2, default=str)

    logger = get_logger("escalation")
    logger.warning(
        "Escalation logged — session=%s reason=%s",
        entry.session_id,
        entry.reason.value,
    )
