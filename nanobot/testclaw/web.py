"""FastAPI dashboard for testclaw."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.templating import Jinja2Templates
import uvicorn

from nanobot.testclaw.runner import NoActiveSessionError, TestClawService


LANG_PACKS = {
    "en": {
        "page_title": "testclaw chat simulator",
        "brand_eyebrow": "Conversation Lab",
        "lede": "Use the chat flow to test agent-native products in a clean, isolated session.",
        "template_label": "Template (Optional)",
        "no_template": "No template · start a clean chat",
        "new_session": "New Session",
        "session": "Session",
        "no_active_session": "No active session",
        "simulator": "IM Simulator",
        "start_heading": "Start a session to begin",
        "chat_subtitle": "Send messages as if you were testing the real product.",
        "idle": "idle",
        "ready": "Ready",
        "empty_title": "Start an IM-style test conversation",
        "empty_body": "Start with a clean session, or optionally use a template preset.",
        "composer_hint": "Messages stay inside the current isolated session.",
        "message_placeholder": "Type a message to test the agent...",
        "send": "Send",
        "reset": "Reset",
        "loaded_skills": "Loaded Skills",
        "no_skills": "No skills loaded",
        "report": "Report",
        "report_none": "No report available yet.",
        "errors": "Errors",
        "none": "None",
        "report_events": "events",
        "report_status": "status",
        "report_tools": "tools",
        "start_with_template": 'Started session with template "{template}"',
        "start_clean": "Started clean ad hoc session",
        "reset_notice": "Session reset and isolated workspace cleaned.",
        "adhoc": "ad hoc",
        "adhoc_session": "ad hoc session",
        "working": "Working...",
        "start_failed": "Failed to start session",
        "inject_failed": "Failed to send message",
        "reset_failed": "Failed to reset session",
        "switch_label": "中文",
        "switch_lang": "zh-CN",
    },
    "zh-CN": {
        "page_title": "testclaw 对话测试模拟器",
        "brand_eyebrow": "对话实验室",
        "lede": "把测试行为拉回真实 IM 对话。左边直接新建 session，模板只是可选预设，中间像发消息一样和 Agent 交互，右边看测试遥测和技能装载。",
        "template_label": "模板（可选）",
        "no_template": "不使用模板，直接开始干净会话",
        "new_session": "新建会话",
        "session": "会话",
        "no_active_session": "当前无活动会话",
        "simulator": "即时消息模拟器",
        "start_heading": "新建会话开始测试",
        "chat_subtitle": "模拟真实会话发送消息，观察 Agent 在干净上下文中的响应。",
        "idle": "空闲",
        "ready": "就绪",
        "empty_title": "像在 IM 里一样开始一段测试对话",
        "empty_body": "点击左侧直接新建一个干净 session，然后像在 IM 里一样发消息。你也可以选一个可选模板，预装一些 skill 或说明。",
        "composer_hint": "当前输入会通过 `/test inject` 进入隔离会话，不会污染下一次测试。",
        "message_placeholder": "输入一条要模拟发送给产品 Agent 的消息...",
        "send": "发送",
        "reset": "重置",
        "loaded_skills": "已加载技能",
        "no_skills": "当前未加载技能",
        "report": "报告",
        "report_none": "暂无可用报告。",
        "errors": "错误",
        "none": "无",
        "report_events": "事件",
        "report_status": "状态",
        "report_tools": "工具",
        "start_with_template": '已使用模板 "{template}" 启动会话',
        "start_clean": "已启动干净会话",
        "reset_notice": "会话已重置，隔离 workspace 已清理。",
        "adhoc": "自由会话",
        "adhoc_session": "自由会话",
        "working": "处理中...",
        "start_failed": "启动会话失败",
        "inject_failed": "发送消息失败",
        "reset_failed": "重置会话失败",
        "switch_label": "English",
        "switch_lang": "en",
    },
}


def _resolve_lang(request: Request) -> str:
    candidate = (request.query_params.get("lang") or "").strip()
    if candidate in LANG_PACKS:
        return candidate
    return "en"


def create_app(
    service: TestClawService | None = None,
    *,
    config_path: str | None = None,
    workspace: str | None = None,
) -> FastAPI:
    """Create the Web dashboard application."""
    app = FastAPI(title="testclaw / 对话测试工具")
    app.state.service = service or TestClawService.from_runtime(config_path=config_path, workspace=workspace)
    templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

    @app.get("/", response_class=HTMLResponse)
    async def dashboard(request: Request) -> HTMLResponse:
        lang = _resolve_lang(request)
        copy = LANG_PACKS[lang]
        status = app.state.service.status()
        active = status["active_session"]
        report = None
        events: list[dict] = []
        if active:
            try:
                report = app.state.service.report(active["session_id"])
            except FileNotFoundError:
                report = None
            try:
                events = app.state.service.events(active["session_id"])
            except (NoActiveSessionError, FileNotFoundError):
                events = []
        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {
                "request": request,
                "status": status,
                "active": active,
                "report": report,
                "events": events,
                "lang": lang,
                "t": copy,
            },
        )

    @app.get("/favicon.ico")
    async def favicon() -> Response:
        return Response(status_code=204)

    @app.get("/api/test/status")
    async def api_status() -> dict:
        return app.state.service.status()

    @app.post("/api/test/start")
    async def api_start(payload: dict[str, str]) -> dict:
        template = (payload.get("template") or payload.get("scenario") or "").strip()
        return app.state.service.start(template or None)

    @app.post("/api/test/inject")
    async def api_inject(payload: dict[str, str]) -> dict:
        message = (payload.get("message") or "").strip()
        if not message:
            raise HTTPException(status_code=400, detail="message is required / 必须提供 message")
        try:
            return await app.state.service.inject(message)
        except NoActiveSessionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/test/reset")
    async def api_reset() -> dict:
        try:
            return app.state.service.reset()
        except NoActiveSessionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/test/report/{session_id}")
    async def api_report(session_id: str) -> dict:
        try:
            return app.state.service.report(session_id)
        except (NoActiveSessionError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/test/events/{session_id}")
    async def api_events(session_id: str) -> dict:
        try:
            return {"events": app.state.service.events(session_id)}
        except (NoActiveSessionError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return app


def serve_dashboard(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    config_path: str | None = None,
    workspace: str | None = None,
) -> None:
    """Run the dashboard with uvicorn."""
    app = create_app(config_path=config_path, workspace=workspace)
    uvicorn.run(app, host=host, port=port)
