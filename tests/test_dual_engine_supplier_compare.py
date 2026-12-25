"""Dual-engine 294th batch A: supplier compare
judgement sole authority is the TS core
(supplier.compare)."""
import json

import pytest

from src.ai import supplier_compare as sc


def _path(tmp_path):
    return tmp_path / "offers.json"


def test_record_validation_and_normalisation(tmp_path):
    p = _path(tmp_path)
    with pytest.raises(sc.SupplierCompareError):
        sc.record_offer(space_id=" ", sku="a", supplier="s",
                        unit_cost="1", path=p)
    with pytest.raises(sc.SupplierCompareError):
        sc.record_offer(space_id="sp", sku=" ", supplier="s",
                        unit_cost="1", path=p)
    with pytest.raises(sc.SupplierCompareError):
        sc.record_offer(space_id="sp", sku="a", supplier="s",
                        unit_cost="nope", path=p)
    with pytest.raises(sc.SupplierCompareError):
        sc.record_offer(space_id="sp", sku="a", supplier="s",
                        unit_cost="0", path=p)
    with pytest.raises(sc.SupplierCompareError):
        sc.record_offer(space_id="sp", sku="a", supplier="s",
                        unit_cost="1", freight_per_unit="-0.5",
                        path=p)
    offer = sc.record_offer(
        space_id=" sp ", sku=" sku1 ", supplier=" Acme ",
        unit_cost="1.2300", moq=0, freight_per_unit="0.10",
        lead_days=-3, currency="eurx", path=p)
    assert offer["space_id"] == "sp"
    assert offer["sku"] == "sku1"
    assert offer["supplier"] == "Acme"
    assert offer["unit_cost"] == "1.2300"
    assert offer["freight_per_unit"] == "0.10"
    assert offer["moq"] == 1
    assert offer["lead_days"] == 0
    assert offer["currency"] == "EUR"


def test_record_overwrites_same_supplier_and_isolates(tmp_path):
    p = _path(tmp_path)
    sc.record_offer(space_id="sp", sku="a", supplier="s1",
                    unit_cost="2", path=p)
    sc.record_offer(space_id="sp", sku="a", supplier="s1",
                    unit_cost="3", path=p)
    sc.record_offer(space_id="other", sku="a", supplier="s1",
                    unit_cost="1", path=p)
    rows = sc.list_offers(space_id="sp", path=p)
    assert len(rows) == 1
    assert rows[0]["unit_cost"] == "3"


def test_list_filter_and_sort(tmp_path):
    p = _path(tmp_path)
    for sku, sup in [("b", "s2"), ("a", "s2"), ("a", "s1")]:
        sc.record_offer(space_id="sp", sku=sku, supplier=sup,
                        unit_cost="1", path=p)
    rows = sc.list_offers(space_id="sp", path=p)
    assert [(r["sku"], r["supplier"]) for r in rows] == [
        ("a", "s1"), ("a", "s2"), ("b", "s2")]
    rows = sc.list_offers(space_id="sp", sku="b", path=p)
    assert [r["supplier"] for r in rows] == ["s2"]


def test_compare_ranking_eligible_best_and_quantize(tmp_path):
    p = _path(tmp_path)
    sc.record_offer(space_id="sp", sku="a", supplier="cheap-bulk",
                    unit_cost="1.00005", moq=100, lead_days=1,
                    path=p)
    sc.record_offer(space_id="sp", sku="a", supplier="mid",
                    unit_cost="2", freight_per_unit="0.5",
                    moq=10, lead_days=9, path=p)
    sc.record_offer(space_id="sp", sku="a", supplier="tie-fast",
                    unit_cost="2.5", moq=1, lead_days=2, path=p)
    out = sc.compare(space_id="sp", sku="a", qty=10, path=p)
    assert out["order_placed"] is False
    assert [r["supplier"] for r in out["rows"]] == [
        "tie-fast", "mid", "cheap-bulk"]
    assert out["best"]["supplier"] == "tie-fast"
    bulk = out["rows"][2]
    assert bulk["eligible"] is False
    assert bulk["landed_unit_cost"] == "1.0001"
    assert bulk["total_cost"] == "10.00"
    assert "100" in bulk["ineligible_reason"]
    with pytest.raises(sc.SupplierCompareError):
        sc.compare(space_id="sp", sku="a", qty=0, path=p)


def test_compare_no_eligible_best_none(tmp_path):
    p = _path(tmp_path)
    sc.record_offer(space_id="sp", sku="a", supplier="s",
                    unit_cost="1", moq=50, path=p)
    out = sc.compare(space_id="sp", sku="a", qty=5, path=p)
    assert out["best"] is None
    assert out["rows"][0]["eligible"] is False


def test_contract_space_claim_mismatch_refused():
    from src.dual_engine import supplier_compare_judgement as c

    with pytest.raises(c.SupplierCompareRefusalError):
        c.judge("list", "sp", {
            "space_blank": False, "sku_none": True, "rows": [],
            "supplier_compare_space_id": "other"})
    state = json.loads(json.dumps({"ok": True}))
    assert state["ok"] is True
