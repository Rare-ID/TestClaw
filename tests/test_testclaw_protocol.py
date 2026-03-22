from nanobot.testclaw.protocol import (
    build_inject_command,
    build_report_command,
    build_reset_command,
    build_start_command,
    build_status_command,
    parse_test_protocol,
)


def test_protocol_round_trip():
    assert parse_test_protocol(build_start_command()).action == "start"
    assert parse_test_protocol(build_start_command("baseline")).template == "baseline"
    assert parse_test_protocol(build_inject_command("hello")).message == "hello"
    assert parse_test_protocol(build_reset_command()).action == "reset"
    assert parse_test_protocol(build_status_command()).action == "status"
    assert parse_test_protocol(build_report_command("abc")).session_id == "abc"


def test_protocol_rejects_invalid_commands():
    try:
        parse_test_protocol("/ping")
    except ValueError as exc:
        assert "Unsupported protocol" in str(exc)
    else:
        raise AssertionError("Expected invalid protocol to fail")
