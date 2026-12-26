"""Stripe check 2026-12-26: payment payload judgement.

Registration: docs/STRIPE-CHECK-20261226.md
"""
import hashlib
import hmac
import time

import pytest

from src.common.payment_value import (
    minor_amount_or_zero, signed_amount_or_zero, status_or_default,
    text_or_empty)
from src.integrations.stripe_adapter import (
    StripeAdapter, StripeInvoiceStatus, StripeSubscriptionStatus)


def _adapter():
    a = object.__new__(StripeAdapter)
    a._webhook_secret = ""
    return a


def test_authority_judgements():
    assert minor_amount_or_zero(100) == 100
    assert minor_amount_or_zero(100.0) == 100
    for bad in (True, -1, 1.5, "100", None, float("inf"), 10 ** 20):
        assert minor_amount_or_zero(bad) == 0
    assert signed_amount_or_zero(-50) == -50
    assert signed_amount_or_zero(True) == 0
    assert text_or_empty(None) == ""
    assert text_or_empty(123) == ""
    assert status_or_default(
        StripeInvoiceStatus, "paid", StripeInvoiceStatus.DRAFT
    ) is StripeInvoiceStatus.PAID
    assert status_or_default(
        StripeInvoiceStatus, "future", StripeInvoiceStatus.DRAFT
    ) is StripeInvoiceStatus.DRAFT
    assert status_or_default(
        StripeInvoiceStatus, None, StripeInvoiceStatus.DRAFT
    ) is StripeInvoiceStatus.DRAFT


def test_unknown_or_null_status_does_not_crash_list_read():
    a = _adapter()
    sub = a._parse_subscription({"id": "sub_1", "status": "future_status"})
    assert sub.status is StripeSubscriptionStatus.INCOMPLETE
    assert a._parse_subscription(
        {"status": None}).status is StripeSubscriptionStatus.INCOMPLETE
    assert a._parse_invoice({"status": "paid"}).status.value == "paid"
    assert a._parse_payment_intent({"status": None}).status.value == \
        "requires_payment_method"
    assert a._parse_refund({"status": "weird"}).status.value == "pending"


def test_amount_bool_text_shapes_judged():
    a = _adapter()
    charge = a._parse_charge({
        "id": "ch_1", "amount": True, "amount_captured": -5,
        "amount_refunded": "10", "paid": "false", "captured": "true",
        "description": None, "metadata": [1], "customer": 123,
        "created": "yesterday", "livemode": 1})
    assert charge.amount == charge.amount_captured == \
        charge.amount_refunded == 0
    assert charge.paid is False and charge.captured is False
    assert charge.description == "" and charge.metadata == {}
    assert charge.customer == "" and charge.created == 0
    assert charge.livemode is False
    cust = a._parse_customer({
        "id": None, "email": 123, "balance": -50,
        "delinquent": "false", "address": "x", "currency": "USD"})
    assert cust.id == "" and cust.email == "" and cust.balance == -50
    assert cust.delinquent is False and cust.address == {}
    assert cust.currency == "usd"


def test_nested_shapes_and_urls_judged():
    a = _adapter()
    inv = a._parse_invoice({
        "lines": [1], "hosted_invoice_url": "javascript:alert(1)",
        "invoice_pdf": "https://pay.stripe.com/invoice.pdf",
        "amount_due": -5, "total": -100})
    assert inv.lines == [] and inv.hosted_invoice_url == ""
    assert inv.invoice_pdf == "https://pay.stripe.com/invoice.pdf"
    assert inv.amount_due == 0 and inv.total == -100
    sub = a._parse_subscription({"items": "junk"})
    assert sub.items == []
    sub = a._parse_subscription(
        {"items": {"data": [{"id": "si_1"}, "junk", 3]}})
    assert sub.items == [{"id": "si_1"}]
    prod = a._parse_product({
        "images": ["https://example.com/a.png", 3, "javascript:x"],
        "url": "javascript:alert(1)", "active": "false"})
    assert prod.images == ["https://example.com/a.png"]
    assert prod.url == "" and prod.active is True
    price = a._parse_price({"unit_amount": None, "active": False})
    assert price.unit_amount == 0 and price.active is False


def test_webhook_rotation_multiple_v1_and_v0_rejected():
    a = _adapter()
    ts = str(int(time.time()))
    payload, secret = "{}", "whsec_test"
    sig = hmac.new(secret.encode(), f"{ts}.{payload}".encode(),
                   hashlib.sha256).hexdigest()
    # Stripe sends multiple v1 during secret rotation; any may match.
    assert a.verify_webhook(payload, f"t={ts},v1={sig},v1=deadbeef", secret)
    assert a.verify_webhook(payload, f"t={ts},v1=deadbeef,v1={sig}", secret)
    assert not a.verify_webhook(payload, f"t={ts},v0={sig}", secret)
    assert not a.verify_webhook(
        payload, f"t={ts},v1={sig}", secret, tolerance=-1)
    assert not a.verify_webhook(
        payload, f"t={ts},v1={sig}", secret, tolerance=True)


def test_write_amount_and_currency_validated_before_api():
    # Write methods sit behind the central approval gate
    # (fail-closed first); validate the method body itself,
    # which runs after approval and before any API call.
    a = _adapter()
    a.create_charge = StripeAdapter.create_charge.__wrapped__.__get__(a)
    a.create_payment_intent = \
        StripeAdapter.create_payment_intent.__wrapped__.__get__(a)
    a.create_price = StripeAdapter.create_price.__wrapped__.__get__(a)
    a.create_refund = StripeAdapter.create_refund.__wrapped__.__get__(a)
    a.capture_charge = getattr(StripeAdapter.capture_charge, '__wrapped__', StripeAdapter.capture_charge).__get__(a)
    for bad in (True, -100, 0, 1.5, "100", None):
        with pytest.raises(ValueError):
            a.create_charge(bad)
        with pytest.raises(ValueError):
            a.create_payment_intent(bad)
    for bad in (True, -100, 1.5, "100", None):
        with pytest.raises(ValueError):
            a.create_price("prod_1", bad)
    with pytest.raises(ValueError):
        a.create_charge(100, currency="not-a-currency")
    with pytest.raises(ValueError):
        a.create_refund(charge="ch_1", amount=-5)
    with pytest.raises(ValueError):
        a.capture_charge("ch_1", amount=0)
