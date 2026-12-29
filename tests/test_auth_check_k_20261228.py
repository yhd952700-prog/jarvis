"""Auth-check-k guards: non-ASCII namespace / leet reserved /
bare-email identity / aud leet duplicate / PII keys / shadow
duplicate keys / labelled PII text (2026-12-28)."""
from src.common.auth_value import (
    api_key_hash_or_none, api_key_id_or_none,
    api_key_metadata_or_none, auth_claims_or_none,
    auth_event_type_or_none, auth_issuer_or_none,
    auth_metadata_or_none, auth_scopes_or_none,
    auth_text_or_none, judged_payload_or_none)


def test_nonascii_namespace_identity_refused():
    for bad in ("human\u5bc6alice", "role\U0001f600alice"):
        assert auth_issuer_or_none(bad) is None
        assert auth_scopes_or_none([bad]) is None
        assert api_key_hash_or_none(bad) is None
        assert auth_metadata_or_none({bad: "x"}) is None
    assert auth_issuer_or_none("alice\u5bc6bob") == "alice\u5bc6bob"
    assert auth_issuer_or_none("caf\u00e9") == "caf\u00e9"


def test_leet_reserved_identity_refused():
    for bad in ("nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert auth_issuer_or_none(bad) is None
        assert auth_scopes_or_none([bad]) is None
        assert auth_event_type_or_none(bad) is None
        assert api_key_id_or_none(bad) is None
    assert auth_issuer_or_none("admin") == "admin"


def test_bare_email_identity_retained():
    assert auth_issuer_or_none("alice@example.com") == \
        "alice@example.com"
    assert auth_scopes_or_none(["alice@example.com"]) == \
        ["alice@example.com"]
    assert api_key_hash_or_none("alice@example.com") == \
        "alice@example.com"
    assert auth_issuer_or_none("https://issuer.example.com") == \
        "https://issuer.example.com"


def test_aud_leet_duplicate_one_identity():
    out = judged_payload_or_none(
        {"sub": "alice", "type": "access",
         "aud": ["admin", "4dmin"]})
    assert out["aud"] == ["admin"]


def test_pii_keys_do_not_ride():
    for meta in ({"\u8eab\u4efd\u8bc1\u53f7": "110101199001011234"},
                 {"voter_id": "V123456"},
                 {"credit_score": 750},
                 {"alarm_code": "9876"}):
        for face in (auth_metadata_or_none,
                     api_key_metadata_or_none,
                     auth_claims_or_none):
            out = face(meta)
            assert out is None or out == {}, (face, meta, out)
    assert auth_metadata_or_none({"author": "alice"}) == \
        {"author": "alice"}
    assert api_key_metadata_or_none({"author": "alice"}) == \
        {"author": "alice"}
    # Leet shadow of a PII key drops too, never rides alone.
    assert auth_metadata_or_none({"cr3dit_score": 750}) == {}
    # Established innocent key keeps.
    assert auth_metadata_or_none({"name": "alice"}) == \
        {"name": "alice"}


def test_shadow_duplicate_keys_one_identity():
    for meta in ({"author": "alice", "4uthor": "bob"},
                 {"label": "alice", "l4bel": "bob"}):
        for face in (auth_metadata_or_none,
                     api_key_metadata_or_none,
                     auth_claims_or_none):
            out = face(meta)
            assert out is not None and len(out) == 1, (face, out)
            assert list(out.values()) == ["alice"]


def test_labelled_pii_text_refused():
    for bad in ("\u53d6\u4ef6\u7801-123456", "credit score 750",
                "alarm code 9876"):
        assert auth_text_or_none(bad, 256) is None
    assert auth_text_or_none("credit score explained", 256)
    assert auth_text_or_none("password manager tips", 256)
