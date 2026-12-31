"""Patrol takeover103: price-parser extraction single-exit guard."""
from src.common.price_extract import extract_price


def test_extracts_amount_and_currency():
    assert extract_price("$7.50/pack EXW") == {
        "amount": "7.50", "currency": "$", "amount_text": "7.50"}
    assert extract_price("22,90 €")["amount"] == "22.90"
    assert extract_price("US$1,234.56")["amount"] == "1234.56"
    assert extract_price("1.234,56 €")["currency"] == "€"


def test_garbage_fail_closed():
    assert extract_price(None) is None
    assert extract_price(123) is None
    assert extract_price(True) is None
    assert extract_price(b"$5") is None
    assert extract_price("") is None
    assert extract_price("free") is None
    assert extract_price("100") is None
    assert extract_price("-5 USD") is None
    assert extract_price("999999999999999999 USD") is None
