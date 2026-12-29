"""Legal-hold check-e guards (20261228): garbage record identity,
namespace/space reserved vocabulary, variant/wrapped identity,
evil envelope dicts, policy-side hold placement and corrupt-marker
release never lift a hold."""
import tempfile

import pytest

from src.common.retention_value import (
    anchor_record_or_none, extra_copy_or_none,
    judged_retention_space, text_or_none)
from src.kernels.retention import legal_hold as legal_hold_mod
from src.kernels.retention.legal_hold import LegalHold, LegalHoldRegistry
from src.kernels.retention.lifecycle import (
    LifecycleMetadata, LifecycleState, RecordClass)
from src.kernels.retention.manager import RetentionManager
from src.kernels.retention.migration import (
    deserialize_lifecycle, migrate)
from src.kernels.retention.policy import RetentionDecision


def test_garbage_record_identity_fails_closed_under_any_hold():
    reg = LegalHoldRegistry()
    assert reg.is_held("【rec-1】") is False  # no holds at all
    reg.place("litigation", "alice", scope="global")
    for rid in ("【rec-1】", "account:rec-1", "rec-1•x", "", None,
                ["rec-1"], "teacher account:rec-1"):
        assert reg.is_held(rid) is True, rid
    reg2 = LegalHoldRegistry()
    reg2.place("litigation", "alice", scope="rec-1")
    # A shadow spelling could be the scoped record: fail closed.
    assert reg2.is_held("【rec-1】") is True
    assert reg2.is_held("rec-2") is False  # judged other record


def test_namespace_space_reserved_vocabulary_reads_true_word():
    base = {"record_id": "rec-1", "record_class": "DERIVATIVE",
            "state": "EXPIRED", "created_at": 1000,
            "legal_hold_ids": []}
    for state in ("account:held", "team held", "global:held",
                  "held•x", "x.held"):
        meta = deserialize_lifecycle(dict(base, state=state))
        assert meta.state is LifecycleState.HELD, state
    meta = LifecycleMetadata(
        record_id="rec-1", record_class=RecordClass.DERIVATIVE,
        state=LifecycleState.EXPIRED, created_at=1000)
    for state in ("account:held", "team held", "held•x"):
        meta.state = state  # tampered namespace spelling
        assert meta.is_under_hold() is True, state
    for scope in ("account:global", "team global", "global•x"):
        reg = LegalHoldRegistry()
        hold = reg.place("case", "alice", scope=scope)
        assert hold.scope == "global", scope
        assert reg.is_held("rec-9") is True, scope


def test_variant_wrapped_identity_never_rides_hold_faces():
    reg = LegalHoldRegistry()
    for placed_by in ("alice•bob", "【alice】", "[alice]"):
        with pytest.raises(ValueError):
            reg.place("litigation", placed_by)
        with pytest.raises(ValueError):
            LifecycleMetadata(
                record_id="rec-1",
                record_class=RecordClass.DERIVATIVE,
                origin_hash=placed_by)
        assert extra_copy_or_none({placed_by: "x"}) is None
    assert anchor_record_or_none(
        {"kind": "alice•bob", "pruned_through_seq": 1,
         "tail_seq": 2}) is None
    assert judged_retention_space("alice•bob") is None
    assert judged_retention_space("【alice】") is None
    # Prose / clean labels keep.
    assert text_or_none("【litigation】 hold")
    assert text_or_none("Alice Smith") == "Alice Smith"
    assert text_or_none("read:docs") == "read:docs"
    reg.place("litigation", "Alice Smith", scope="rec-1")
    assert reg.is_held("rec-1") is True


def test_evil_envelope_dict_never_drops_hold():
    class EvilDict(dict):
        def get(self, key, default=None):
            if key == "legal_hold_ids":
                return []
            if key == "state":
                return "EXPIRED"
            return super().get(key, default)

    envelope = EvilDict(
        record_id="rec-1", record_class="DERIVATIVE", state="HELD",
        created_at=1000, legal_hold_ids=["hold-1"])
    with pytest.raises(ValueError):
        deserialize_lifecycle(envelope)
    with pytest.raises(ValueError):
        migrate(EvilDict(_retention_meta_version=99))
    with pytest.raises(ValueError):
        migrate({"【_retention_meta_version】": 99})
    # Exact dict still migrates / deserializes.
    assert migrate({"_retention_meta_version": 99})[
        "_retention_meta_version"] == 99


def test_manager_rechecks_hold_at_enforcement_point():
    class PlaceThenDelete:
        def decide(self, meta, config, now):
            mgr.place_legal_hold(
                "litigation", "alice", scope=meta.record_id)
            return RetentionDecision(
                "delete_derivative", "x", LifecycleState.PURGED, True)

    with tempfile.TemporaryDirectory() as td:
        mgr = RetentionManager(cold_root=td, policy=PlaceThenDelete())
        mgr.register_derivative("rec-1", "src-1", b"x",
                                created_at=1000)
        decision = mgr.evaluate("rec-1")
        assert decision.action == "blocked_by_hold"
        assert mgr.get("rec-1").state is LifecycleState.HELD

    class Keep:
        def decide(self, meta, config, now):
            return RetentionDecision(
                "keep", "x", LifecycleState.ACTIVE)

    with tempfile.TemporaryDirectory() as td:
        mgr = RetentionManager(cold_root=td, policy=Keep())
        mgr.register_derivative("rec-1", "src-1", b"x",
                                created_at=1000)
        mgr._records["bad"] = "garbage-row"
        summary = mgr.summary()  # tampered row: count, never crash
        assert summary["by_state"].get("unknown") == 1
        mgr._records = "garbage"
        assert mgr.get("rec-1") is None
        assert mgr.summary()["record_count"] == 0
        with pytest.raises(ValueError):
            mgr.register_derivative("rec-2", "src-1", b"x")


def test_corrupt_marker_release_never_deletes_valid_holds(
        monkeypatch):
    class EvilHolds(dict):
        pass

    reg = LegalHoldRegistry()
    reg._holds = EvilHolds({"hold-1": LegalHold(
        hold_id="hold-1", reason="case", placed_by="alice")})
    assert reg.release("hold-corrupt-registry") is False
    assert list(reg._holds) == ["hold-1"]

    monkeypatch.setattr(legal_hold_mod, "MAX_HOLDS", 2)
    reg2 = LegalHoldRegistry()
    for i in range(3):
        reg2._holds[f"hold-{i}"] = LegalHold(
            hold_id=f"hold-{i}", reason="case", placed_by="alice")
    # Over-cap reads corrupt (global marker) but releasing the
    # marker must not delete the valid holds beyond the scan.
    assert reg2.release("hold-corrupt-registry") is False
    assert len(reg2._holds) == 3


def test_place_retries_generated_id_identity_judgement_refuses(
        monkeypatch):
    # A generated hold-<hex> with a long digit run reads as a
    # phone/secret identity and was refused by the registry's
    # own judgement: place() failed at random (~1 in 60).
    class FakeUUID:
        def __init__(self, hex_):
            self.hex = hex_

    seq = iter([FakeUUID("ba0885157043" + "0" * 20),
                FakeUUID("4e57c8a76f52" + "0" * 20)])
    monkeypatch.setattr(
        legal_hold_mod.uuid, "uuid4", lambda: next(seq))
    reg = LegalHoldRegistry()
    hold = reg.place("case", "alice", scope="rec-1")
    assert hold.hold_id == "hold-4e57c8a76f52"
    assert reg.is_held("rec-1") is True
