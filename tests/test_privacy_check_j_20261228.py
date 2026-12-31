"""privacy-check-j 20261228: field-name/encoded-secret/restore/chain shapes."""
from src.common import privacy_value as pv
from src.security.data_protection20 import (
    PrivacyBudget, audit_chain_append, audit_chain_verify,
    key_rotation_plan,
)

SECRET = "sk-1234567890abcdefghij"


def test_plaintext_field_new_names_and_encoded_spellings():
    for field in (
            "secret_access_key", "aws_secret_access_key", "signing_key",
            "hmac_key", "master_key", "password_hash", "auth_code",
            "verification_code", "recovery_code", "backup_codes",
            "private_key_pem", "key_pem", "pass&#119;ord", "pass%77ord",
            "访问令牌", "刷新令牌"):
        assert pv.has_plaintext_key_field({field: "x"}), field
    for field in ("author", "monkey", "keyboard", "token_count",
                  "key_id", "api_key_id", "session_id"):
        assert not pv.has_plaintext_key_field({field: "x"}), field


def test_record_entity_percent_encoded_secret_refused():
    for value in ("&#115;k-1234567890abcdefghij",
                  "%73k-1234567890abcdefghij"):
        assert pv.judged_record(
            {"space_id": "a", "note": value}) is None, value
    assert pv.judged_record(
        {"space_id": "a", "note": "100% coverage"}) is not None


def test_restore_shadow_unknown_and_garbage_total_fail_closed():
    for snap in (
            {"total_epsilon": 1.0, "spent": {},
             "ｅｘｈａｕｓｔｅｄ": True},
            {"total_epsilon": 1.0, "spent": {}, "unknown": 1},
            {"total_epsilon": "garbage", "spent": {"a": 0.1}},
            {"total_epsilon": 1.0, "spent": {}, "exhausted": False,
             "Exhausted": True}):
        budget = PrivacyBudget.restore(snap)
        assert budget.remaining("a") == 0.0, snap
        assert budget.spend("a", 0.1) is False, snap
    budget = PrivacyBudget(1.0)
    assert budget.spend("a", 0.4)
    assert PrivacyBudget.restore(
        budget.snapshot()).remaining("a") == 0.6


def test_chain_fullwidth_hash_normalized_head():
    chain = audit_chain_append([], {"space_id": "a", "n": 1})
    chain = audit_chain_append(chain, {"space_id": "a", "n": 2})
    fw = chain[0]["hash"].translate(str.maketrans(
        "0123456789abcdef", "０１２３４５６７８９ａｂｃｄｅｆ"))
    out = audit_chain_verify([dict(chain[0], hash=fw), chain[1]])
    assert out["ok"] is True
    assert out["head"] == chain[1]["hash"]


def test_rotation_secret_value_under_benign_name_refused():
    import pytest
    with pytest.raises(ValueError):
        key_rotation_plan(
            [{"space_id": "a", "key_id": "k1", "created_at": 0,
              "ttl_days": 1, "note": SECRET}],
            space_id="a", now=200000)
