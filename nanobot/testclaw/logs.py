"""Structured event logging and report generation for testclaw."""

from __future__ import annotations

import json
from pathlib import Path

from nanobot.testclaw.state import TestEvent, TestReport, TestSessionState, dump_json
from nanobot.utils.helpers import ensure_dir


class TestJournal:
    """Append JSONL events and maintain roll-up reports."""

    def __init__(self, session_root: Path):
        self.session_root = ensure_dir(session_root)
        self.events_path = self.session_root / "events.jsonl"
        self.report_json_path = self.session_root / "report.json"
        self.report_text_path = self.session_root / "report.txt"

    def append(self, event: TestEvent) -> None:
        with open(self.events_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.to_dict(), ensure_ascii=False) + "\n")

    def load_events(self) -> list[TestEvent]:
        if not self.events_path.exists():
            return []
        events: list[TestEvent] = []
        with open(self.events_path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    events.append(TestEvent.from_dict(json.loads(line)))
        return events

    def build_report(self, state: TestSessionState) -> TestReport:
        events = self.load_events()
        errors = [item.error for item in events if item.error]
        tools_used = sorted({name for item in events for name in item.tools_used if name})
        return TestReport(
            session_id=state.session_id,
            scenario=state.scenario,
            status=state.status,
            loaded_skills=state.loaded_skills,
            started_at=state.started_at,
            updated_at=state.updated_at,
            event_count=len(events),
            last_command=state.last_command,
            last_input=state.last_input,
            last_response=state.last_response,
            errors=errors,
            tools_used=tools_used,
        )

    def write_report(self, state: TestSessionState) -> TestReport:
        report = self.build_report(state)
        dump_json(self.report_json_path, report.to_dict())
        lines = [
            f"session_id / 会话ID: {report.session_id}",
            f"template / 模板: {report.scenario or '(none)'}",
            f"status / 状态: {report.status}",
            f"loaded_skills / 已加载技能: {', '.join(report.loaded_skills) if report.loaded_skills else '(none)'}",
            f"started_at / 开始时间: {report.started_at}",
            f"updated_at / 更新时间: {report.updated_at}",
            f"event_count / 事件数: {report.event_count}",
            f"last_command / 最后命令: {report.last_command or '(none)'}",
            f"last_input / 最后输入: {report.last_input or '(none)'}",
            f"last_response / 最后响应: {report.last_response or '(none)'}",
            f"tools_used / 使用工具: {', '.join(report.tools_used) if report.tools_used else '(none)'}",
            f"errors / 错误: {' | '.join(report.errors) if report.errors else '(none)'}",
        ]
        self.report_text_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return report
