"""Currency-check 2026-12-28: shadow currency identity.

Trips/shopping gates judged currency locally with
``str().strip().upper()`` + isalpha: "ÄBC" stored as a
currency and fullwidth "ＵＳＤ" stored as a second USD,
splitting cost_by_currency / compare exclusion. Supplier
refused the fullwidth spelling the locale authority
accepts. One judgement: locale_value.currency_code_or_none.
"""
import json

import pytest


def _trip(tmp_path):
    from src.life.trips import create_trip

    p = tmp_path / "trips.json"
    t = create_trip(space_id="s1", title="t",
                    start="2027-01-01", end="2027-01-02", path=p)
    return p, t["id"]


def _add(p, tid, currency):
    from src.life.trips import add_item

    return add_item(space_id="s1", trip_id=tid, kind="transport",
                    title="x", start="2027-01-01T10:00",
                    end="2027-01-01T12:00", cost="10",
                    currency=currency, path=p)


def test_trips_shadow_currency_one_identity(tmp_path):
    from src.life._common import LifeError
    from src.life.trips import trip_summary

    p, tid = _trip(tmp_path)
    assert _add(p, tid, "ＵＳＤ")["currency"] == "USD"
    assert _add(p, tid, "usd")["currency"] == "USD"
    for junk in ("ÄBC", "U\u200bSD", True, 123):
        with pytest.raises(LifeError):
            _add(p, tid, junk)
    summary = trip_summary(space_id="s1", trip_id=tid, path=p)
    assert summary["cost_by_currency"] == {"USD": "20"}


def test_trips_stored_shadow_currency_merges(tmp_path):
    from src.life.trips import trip_summary

    p, tid = _trip(tmp_path)
    _add(p, tid, "USD")
    state = json.loads(p.read_text())
    state["trips"][0]["items"][0]["currency"] = "ＵＳＤ"
    p.write_text(json.dumps(state))
    summary = trip_summary(space_id="s1", trip_id=tid, path=p)
    assert summary["cost_by_currency"] == {"USD": "10"}


def test_shopping_shadow_currency_one_identity(tmp_path):
    from src.life._common import LifeError
    from src.life.shopping import add_offer, compare

    p = tmp_path / "shop.json"
    offer = add_offer(space_id="s1", item="x", merchant="m",
                      price="10", currency="ＵＳＤ",
                      source="manual", recorded_at="2027-01-01",
                      path=p)
    assert offer["currency"] == "USD"
    for junk in ("ÄBC", "U\u200bSD", True, 123):
        with pytest.raises(LifeError):
            add_offer(space_id="s1", item="x", merchant="m",
                      price="10", currency=junk, source="manual",
                      recorded_at="2027-01-01", path=p)
    result = compare(space_id="s1", item="x", currency="USD",
                     today="2027-01-01", path=p)
    assert len(result["offers"]) == 1
    assert result["excluded_other_currency"] == 0


def test_shopping_stored_shadow_currency_matches(tmp_path):
    from src.life.shopping import add_offer, compare

    p = tmp_path / "shop.json"
    add_offer(space_id="s1", item="x", merchant="m", price="10",
              currency="USD", source="manual",
              recorded_at="2027-01-01", path=p)
    state = json.loads(p.read_text())
    state["offers"][0]["currency"] = "ＵＳＤ"
    p.write_text(json.dumps(state))
    result = compare(space_id="s1", item="x", currency="usd",
                     today="2027-01-01", path=p)
    assert len(result["offers"]) == 1
    assert result["offers"][0]["currency"] == "USD"


def test_supplier_shadow_currency_one_identity(tmp_path):
    from src.ai.supplier_compare import (
        SupplierCompareError, record_offer)

    p = tmp_path / "sup.json"
    offer = record_offer(space_id="s1", sku="k", supplier="sup",
                         unit_cost="1", currency="ＵＳＤ", path=p)
    assert offer["currency"] == "USD"
    for junk in ("ÄBC", "U\u200bSD", True, 123):
        with pytest.raises(SupplierCompareError):
            record_offer(space_id="s1", sku="k", supplier="sup",
                         unit_cost="1", currency=junk, path=p)
