"""currency-check-b 2026-12-28 guards.

Residual: external_requests second USD judgement (shadow USD
blocked, secret/bidi currency echoed into flags) and Shopify
order/customer currency riding raw (junk/container/secret),
while Stripe/life/finance delegate locale_value authority.
"""
import src.ai.external_requests as er
from src.integrations.shopify_adapter import ShopifyAdapter

PROFILE = {"floor_margin": "0.25", "catalog": [
    {"sku": "A1", "name": "Widget", "moq": 1, "unit_cost": "1"}]}


def _flags(cur):
    req = {"lines": [{"name": "Widget", "sku": "A1", "qty": 10,
                      "unit_price": "10", "target_price": "9",
                      "target_currency": cur}]}
    er._refresh_flags(PROFILE, req)
    return req


def test_shadow_usd_is_usd_not_blocked():
    for cur in ("USD", "usd", " USD ", "ＵＳＤ"):
        req = _flags(cur)
        assert req["below_floor"] is False, cur
        assert req["flags"] == [], cur
        # target margin recomputed for shadow USD too
        assert req["lines"][0].get("target_margin") is not None
    req = _flags(None)  # unstated currency: not blocked, not guessed
    assert req["below_floor"] is False and req["flags"] == []


def test_non_usd_blocks_without_echoing_junk():
    req = _flags("EUR")
    assert req["below_floor"] is True
    assert "EUR" in req["flags"][0]
    for cur in ("sk-secret123456", "USD\u202e", "ÄBC", 123,
                {"x": 1}, ""):
        req = _flags(cur)
        assert req["below_floor"] is True, cur
        joined = " ".join(req["flags"])
        assert "secret" not in joined and "\u202e" not in joined
        assert "ÄBC" not in joined


def test_shopify_currency_delegates_authority():
    a = object.__new__(ShopifyAdapter)
    for raw, want in (("USD", "USD"), ("usd", "USD"),
                      ("ＵＳＤ", "USD"), ("EUR", "EUR")):
        assert a._parse_order({"currency": raw}).currency == want
        assert a._parse_customer({"currency": raw}).currency == want
    for raw in ("USDD", "ÄBC", 123, True, {"x": 1}, ["USD"],
                "sk-secret123456", "USD\u202e", None, ""):
        assert a._parse_order({"currency": raw}).currency == ""
        assert a._parse_customer({"currency": raw}).currency == ""
