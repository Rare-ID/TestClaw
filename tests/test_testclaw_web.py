from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from nanobot.config.schema import Config
from nanobot.providers.base import LLMProvider, LLMResponse
from nanobot.testclaw.runner import TestClawService as Service
from nanobot.testclaw.web import create_app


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


def make_app(tmp_path: Path) -> TestClient:
    config = Config()
    config.agents.defaults.workspace = str(tmp_path / "workspace")
    service = Service(config=config, provider_factory=lambda _config: EchoProvider())
    app = create_app(service=service)
    return TestClient(app)


def test_web_lifecycle(tmp_path: Path):
    client = make_app(tmp_path)

    dashboard = client.get("/")
    assert dashboard.status_code == 200
    assert "IM Simulator" in dashboard.text
    assert "即时消息模拟器" not in dashboard.text

    dashboard_zh = client.get("/?lang=zh-CN")
    assert dashboard_zh.status_code == 200
    assert "即时消息模拟器" in dashboard_zh.text
    assert "IM Simulator" not in dashboard_zh.text

    start = client.post("/api/test/start", json={})
    assert start.status_code == 200
    session_id = start.json()["state"]["session_id"]

    inject = client.post("/api/test/inject", json={"message": "ping"})
    assert inject.status_code == 200
    assert "ping" in inject.json()["response"]

    status = client.get("/api/test/status")
    assert status.status_code == 200
    assert status.json()["active_session"]["session_id"] == session_id

    report = client.get(f"/api/test/report/{session_id}")
    assert report.status_code == 200
    assert report.json()["event_count"] == 2

    events = client.get(f"/api/test/events/{session_id}")
    assert events.status_code == 200
    assert len(events.json()["events"]) == 2

    reset = client.post("/api/test/reset")
    assert reset.status_code == 200
    assert reset.json()["state"]["status"] == "reset"
