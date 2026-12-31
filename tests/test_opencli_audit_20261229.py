"""OpenCLI audit guard: agent command contract judgement."""
from src.common.cli_value import agent_result_may_report, judged_agent_result


def test_success_exact():
    r = {"ok": True, "data": {"x": 1}}
    assert judged_agent_result(r, 0) == r
    assert agent_result_may_report(r, 0) is True


def test_failure_exact_with_hint():
    r = {"ok": False, "error": {"code": "not_found", "message": "no", "hint": "retry"}}
    assert judged_agent_result(r, 1) == r


def test_garbage_ok_never_success():
    for bad in ("true", 1, None, []):
        assert judged_agent_result({"ok": bad, "data": 1}, 0) is None


def test_exit_coupling_and_shape():
    assert judged_agent_result({"ok": True, "data": 1}, 1) is None
    assert judged_agent_result({"ok": False, "error": {"code": "x", "message": "y"}}, 0) is None
    assert judged_agent_result({"ok": True}, 0) is None
    assert judged_agent_result({"ok": False, "error": {"code": "", "message": "y"}}, 2) is None
    assert judged_agent_result({"ok": True, "data": 1, "error": {}}, 0) is None
    assert agent_result_may_report({"ok": "yes", "data": 1}, 0) is False
