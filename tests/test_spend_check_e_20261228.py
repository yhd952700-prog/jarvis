"""spend-check-e guards: synonym-namespace, bank/pin labelled,
homoglyph/fullwidth/format shadow spend identity, bank/pin
params keys."""
from src.common.spend_value import (
    judged_spend_key, judged_spend_params, judged_spend_space,
    spend_id_or_none, spend_text_or_none)

SYNONYM_NS = ("identity:alice", "contact:alice",
              "operator:alice", "sender:alice", "author:alice",
              "creator:alice", "approver:alice",
              "reviewer:alice", "manager:alice", "leader:alice",
              "staff:alice", "worker:alice")

LABELLED = ("bank_account-12345678", "account_number-12345678",
            "national_id-12345678", "pin code 1234",
            "my pin is 1234", "credit-score-750",
            "信用分 750", "voter-id-12345", "alarm_code-1234",
            "bank_account: 12345678")


def test_synonym_namespace_refused_everywhere():
    for bad in SYNONYM_NS:
        assert spend_id_or_none(bad) is None, bad
        assert judged_spend_space(bad) is None, bad
        assert judged_spend_key(bad) == "", bad
        assert spend_text_or_none(bad) is None, bad
    for good in ("alice", "llama3:8b", "read:docs", "café",
                 "alice@example.com"):
        assert spend_id_or_none(good) == good, good
        assert judged_spend_space(good) == good, good


def test_bank_pin_labelled_refused_prose_keeps():
    for bad in LABELLED:
        assert spend_id_or_none(bad) is None, bad
        assert judged_spend_key(bad) == "", bad
        assert spend_text_or_none(bad) is None, bad
    for bad in ("bank_account-12345678", "credit-score-750",
                "voter-id-12345", "alarm_code-1234"):
        assert judged_spend_space(bad) is None, bad
    for good in ("pin count is 3", "bank account explained",
                 "password-manager", "token_count",
                 "alice@example.com"):
        assert spend_text_or_none(good) == good, good


def test_homoglyph_fullwidth_format_shadow():
    for bad in ("аlice", "hughеs", "αlice"):
        assert spend_id_or_none(bad) is None, bad
        assert judged_spend_key(bad) == "", bad
        assert spend_text_or_none(bad) is None, bad
        assert judged_spend_space(bad) is None, bad
    # Fullwidth / decomposed spellings canonicalize to the one
    # identity instead of presenting a second one.
    assert judged_spend_key("ａlice") == "alice"
    assert spend_text_or_none("ＡＬＩＣＥ") == "ALICE"
    assert judged_spend_key("café") == "café"
    # Format/variation glyphs stuck to an ASCII identity refuse
    # on the envelope Space too; a real emoji ZWJ sequence and
    # a pure-script name keep.
    assert judged_spend_space("alice‍") is None
    assert judged_spend_space("alice️") is None
    assert judged_spend_space("👨‍👩‍👧") == "👨‍👩‍👧"
    assert spend_id_or_none("Москва") == "Москва"
    assert judged_spend_key("Москва") == "Москва"


def test_params_bank_pin_pii_keys_dropped():
    params = judged_spend_params({
        "bank_account": "1", "pin_code": "1", "ssh_key": "1",
        "access_key_id": "1", "account_number": "1",
        "national_id": "1", "voter_id": "1",
        "credit_score": "1", "alarm_code": "1",
        "author": "a", "token_count": 5, "country_code": "CN"})
    assert params == {"author": "a", "token_count": 5,
                      "country_code": "CN"}
