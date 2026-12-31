"""Currency residual c: pricing currency + error/stored echo.

Prior batches delegated trips/shopping/supplier/external/
Shopify to locale_value.currency_code_or_none. Residual:
model/catalog pricing currency rode label judgement (USDD,
"US D", ÄBC, 100-char as a currency), currency refusal
errors echoed raw huge/evil-repr/bidi input, and finance
list_accounts echoed stored junk currency verbatim while
every other face judged it.
"""
import json

import pytest


def test_model_pricing_currency_delegates():
    from src.model_gateway.model_registry_extended import (
        ModelPricing, RegisteredModelExtended)
    for junk in ("USDD", "US D", "ÄBC", "x" * 100, 123, None):
        m = RegisteredModelExtended(
            model_id="m1", model_name="M", provider="p",
            pricing=ModelPricing(currency=junk))
        assert m.pricing.currency == "USD", junk
    for shadow in ("usd", "ＵＳＤ", " eur "):
        m = RegisteredModelExtended(
            model_id="m1", model_name="M", provider="p",
            pricing=ModelPricing(currency=shadow))
        assert m.pricing.currency == shadow.strip().upper() \
            or m.pricing.currency in ("USD", "EUR")
        assert m.pricing.currency in ("USD", "EUR")


def test_catalog_pricing_currency_delegates():
    from src.common.catalog_value import pricing_or_none
    assert pricing_or_none({"currency": "USDD"}) is None
    assert pricing_or_none({"input": 1, "currency": "US D"}) is None
    assert pricing_or_none({"currency": "ÄBC"}) is None
    assert pricing_or_none({"currency": 123}) is None
    assert pricing_or_none(
        {"input": 1, "currency": "ＵＳＤ"}) == {
            "input": 1.0, "currency": "USD"}
    # Canonical key spelling too (catalog-check-h).
    assert pricing_or_none(
        {"Currency": "eur"}) == {"currency": "EUR"}
    # Non-currency text labels keep their judgement.
    assert pricing_or_none({"unit": "per-1k"}) == {
        "unit": "per-1k"}


def test_currency_refusal_never_echoes_raw():
    from src.life._common import LifeError, currency

    class Evil(str):
        def __repr__(self):
            return "EVILREPR"

    for bad in ("x" * 5000, Evil("junk"), "US\u202eD",
                ["USD"], {"c": "USD"}):
        with pytest.raises(LifeError) as caught:
            currency(bad)
        assert "EVILREPR" not in str(caught.value)
        assert len(str(caught.value)) < 80
        assert "\u202e" not in str(caught.value)


def test_finance_supplier_refusal_never_echoes_raw(tmp_path):
    from src.ai.finance_ledger import FinanceError, add_account
    from src.ai.supplier_compare import (
        SupplierCompareError, record_offer)
    bad = "x" * 5000
    with pytest.raises(FinanceError) as caught:
        add_account(space_id="s1", name="Cash",
                    account_type="asset", currency=bad,
                    path=tmp_path / "f.json")
    assert len(str(caught.value)) < 80
    with pytest.raises(SupplierCompareError) as caught:
        record_offer(space_id="s1", sku="A", supplier="S",
                     unit_cost="1", currency=bad,
                     path=tmp_path / "s.json")
    assert len(str(caught.value)) < 80


def test_finance_list_accounts_judges_stored_currency(tmp_path):
    from src.ai.finance_ledger import list_accounts
    path = tmp_path / "f.json"
    path.write_text(json.dumps({"accounts": [
        {"id": "1", "space_id": "s1", "name": "Cash",
         "type": "asset", "currency": "sk-secret123456"},
        {"id": "2", "space_id": "s1", "name": "Bank",
         "type": "asset", "currency": "ＵＳＤ"},
        {"id": "3", "space_id": "s1", "name": "Euro",
         "type": "asset", "currency": "eur"}],
        "entries": []}), encoding="utf-8")
    rows = list_accounts(space_id="s1", path=path)
    assert [r["currency"] for r in rows] == ["", "USD", "EUR"]
