"""Receipt check b 2026-12-28: shadow/invisible residual shapes.

Registration: docs/RECEIPT-CHECK-B-20261228.md
"""
from src.common.receipt_value import (
    receipt_email_or_empty, receipt_number_or_empty, receipt_url_or_empty)


class _EvilStr(str):
    def strip(self, *args):
        raise RuntimeError("hook")

    def lower(self):
        raise RuntimeError("hook")


def test_evil_str_hooks_never_run():
    assert receipt_email_or_empty(_EvilStr("a@b.com")) == ""
    assert receipt_number_or_empty(_EvilStr("42")) == ""
    assert receipt_url_or_empty(_EvilStr("https://x.com/r")) == ""


def test_fullwidth_shadow_reads_one_identity():
    assert receipt_email_or_empty(
        "Ｕｓｅｒ＠Ｅｘａｍｐｌｅ．ｃｏｍ") == "user@example.com"
    assert receipt_number_or_empty("１２３４-５６") == "1234-56"
    assert receipt_url_or_empty(
        "ｈｔｔｐｓ：／／pay.stripe.com/r") == "https://pay.stripe.com/r"
    assert receipt_url_or_empty(
        "HTTPS://PAY.STRIPE.COM/R") == "https://pay.stripe.com/R"


def test_email_dot_garbage_rejected():
    for bad in ("a..b@c.com", ".a@c.com", "a.@c.com"):
        assert receipt_email_or_empty(bad) == ""


def test_reserved_number_spellings_rejected():
    for bad in ("null", "ＮＵＬＬ", "undefined", "none", "n/a"):
        assert receipt_number_or_empty(bad) == ""
    assert receipt_number_or_empty("1234-5678") == "1234-5678"


def test_url_credentials_invisible_private_rejected():
    for bad in (
            "https://user:pass@pay.stripe.com/r",
            "https://pay.stripe.com/r\u202egnp",
            "https://pay.stripe.com/\u200br",
            "https://pay_stripe.com/r",
            "https://127.0.0.1/r",
            "https://[::1]/r",
            "https://localhost/r"):
        assert receipt_url_or_empty(bad) == "", bad
    assert receipt_url_or_empty(
        "https://pay.stripe.com/receipts/x") == \
        "https://pay.stripe.com/receipts/x"
