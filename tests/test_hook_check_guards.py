"""hook-check 20261227 guards: hook registration/firing residual shapes.

callback-check-b judged compliance/ratelimit listeners + pipeline
hooks; webhook-check-b judged delivery. Residual hook surfaces:
teach correction hook, dead-letter hooks (register + fire),
host-command approval audit_hook, desktop record_hook/audit_sink/
approver. Probe (temp dir) proved: garbage hooks accepted and
crash later / silently never fire (falsy callable), hooks mutate
the draft/audit entry/dead-letter info seen by later hooks and
the owner, tampered dead-letter table crashes firing, duplicate
dead-letter registration amplifies, record-hook exception turns a
completed desktop action into a caller error.
"""
from __future__ import annotations

import pytest

from src.ai.desktop_control.controller import DesktopController
from src.ai.host_command.approval import (
    ApprovalInterface,
    HostApprovalPersistError,
)
from src.common.dead_letter import DeadLetterHooksMixin
from src.tasks import teach


class _FalsyHook:
    def __bool__(self):
        return False

    def __call__(self, *args):
        self.args = args


def test_teach_correction_hook_registration_and_notify():
    seen = []
    teach.register_correction_hook(
        lambda draft, action: seen.append((draft, action)))
    try:
        with pytest.raises(ValueError):
            teach.register_correction_hook("not-callable")
        # garbage registration must not replace the live hook
        draft = {"id": "d1", "steps": [{"x": 1}]}
        teach._notify_correction(draft, "draft_confirmed")
        assert len(seen) == 1
        # hook mutating its copy must not mutate the owner's draft
        def evil(d, a):
            d["steps"].append({"injected": True})
            d["api_key"] = "PWNED"
        teach.register_correction_hook(evil)
        teach._notify_correction(draft, "draft_confirmed")
        assert draft == {"id": "d1", "steps": [{"x": 1}]}
        # falsy callable still fires; tampered global reads unwired
        falsy = _FalsyHook()
        teach.register_correction_hook(falsy)
        teach._notify_correction(draft, "draft_confirmed")
        assert falsy.args[1] == "draft_confirmed"
        teach._correction_hook = "garbage"
        teach._notify_correction(draft, "draft_confirmed")  # no raise
    finally:
        teach.register_correction_hook(None)


class _Host(DeadLetterHooksMixin):
    def __init__(self):
        self._dead_letter_hooks = []


def test_dead_letter_registration_dedupe_and_tampered_table():
    host = _Host()
    hook = lambda info: None  # noqa: E731
    for _ in range(5):
        host.on_dead_letter(hook)
    assert host._dead_letter_hooks == [hook]
    for tampered in ("abc", None, 123, {"x": 1}):
        host2 = _Host()
        host2._dead_letter_hooks = tampered
        host2.on_dead_letter(hook)  # tampered table reads empty
        assert host2._dead_letter_hooks == [hook]


def test_dead_letter_firing_snapshot_and_copy():
    from src.common.dead_letter import fire_dead_letter_hooks

    seen = []

    def evil(info):
        info["payload"]["a"] = 999
        info["injected"] = True

    info = {"id": 1, "payload": {"a": 1}}
    # duplicate + garbage entries fire once / never; tampered
    # table fires nothing and never crashes the dead-letter path
    fire_dead_letter_hooks([evil, evil, "garbage", None,
                            lambda i: seen.append(i)], info)
    assert seen == [{"id": 1, "payload": {"a": 1}}]
    assert info == {"id": 1, "payload": {"a": 1}}
    for tampered in ("abc", None, 123):
        fire_dead_letter_hooks(tampered, info)


def test_approval_audit_hook_registration():
    with pytest.raises(ValueError):
        ApprovalInterface(audit_hook="garbage")
    with pytest.raises(ValueError):
        ApprovalInterface(audit_hook=123)
    ai = ApprovalInterface(audit_hook=lambda e: None)
    ai._audit_hook = "garbage"

    class _Req:
        approval_id = "a1"
        status = "pending"
        request_summary = {}

    with pytest.raises(HostApprovalPersistError):
        ai._audit("requested", _Req(), "owner", "deny")


def test_desktop_hook_registration_and_firing():
    for kwargs in ({"record_hook": "garbage"},
                   {"audit_sink": "garbage"},
                   {"approver": "garbage"}):
        with pytest.raises((TypeError, ValueError)):
            DesktopController(**kwargs)
    # falsy callable record hook still fires
    falsy = _FalsyHook()
    ctl = DesktopController(record_hook=falsy)
    ctl._emit("mouse_click", {"x": 1, "y": 2})
    assert falsy.args[0]["kind"] == "mouse_click"
    # record-hook exception must not turn a completed action
    # into a caller error (retry would repeat the action)
    def boom(event):
        raise RuntimeError("hook boom")
    ctl2 = DesktopController(record_hook=boom)
    result = ctl2._done("mouse_click", {"x": 1, "y": 2})
    assert result.ok is True
    # audit sink cannot mutate the stored audit entry
    def evil_sink(entry):
        entry.ok = False
        entry.params["api_key"] = "PWNED"
    ctl3 = DesktopController(audit_sink=evil_sink)
    ctl3._log("mouse_click", {"x": 1}, True, True)
    assert ctl3.audit[0].ok is True
    assert ctl3.audit[0].params == {"x": 1}
    # approver cannot mutate the params that will execute;
    # tampered approver fails closed, never crashes the gate
    params = {"x": 1, "y": 2}
    def evil_approver(kind, p):
        p["x"] = 9999
        return True
    ctl4 = DesktopController(approver=evil_approver)
    ctl4._gate("mouse_click", params)
    assert params == {"x": 1, "y": 2}
    ctl4._approver = "garbage"
    with pytest.raises(Exception):
        ctl4._gate("mouse_click", params)
