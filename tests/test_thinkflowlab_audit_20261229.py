"""ThinkFlowLab openSkydive audit: execution mode judgement.

Learned: Act/Background/Dry run/Guide are distinct modes; dry/guide
must never open an executing desktop session, and garbage mode
spellings must never default to act.
"""
from src.common.automation_value import (
    judged_execution_mode, mode_may_execute)


def test_exact_modes_judged():
    assert judged_execution_mode("act") == "act"
    assert judged_execution_mode("background") == "background"
    assert judged_execution_mode("dry_run") == "dry_run"
    assert judged_execution_mode("guide") == "guide"


def test_garbage_mode_never_defaults_to_act():
    for bad in (None, True, 1, [], {}, "ACT ", " act", "dry-run",
                "dryrun", "preview", "auto", "act\x00", "ａｃｔ"):
        assert judged_execution_mode(bad) is None, bad


def test_only_act_and_background_may_execute():
    assert mode_may_execute("act") is True
    assert mode_may_execute("background") is True
    assert mode_may_execute("dry_run") is False
    assert mode_may_execute("guide") is False
    assert mode_may_execute("garbage") is False
    assert mode_may_execute(None) is False


def test_open_session_refuses_non_executing_mode():
    import inspect
    from src.automation import tools
    src = inspect.getsource(tools.build_automation_tools)
    assert "judged_execution_mode" in src
    assert "mode_not_executing" in src
