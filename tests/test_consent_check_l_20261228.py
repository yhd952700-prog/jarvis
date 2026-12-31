"""Consent-check-l 20261228: non-ASCII separator shadows."""
from src.common.grant_value import (
    consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_reason_or_none, stored_grant_ids)

TOK = "Ab3dEf7hIjKlMnOpQrStUvWx"


def test_nonascii_separator_split_secret_refused():
    for bad in ("sk-\u5bc6" + TOK, "s\u5bc6k-" + TOK,
                "ghp_\u5bc6" + TOK, "sk-\U0001f600" + TOK,
                "sk-\u20ac" + TOK, "password\u5bc6" + TOK,
                "magic\u5bc6link " + TOK):
        assert grant_id_or_none(bad) is None, bad
        assert grant_reason_or_none(bad) is None, bad
        assert consent_evidence_or_none(bad, 1024) is None, bad
    # Ordinary non-ASCII names/prose keep.
    assert grant_id_or_none("alice\u5bc6bob") == "alice\u5bc6bob"
    assert grant_id_or_none("caf\u00e9") == "caf\u00e9"
    assert grant_reason_or_none("caf\u00e9 meeting") == \
        "caf\u00e9 meeting"
    assert grant_reason_or_none("na\u00efve approach") == \
        "na\u00efve approach"


def test_nonascii_separator_synonym_secret_refused():
    for bad in ("magic\u5bc6link " + TOK,
                "pass\u5bc6word " + TOK,
                "api\u5bc6key " + TOK,
                "invite\u5bc6code " + TOK):
        assert grant_reason_or_none(bad) is None, bad
        assert consent_evidence_or_none(bad, 1024) is None, bad
    assert grant_reason_or_none("password manager review") == \
        "password manager review"
    assert grant_reason_or_none("token count is 3") == \
        "token count is 3"


def test_nonascii_separator_pii_label_refused():
    bad = "\u8eab\u4efd\u8bc1\u53f7\u5bc6110101199001011234"
    assert grant_id_or_none(bad) is None
    assert grant_reason_or_none(bad) is None
    assert consent_evidence_or_none(bad, 1024) is None
    # Ordinary Chinese prose keeps.
    ok = "\u540c\u610f\u8425\u9500\u90ae\u4ef6"
    assert grant_reason_or_none(ok) == ok
    ok2 = "\u4f1a\u8bae\u8bb0\u5f552026"
    assert grant_reason_or_none(ok2) == ok2


def test_nonascii_separator_namespace_identity_refused():
    for bad in ("role\u5bc6admin", "human\u5bc6alice",
                "subject\u5bc6alice", "login\u5bc6alice",
                "agent\u5bc6alice"):
        assert grant_id_or_none(bad) is None, bad
    assert grant_id_or_none("marketing\u5bc6emails") == \
        "marketing\u5bc6emails"
    assert grant_id_or_none("alice\u5bc6bob") == "alice\u5bc6bob"


def test_nonascii_split_secret_garbage_prefix_hides_nothing():
    rows = ["sk-\u5bc6" + TOK + str(i) for i in range(10001)]
    assert "alice" in stored_grant_ids(rows + ["alice"])
    consent = {row: True for row in rows}
    consent["alice"] = True
    assert "alice" in consent_map_or_empty(consent)
