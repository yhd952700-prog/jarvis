"""Dual-engine 118A: ledger judgement TS sole authority."""
from __future__ import annotations

import pytest


def test_parse_and_category_through_ts_core():
    from src.calendar_ledger.ledger import guess_category, parse_invoice_text

    parsed = parse_invoice_text(
        "星巴克咖啡\n日期：2026年11月17日\n合计 ¥35.50\n谢谢惠顾")
    assert parsed.amount_cents == 3550
    assert parsed.occurred_on.isoformat() == "2026-11-17"
    assert parsed.merchant == "星巴克咖啡"
    assert parsed.category == "餐饮"
    assert parse_invoice_text("没有任何金额的票据").amount_cents is None
    assert guess_category("打车去机场") == "交通"
    assert guess_category("完全无关的文字内容") == "其他"


def test_monthly_summary_through_ts_core(tmp_path):
    from datetime import date

    from src.calendar_ledger.ledger import Expense, LedgerStore

    store = LedgerStore(tmp_path / "ledger.db")
    store.add(Expense(id="a", occurred_on=date(2026, 11, 3),
                      amount_cents=100, category="餐饮"))
    store.add(Expense(id="b", occurred_on=date(2026, 11, 4),
                      amount_cents=250, category="交通"))
    store.add(Expense(id="c", occurred_on=date(2026, 11, 5),
                      amount_cents=50, category="餐饮"))
    summary = store.monthly_summary(2026, 11)
    assert summary["total_cents"] == 400
    assert summary["count"] == 3
    assert summary["by_category_cents"] == {"餐饮": 150, "交通": 250}


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.ledger_judgement as contract
    from src.calendar_ledger.ledger import parse_invoice_text

    def _down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(RuntimeError, match="core down"):
        parse_invoice_text("星巴克咖啡 合计 ¥35.50")
