"""Consent residual guards (consent-check 20261227).

Grant faces were judged in grant-check a/b/c; residual consent
faces: a3m absorption opt-out stored/write shapes, GDPR tampered
record fields, gateway consent/confirm bodies coercing 1/"true".
"""
import os
import time

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/consent-check-audit.db")

import pytest
from pydantic import ValidationError


def test_a3m_opt_out_stored_shapes(monkeypatch):
    from src.gateway import a3m

    for stored, expected in [
        ({"alice": True}, True),
        ({"alice": "false"}, False),
        ({"alice": 1}, False),
        ({"alice": {"secret": "s3cr3t"}}, False),
        ("alice", False),
        (123, False),
        (None, False),
    ]:
        monkeypatch.setattr(
            a3m, "load_state",
            lambda s=stored: {"absorption_opt_out": s})
        assert a3m.absorption_opted_out("alice") is expected
    monkeypatch.setattr(
        a3m, "load_state",
        lambda: {"absorption_opt_out": {"alice": True}})
    # Padded principal still hits the opt-out (never absorb).
    assert a3m.absorption_opted_out(" alice ") is True
    # Garbage principal fails closed: skip absorption.
    assert a3m.absorption_opted_out({"secret": "s3cr3t"}) is True


def test_a3m_opt_out_write_garbage_refused(monkeypatch):
    from fastapi import HTTPException

    from src.gateway import a3m

    saved = []
    state = {"absorption_opt_out": "alice"}
    monkeypatch.setattr(a3m, "_manager", lambda: object())
    monkeypatch.setattr(
        a3m, "_target_node",
        lambda manager, principal: type("N", (), {"is_root": False})())
    monkeypatch.setattr(a3m, "load_state", lambda: state)
    monkeypatch.setattr(a3m, "save_state", saved.append)
    monkeypatch.setattr(a3m, "_owner_audit", lambda *a, **k: None)
    for garbage in ("false", 1, {"secret": "s3cr3t"}, None):
        with pytest.raises(HTTPException):
            a3m.set_absorption_opt_out("owner", "alice", garbage)
    assert saved == []
    # Tampered non-dict map recovers instead of crashing the write.
    out = a3m.set_absorption_opt_out("owner", "alice", True)
    assert out == {"account": "alice", "absorption_opt_out": True}
    assert state["absorption_opt_out"] == {"alice": True}
    out = a3m.set_absorption_opt_out("owner", " alice ", False)
    assert out["absorption_opt_out"] is False
    assert state["absorption_opt_out"] == {}




def test_gateway_consent_bodies_strict_bool():
    from src.gateway.a3m import OptOutBody
    from src.gateway.account_erasure import DeleteMyDataRequest
    from src.gateway.skills import SkillEnableRequest
    from src.gateway.workbench import (
        BotArchiveRequest, BotCreationDraftPatchRequest)

    for make in (
        lambda v: SkillEnableRequest(confirm=v),
        lambda v: BotCreationDraftPatchRequest(acknowledgeLocalAuto=v),
        lambda v: BotCreationDraftPatchRequest(acknowledgePeerScope=v),
        lambda v: BotArchiveRequest(confirm=v),
        lambda v: DeleteMyDataRequest(confirm=v),
        lambda v: DeleteMyDataRequest(confirm=True, dry_run=v),
        lambda v: OptOutBody(opt_out=v),
    ):
        for garbage in (1, "true", "false"):
            with pytest.raises(ValidationError):
                make(garbage)
        assert make(True) is not None
