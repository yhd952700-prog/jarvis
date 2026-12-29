"""Conductor audit guard: durable workflow resume.

Completed steps are saved; a crash/deploy resumes from
the first incomplete step on the same definition
version, never reruns finished work, never double-runs,
and human/timer waits hold no worker.
"""
from src.common.workflow_value import (
    judged_workflow_resume, workflow_may_resume)


def test_resume_from_first_incomplete_step():
    assert judged_workflow_resume(
        "failed", 3, 3, 2, 5) == "resume:2"
    assert workflow_may_resume("paused", 3, 3, 0, 5)
    assert judged_workflow_resume(
        "timed_out", 1, 1, 4, 5) == "resume:4"


def test_version_mismatch_never_resumes():
    assert judged_workflow_resume(
        "failed", 4, 3, 2, 5) == "refuse_version_mismatch"
    assert not workflow_may_resume("failed", 4, 3, 2, 5)


def test_terminal_running_and_waits_never_resume():
    for status in ("completed", "cancelled"):
        assert judged_workflow_resume(
            status, 3, 3, 5, 5) == "refuse_terminal"
    assert judged_workflow_resume(
        "running", 3, 3, 2, 5) == "refuse_running"
    for status in ("waiting_human", "waiting_timer"):
        assert judged_workflow_resume(
            status, 3, 3, 2, 5) == "hold_wait"
        assert not workflow_may_resume(status, 3, 3, 2, 5)


def test_garbage_never_resumes():
    assert judged_workflow_resume(
        "failed", True, 3, 2, 5) is None
    assert judged_workflow_resume(
        "failed", 3, "3", 2, 5) is None
    assert judged_workflow_resume(
        "failed", 3, 3, 6, 5) is None
    assert judged_workflow_resume(
        "failed", 3, 3, -1, 5) is None
    assert judged_workflow_resume(
        "unknown", 3, 3, 2, 5) is None
    assert not workflow_may_resume("failed", 3, 3, 2, 0)
