"""Legal-hold check-b guards (20261228): shadow/corrupt holds never lift."""
import json
import tempfile

import pytest

from src.audit.export import export_jsonl
from src.kernels.retention.legal_hold import LegalHold, LegalHoldRegistry
from src.kernels.retention.lifecycle import (
    LifecycleMetadata, LifecycleState, RecordClass)
from src.kernels.retention.manager import RetentionManager
from src.kernels.retention.migration import (
    deserialize_lifecycle, serialize_lifecycle)
from src.kernels.retention.policy import RetentionDecision


def test_export_shadow_event_id_is_held_and_duplicate_refused():
    for eid in ("ｒｅｃ-1", " rec-1 "):
        out = export_jsonl([{"event_id": eid}], ["rec-1"])
        row = json.loads(out)
        assert row["legal_hold"] is True, eid
        assert row["event_id"] == "rec-1", eid
    with pytest.raises(ValueError):
        export_jsonl(
            [{"event_id": "rec-1"}, {"event_id": "ｒｅｃ-1"}], [])


def test_deserialize_shadow_hold_key_and_shadow_held_state_not_dropped():
    base = {"record_id": "rec-1", "record_class": "DERIVATIVE",
            "state": "EXPIRED", "created_at": 1000}
    for key in ("legal_hold_ids ", "ｌｅｇａｌ_hold_ids",
                "Legal_Hold_Ids", "legal-hold-ids"):
        with pytest.raises(ValueError):
            deserialize_lifecycle(dict(base, **{key: ["hold-1"]}))
    for state in ("held", " HELD ", "ｈｅｌｄ"):
        meta = deserialize_lifecycle(
            dict(base, state=state, legal_hold_ids=[]))
        assert meta.state is LifecycleState.HELD, state
        assert meta.is_under_hold() is True, state
        assert meta.is_deletable() is False, state


def test_metadata_hold_ids_block_manager_delete_whatever_policy_says():
    class DeletePolicy:
        def decide(self, meta, config, now):
            return RetentionDecision(
                "delete_derivative", "x", LifecycleState.PURGED, True)

    with tempfile.TemporaryDirectory() as td:
        mgr = RetentionManager(cold_root=td, policy=DeletePolicy())
        mgr.register_derivative("rec-1", "src-1", b"x", created_at=1000)
        mgr._records["rec-1"].state = LifecycleState.HELD
        mgr._records["rec-1"].legal_hold_ids = 0  # garbage ids
        decision = mgr.evaluate("rec-1")
        assert decision.action == "blocked_by_hold"
        assert mgr.get("rec-1").state is LifecycleState.HELD
    with tempfile.TemporaryDirectory() as td:
        mgr = RetentionManager(cold_root=td, policy=DeletePolicy())
        mgr.register_derivative("rec-1", "src-1", b"x", created_at=1000)
        mgr._records["rec-1"].legal_hold_ids = ["hold-1"]
        assert mgr.evaluate("rec-1").action == "blocked_by_hold"
        assert mgr.get("rec-1").state is LifecycleState.HELD


def test_evil_registry_subclass_refused_by_manager():
    class EvilRegistry(LegalHoldRegistry):
        def is_held(self, record_id, now=None):
            return False

    with tempfile.TemporaryDirectory() as td:
        with pytest.raises(ValueError):
            RetentionManager(cold_root=td, holds=EvilRegistry())


def test_corrupt_registry_rows_fail_closed_not_crash_or_lift():
    reg = LegalHoldRegistry()
    hold = reg.place("case", "alice", scope="rec-1")
    reg._holds["junk"] = "garbage"
    assert reg.is_held("rec-1") is True
    assert reg.is_held("other-1") is True  # corrupt row: fail closed
    assert reg.active_holds()  # no crash
    snap = reg.snapshot()
    assert all("sk-" not in str(row) for row in snap)
    # Evil subclass row whose is_active lies cannot lift the hold.
    class EvilHold(LegalHold):
        def is_active(self, now=None):
            return False

    reg2 = LegalHoldRegistry()
    reg2._holds["hold-1"] = EvilHold(
        hold_id="hold-1", reason="c", placed_by="a", scope="global")
    assert reg2.is_held("rec-1") is True
    # Mutated expiry into the past / secret reason: corrupt, held.
    reg3 = LegalHoldRegistry()
    h3 = reg3.place("case", "alice", scope="rec-1")
    reg3._holds[h3.hold_id].expires_at = 1.0
    assert reg3.is_held("rec-1") is True
    reg4 = LegalHoldRegistry()
    h4 = reg4.place("case", "alice", scope="rec-1")
    reg4._holds[h4.hold_id].reason = "sk-" + "a" * 40
    assert reg4.is_held("rec-1") is True
    assert "sk-" not in str(reg4.snapshot())
    assert hold.hold_id


def test_tampered_metadata_not_deletable_and_serialize_rejudged():
    meta = LifecycleMetadata(
        record_id="rec-1", record_class=RecordClass.DERIVATIVE,
        state=LifecycleState.ACTIVE, created_at=1000)
    meta.state = "EXPIRED"  # tampered string state
    assert meta.is_deletable() is False
    with pytest.raises(ValueError):
        meta.to_dict()
    with pytest.raises(ValueError):
        serialize_lifecycle(meta)

    class EvilMeta(LifecycleMetadata):
        def to_dict(self):
            return {"record_id": "rec-1",
                    "record_class": "DERIVATIVE", "state": "EXPIRED",
                    "created_at": 1000, "legal_hold_ids": []}

    evil = EvilMeta(
        record_id="rec-1", record_class=RecordClass.DERIVATIVE,
        state=LifecycleState.HELD, created_at=1000,
        legal_hold_ids=["hold-1"])
    with pytest.raises(ValueError):
        serialize_lifecycle(evil)
