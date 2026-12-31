"""Legal-hold check-c guards (20261228): synonym secret, shadow
envelope keys, encoded HELD/global vocabulary, tampered manager
rows and garbage-key floods never lift a hold."""
import tempfile
import time

import pytest

from src.kernels.retention.legal_hold import LegalHoldRegistry
from src.kernels.retention.lifecycle import (
    LifecycleMetadata, LifecycleState, RecordClass)
from src.kernels.retention.manager import RetentionManager
from src.kernels.retention.migration import deserialize_lifecycle
from src.kernels.retention.policy import RetentionDecision

SECRET = "abcde" + "fghij" + "1234567890"  # fake fixture, split for gitleaks


def test_synonym_secret_never_rides_hold_reason_or_extra():
    reg = LegalHoldRegistry()
    for reason in (f"magic_link {SECRET}", f"invite_code {SECRET}",
                   f"reset_code {SECRET}"):
        with pytest.raises(ValueError):
            reg.place(reason, "alice")
    assert reg.snapshot() == []
    # Prose keeps.
    reg.place("password manager review", "alice")
    reg.place("token count is 3", "alice")
    base = {"record_id": "rec-1", "record_class": "DERIVATIVE",
            "state": "EXPIRED", "created_at": 1000,
            "legal_hold_ids": []}
    with pytest.raises(ValueError):
        deserialize_lifecycle(
            dict(base, extra={"note": f"magic_link {SECRET}"}))


def test_deserialize_shadow_envelope_keys_not_absorbed():
    base = {"record_id": "rec-1", "record_class": "DERIVATIVE",
            "state": "EXPIRED", "created_at": 1000,
            "legal_hold_ids": []}
    for key in ("legal_hold=5fids", "[legal_hold_ids]",
                "legal•hold•ids", "legal_hold_ids。",
                "legal_hold_ids•", "«legal_hold_ids»",
                "legal_hold_ids:", "legal/hold/ids",
                "legalHoldIds", "legalholdids"):
        with pytest.raises(ValueError):
            deserialize_lifecycle(dict(base, **{key: ["hold-1"]}))
    # Ordinary future keys still absorb.
    meta = deserialize_lifecycle(dict(base, author="alice"))
    assert meta.extra == {"author": "alice"}


def test_encoded_held_and_class_vocabulary_reads_true_word():
    base = {"record_id": "rec-1", "record_class": "DERIVATIVE",
            "state": "EXPIRED", "created_at": 1000,
            "legal_hold_ids": []}
    for state in ("h=65ld", "h%65ld", "h&#101;ld", "h31d", "h3ld",
                  "[held]", "held。", "held•", "«held»"):
        meta = deserialize_lifecycle(dict(base, state=state))
        assert meta.state is LifecycleState.HELD, state
        assert meta.is_under_hold() is True, state
        assert meta.is_deletable() is False, state
    meta = LifecycleMetadata(
        record_id="rec-1", record_class=RecordClass.DERIVATIVE,
        state=LifecycleState.EXPIRED, created_at=1000)
    for state in ("ｈｅｌｄ", "h=65ld", "[held]", "held。"):
        meta.state = state  # tampered shadow spelling
        assert meta.is_under_hold() is True, state
    # Encoded class reads its true word; garbage stays safest.
    meta = deserialize_lifecycle(
        dict(base, record_class="deriv=61tive"))
    assert meta.record_class is RecordClass.DERIVATIVE
    meta = deserialize_lifecycle(dict(base, record_class="junk"))
    assert meta.record_class is RecordClass.IMMUTABLE_ORIGINAL


def test_leet_or_wrapped_global_scope_holds_everything():
    for scope in ("g1obal", "gl0bal", "glob=61l", "[global]",
                  "global。"):
        reg = LegalHoldRegistry()
        hold = reg.place("case", "alice", scope=scope)
        assert hold.scope == "global", scope
        assert reg.is_held("rec-1") is True, scope
    reg = LegalHoldRegistry()
    reg.place("case", "alice", scope="rec-1")
    assert reg.is_held("rec-1") is True
    assert reg.is_held("rec-2") is False


def test_manager_tampered_row_never_purges():
    class DeletePolicy:
        def decide(self, meta, config, now):
            return RetentionDecision(
                "delete_derivative", "x", LifecycleState.PURGED, True)

    for tamper in ("DERIVATIVE", None, "junk"):
        with tempfile.TemporaryDirectory() as td:
            mgr = RetentionManager(cold_root=td, policy=DeletePolicy())
            mgr.register_original("rec-1", b"x", created_at=1000)
            mgr._records["rec-1"].record_class = tamper
            decision = mgr.evaluate("rec-1")
            assert decision.action == "keep", tamper
            assert mgr._records["rec-1"].state is not \
                LifecycleState.PURGED
    with tempfile.TemporaryDirectory() as td:
        mgr = RetentionManager(cold_root=td, policy=DeletePolicy())
        mgr.register_derivative("rec-1", "src-1", b"x",
                                created_at=1000)
        mgr._records["rec-1"] = "garbage-row"
        assert mgr.evaluate("rec-1").action == "keep"
        assert mgr.get("rec-1") is None


def test_deserialize_garbage_key_flood_refuses_fast():
    base = {"record_id": "rec-1", "record_class": "DERIVATIVE",
            "state": "EXPIRED", "created_at": 1000,
            "legal_hold_ids": []}
    flooded = dict(base)
    flooded.update({f"junk{i}": i for i in range(20000)})
    start = time.time()
    with pytest.raises(ValueError):
        deserialize_lifecycle(flooded)
    assert time.time() - start < 2.0
