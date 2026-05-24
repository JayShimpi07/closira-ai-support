"""
main.py — CLI entry point for the Closira AI Support system.

Provides a rich, coloured terminal interface for interacting
with the AI support workflow.

Usage:
    python -m app.main
"""

from __future__ import annotations

import sys

from colorama import Fore, Style, init as colorama_init  # pyrefly: ignore[missing-import]

from app.logger import get_logger
from app.workflow import SupportWorkflow

# Initialise colorama for cross-platform ANSI support
colorama_init(autoreset=True)

logger = get_logger("main")

# ---------------------------------------------------------------------------
# CLI formatting helpers
# ---------------------------------------------------------------------------

BANNER = f"""
{Fore.MAGENTA}{Style.BRIGHT}
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        🌸  CLOSIRA AI SUPPORT  —  Bloom Aesthetics Clinic    ║
║                                                              ║
║        Intelligent Customer Support Workflow Engine           ║
║        Powered by Gemini · SOP-Grounded · Safe & Reliable    ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
{Style.RESET_ALL}"""

HELP_TEXT = f"""
{Fore.CYAN}Commands:{Style.RESET_ALL}
  {Fore.YELLOW}exit / quit / bye{Style.RESET_ALL}  — End the conversation and generate summary
  {Fore.YELLOW}summary{Style.RESET_ALL}             — Generate conversation summary now
  {Fore.YELLOW}help{Style.RESET_ALL}                — Show this help text
"""


def _print_assistant(text: str) -> None:
    """Print an assistant message with formatting."""
    print(f"\n{Fore.GREEN}{Style.BRIGHT}🤖 Bloom:{Style.RESET_ALL}")
    # Indent the response for readability
    for line in text.split("\n"):
        print(f"   {Fore.WHITE}{line}{Style.RESET_ALL}")
    print()


def _print_escalation_badge(text: str) -> None:
    """Print an escalation notification."""
    print(f"\n{Fore.RED}{Style.BRIGHT}⚠️  ESCALATION DETECTED{Style.RESET_ALL}")
    for line in text.split("\n"):
        print(f"   {Fore.YELLOW}{line}{Style.RESET_ALL}")
    print()


def _print_summary(text: str) -> None:
    """Print the conversation summary with formatting."""
    print(f"\n{Fore.CYAN}{Style.BRIGHT}")
    for line in text.split("\n"):
        print(f"  {line}")
    print(Style.RESET_ALL)


def _get_user_input() -> str:
    """Read user input with a styled prompt."""
    try:
        return input(f"{Fore.BLUE}{Style.BRIGHT}👤 You: {Style.RESET_ALL}").strip()
    except (EOFError, KeyboardInterrupt):
        return "exit"


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the interactive CLI support workflow."""
    print(BANNER)
    print(HELP_TEXT)

    try:
        workflow = SupportWorkflow()
    except EnvironmentError as exc:
        print(f"\n{Fore.RED}{Style.BRIGHT}❌ Configuration Error:{Style.RESET_ALL}")
        print(f"   {exc}")
        print(f"\n   {Fore.YELLOW}Please copy .env.example to .env and add your Gemini API key.{Style.RESET_ALL}\n")
        sys.exit(1)

    # Display the greeting
    greeting = workflow.start()
    _print_assistant(greeting)

    # Conversation loop
    while not workflow.is_ended:
        user_input = _get_user_input()

        if not user_input:
            continue

        if user_input.lower() == "help":
            print(HELP_TEXT)
            continue

        # Process through the workflow
        try:
            response = workflow.process(user_input)
        except Exception as exc:
            logger.error("Unexpected error: %s", exc, exc_info=True)
            print(f"\n{Fore.RED}   An unexpected error occurred. Please try again.{Style.RESET_ALL}\n")
            continue

        # Detect if escalation happened and style accordingly
        if "ESCALATION" in response.upper() or "connecting you" in response.lower():
            _print_escalation_badge(response)
        elif "CONVERSATION SUMMARY" in response.upper():
            _print_summary(response)
        else:
            _print_assistant(response)

    # Final farewell
    print(f"\n{Fore.MAGENTA}{Style.BRIGHT}{'─'*60}")
    print(f"  Session {workflow.session_id} ended. Thank you! 🌸")
    print(f"{'─'*60}{Style.RESET_ALL}\n")


if __name__ == "__main__":
    main()
