"""Mastra audit guard: suspend/resume judgement sole authority."""
from src.common.suspend_value import judged_suspend_resume, resume_may_run

OK = dict(state="suspended", snapshot_persisted=True,
          resume_data_valid=True, decision="approved",
          step_idempotent=True)


def test_suspended_with_snapshot_and_approval_resumes():
    assert judged_suspend_resume(**OK) == "resume"
    assert judged_suspend_resume(**{**OK, "decision": "not_required"}) == "resume"
    assert resume_may_run("resume") is True


def test_rejection_is_terminal_never_success():
    verdict = judged_suspend_resume(**{**OK, "decision": "rejected"})
    assert verdict == "bail_rejected"
    assert resume_may_run(verdict) is False
    assert resume_may_run("success") is False


def test_no_snapshot_invalid_data_or_nonidempotent_refuses():
    for key in ("snapshot_persisted", "resume_data_valid", "step_idempotent"):
        assert judged_suspend_resume(**{**OK, key: False}) == "refuse"
    for state in ("running", "completed", "failed", "cancelled", "pending"):
        assert judged_suspend_resume(**{**OK, "state": state}) == "refuse"


def test_garbage_reads_none_never_resumes():
    assert judged_suspend_resume() is None
    assert judged_suspend_resume(**{**OK, "snapshot_persisted": 1}) is None
    assert judged_suspend_resume(**{**OK, "decision": "yes"}) is None
    assert judged_suspend_resume(**{**OK, "state": "Suspended"}) is None
    assert resume_may_run(None) is False
