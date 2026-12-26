"""Life household judgement TS sole authority (dual311 A)."""
from __future__ import annotations

import pytest

import src.dual_engine.life_household_judgement as contract
from src.life import household
from src.life._common import LifeError


def _ledger(tmp_path):
    from src.ai import finance_ledger as fl
    fp, bp = tmp_path / "fin.json", tmp_path / "bud.json"
    fl.add_account(space_id="home", name="现金",
                   account_type="asset", path=fp)
    for name in ("餐饮", "交通"):
        fl.add_account(space_id="home", name=name,
                       account_type="expense", path=fp)
    fl.post_entry(space_id="home", entry_date="2026-12-05",
                  memo="吃饭",
                  lines=[{"account": "餐饮", "amount": "300"},
                         {"account": "现金", "amount": "-300"}],
                  path=fp)
    return fp, bp


def test_budget_report_order_over(tmp_path):
    fp, bp = _ledger(tmp_path)
    household.set_budget(space_id="home", account="交通",
                         month="2026-12", cap="100",
                         finance_path=fp, path=bp)
    household.set_budget(space_id="home", account="餐饮",
                         month="2026-12", cap="250",
                         finance_path=fp, path=bp)
    household.set_budget(space_id="home", account="餐饮",
                         month="2026-11", cap="999",
                         finance_path=fp, path=bp)
    r = household.monthly_report(space_id="home", month="2026-12",
                                 finance_path=fp, path=bp)
    assert [row["account"] for row in r["rows"]] == ["交通", "餐饮"]
    assert r["rows"][1]["over"] is True
    assert r["rows"][1]["remaining"] == "-50"
    assert r["rows"][0]["over"] is False
    # 2 月月末界须是真日期（ledger-check 2026-12-26）
    feb = household.monthly_report(space_id="home", month="2026-02",
                                   finance_path=fp, path=bp)
    assert feb["rows"] == []


def test_gates_refuse_in_legacy_order(tmp_path):
    fp, bp = _ledger(tmp_path)
    with pytest.raises(LifeError, match="space_id"):
        household.set_budget(space_id="", account="餐饮",
                             month="2026-12", cap="1",
                             finance_path=fp, path=bp)
    with pytest.raises(LifeError, match="不存在于本 Space"):
        household.set_budget(space_id="other", account="餐饮",
                             month="bad", cap="0",
                             finance_path=fp, path=bp)
    with pytest.raises(LifeError, match="月份非法"):
        household.set_budget(space_id="home", account="餐饮",
                             month="2026-13", cap="0",
                             finance_path=fp, path=bp)
    with pytest.raises(LifeError, match="须为正数"):
        household.set_budget(space_id="home", account="餐饮",
                             month="2026-12", cap="0",
                             finance_path=fp, path=bp)


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    def boom():
        raise RuntimeError("down")
    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        household.monthly_report(space_id="home", month="2026-12",
                                 path=tmp_path / "b.json")
