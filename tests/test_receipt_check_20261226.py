"""Receipt check 2026-12-26: Stripe receipt fields judgement.

Registration: docs/RECEIPT-CHECK-20261226.md
"""
from src.common.receipt_value import (
    receipt_email_or_empty, receipt_number_or_empty, receipt_url_or_empty)
from src.integrations.stripe_adapter import StripeAdapter


def _adapter():
    return object.__new__(StripeAdapter)


def test_null_and_junk_read_empty_not_crash():
    for bad in (None, 123, True, ["a@b.com"], {"x": 1}, "", "   "):
        assert receipt_email_or_empty(bad) == ""
        assert receipt_number_or_empty(bad) == ""
        assert receipt_url_or_empty(bad) == ""


def test_valid_normalized():
    assert receipt_email_or_empty("  User@Example.COM ") == "user@example.com"
    assert receipt_number_or_empty(" 1234-5678 ") == "1234-5678"
    assert receipt_url_or_empty(
        " https://pay.stripe.com/receipts/x ") == \
        "https://pay.stripe.com/receipts/x"


def test_invalid_rejected_empty():
    assert receipt_email_or_empty("not-an-email") == ""
    assert receipt_email_or_empty("a b@c.com") == ""
    assert receipt_email_or_empty("a@b") == ""
    assert receipt_email_or_empty("a@@b.com") == ""
    assert receipt_number_or_empty("12 34") == ""
    assert receipt_number_or_empty("12\n34") == ""
    assert receipt_number_or_empty("x" * 65) == ""
    assert receipt_url_or_empty("javascript:alert(1)") == ""
    assert receipt_url_or_empty("ftp://example.com/r") == ""
    assert receipt_url_or_empty("https://") == ""
    assert receipt_url_or_empty("https://exa mple.com/r") == ""
    assert receipt_url_or_empty("https://example.com/" + "x" * 2048) == ""


def test_stripe_parse_sites():
    a = _adapter()
    charge = a._parse_charge({
        "receipt_email": None, "receipt_number": None,
        "receipt_url": None})
    assert charge.receipt_email == charge.receipt_number == \
        charge.receipt_url == ""
    charge = a._parse_charge({
        "receipt_email": " A@B.com ", "receipt_number": " 42 ",
        "receipt_url": "javascript:alert(1)"})
    assert charge.receipt_email == "a@b.com"
    assert charge.receipt_number == "42"
    assert charge.receipt_url == ""
    assert a._parse_invoice({"receipt_number": ["x"]}).receipt_number == ""
    assert a._parse_payment_intent(
        {"receipt_email": "junk"}).receipt_email == ""
    assert a._parse_refund({"receipt_number": None}).receipt_number == ""
