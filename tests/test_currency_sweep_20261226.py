"""Currency judgement sweep (2026-12-26).

Already safe, not redone: finance add_account 3-letter gate
(locale_value), life shopping/trips TS currency gates,
money_time TS exponent authority (unknown currency refuses),
external_requests target-currency parse (non-USD flagged, no
conversion guessed), biz/life/tech API length caps.

True defects fixed here:
1. Supplier offers truncated currency: "eurx" stored as EUR,
   "us" as US, 123 as "123", True as TRU, whitespace stored
   verbatim -- a different currency than asked, silently.
2. Finance post_entry summed lines across accounts of
   different currencies as if one currency (USD 100 + CNY
   -100 "balanced"), no FX conversion exists.
3. Stripe parse crashed (ValueError) on any real currency
   outside the 10-member enum (e.g. chf), killing the whole
   list read; junk currency likewise.
4. CostTracker accepted any junk currency label and exported
   amounts under it.
5. life currency accepted non-ASCII alpha ("ÄBC") while the
   locale authority requires [A-Z]{3}.
"""
import pytest


def test_supplier_currency_junk_refuses(tmp_path):
    from src.ai import supplier_compare as sc

    p = tmp_path / "offers.json"
    for junk in ("eurx", "us", "123", True, "u$d"):
        with pytest.raises(sc.SupplierCompareError):
            sc.record_offer(space_id="sp", sku="a", supplier="s",
                            unit_cost="1", currency=junk, path=p)
    offer = sc.record_offer(space_id="sp", sku="a", supplier="s",
                            unit_cost="1", currency=" eur ", path=p)
    assert offer["currency"] == "EUR"
    offer = sc.record_offer(space_id="sp", sku="a", supplier="s2",
                            unit_cost="1", currency="  ", path=p)
    assert offer["currency"] == "USD"


def test_finance_mixed_currency_entry_refuses(tmp_path):
    from src.ai import finance_ledger as fl

    p = tmp_path / "fin.json"
    fl.add_account(space_id="sp", name="CashUSD",
                   account_type="asset", currency="USD", path=p)
    fl.add_account(space_id="sp", name="CashCNY",
                   account_type="asset", currency="CNY", path=p)
    with pytest.raises(fl.FinanceError):
        fl.post_entry(space_id="sp", entry_date="2026-12-26",
                      memo="mix",
                      lines=[{"account": "CashUSD", "amount": "100"},
                             {"account": "CashCNY",
                              "amount": "-100"}],
                      path=p)
    entry = fl.post_entry(
        space_id="sp", entry_date="2026-12-26", memo="ok",
        lines=[{"account": "CashUSD", "amount": "100"},
               {"account": "CashUSD", "amount": "-100"}], path=p)
    assert entry["memo"] == "ok"


def test_stripe_unknown_currency_does_not_crash():
    from src.integrations.stripe_adapter import StripeAdapter

    adapter = StripeAdapter.__new__(StripeAdapter)
    charge = adapter._parse_charge(
        {"id": "ch_1", "amount": 100, "currency": "chf"})
    assert charge.currency == "chf"
    charge = adapter._parse_charge(
        {"id": "ch_2", "amount": 100, "currency": "USD"})
    assert charge.currency == "usd"
    charge = adapter._parse_charge(
        {"id": "ch_3", "amount": 100, "currency": "junk!"})
    assert charge.currency == ""


def test_cost_tracker_currency_judgement():
    from src.cost.cost_tracker import CostTracker

    assert CostTracker(currency=" eur ").currency == "EUR"
    assert CostTracker(currency="").currency == "USD"
    for junk in ("eurx", "123", True, None):
        with pytest.raises(ValueError):
            CostTracker(currency=junk)


def test_life_currency_ascii_only():
    from src.life._common import LifeError, currency

    assert currency(" eur ") == "EUR"
    for junk in ("ÄBC", "eurx", True, 123):
        with pytest.raises(LifeError):
            currency(junk)
