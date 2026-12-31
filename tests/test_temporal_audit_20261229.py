"""Temporal audit guard: durable resume verdict.

After a crash a workflow may resume from recorded
history only when the history is contiguous, the code
version is pinned, and completed side effects are
recorded (never re-run); pending approval waits;
oversized history continues-as-new; garbage refuses.
"""
from src.common.workflow_value import (
    durable_resume_may_run,
    judged_durable_resume,
)


def test_clean_history_resumes():
    assert judged_durable_resume(
        120, True, True, True, False) == "resume"
    assert durable_resume_may_run(
        120, True, True, True, False) is True
    assert judged_durable_resume(
        0, True, True, True, False) == "resume"


def test_gap_unpinned_unrecorded_refuse():
    assert judged_durable_resume(
        120, False, True, True, False) == "refuse_history_gap"
    assert judged_durable_resume(
        120, True, False, True, False) == "refuse_unpinned_version"
    assert judged_durable_resume(
        120, True, True, False,
        False) == "refuse_unrecorded_side_effects"
    for args in [(120, False, True, True, False),
                 (120, True, False, True, False),
                 (120, True, True, False, False)]:
        assert durable_resume_may_run(*args) is False


def test_approval_waits_and_large_history_continues_as_new():
    assert judged_durable_resume(
        120, True, True, True, True) == "wait_approval"
    assert durable_resume_may_run(
        120, True, True, True, True) is False
    assert judged_durable_resume(
        10001, True, True, True, False) == "continue_as_new"
    assert judged_durable_resume(
        10000, True, True, True, False) == "resume"


def test_garbage_refuses_never_resumes():
    for args in [
        (None, True, True, True, False),
        (True, True, True, True, False),
        ("120", True, True, True, False),
        (-1, True, True, True, False),
        (120.5, True, True, True, False),
        (120, 1, True, True, False),
        (120, True, "yes", True, False),
        (120, True, True, 1, False),
        (120, True, True, True, 0),
    ]:
        assert judged_durable_resume(*args) is None
        assert durable_resume_may_run(*args) is False
