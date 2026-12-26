"""Life shopping judgement TS sole authority (dual310 A)."""
from __future__ import annotations

import pytest

import src.dual_engine.life_shopping_judgement as contract
from src.life import shopping
from src.life._common import LifeError


def test_add_compare_ranking_stale_excluded(tmp_path):
    path = tmp_path / "shopping.json"
    shopping.add_offer(space_id="s1", item="耳机", merchant="A店",
                       price="100", shipping="0", qty=1,
                       source="人工", recorded_at="2026-11-01",
                       path=path)
    shopping.add_offer(space_id="s1", item="耳机", merchant="B店",
                       price="90", shipping="10", qty=2,
                       source="人工", recorded_at="2026-12-20",
                       path=path)
    shopping.add_offer(space_id="s1", item="耳机", merchant="C店",
                       price="10", currency="USD",
                       source="人工", recorded_at="2026-12-20",
                       path=path)
    shopping.add_offer(space_id="s2", item="耳机", merchant="D店",
                       price="1", source="人工",
                       recorded_at="2026-12-20", path=path)
    result = shopping.compare(space_id="s1", item="耳机",
                              today="2026-12-26", path=path)
    assert [o["merchant"] for o in result["offers"]] == ["B店", "A店"]
    assert result["offers"][0]["unit_landed"] == "95"
    assert result["offers"][1]["stale"] is True
    assert result["cheapest"] == "B店"
    assert result["excluded_other_currency"] == 1
    assert result["auto_scraped"] is False
    assert result["order_placed"] is False


def test_gates_refuse_in_legacy_order(tmp_path):
    path = tmp_path / "shopping.json"
    with pytest.raises(LifeError, match="space_id"):
        shopping.add_offer(space_id="", item="x", merchant="m",
                           price="1", source="s",
                           recorded_at="2026-12-26", path=path)
    with pytest.raises(LifeError, match="数量非法"):
        shopping.add_offer(space_id="s1", item="x", merchant="m",
                           price="1", qty="x", source="s",
                           recorded_at="2026-12-26", path=path)
    with pytest.raises(LifeError, match="单价 须为正数"):
        shopping.add_offer(space_id="s1", item="x", merchant="m",
                           price="0", source="s",
                           recorded_at="2026-12-26", path=path)
    with pytest.raises(LifeError, match="币种非法"):
        shopping.compare(space_id="s1", item="x", currency="CN",
                         today="2026-12-26", path=path)


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    def boom():
        raise RuntimeError("down")
    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        shopping.compare(space_id="s1", item="x",
                         today="2026-12-26",
                         path=tmp_path / "s.json")
