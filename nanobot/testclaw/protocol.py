"""Unified /test protocol parsing."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedProtocolCommand:
    """Normalized test command."""

    action: str
    template: str | None = None
    message: str | None = None
    session_id: str | None = None


def build_start_command(template: str | None = None) -> str:
    return f"/test start {template}".strip() if template else "/test start"


def build_inject_command(message: str) -> str:
    return f"/test inject {message}".strip()


def build_reset_command() -> str:
    return "/test reset"


def build_status_command() -> str:
    return "/test status"


def build_report_command(session_id: str | None = None) -> str:
    return f"/test report {session_id}".strip() if session_id else "/test report"


def parse_test_protocol(text: str) -> ParsedProtocolCommand:
    """Parse slash-style test commands into a normalized structure."""
    raw = text.strip()
    if not raw:
        raise ValueError("Empty test command.")
    if not raw.startswith("/test "):
        raise ValueError("Unsupported protocol. Expected '/test ...'.")

    parts = raw.split(" ", 2)
    if len(parts) < 2:
        raise ValueError("Incomplete test command.")

    action = parts[1].strip().lower()
    payload = parts[2].strip() if len(parts) == 3 else ""

    if action == "start":
        return ParsedProtocolCommand(action=action, template=payload or None)
    if action == "inject":
        if not payload:
            raise ValueError("Message is required for '/test inject'.")
        return ParsedProtocolCommand(action=action, message=payload)
    if action == "reset":
        return ParsedProtocolCommand(action=action)
    if action == "status":
        return ParsedProtocolCommand(action=action)
    if action == "report":
        return ParsedProtocolCommand(action=action, session_id=payload or None)

    raise ValueError(f"Unsupported test command action: {action}")
