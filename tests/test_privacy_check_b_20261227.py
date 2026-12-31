"""privacy-check-b 20261227: restore refund / field variants / evil shapes."""
import pytest

from src.common import privacy_value as pv
from src.security.data_protection20 import (
    PrivacyBudget, audit_chain_append, audit_chain_verify,
    key_rotation_plan, sign_hmac, verify_digest,
)

NOW = 1_700_000_000.0


def test_restore_garbage_spent_never_refunds():
    for snap in (
        {"total_epsilon": 1.0},
        {"total_epsilon": 1.0, "spent": "garbage"},
        {"total_epsilon": 1.0, "spent": [("s", 1.0)]},
        {"total_epsilon": 0, "spent": {}},
        {"total_epsilon": 1.0, "spent": {}, "exhausted": "false"},
        "garbage", None, [],
    ):
        restored = PrivacyBudget.restore(snap)
        assert restored.remaining("s") == 0.0, snap
        assert restored.spend("s", 0.1) is False, snap
    # Tampered live budget snapshot must not restore into a fresh budget.
    budget = PrivacyBudget(1.0)
    assert budget.spend("s", 1.0) is True
    budget._spent = "tamper"
    assert PrivacyBudget.restore(budget.snapshot()).remaining("s") == 0.0
    # A genuine snapshot still restores its spent map.
    budget = PrivacyBudget(1.0)
    budget.spend("s", 0.4)
    assert PrivacyBudget.restore(budget.snapshot()).remaining("s") == 0.6


def test_plaintext_field_variants_rejected():
    for field in ("Api-Key", "accessToken", "client_secret", "secret_key",
                  "passwd", "pwd", "privateKey", "auth_token",
                  "session_key", "encryption_key", "key_material",
                  "seed_phrase", "my_secret", "x-api-key"):
        assert pv.has_plaintext_key_field(
            {"space_id": "s", field: "FAKE"}), field
        with pytest.raises(ValueError):
            key_rotation_plan(
                [{"key_id": "k", "space_id": "s", "created_at": 1,
                  "ttl_days": 30, field: "FAKE"}],
                space_id="s", now=NOW)
    # Benign lookalikes stay usable.
    assert not pv.has_plaintext_key_field(
        {"space_id": "s", "token_count": 3, "secretary": "ann"})


def test_evil_subclasses_never_crash_or_leak():
    class EvilDict(dict):
        def items(self):
            raise RuntimeError("SECRETLEAK")

        def get(self, *a):
            raise RuntimeError("SECRETLEAK")

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("SECRETLEAK")

    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError("SECRETLEAK")

        def lower(self):
            raise RuntimeError("SECRETLEAK")

    class EvilInt(int):
        def __eq__(self, other):
            raise RuntimeError("SECRETLEAK")

        __hash__ = int.__hash__

    assert pv.judged_record(EvilDict(space_id="s")) is None
    assert pv.has_plaintext_key_field(EvilDict(space_id="s")) is True
    assert pv.judged_space_id(EvilStr("s")) is None
    assert pv.judged_hex64(EvilStr("a" * 64)) is None
    assert pv.judged_count(EvilInt(10)) is None
    assert pv.judged_min_cell(EvilInt(5)) is None
    assert pv.judged_seed(EvilInt(1))[0] is False
    with pytest.raises(ValueError):
        key_rotation_plan(EvilList(), space_id="s", now=NOW)
    with pytest.raises(ValueError):
        key_rotation_plan([EvilDict(space_id="s")], space_id="s", now=NOW)
    with pytest.raises(ValueError):
        audit_chain_append(EvilList(), {"space_id": "s"})
    assert audit_chain_verify(EvilList())["ok"] is False
    assert audit_chain_verify([EvilDict(space_id="s")])["ok"] is False
    assert sign_hmac(bytearray(b"data"), b"0123456789abcdef")
    assert verify_digest(EvilStr("x"), "a" * 64) is False


def test_record_deep_copy_and_bounds():
    record = {"space_id": "s", "meta": {"n": 1}}
    chain = audit_chain_append([], record)
    record["meta"]["n"] = 999
    assert audit_chain_verify(chain)["ok"] is True
    with pytest.raises(ValueError):
        key_rotation_plan(
            [{"space_id": "s", "key_id": str(i), "created_at": 0,
              "ttl_days": 1} for i in range(10001)],
            space_id="s", now=NOW)
    assert audit_chain_verify([{"space_id": "s"}] * 100001)["ok"] is False
