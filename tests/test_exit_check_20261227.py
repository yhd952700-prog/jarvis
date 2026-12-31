"""Exit-check guards (2026-12-27): residual exit shapes fail closed."""


def test_gateway_failure_garbage_exit_code_never_crashes_or_fakes():
    from src.desktop.gateway_failure import classify_gateway_failure

    for bad in (True, "1", "-2", {"secret": "x"}, [1], 1.0, float("nan")):
        out = classify_gateway_failure(bad, "hello")
        assert out["category"] == "unknown", bad
    assert classify_gateway_failure(1, "hello")["category"] == "interpreter"
    assert classify_gateway_failure(-2, "hello")["category"] == "crash"
    assert classify_gateway_failure(None, "hello")["category"] == "timeout"


def test_gateway_failure_garbage_text_root_missing_never_echo():
    from src.desktop.gateway_failure import (
        classify_gateway_failure, format_failure_detail,
        summarize_gateway_failure)

    out = classify_gateway_failure(
        1, {"secret": "x"}, root={"secret": "x"},
        missing_file={"secret": "x"})
    assert "secret" not in repr(out)
    detail = format_failure_detail(
        {"reason": {"secret": "x"}, "action": ["x"],
         "root": {"secret": "x"}, "missing_file": {"secret": "x"},
         "evidence": [{"secret": "x"}, "real line"]},
        exit_code={"secret": "x"})
    assert "secret" not in detail
    assert "real line" in detail
    summary = summarize_gateway_failure({"secret": "x"}, None)
    assert summary["exit_code"] is None
    assert "secret" not in summary["detail"]


def test_terminal_runner_garbage_result_never_rides_history():
    from src.common.exit_value import terminal_result_or_invalid

    out = terminal_result_or_invalid({
        "exit_code": {"secret": "x"}, "timed_out": "false",
        "stdout": {"secret": "x"}, "stderr": ["x"],
        "duration_ms": float("inf"), "command": "spoof",
        "secret": "x"})
    assert out["exit_code"] is None
    assert out["timed_out"] is False
    assert "secret" not in repr(out)
    good = terminal_result_or_invalid({
        "exit_code": 0, "timed_out": True,
        "stdout": {"text": "hi", "truncated": False, "bytes": 2},
        "stderr": {"text": "", "truncated": False, "bytes": 0},
        "duration_ms": 12})
    assert good["exit_code"] == 0 and good["timed_out"] is True
    assert good["stdout"]["text"] == "hi"


def test_jcode_garbage_rc_result_exit_code_judged():
    from src.common.exit_value import judged_exit_code

    assert judged_exit_code(0) == 0
    assert judged_exit_code(-9) == -9
    for bad in (True, "0", {"secret": "x"}, 0.0, None, 999999):
        assert judged_exit_code(bad) is None


def test_desktop_stop_tampered_returncode_never_proves_stopped():
    from src.desktop.service import stop_process

    class FakeProc:
        returncode = {"secret": "x"}
        stdin = None

        def poll(self):
            return {"secret": "x"}

    out = stop_process(FakeProc(), timeout=0)
    assert out["stopped"] is False
    assert out["exit_code"] is None
    assert "secret" not in repr(out)

    class DoneProc:
        returncode = 0
        stdin = None

        def poll(self):
            return 0

    out = stop_process(DoneProc(), timeout=0)
    assert out["stopped"] is True and out["exit_code"] == 0


def test_exit_value_text_and_summary_cleaning():
    from src.common.exit_value import exit_text_or_empty, summary_text

    assert exit_text_or_empty("hi") == "hi"
    assert exit_text_or_empty({"secret": "x"}) == ""
    assert summary_text({"secret": "x"}, "fallback") == "fallback"
    assert summary_text("  real  ", "fallback") == "real"
