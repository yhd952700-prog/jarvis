"""Dual-engine deletion proof core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.deletion_proof import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.deletion_proof as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


class _Event:
    event_id = "evt-1"
    event_hash = "hash-1"


def _issue(**kw):
    from src.reliability.deletion_proof import issue_deletion_proof

    base = dict(
        source="account_erasure", actor="owner", principal="owner",
        space_id="space-1", counts={"conversations": 3},
        residual={"conversations": 0},
        audit_log=lambda *a, **k: _Event(),
    )
    base.update(kw)
    return issue_deletion_proof(**base)


def test_tier_through_ts_core(ts_core):
    zero = _issue()
    assert zero["tier"] == "residual_zero"
    assert zero["irrecoverable_claim"] is True
    present = _issue(residual={"conversations": 2})
    assert present["tier"] == "residual_present"
    assert present["irrecoverable_claim"] is False
    unknown = _issue(residual=None)
    assert unknown["tier"] == "residual_unknown"
    assert unknown["irrecoverable_claim"] is False
    unmeasured = _issue(residual={"conversations": None})
    assert unmeasured["tier"] == "residual_unknown"


def test_verify_through_ts_core(ts_core):
    from src.reliability.deletion_proof import verify_deletion_proof

    proof = _issue()
    store = {"evt-1": {
        "event_hash": "hash-1",
        "details": {"digest": proof["digest"],
                    "proof_id": proof["proof_id"],
                    "action": "data.deletion_proof",
                    "tier": proof["tier"]},
    }}
    ok = verify_deletion_proof(
        proof, expected_space_id="space-1",
        expected_principal="owner", audit_get=store.get)
    assert ok["ok"] is True
    assert ok["reasons"] == []

    tampered = dict(proof, counts={"conversations": 99})
    bad = verify_deletion_proof(tampered, audit_get=store.get)
    assert bad["ok"] is False
    assert bad["reasons"] == ["digest_mismatch"]

    wrong_space = verify_deletion_proof(
        proof, expected_space_id="other", audit_get=store.get)
    assert wrong_space["reasons"] == ["space_mismatch"]

    missing = verify_deletion_proof(proof, audit_get=lambda _id: None)
    assert missing["reasons"] == ["audit_event_not_found"]

    schema = verify_deletion_proof({"schema": "nope"})
    assert schema == {
        "ok": False, "reasons": ["schema_mismatch"],
        "proof_id": "", "tier": "", "irrecoverable_claim": False,
        "irrecoverable_claim_scope":
            "residual_checked_categories_only",
        "retained_present": False}


def test_status_through_ts_core(ts_core):
    from src.reliability.deletion_proof import deletion_proof_status

    events = [
        {"details": {"action": "data.deletion_proof",
                     "tier": "residual_zero"}},
        {"details": {"action": "other", "tier": "residual_zero"}},
        {"details": {"action": "data.deletion_proof", "tier": ""}},
    ]
    status = deletion_proof_status(
        audit_query_fn=lambda reverse, limit: events)
    assert status == {
        "proof_count": 2,
        "tiers": {"residual_zero": 1, "unknown": 1},
        "last_tier": "residual_zero",
        "scanned_events": 3,
    }


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.deletion_proof as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.reliability import deletion_proof as mod

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(SidecarUnavailableError):
        _issue()
    verdict = mod.verify_deletion_proof({"schema": mod.SCHEMA})
    assert verdict["ok"] is False
    assert verdict["reasons"] == ["core_unavailable"]
    assert verdict["irrecoverable_claim"] is False
    with pytest.raises(SidecarUnavailableError):
        mod.deletion_proof_status(
            audit_query_fn=lambda reverse, limit: [])


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.deletion_proof import (
        GLOBAL_SPACE,
        DeletionProofRefusalError,
    )

    with pytest.raises(DeletionProofRefusalError) as caught:
        ts_core.call("tier", GLOBAL_SPACE, {
            "deletion_proof_space_id": "other-space",
            "residual_present": False,
        })
    assert caught.value.reason == "space_mismatch"
