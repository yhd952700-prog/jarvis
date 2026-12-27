"""approval-check-c 2026-12-26: desktop binding + host revoke faces.

Registration: docs/APPROVAL-CHECK-C-20261226.md. Ai-gate workflow
shape is approval-check-b2's authority; host fingerprint shell-check's.
"""
import json

import pytest

from src.ai.desktop_control.approval_store import (
    ApprovalBindingError, ApprovalBindingStore)
from src.ai.host_command.approval import ApprovalInterface
from src.ai.host_command.models import HostCommandRequest
from src.common.approval_value import binding_record_or_none

NOW = 1798340000.0


def _rec(**over):
    rec = {"session_id": "sess1", "space_id": "sp1", "bot_key": "bot1",
           "kind": "click", "fingerprint": "fp123",
           "created_at": NOW, "expires_at": NOW + 3600,
           "consumed": False}
    rec.update(over)
    return rec


def test_binding_record_judgement():
    assert binding_record_or_none(_rec()) == _rec()
    for bad in (["x"], None, _rec(fingerprint=["fp"]), _rec(kind=123),
                _rec(space_id=["sp"]), _rec(consumed="false"),
                _rec(expires_at=float("inf")), _rec(expires_at="x"),
                _rec(created_at=True)):
        assert binding_record_or_none(bad) is None, bad
    cleaned = binding_record_or_none(
        _rec(extra={"token": "sek"}, approval_id="x"))
    assert "extra" not in cleaned and "approval_id" not in cleaned


def test_put_refuses_garbage_never_poisons_store(tmp_path):
    store = ApprovalBindingStore(tmp_path)
    for aid, rec in [(["x"], _rec()), ("", _rec()), ("a b", _rec()),
                     ("a1", _rec(fingerprint=["fp"])),
                     ("a1", _rec(kind=123)),
                     ("a1", _rec(space_id=["sp"])),
                     ("a1", _rec(consumed="false")),
                     ("a1", _rec(expires_at=float("nan")))]:
        with pytest.raises(ApprovalBindingError):
            store.put(aid, rec, now=NOW)
    # Store still usable: garbage never landed as a corrupt record.
    store.put("a1", _rec(extra={"token": "sek"}), now=NOW)
    got = store.get("a1", now=NOW)
    assert got["fingerprint"] == "fp123" and "extra" not in got


def test_bad_id_and_now_read_missing_never_repr(tmp_path):
    store = ApprovalBindingStore(tmp_path)
    store.put("a1", _rec(), now=NOW)
    assert store.get(["a1"], now=NOW) is None
    with pytest.raises(ApprovalBindingError):
        store.consume(["a1"], kind="click", fingerprint="fp123",
                      space_id="sp1", bot_key="bot1", now=NOW)
    for bad_now in (float("nan"), float("inf"), "x", True):
        with pytest.raises((ApprovalBindingError, ValueError)):
            store.cleanup_expired(now=bad_now)
    for root in (["x"], 123, None, ""):
        with pytest.raises((ApprovalBindingError, ValueError, TypeError)):
            ApprovalBindingStore(root)


def test_consume_exact_fields_and_consumed_bool(tmp_path):
    store = ApprovalBindingStore(tmp_path)
    store.put("a1", _rec(), now=NOW)
    for kw in (dict(kind=["click"]), dict(fingerprint=["fp123"]),
               dict(space_id=["sp1"]), dict(bot_key=["bot1"])):
        args = dict(kind="click", fingerprint="fp123",
                    space_id="sp1", bot_key="bot1", now=NOW)
        args.update(kw)
        with pytest.raises(ApprovalBindingError):
            store.consume("a1", **args)
    out = store.consume("a1", kind="click", fingerprint="fp123",
                        space_id="sp1", bot_key="bot1", now=NOW)
    assert out["consumed"] is True
    with pytest.raises(ApprovalBindingError):
        store.consume("a1", kind="click", fingerprint="fp123",
                      space_id="sp1", bot_key="bot1", now=NOW)


def test_stored_garbage_fails_closed_and_extra_stripped(tmp_path):
    store = ApprovalBindingStore(tmp_path)
    store.put("a1", _rec(), now=NOW)
    data = json.loads(store.path.read_text())
    data["bindings"]["a1"]["extra"] = {"token": "sek"}
    data["bindings"]["a1"]["consumed"] = "false"
    store.path.write_text(json.dumps(data))
    with pytest.raises(ApprovalBindingError):
        store.get("a1", now=NOW)


def test_host_revoke_garbage_decider_never_decides():
    iface = ApprovalInterface()
    req = HostCommandRequest(command="ls", actor="bot1")
    ar = iface.request(req, "need ls")
    for bad_by in (["hughes"], "", "role:admin", None, 123):
        assert iface.revoke(ar.approval_id, by=bad_by) is False
    assert iface.pending()[ar.approval_id].status == "pending"
    assert iface.revoke(ar.approval_id, by="hughes") is True
    assert iface.pending()[ar.approval_id].decided_by == "hughes"
