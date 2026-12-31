from src.common.workflow_value import (
    interrupt_resume_may_run, judged_interrupt_resume)

GOOD = dict(space="space-a", thread_id="thread-1",
            checkpoint_id="ckpt-9", pending_interrupt_id="int-1",
            resume_interrupt_id="int-1",
            pre_interrupt_idempotent=True, recursion_limit=25,
            owner_approved=True)


def test_good_resume():
    assert judged_interrupt_resume(**GOOD) == "resume_interrupt"
    assert interrupt_resume_may_run(**GOOD) is True


def test_wildcard_and_mismatch_refused():
    assert judged_interrupt_resume(**{**GOOD, "space": "*"}) == \
        "refuse_wildcard_space"
    assert judged_interrupt_resume(
        **{**GOOD, "resume_interrupt_id": "int-2"}) == \
        "refuse_interrupt_mismatch"
    assert judged_interrupt_resume(**{**GOOD, "thread_id": ""}) is None


def test_nonidempotent_pre_interrupt_refused():
    # LangGraph restarts the interrupted node from its first
    # line on resume: non-idempotent work before interrupt()
    # would repeat a real-world action.
    assert judged_interrupt_resume(
        **{**GOOD, "pre_interrupt_idempotent": False}) == \
        "refuse_nonidempotent_pre_interrupt"


def test_unapproved_and_unbounded_refused():
    assert judged_interrupt_resume(
        **{**GOOD, "owner_approved": False}) == \
        "refuse_resume_not_approved"
    assert judged_interrupt_resume(
        **{**GOOD, "recursion_limit": 100000}) == \
        "refuse_recursion_unbounded"
    assert judged_interrupt_resume(
        **{**GOOD, "recursion_limit": 1000}) == "resume_interrupt"


def test_garbage_never_resumes():
    for bad in ({"recursion_limit": True}, {"owner_approved": 1},
                {"checkpoint_id": None}, {"space": 7}):
        assert judged_interrupt_resume(**{**GOOD, **bad}) is None
        assert interrupt_resume_may_run(**{**GOOD, **bad}) is False
