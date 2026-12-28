"""credential-check-f 20261228 guards: residual shadow/sensitive shapes.

Probe-proven (temp dirs, fake values): multi-space identity was a
second principal beside the single-space one (principal authority
collapses), enclosing-mark (Me) suffix rode as a shadow identity,
pwd/passphrase/passcode/totp/cvv/mnemonic/seed_phrase/recovery_code/
encryption_key/signing_key sensitive keys rode into imported records,
clean record kept -0.0, plain body carried giant ints (repr crash)
and lone surrogates, JSON object carried lone surrogates, and
constant f-string / fullwidth-identifier env reads were missed.
"""
from src.common.credential_value import (
    clean_credential_record,
    env_read_literal_names,
    json_object_no_dup_or_none,
    permissions_or_empty,
    plain_body_or_empty,
    principal_or_empty,
    vault_name_or_empty,
)


def test_identity_whitespace_one_identity_and_enclosing_refused():
    assert principal_or_empty("alice  bob") == "alice bob"
    assert principal_or_empty("alice\u00a0\u00a0bob") == "alice bob"
    assert vault_name_or_empty("my  key") == "my key"
    assert permissions_or_empty(["read  data", "read data"]) == ["read data"]
    assert principal_or_empty("alice\u20d0") == ""
    assert principal_or_empty("alice\ufe20") == ""
    # Legitimate names keep working.
    assert principal_or_empty("café 团队") == "café 团队"
    assert principal_or_empty("alice") == "alice"


def test_sensitive_key_synonyms_stripped_recovery_kept():
    for key in ("pwd", "passphrase", "passcode", "totp", "cvv",
                "mnemonic", "seed_phrase", "recovery_code", "mfa_code",
                "encryption_key", "signing_key", "user_passphrase",
                "db_pwd"):
        cleaned = clean_credential_record({key: "FAKE", "ok": 1})
        assert cleaned == {"ok": 1}, key
    # Recovery fields for migration stay (algo/salt/hash retained).
    kept = clean_credential_record(
        {"algo": "pbkdf2", "salt": "FAKESALT", "hash": "FAKEHASH"})
    assert kept == {"algo": "pbkdf2", "salt": "FAKESALT",
                    "hash": "FAKEHASH"}


def test_clean_record_negative_zero_normalised():
    cleaned = clean_credential_record({"x": -0.0, "y": [-0.0]})
    assert cleaned == {"x": 0.0, "y": [0.0]}
    assert str(cleaned["x"]) == "0.0"


def test_plain_body_giant_int_and_surrogate_refused():
    assert plain_body_or_empty({"x": 10 ** 5000}) == {"x": None}
    assert plain_body_or_empty({"x": 2 ** 63}) == {"x": None}
    assert plain_body_or_empty({"x": 2 ** 63 - 1}) == {"x": 2 ** 63 - 1}
    assert plain_body_or_empty({"x": "a\ud800b"}) == {"x": None}
    assert plain_body_or_empty({"a\ud800": 1}) == {}
    assert plain_body_or_empty({"a\u200b": 1, "ok": 2}) == {"ok": 2}
    assert plain_body_or_empty({"ok": "fine"}) == {"ok": "fine"}


def test_json_lone_surrogate_refused():
    assert json_object_no_dup_or_none('{"x": "\\ud800"}') is None
    assert json_object_no_dup_or_none('{"\\ud800": 1}') is None
    assert json_object_no_dup_or_none('{"x": ["ok"]}') == {"x": ["ok"]}


def test_env_constant_fstring_and_fullwidth_identifier():
    assert env_read_literal_names(
        'os.getenv(f"OPENAI_API_KEY")') == [(3, "OPENAI_API_KEY")]
    assert env_read_literal_names(
        "os.getenv(fr'OPENAI_API_KEY')") == [(3, "OPENAI_API_KEY")]
    # Interpolated f-string is not a literal name.
    assert env_read_literal_names('os.getenv(f"OPENAI_{x}")') == []
    # Python identifiers are NFKC-normalised: fullwidth spelling is
    # the same getenv/environ/key in source.
    assert env_read_literal_names(
        'os.ｇetenv("OPENAI_API_KEY")')[0][1] == "OPENAI_API_KEY"
    assert env_read_literal_names(
        'os.ｅｎｖｉｒｏｎ.get("OPENAI_API_KEY")')[0][1] == \
        "OPENAI_API_KEY"
    assert env_read_literal_names(
        'getenv(ｋey="OPENAI_API_KEY")')[0][1] == "OPENAI_API_KEY"
    assert env_read_literal_names(
        'os.getenv("OPENAI_API_KEY")') == [(3, "OPENAI_API_KEY")]
