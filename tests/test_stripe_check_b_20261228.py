"""Stripe check b 2026-12-28: webhook/connect residual shapes.

Registration: docs/STRIPE-CHECK-B-20261228.md
"""
import hashlib
import hmac
import logging
import time

from src.integrations.stripe_adapter import StripeAdapter

SECRET = "whsec_test"
PAYLOAD = '{"id":"evt_1"}'


def _adapter():
    a = object.__new__(StripeAdapter)
    a._webhook_secret = SECRET
    a._cached_customers = {}
    a._cached_products = {}
    a._logger = logging.getLogger("stripe-check-b")
    return a


def _header(ts):
    sig = hmac.new(SECRET.encode(), f"{ts}.{PAYLOAD}".encode(),
                   hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def test_webhook_tolerance_cannot_disable_replay_window():
    a = _adapter()
    old = _header(int(time.time()) - 100000)
    assert a.verify_webhook(PAYLOAD, old, tolerance=300) is False
    for bad in (float("nan"), float("inf"), 10 ** 18, True, "300"):
        assert a.verify_webhook(PAYLOAD, old, tolerance=bad) is False
    fresh = _header(int(time.time()))
    assert a.verify_webhook(PAYLOAD, fresh, tolerance=300) is True


def test_webhook_evil_str_hooks_never_run():
    class EvilStr(str):
        def split(self, *args, **kwargs):
            raise RuntimeError("hook ran")

        def encode(self, *args, **kwargs):
            raise RuntimeError("hook ran")

    a = _adapter()
    fresh = _header(int(time.time()))
    assert a.verify_webhook(PAYLOAD, EvilStr(fresh)) is True
    assert a.verify_webhook(EvilStr(PAYLOAD), fresh) is True
    assert a.verify_webhook(
        PAYLOAD, fresh, webhook_secret=EvilStr(SECRET)) is True


def test_webhook_signature_header_bounded():
    a = _adapter()
    big = f"t={int(time.time())}," + ",".join(
        "v1=" + "0" * 64 for _ in range(5000))
    assert a.verify_webhook(PAYLOAD, big) is False
    # A valid signature still verifies among a few rotated v1s.
    ts = int(time.time())
    sig = hmac.new(SECRET.encode(), f"{ts}.{PAYLOAD}".encode(),
                   hashlib.sha256).hexdigest()
    header = f"t={ts},v1={'0' * 64},v1={sig}"
    assert a.verify_webhook(PAYLOAD, header) is True


def test_connect_and_delete_judge_raw_fields():
    a = _adapter()
    a._api_call = lambda *x, **y: {
        "id": "acct_1", "email": "x@y.z", "livemode": "false"}
    assert a.connect() is True
    assert a._livemode is False
    assert a._account_id == "acct_1"
    a._api_call = lambda *x, **y: {"deleted": "false"}
    delete = StripeAdapter.delete_customer.__wrapped__.__get__(a)
    assert delete("cus_1") is False
    a._api_call = lambda *x, **y: {"deleted": True}
    assert delete("cus_1") is True
