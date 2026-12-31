"""Skyvern audit guard: browser task stop-code + validation verdict."""
from src.common.browser_value import (
    browser_task_may_complete,
    judged_browser_task_outcome,
)

STOP = ["login_wall", "payment_required"]


def test_validated_only_without_stop_code():
    assert judged_browser_task_outcome(None, STOP, "passed") == "validated"
    assert browser_task_may_complete(None, STOP, "passed") is True
    assert judged_browser_task_outcome(
        "slow_page", STOP, "passed") == "validated"


def test_stop_code_wins_over_validation():
    for state in ("passed", "failed", "unknown"):
        assert judged_browser_task_outcome(
            "login_wall", STOP, state) == "stop"
        assert browser_task_may_complete(
            "login_wall", STOP, state) is False


def test_unknown_or_failed_never_completes():
    assert judged_browser_task_outcome(None, STOP, "unknown") == "continue"
    assert judged_browser_task_outcome(None, STOP, "failed") == "failed"
    assert browser_task_may_complete(None, STOP, "unknown") is False
    assert browser_task_may_complete(None, STOP, "failed") is False


def test_garbage_refuses_never_completes():
    for args in [
        (None, STOP, True),
        (None, STOP, "pass"),
        (None, STOP, None),
        ("", STOP, "passed"),
        ("Login Wall", STOP, "passed"),
        (123, STOP, "passed"),
        (None, None, "passed"),
        (None, "login_wall", "passed"),
        (None, ["login_wall", "login_wall"], "passed"),
        (None, ["Bad Code"], "passed"),
        (None, [123], "passed"),
        (None, ["x"] * 65, "passed"),
    ]:
        assert judged_browser_task_outcome(*args) is None
        assert browser_task_may_complete(*args) is False
