"""Ledger check H guards (2026-12-28).

Residual shapes after ledger a-g: detail sensitive-key
separator/suffix variants rode, shadow duplicate detail
keys coexisted, and drill numeric text garbage/shadow
spellings rode the token/cost output face.
"""
from src.common.ledger_value import (
    drill_field_or_none, drill_int_fact, ledger_detail_or_none)


def test_detail_sensitive_key_variants_refuse():
    for key in ("api.key", "pass-word", "a p i_key",
                "token_value", "secret2", "api_key_v2",
                "access-token-value"):
        assert ledger_detail_or_none({key: "x"}) is None, key
    # Legit neighbours keep.
    assert ledger_detail_or_none({"token_count": 3}) == {
        "token_count": 3}
    assert ledger_detail_or_none({"secretary": "a"}) == {
        "secretary": "a"}


def test_detail_shadow_duplicate_keys_refuse():
    assert ledger_detail_or_none(
        {"name": "a", "nаme": "b"}) is None
    assert ledger_detail_or_none(
        {"Name": "a", "name": "b"}) is None
    assert ledger_detail_or_none(
        {"name": "a", "ｎame": "b"}) is None
    assert ledger_detail_or_none({"name": "a", "city": "b"}) == {
        "name": "a", "city": "b"}


def test_drill_numeric_text_canonical_only():
    for bad in ("banana", "1_000", "１２３", "+5", " 5 ",
                "007", "1e3", "nan"):
        assert drill_field_or_none("tokens_in", bad) is None, bad
    assert drill_field_or_none("tokens_in", "123") == "123"
    assert drill_field_or_none("cost", "0.5") == "0.5"
    assert drill_field_or_none("tokens_in", "-0") == "0"
    assert drill_field_or_none("tokens_in", 123) == 123


def test_drill_int_fact_shadow_spelling_refuses():
    for bad in ("１２３", "1_0", " +5 ", "007"):
        fact = drill_int_fact(bad)
        assert fact["error"] == "ValueError", bad
        assert fact["value"] is None
    assert drill_int_fact("123")["value"] == "123"
    assert drill_int_fact("-0")["value"] == "0"
