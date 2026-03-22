"""Core session controller and service for testclaw."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
import shutil
from typing import Any, Callable
from uuid import uuid4

from nanobot.agent.loop import AgentLoop
from nanobot.agent.skills import SkillsLoader
from nanobot.bus.queue import MessageBus
from nanobot.config.paths import get_workspace_path
from nanobot.config.schema import Config
from nanobot.cron.service import CronService
from nanobot.session.manager import SessionManager
from nanobot.testclaw.logs import TestJournal
from nanobot.testclaw.protocol import parse_test_protocol
from nanobot.testclaw.scenarios import ScenarioRegistry
from nanobot.testclaw.state import ScenarioSpec, StateStore, TestEvent, TestSessionState, load_json
from nanobot.utils.helpers import ensure_dir, sync_workspace_templates


ProviderFactory = Callable[[Config], Any]

ADHOC_TEMPLATE = ScenarioSpec(
    name="adhoc",
    description="Free chat session with no required template / 无需模板的自由聊天会话。",
    instructions="",
    active_skills=[],
    source="adhoc",
)


class NoActiveSessionError(RuntimeError):
    """Raised when an operation requires an active test session."""


class TestSessionController:
    """Manage isolated per-test workspaces and lifecycle state."""

    BOOTSTRAP_FILES = ("AGENTS.md", "SOUL.md", "USER.md", "TOOLS.md")

    def __init__(self, config: Config):
        self.config = config
        self.base_workspace = get_workspace_path(str(config.workspace_path))
        self.runtime_root = ensure_dir(self.base_workspace / "testclaw")
        self.sessions_root = ensure_dir(self.runtime_root / "sessions")
        self.registry = ScenarioRegistry(self.base_workspace)
        self.state_store = StateStore(self.runtime_root)
        self.repo_root = Path(__file__).resolve().parents[2]

    def list_scenarios(self) -> list[ScenarioSpec]:
        return self.registry.list()

    def load_current(self) -> TestSessionState | None:
        return self.state_store.load_current()

    def session_root(self, session_id: str) -> Path:
        return self.sessions_root / session_id

    def session_workspace(self, session_id: str) -> Path:
        return self.session_root(session_id) / "workspace"

    def journal(self, session_id: str) -> TestJournal:
        return TestJournal(self.session_root(session_id))

    def _scenario_or_fail(self, name: str | None) -> ScenarioSpec:
        if not name:
            return ADHOC_TEMPLATE
        try:
            return self.registry.get(name)
        except KeyError as exc:
            available = ", ".join(self.registry.names()) or "(none)"
            raise ValueError(
                f"Unknown template '{name}'. Available templates: {available} / 未知模板 '{name}'。可用模板: {available}"
            ) from exc

    def _materialize_skill(self, session_workspace: Path, skill_name: str) -> None:
        workspace_source = self.base_workspace / "skills" / skill_name
        if workspace_source.exists():
            shutil.copytree(workspace_source, session_workspace / "skills" / skill_name, dirs_exist_ok=True)
            return

        loader = SkillsLoader(self.base_workspace)
        if loader.load_skill(skill_name) is None:
            raise ValueError(
                f"Skill '{skill_name}' is not available in workspace or built-in skills. / 技能 '{skill_name}' 不存在于 workspace 或内置技能中。"
            )

    def _seed_workspace(self, session_workspace: Path, scenario: ScenarioSpec) -> None:
        sync_workspace_templates(session_workspace, silent=True)
        for filename in self.BOOTSTRAP_FILES:
            candidates = [self.base_workspace / filename, self.repo_root / filename]
            for candidate in candidates:
                if candidate.exists():
                    shutil.copy2(candidate, session_workspace / filename)
                    break
        for skill_name in scenario.active_skills:
            self._materialize_skill(session_workspace, skill_name)

    def start(self, template_name: str | None = None) -> TestSessionState:
        scenario = self._scenario_or_fail(template_name)
        session_id = f"{datetime.now().strftime('%Y%m%dT%H%M%S')}-{uuid4().hex[:8]}"
        session_key = f"testclaw:{session_id}"
        session_root = ensure_dir(self.session_root(session_id))
        session_workspace = ensure_dir(self.session_workspace(session_id))
        self._seed_workspace(session_workspace, scenario)
        state = TestSessionState(
            session_id=session_id,
            session_key=session_key,
            scenario=None if scenario.source == "adhoc" else scenario.name,
            status="ready",
            loaded_skills=scenario.active_skills,
            session_dir=str(session_root),
            workspace_dir=str(session_workspace),
            last_command="/test start",
        )
        journal = self.journal(session_id)
        journal.append(
            TestEvent(
                session_id=session_id,
                scenario=None if scenario.source == "adhoc" else scenario.name,
                command="/test start",
                status=state.status,
                loaded_skills=state.loaded_skills,
            )
        )
        journal.write_report(state)
        self.state_store.save_current(state)
        return state

    def require_current(self) -> TestSessionState:
        state = self.load_current()
        if not state:
            raise NoActiveSessionError("No active test session. Run '/test start' first. / 当前没有活动测试会话，请先执行 '/test start'。")
        return state

    def finalize(self, state: TestSessionState) -> None:
        self.journal(state.session_id).write_report(state)

    def reset(self) -> TestSessionState:
        state = self.require_current()
        state.touch(status="reset")
        state.last_command = "/test reset"
        journal = self.journal(state.session_id)
        journal.append(
            TestEvent(
                session_id=state.session_id,
                scenario=state.scenario,
                command="/test reset",
                status=state.status,
                loaded_skills=state.loaded_skills,
            )
        )
        self.finalize(state)

        workspace_dir = Path(state.workspace_dir)
        if workspace_dir.exists():
            shutil.rmtree(workspace_dir)

        cron_dir = self.session_root(state.session_id) / "cron"
        if cron_dir.exists():
            shutil.rmtree(cron_dir)

        self.state_store.clear_current()
        return state


class TestClawService:
    """High-level service shared by CLI and Web entry points."""

    def __init__(self, config: Config, provider_factory: ProviderFactory | None = None):
        self.config = config
        self.controller = TestSessionController(config)
        self.provider_factory = provider_factory or self._default_provider_factory

    @staticmethod
    def from_runtime(
        config_path: str | None = None,
        workspace: str | None = None,
        provider_factory: ProviderFactory | None = None,
    ) -> "TestClawService":
        from nanobot.cli.commands import _load_runtime_config

        config = _load_runtime_config(config=config_path, workspace=workspace)
        return TestClawService(config=config, provider_factory=provider_factory)

    @staticmethod
    def _default_provider_factory(config: Config) -> Any:
        from nanobot.cli.commands import _make_provider

        return _make_provider(config)

    def _scenario(self, state: TestSessionState) -> ScenarioSpec:
        return self.controller._scenario_or_fail(state.scenario)

    def _build_input(self, scenario: ScenarioSpec, message: str) -> str:
        if not scenario.instructions:
            return message
        return (
            f"[Test Template: {scenario.name}]\n"
            f"{scenario.instructions}\n\n"
            f"[User Message]\n{message}"
        )

    async def _run_agent(self, state: TestSessionState, message: str) -> tuple[str, list[str]]:
        scenario = self._scenario(state)
        workspace_dir = Path(state.workspace_dir)
        session_manager = SessionManager(workspace_dir)
        before_messages = len(session_manager.get_or_create(state.session_key).messages)

        provider = self.provider_factory(self.config)
        bus = MessageBus()
        cron = CronService(self.controller.session_root(state.session_id) / "cron" / "jobs.json")
        agent = AgentLoop(
            bus=bus,
            provider=provider,
            workspace=workspace_dir,
            model=self.config.agents.defaults.model,
            max_iterations=self.config.agents.defaults.max_tool_iterations,
            context_window_tokens=self.config.agents.defaults.context_window_tokens,
            web_search_config=self.config.tools.web.search,
            web_proxy=self.config.tools.web.proxy or None,
            exec_config=self.config.tools.exec,
            cron_service=cron,
            restrict_to_workspace=self.config.tools.restrict_to_workspace,
            session_manager=session_manager,
            mcp_servers=self.config.tools.mcp_servers,
            channels_config=self.config.channels,
        )
        response = ""
        try:
            response = await agent.process_direct(
                self._build_input(scenario, message),
                session_key=state.session_key,
                channel="testclaw",
                chat_id=state.session_id,
                active_skill_names=state.loaded_skills,
                metadata={"testclaw": True, "template": state.scenario},
            )
        finally:
            await agent.close_mcp()

        session = session_manager.get_or_create(state.session_key)
        delta = session.messages[before_messages:]
        tools_used = sorted(
            {
                str(item.get("name"))
                for item in delta
                if item.get("role") == "tool" and item.get("name")
            }
        )
        return response, tools_used

    async def inject(self, message: str) -> dict[str, Any]:
        state = self.controller.require_current()
        try:
            response, tools_used = await self._run_agent(state, message)
            state.touch(status="active")
            state.last_command = "/test inject"
            state.last_input = message
            state.last_response = response
            state.error = None
            event = TestEvent(
                session_id=state.session_id,
                scenario=state.scenario,
                command="/test inject",
                status=state.status,
                loaded_skills=state.loaded_skills,
                input_message=message,
                agent_response=response,
                tools_used=tools_used,
            )
        except Exception as exc:
            state.touch(status="failed")
            state.last_command = "/test inject"
            state.last_input = message
            state.error = str(exc)
            event = TestEvent(
                session_id=state.session_id,
                scenario=state.scenario,
                command="/test inject",
                status=state.status,
                loaded_skills=state.loaded_skills,
                input_message=message,
                error=str(exc),
            )
            self.controller.state_store.save_current(state)
            journal = self.controller.journal(state.session_id)
            journal.append(event)
            journal.write_report(state)
            raise RuntimeError(str(exc)) from exc

        self.controller.state_store.save_current(state)
        journal = self.controller.journal(state.session_id)
        journal.append(event)
        report = journal.write_report(state)
        return {"state": state.to_dict(), "response": response, "tools_used": tools_used, "report": report.to_dict()}

    def start(self, template: str | None = None) -> dict[str, Any]:
        state = self.controller.start(template)
        report = self.controller.journal(state.session_id).build_report(state)
        return {"state": state.to_dict(), "report": report.to_dict()}

    def reset(self) -> dict[str, Any]:
        state = self.controller.reset()
        report = load_json(self.controller.journal(state.session_id).report_json_path) or {}
        return {"state": state.to_dict(), "report": report}

    def status(self) -> dict[str, Any]:
        state = self.controller.load_current()
        templates = [asdict(item) for item in self.controller.list_scenarios()]
        return {
            "active_session": state.to_dict() if state else None,
            "templates": templates,
            "presets": templates,
            "scenarios": templates,
        }

    def report(self, session_id: str | None = None) -> dict[str, Any]:
        resolved = session_id or (self.controller.load_current().session_id if self.controller.load_current() else None)
        if not resolved:
            raise NoActiveSessionError("No active or requested session report. / 当前没有活动会话，也未指定要读取的报告。")
        journal = self.controller.journal(resolved)
        report = load_json(journal.report_json_path)
        if report is None:
            raise FileNotFoundError(f"Report not found for session '{resolved}'. / 未找到会话 '{resolved}' 的报告。")
        return report

    def events(self, session_id: str | None = None) -> list[dict[str, Any]]:
        """Return structured events for a test session."""
        resolved = session_id or (self.controller.load_current().session_id if self.controller.load_current() else None)
        if not resolved:
            raise NoActiveSessionError("No active or requested session events. / 当前没有活动会话，也未指定要读取的事件流。")
        journal = self.controller.journal(resolved)
        return [item.to_dict() for item in journal.load_events()]

    async def handle_protocol(self, command: str) -> dict[str, Any]:
        parsed = parse_test_protocol(command)
        if parsed.action == "start":
            return self.start(parsed.template)
        if parsed.action == "inject":
            return await self.inject(parsed.message or "")
        if parsed.action == "reset":
            return self.reset()
        if parsed.action == "status":
            return self.status()
        if parsed.action == "report":
            return self.report(parsed.session_id)
        raise ValueError(f"Unsupported action: {parsed.action}")

    def run_protocol(self, command: str) -> dict[str, Any]:
        return asyncio.run(self.handle_protocol(command))
