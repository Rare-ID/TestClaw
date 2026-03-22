"""State models and persistence for testclaw."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from nanobot.utils.helpers import ensure_dir


def _iso_now() -> str:
    return datetime.now().isoformat()


@dataclass
class ScenarioSpec:
    """A declarative test template preset."""

    name: str
    description: str
    instructions: str = ""
    active_skills: list[str] = field(default_factory=list)
    source: str = "builtin"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScenarioSpec":
        return cls(
            name=str(data["name"]),
            description=str(data.get("description", "")),
            instructions=str(data.get("instructions", "")),
            active_skills=[str(item) for item in data.get("active_skills", [])],
            source=str(data.get("source", "custom")),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TestSessionState:
    """Explicit state for the active test session."""

    session_id: str
    session_key: str
    scenario: str | None
    status: str
    loaded_skills: list[str]
    session_dir: str
    workspace_dir: str
    started_at: str = field(default_factory=_iso_now)
    updated_at: str = field(default_factory=_iso_now)
    last_command: str | None = None
    last_input: str | None = None
    last_response: str | None = None
    error: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TestSessionState":
        template = data.get("template", data.get("scenario"))
        return cls(
            session_id=str(data["session_id"]),
            session_key=str(data["session_key"]),
            scenario=str(template) if template is not None else None,
            status=str(data["status"]),
            loaded_skills=[str(item) for item in data.get("loaded_skills", [])],
            session_dir=str(data["session_dir"]),
            workspace_dir=str(data["workspace_dir"]),
            started_at=str(data.get("started_at", _iso_now())),
            updated_at=str(data.get("updated_at", _iso_now())),
            last_command=data.get("last_command"),
            last_input=data.get("last_input"),
            last_response=data.get("last_response"),
            error=data.get("error"),
        )

    def touch(self, *, status: str | None = None) -> None:
        if status:
            self.status = status
        self.updated_at = _iso_now()

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["template"] = payload["scenario"]
        return payload


@dataclass
class TestEvent:
    """A structured, append-only test event."""

    session_id: str
    scenario: str | None
    command: str
    status: str
    loaded_skills: list[str]
    input_message: str | None = None
    agent_response: str | None = None
    tools_used: list[str] = field(default_factory=list)
    error: str | None = None
    timestamp: str = field(default_factory=_iso_now)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TestEvent":
        template = data.get("template", data.get("scenario"))
        return cls(
            session_id=str(data["session_id"]),
            scenario=str(template) if template is not None else None,
            command=str(data["command"]),
            status=str(data["status"]),
            loaded_skills=[str(item) for item in data.get("loaded_skills", [])],
            input_message=data.get("input_message"),
            agent_response=data.get("agent_response"),
            tools_used=[str(item) for item in data.get("tools_used", [])],
            error=data.get("error"),
            timestamp=str(data.get("timestamp", _iso_now())),
        )

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["template"] = payload["scenario"]
        return payload


@dataclass
class TestReport:
    """Roll-up report for a test session."""

    session_id: str
    scenario: str | None
    status: str
    loaded_skills: list[str]
    started_at: str
    updated_at: str
    event_count: int
    last_command: str | None = None
    last_input: str | None = None
    last_response: str | None = None
    errors: list[str] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["template"] = payload["scenario"]
        return payload


def dump_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


class StateStore:
    """Persist the currently active session pointer."""

    def __init__(self, runtime_root: Path):
        self.runtime_root = ensure_dir(runtime_root)
        self.state_dir = ensure_dir(self.runtime_root / "state")
        self.current_session_path = self.state_dir / "current_session.json"

    def save_current(self, state: TestSessionState) -> None:
        dump_json(self.current_session_path, state.to_dict())

    def load_current(self) -> TestSessionState | None:
        data = load_json(self.current_session_path)
        return TestSessionState.from_dict(data) if data else None

    def clear_current(self) -> None:
        if self.current_session_path.exists():
            self.current_session_path.unlink()
