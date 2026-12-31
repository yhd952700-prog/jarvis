"""privacy-check-d 20261227: identity nesting / secret values / chain append."""
import pytest

from src.common import privacy_value as pv
from src.security.data_protection20 import (
    audit_chain_append, audit_chain_verify, key_rotation_plan,
)

NOW = 1_800_000_000.0
FAKE_SECRET = "sk-" + "FAKE1234567890abcdef"


def test_identity_field_nesting_and_secret_values_rejected():
    # Plaintext hidden under an identity field name is still plaintext.
    assert pv.has_plaintext_key_field(
        {"meta": {"key_id": {"api_key": "x"}}}) is True
    assert pv.has_plaintext_key_field(
        {"meta": {"space_id": [{"token": "x"}]}}) is True
    # Identity scalars themselves stay usable.
    assert pv.has_plaintext_key_field(
        {"key_id": "k-1", "space_id": "sp-a"}) is False
    # Secret-shaped values under benign field names never ride the chain.
    for record in (
        {"space_id": "s", "detail": {"note": FAKE_SECRET}},
        {"space_id": "s", "detail": {FAKE_SECRET: "x"}},
        {"space_id": "s", "meta": {"key_id": {"api_key": "x"}}},
    ):
        assert pv.judged_record(record) is None, record
        with pytest.raises(ValueError):
            audit_chain_append([], record)
    # Benign records still append and verify.
    chain = audit_chain_append(
        [], {"space_id": "s", "action": "approve", "count": 3})
    assert audit_chain_verify(chain)["ok"] is True


def test_rotation_garbage_rows_not_silent_and_space_isolated():
    # Garbage rows are not silently dropped from a rotation plan.
    for keys in (
        [None], ["k1"], [123],
        [{"space_id": 123, "key_id": "k2"}],
        [{"key_id": "k3"}],
    ):
        with pytest.raises(ValueError):
            key_rotation_plan(keys, space_id="s", now=NOW)
    # Another Space's rows neither block nor leak into this plan.
    plan = key_rotation_plan(
        [{"space_id": "other", "key_id": "k-other", "api_key": "x",
          "created_at": 0, "ttl_days": 1},
         {"space_id": "s", "key_id": "k-ok",
          "created_at": NOW, "ttl_days": 90}],
        space_id="s", now=NOW)
    assert plan == {"space_id": "s", "due": [], "values_read": False}
    # Secret-shaped key_id is never echoed back in a due entry.
    plan = key_rotation_plan(
        [{"space_id": "s", "key_id": FAKE_SECRET,
          "created_at": 0, "ttl_days": 1}],
        space_id="s", now=NOW)
    assert plan["due"][0]["key_id"] is None
    assert FAKE_SECRET not in repr(plan)


def test_record_node_budget_bounded():
    node = 0
    for _ in range(5):
        node = [node] * 30
    assert pv.judged_record({"space_id": "s", "meta": node}) is None
    assert pv.has_plaintext_key_field({"meta": [0] * 200000}) is True
    assert pv.judged_record(
        {"space_id": "s", "note": "x" * 2_000_000}) is None
    assert pv.judged_record(
        {"space_id": "s", "n": 10 ** 4000}) is None


def test_append_refuses_forged_or_cross_space_chain():
    chain = audit_chain_append([], {"space_id": "s", "action": "a"})
    forged = [dict(chain[0], action="forged")]
    assert audit_chain_verify(forged)["ok"] is False
    with pytest.raises(ValueError):
        audit_chain_append(forged, {"space_id": "s", "action": "b"})
    with pytest.raises(ValueError):
        audit_chain_append(chain, {"space_id": "other", "action": "b"})
    extended = audit_chain_append(chain, {"space_id": "s", "action": "b"})
    assert audit_chain_verify(extended)["ok"] is True
    assert len(extended) == 2
