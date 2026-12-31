"""lock-check c guards (2026-12-27): idle-lock residual shapes.

Probe-proven defects: container/empty principal str()-ified into a
lock record, container/newline reason persisted, NaN/inf/container
activity times silently disabling the idle lock or crashing, garbage
stored explicit-lock rows crashing lock_state / riding extra fields,
float-string env timeout truncating to 0 (lock disabled), float/str
set-timeout truncation, account-settings "false" string read as True,
tus keyed locks crashing on container keys and growing unbounded.
"""
from __future__ import annotations

import json
import math

import pytest


@pytest.fixture()
def idle_env(tmp_path, monkeypatch):
    lock_file = tmp_path / "idle_lock.json"
    settings = tmp_path / "account_settings.json"
    monkeypatch.setenv("JARVIS_IDLE_LOCK_FILE", str(lock_file))
    monkeypatch.setenv("JARVIS_ACCOUNT_SETTINGS_FILE", str(settings))
    monkeypatch.delenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", raising=False)
    from src.gateway import idle_lock

    idle_lock.reset_for_tests()
    yield {"lock_file": lock_file, "settings": settings}
    idle_lock.reset_for_tests()


def test_container_and_empty_principal_never_lock(idle_env):
    from src.gateway import idle_lock

    for bad in (["alice"], {"a": 1}, "", "   ", None, 123, True):
        entry = idle_lock.lock_now(bad)  # type: ignore[arg-type]
        assert entry.get("locked") is not True or entry == {}
        assert idle_lock.lock_state(bad)["locked"] is False  # type: ignore[arg-type]
        assert idle_lock.unlock(bad) is False  # type: ignore[arg-type]
    raw = idle_env["lock_file"]
    if raw.exists():
        assert json.loads(raw.read_text()) == {}


def test_reason_judged_single_line_bounded(idle_env):
    from src.gateway import idle_lock

    entry = idle_lock.lock_now("bob", reason={"secret": "x"})  # type: ignore[arg-type]
    assert entry["reason"] == "manual"
    entry2 = idle_lock.lock_now("carol", reason="a\nb" * 200)
    assert "\n" not in entry2["reason"] and len(entry2["reason"]) <= 64


def test_garbage_activity_times_do_not_disable_or_crash(idle_env):
    from src.gateway import idle_lock

    idle_lock.touch("dave", now=1000.0)
    for bad in (math.nan, math.inf, -math.inf, ["x"], "soon", True, None.__class__):
        idle_lock.touch("dave", now=bad)  # type: ignore[arg-type]
    state = idle_lock.lock_state("dave", now=1000.0 + 901)
    assert state["locked"] is True
    assert state["last_activity_at"] == 1000.0
    # garbage now falls back to wall clock, never crashes / NaN state
    state2 = idle_lock.lock_state("dave", now=math.nan)
    assert math.isfinite(state2["idle_seconds"])
    idle_lock.touch("erin", now=["x"])  # type: ignore[arg-type]
    assert idle_lock.lock_state("erin")["locked"] is False


def test_check_locked_garbage_iat(idle_env):
    from src.gateway import idle_lock

    idle_lock.touch("frank", now=1000.0)
    for bad in (math.inf, math.nan, ["x"], "soon", True):
        idle_lock.check_locked("frank", token_iat=bad)  # type: ignore[arg-type]
    # activity was refreshed by check_locked itself to wall clock;
    # the point is no crash and no inf/NaN baseline persisted.
    last = idle_lock.lock_state("frank")["last_activity_at"]
    assert last is not None and math.isfinite(last)


def test_stored_explicit_lock_garbage_rows(idle_env):
    from src.gateway import idle_lock

    idle_env["lock_file"].write_text(json.dumps({
        "gina": {"locked_at": {"x": 1}, "reason": ["r"], "secret": "s"},
        "hank": {"locked_at": "false", "reason": "manual"},
        "ivan": {"locked_at": True},
        "judy": {"locked_at": 123.0, "reason": "ok\nforged", "extra": [1]},
        "kyle": "not-a-dict",
        "": {"locked_at": 5.0},
    }))
    idle_lock.reset_for_tests()
    for name in ("gina", "hank", "ivan", "kyle"):
        assert idle_lock.lock_state(name)["locked"] is False
    judy = idle_lock.lock_state("judy")
    assert judy["locked"] is True and judy["locked_at"] == 123.0
    assert "\n" not in judy["locked_reason"]
    # re-persisting must not carry the garbage/extra fields back out
    idle_lock.lock_now("leo")
    stored = json.loads(idle_env["lock_file"].read_text())
    assert "secret" not in json.dumps(stored)
    assert "extra" not in json.dumps(stored)
    assert "" not in stored


def test_env_timeout_float_string_never_disables(idle_env, monkeypatch):
    from src.gateway import idle_lock

    for raw in ("0.9", "0.5", "60.9", "-5", "nan", "inf", "1e3"):
        monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", raw)
        assert idle_lock.idle_timeout_seconds() == 900, raw
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "0")
    assert idle_lock.idle_timeout_seconds() == 0
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "30")
    assert idle_lock.idle_timeout_seconds() == 60


def test_set_timeout_strict_int(idle_env):
    from src.gateway import idle_lock

    for bad in (60.9, "60", True, math.nan, math.inf, [60]):
        with pytest.raises(ValueError):
            idle_lock.set_idle_timeout_seconds(bad)  # type: ignore[arg-type]
    assert idle_lock.set_idle_timeout_seconds(300) == 300


def test_account_settings_lock_shapes(idle_env):
    from src.gateway import account_settings as acs

    idle_env["settings"].write_text(json.dumps(
        {"allow_self_registration": "false",
         "idle_lock_timeout_seconds": True}))
    assert acs.allow_self_registration() is True  # default, not "false"->True lie
    assert acs.idle_lock_timeout_seconds() is None
    idle_env["settings"].write_text(json.dumps(
        {"allow_self_registration": False,
         "idle_lock_timeout_seconds": 60.9}))
    assert acs.allow_self_registration() is False
    assert acs.idle_lock_timeout_seconds() is None
    with pytest.raises((ValueError, TypeError)):
        acs.set_allow_self_registration("false")  # type: ignore[arg-type]
    assert acs.set_allow_self_registration(False)["allow_self_registration"] is False
    for bad in (True, 60.9, "60"):
        with pytest.raises((ValueError, TypeError)):
            acs.set_idle_lock_timeout_seconds(bad)  # type: ignore[arg-type]


def test_maybe_audit_garbage_state(idle_env):
    from src.gateway import idle_lock

    assert idle_lock.maybe_audit_auto_lock(["x"], "notdict") is True  # type: ignore[arg-type]
    assert idle_lock.maybe_audit_auto_lock("amy", None) is True  # type: ignore[arg-type]


def test_tus_keyed_locks_judged_and_bounded():
    from src.gateway import tus_uploads as tus

    with pytest.raises((ValueError, TypeError)):
        tus._lock_for(["x"])  # type: ignore[arg-type]
    with pytest.raises((ValueError, TypeError)):
        tus._lock_for("")
    before = len(tus._locks)
    for i in range(600):
        tus._lock_for(f"{i:032x}")
    assert len(tus._locks) <= before + 512
    # same id still same lock while held in table
    assert tus._lock_for(f"{599:032x}") is tus._lock_for(f"{599:032x}")
