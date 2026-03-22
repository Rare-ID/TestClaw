from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from nanobot.config.schema import Config
from nanobot.providers.base import LLMProvider, LLMResponse
from nanobot.testclaw.cli import app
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


def test_cli_commands(monkeypatch, tmp_path: Path):
    config = Config()
    config.agents.defaults.workspace = str(tmp_path / "workspace")
    service = Service(config=config, provider_factory=lambda _config: EchoProvider())

    monkeypatch.setattr("nanobot.testclaw.cli._build_service", lambda config, workspace: service)
    runner = CliRunner()

    start = runner.invoke(app, ["test", "start"])
    assert start.exit_code == 0
    assert '"template": null' in start.stdout

    inject = runner.invoke(app, ["test", "inject", "hello"])
    assert inject.exit_code == 0
    assert "hello" in inject.stdout

    status = runner.invoke(app, ["test", "status"])
    assert status.exit_code == 0
    assert '"active_session"' in status.stdout


def test_cli_onboard_delegates_to_nanobot(monkeypatch):
    calls: list[str] = []

    def fake_onboard():
        calls.append("called")

    monkeypatch.setattr("nanobot.cli.commands.onboard", fake_onboard)
    runner = CliRunner()

    result = runner.invoke(app, ["onboard"])

    assert result.exit_code == 0
    assert calls == ["called"]
