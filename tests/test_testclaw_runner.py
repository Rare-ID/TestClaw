from __future__ import annotations

import json
from pathlib import Path

from nanobot.config.schema import Config
from nanobot.providers.base import LLMProvider, LLMResponse
from nanobot.testclaw.runner import TestClawService as Service


class EchoProvider(LLMProvider):
    def __init__(self):
        super().__init__(api_key="test-key")

    async def chat(
        self,
        messages,
        tools=None,
        model=None,
        max_tokens=4096,
        temperature=0.7,
        reasoning_effort=None,
        tool_choice=None,
    ) -> LLMResponse:
        user_messages = [item for item in messages if item.get("role") == "user"]
        content = user_messages[-1]["content"] if user_messages else ""
        if isinstance(content, list):
            content = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
        return LLMResponse(content=f"ECHO: {content}")

    def get_default_model(self) -> str:
        return "test-model"


def make_service(tmp_path: Path) -> Service:
    config = Config()
    config.agents.defaults.workspace = str(tmp_path / "workspace")
    return Service(config=config, provider_factory=lambda _config: EchoProvider())


def test_start_inject_reset_creates_isolated_runtime(tmp_path: Path):
    service = make_service(tmp_path)

    start = service.start()
    state = start["state"]
    session_id = state["session_id"]
    workspace_dir = Path(state["workspace_dir"])
    assert workspace_dir.exists()
    assert state["template"] is None

    inject = service.run_protocol("/test inject hello world")
    assert "hello world" in inject["response"]
    assert inject["state"]["status"] == "active"

    report_path = workspace_dir.parent / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["session_id"] == session_id
    assert report["event_count"] == 2

    reset = service.reset()
    assert reset["state"]["status"] == "reset"
    assert not workspace_dir.exists()
    assert service.status()["active_session"] is None

    second = service.start()
    assert second["state"]["session_id"] != session_id


def test_custom_template_copies_workspace_skills(tmp_path: Path):
    service = make_service(tmp_path)
    workspace = Path(service.config.workspace_path)

    custom_skill = workspace / "skills" / "demo-skill"
    custom_skill.mkdir(parents=True, exist_ok=True)
    (custom_skill / "SKILL.md").write_text("# Demo\n", encoding="utf-8")

    templates_dir = workspace / "testclaw" / "scenarios"
    templates_dir.mkdir(parents=True, exist_ok=True)
    template_file = templates_dir / "custom.json"
    template_file.write_text(
        json.dumps(
            {
                "name": "custom-template",
                "description": "custom",
                "instructions": "Use the loaded skill when appropriate.",
                "active_skills": ["demo-skill"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    result = service.start("custom-template")
    state = result["state"]
    copied_skill = Path(state["workspace_dir"]) / "skills" / "demo-skill" / "SKILL.md"
    assert copied_skill.exists()
    assert state["loaded_skills"] == ["demo-skill"]
    assert state["template"] == "custom-template"
