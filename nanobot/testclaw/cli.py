"""CLI entry point for testclaw."""

from __future__ import annotations

import json

import typer

from nanobot.testclaw.protocol import (
    build_inject_command,
    build_report_command,
    build_reset_command,
    build_start_command,
    build_status_command,
)
from nanobot.testclaw.runner import NoActiveSessionError, TestClawService


CLI_LOGO = r"""
 _______ ______  _____ _______ _____ _      ______          __
|__   __|  ____|/ ____|__   __/ ____| |    / __ \ \        / /
   | |  | |__  | (___    | | | |    | |   | |  | |\ \  /\  / /
   | |  |  __|  \___ \   | | | |    | |   | |  | | \ \/  \/ /
   | |  | |____ ____) |  | | | |____| |___| |__| |  \  /\  /
   |_|  |______|_____/   |_|  \_____|______\____/    \/  \/
""".strip("\n")


app = typer.Typer(
    name="testclaw",
    no_args_is_help=True,
    help="Session-isolated agent testing harness / 会话隔离的 Agent 测试工具",
)
test_app = typer.Typer(name="test", help="Run isolated test sessions / 运行隔离测试会话。")
app.add_typer(test_app, name="test")


def _build_service(config: str | None, workspace: str | None) -> TestClawService:
    return TestClawService.from_runtime(config_path=config, workspace=workspace)


def _print_json(payload: dict) -> None:
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))


def _exit_with_error(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(1)


@app.command("onboard")
def onboard():
    """Initialize shared nanobot config for testclaw / 初始化 testclaw 复用的 nanobot 配置。"""
    from nanobot.cli.commands import onboard as nanobot_onboard

    nanobot_onboard()


@app.command("logo")
def logo():
    """Print the ASCII testclaw logo / 输出 ASCII 风格的 testclaw logo。"""
    typer.echo(CLI_LOGO)


@test_app.command("start")
def start(
    template: str | None = typer.Argument(None, help="Optional template name / 可选模板名"),
    workspace: str | None = typer.Option(None, "--workspace", "-w", help="Workspace directory / 工作目录"),
    config: str | None = typer.Option(None, "--config", "-c", help="Config file path / 配置文件路径"),
):
    """Start a new isolated test session / 启动新的隔离测试会话。"""
    service = _build_service(config, workspace)
    result = service.run_protocol(build_start_command(template))
    _print_json(result)


@test_app.command("inject")
def inject(
    message: str,
    workspace: str | None = typer.Option(None, "--workspace", "-w", help="Workspace directory / 工作目录"),
    config: str | None = typer.Option(None, "--config", "-c", help="Config file path / 配置文件路径"),
):
    """Inject a message into the active test session / 向活动测试会话注入消息。"""
    service = _build_service(config, workspace)
    try:
        result = service.run_protocol(build_inject_command(message))
    except NoActiveSessionError as exc:
        _exit_with_error(str(exc))
    _print_json(result)


@test_app.command("reset")
def reset(
    workspace: str | None = typer.Option(None, "--workspace", "-w", help="Workspace directory / 工作目录"),
    config: str | None = typer.Option(None, "--config", "-c", help="Config file path / 配置文件路径"),
):
    """Reset the active test session and clean its isolated runtime state / 重置活动测试会话并清理隔离运行态。"""
    service = _build_service(config, workspace)
    try:
        result = service.run_protocol(build_reset_command())
    except NoActiveSessionError as exc:
        _exit_with_error(str(exc))
    _print_json(result)


@test_app.command("status")
def status(
    workspace: str | None = typer.Option(None, "--workspace", "-w", help="Workspace directory / 工作目录"),
    config: str | None = typer.Option(None, "--config", "-c", help="Config file path / 配置文件路径"),
):
    """Show active session state and available templates / 查看活动会话状态和可用模板。"""
    service = _build_service(config, workspace)
    _print_json(service.run_protocol(build_status_command()))


@test_app.command("report")
def report(
    session_id: str | None = typer.Option(None, "--session-id", "-s", help="Session ID / 会话 ID"),
    format: str = typer.Option("text", "--format", help="Report format: text or json / 报告格式：text 或 json"),
    workspace: str | None = typer.Option(None, "--workspace", "-w", help="Workspace directory / 工作目录"),
    config: str | None = typer.Option(None, "--config", "-c", help="Config file path / 配置文件路径"),
):
    """Print the generated report for a session / 输出某个会话的测试报告。"""
    service = _build_service(config, workspace)
    result = service.run_protocol(build_report_command(session_id))
    if format == "json":
        _print_json(result)
        return
    lines = [
        f"session_id / 会话ID: {result['session_id']}",
        f"template / 模板: {result['template'] or '(none)'}",
        f"status / 状态: {result['status']}",
        f"loaded_skills / 已加载技能: {', '.join(result['loaded_skills']) if result['loaded_skills'] else '(none)'}",
        f"event_count / 事件数: {result['event_count']}",
        f"last_command / 最后命令: {result.get('last_command') or '(none)'}",
        f"last_input / 最后输入: {result.get('last_input') or '(none)'}",
        f"last_response / 最后响应: {result.get('last_response') or '(none)'}",
        f"tools_used / 使用工具: {', '.join(result.get('tools_used', [])) if result.get('tools_used') else '(none)'}",
        f"errors / 错误: {' | '.join(result.get('errors', [])) if result.get('errors') else '(none)'}",
    ]
    typer.echo("\n".join(lines))


@app.command("web")
def web(
    host: str = typer.Option("127.0.0.1", "--host", help="Host to bind / 绑定地址"),
    port: int = typer.Option(8765, "--port", help="Port to bind / 端口"),
    workspace: str | None = typer.Option(None, "--workspace", "-w", help="Workspace directory / 工作目录"),
    config: str | None = typer.Option(None, "--config", "-c", help="Config file path / 配置文件路径"),
):
    """Run the lightweight testclaw Web dashboard / 启动轻量 Web 测试界面。"""
    from nanobot.testclaw.web import serve_dashboard

    serve_dashboard(host=host, port=port, config_path=config, workspace=workspace)
