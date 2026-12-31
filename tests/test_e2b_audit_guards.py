"""E2B audit guards: sandbox lifecycle admission (queue 58)."""
from src.common.sandbox_value import (
    judged_sandbox_lifecycle, sandbox_may_resume)

BASE = {"space": "trade", "backend": "local", "timeout_seconds": 600,
        "on_timeout": "pause", "auto_resume": True,
        "snapshot_kind": "memory", "retention_seconds": 86400}


def test_pause_lifecycle_admitted_local_default():
    got = judged_sandbox_lifecycle(dict(BASE))
    assert got["on_timeout"] == "pause" and got["auto_resume"] is True
    assert got["resume_restores_memory"] is True
    assert sandbox_may_resume(BASE, "paused") is True
    assert sandbox_may_resume(BASE, "killed") is False


def test_want_keep_never_defaults_to_kill():
    spec = dict(BASE, want_keep=True)
    del spec["on_timeout"]
    assert judged_sandbox_lifecycle(spec)["on_timeout"] == "pause"
    assert judged_sandbox_lifecycle(
        dict(BASE, want_keep=True, on_timeout="kill")) is None


def test_cloud_needs_owner_approval_local_first():
    assert judged_sandbox_lifecycle(
        dict(BASE, backend="cloud")) is None
    assert judged_sandbox_lifecycle(
        dict(BASE, backend="cloud", owner_approved=True)) is not None
    assert judged_sandbox_lifecycle(
        dict(BASE, backend="cloud", owner_approved="yes")) is None


def test_filesystem_snapshot_never_claims_memory():
    spec = dict(BASE, snapshot_kind="filesystem", auto_resume=False)
    got = judged_sandbox_lifecycle(spec)
    assert got["resume_restores_memory"] is False
    assert judged_sandbox_lifecycle(
        dict(spec, resume_memory=True)) is None
    assert judged_sandbox_lifecycle(
        dict(BASE, snapshot_kind="filesystem")) is None


def test_garbage_and_unbounded_refused():
    assert judged_sandbox_lifecycle(None) is None
    assert judged_sandbox_lifecycle(dict(BASE, space="")) is None
    assert judged_sandbox_lifecycle(
        dict(BASE, timeout_seconds=True)) is None
    assert judged_sandbox_lifecycle(
        dict(BASE, retention_seconds="indefinite")) is None
    assert judged_sandbox_lifecycle(
        dict(BASE, on_timeout="kill", auto_resume=True)) is None
    got = judged_sandbox_lifecycle(
        dict(BASE, retention_seconds=10 ** 12))
    assert got["retention_seconds"] == 30 * 86400
    assert sandbox_may_resume(BASE, "garbage") is False
