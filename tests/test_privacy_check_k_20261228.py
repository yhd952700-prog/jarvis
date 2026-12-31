"""privacy-check-k 20261228: field/secret/record/chain/budget shapes."""
from src.common import privacy_value as pv
from src.security.data_protection20 import (
    PrivacyBudget, audit_chain_append, audit_chain_verify,
    key_rotation_plan, _record_hash,
)


def test_plaintext_field_synonyms_cjk_and_encoded_spellings():
    for field in (
            "mnemonic_phrase", "recovery_phrase", "backup_phrase",
            "wallet_seed", "private_seed", "otp_code", "mfa_code",
            "2fa_code", "verification_pin", "signature", "csrf",
            "dsn", "database_url", "connection_string",
            "authorization", "auth_header", "decryption_key",
            "db_encryption_key", "aws_credentials",
            "访问密钥", "加密密钥", "签名密钥", "身份令牌", "认证令牌",
            "秘密鍵", "アクセストークン", "비밀키",
            "pass%2577ord", "pass&amp;#119;ord",
            r"pass\u0077ord", r"pass\x77ord"):
        assert pv.has_plaintext_key_field({field: "x"}), field
    for field in ("author", "monkey", "keyboard", "token_count",
                  "key_id", "api_key_id", "session_id", "client_id",
                  "public_key", "random_seed", "catch_phrase",
                  "密钥编号", "token_present"):
        assert not pv.has_plaintext_key_field({field: "x"}), field


def test_secret_escape_and_unicode_hyphen_spellings_refused():
    for value in (r"\u0073k-1234567890abcdefghij",
                  r"\x73k-1234567890abcdefghij",
                  "sk\u20101234567890abcdefghij",
                  "sk\u22121234567890abcdefghij",
                  "sk\u20131234567890abcdefghij"):
        assert pv.has_secret_text_field({"note": value}), value
        assert pv.judged_record(
            {"space_id": "a", "note": value}) is None, value
    assert pv.judged_record(
        {"space_id": "a", "note": "well\u2013known 100% coverage"}
    ) is not None


def test_record_encoded_duplicate_shadow_hash_unsafe_int_refused():
    for record in (
            {"space_id": "a", "x": 1, "&#120;": 2},
            {"space_id": "a", "x": 1, "%78": 2},
            {"space_id": "a", "x": 1, r"\u0078": 2},
            {"space_id": "a", "&#115;pace_id": "evil"},
            {"space_id": "a", "ｈash": "evil"},
            {"space_id": "a", "prev_hash": "0" * 64},
            {"space_id": "a", "n": 9007199254740993}):
        assert pv.judged_record(record) is None, record
    assert pv.judged_record(
        {"space_id": "a", "nested": {"hash": "data"},
         "n": 9007199254740991}) is not None


def test_mixed_space_chain_verify_fails():
    first = {"space_id": "a", "n": 1, "prev_hash": "0" * 64}
    first["hash"] = _record_hash(first["prev_hash"], first)
    second = {"space_id": "b", "n": 2, "prev_hash": first["hash"]}
    second["hash"] = _record_hash(second["prev_hash"], second)
    assert audit_chain_verify([first, second])["ok"] is False
    chain = audit_chain_append([], {"space_id": "a", "n": 1})
    chain = audit_chain_append(chain, {"space_id": "a", "n": 2})
    assert audit_chain_verify(chain)["ok"] is True


def test_exhausted_tamper_non_bool_fail_closed():
    for tampered in (1, "true", None):
        budget = PrivacyBudget.restore(
            {"total_epsilon": 1.0, "spent": {}, "exhausted": True})
        budget._exhausted = tampered
        assert budget.remaining("a") == 0.0, tampered
        assert budget.spend("a", 0.1) is False, tampered
    budget = PrivacyBudget(1.0)
    assert budget.spend("a", 0.4)
    assert budget.remaining("a") == 0.6


def test_rotation_new_plaintext_field_refused():
    import pytest
    with pytest.raises(ValueError):
        key_rotation_plan(
            [{"space_id": "a", "key_id": "k1", "created_at": 0,
              "ttl_days": 1, "mnemonic_phrase": "x"}],
            space_id="a", now=200000)
