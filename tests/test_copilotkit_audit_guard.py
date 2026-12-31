from src.common.interrupt_value import (
    interrupt_may_resume,
    judged_interrupt_resume,
)

BASE = dict(interrupt_id="int-1", resume_id="int-1",
            consequential=True, timed_out=False)


def test_human_decision_resumes_or_aborts():
    assert judged_interrupt_resume("approve", **BASE) == "resume_approved"
    assert judged_interrupt_resume("edit", **BASE) == "resume_edited"
    assert judged_interrupt_resume("reject", **BASE) == "abort_rejected"
    assert interrupt_may_resume("approve", **BASE) is True
    assert interrupt_may_resume("reject", **BASE) is False


def test_resume_must_answer_the_same_interrupt():
    # A stale or foreign resume token must never release a paused
    # consequential step the human never saw.
    assert judged_interrupt_resume(
        "approve", **{**BASE, "resume_id": "int-2"}
    ) == "refuse_id_mismatch"
    assert interrupt_may_resume(
        "approve", **{**BASE, "resume_id": "int-2"}) is False
    assert judged_interrupt_resume(
        "approve", **{**BASE, "interrupt_id": ""}) is None


def test_timeout_never_auto_approves_consequential():
    assert judged_interrupt_resume(
        "approve", **{**BASE, "timed_out": True}
    ) == "refuse_timeout_auto_approve"
    assert interrupt_may_resume(
        "approve", **{**BASE, "timed_out": True}) is False
    # a timed-out rejection still aborts: stopping is always safe
    assert judged_interrupt_resume(
        "reject", **{**BASE, "timed_out": True}) == "abort_rejected"
    # non-consequential steps may resume after timeout only on an
    # explicit human decision, same id rules
    assert judged_interrupt_resume(
        "approve", **{**BASE, "consequential": False,
                      "timed_out": True}) == "resume_approved"


def test_garbage_never_resumes():
    for bad in ("yes", "APPROVE", "", None, 1, True):
        assert judged_interrupt_resume(bad, **BASE) is None
        assert interrupt_may_resume(bad, **BASE) is False
    for field in ("consequential", "timed_out"):
        for bad in ("true", 1, None):
            assert judged_interrupt_resume(
                "approve", **{**BASE, field: bad}) is None
