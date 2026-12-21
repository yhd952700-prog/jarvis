"""九能力一期：舆情层 + 财务复式账本（Space 隔离负测在内）。"""
import pytest

from src.ai import finance_ledger as fin
from src.ai import opinion_monitor as op


def test_finance_balanced_entry_and_trial(tmp_path):
    p = tmp_path / "fin.json"
    fin.add_account(space_id="s1", name="Assets:Cash",
                    account_type="asset", path=p)
    fin.add_account(space_id="s1", name="Income:Sales",
                    account_type="income", path=p)
    fin.post_entry(space_id="s1", entry_date="2026-12-01", memo="sale",
                   lines=[{"account": "Assets:Cash", "amount": "100.50"},
                          {"account": "Income:Sales", "amount": "-100.50"}],
                   path=p)
    tb = fin.trial_balance(space_id="s1", path=p)
    assert tb["balanced"] is True and float(tb["total"]) == 0
    assert tb["balances"]["Assets:Cash"] == "100.50"
    ws = fin.tax_worksheet(space_id="s1", since="2026-12-01",
                           until="2026-12-31", path=p)
    assert ws["total_income"] == "100.50" and ws["net"] == "100.50"
    assert "Assets:Cash" in fin.export_beancount(space_id="s1", path=p)


def test_finance_rejects_unbalanced_and_cross_space(tmp_path):
    p = tmp_path / "fin.json"
    fin.add_account(space_id="s1", name="Assets:Cash",
                    account_type="asset", path=p)
    fin.add_account(space_id="s1", name="Income:Sales",
                    account_type="income", path=p)
    with pytest.raises(fin.FinanceError):
        fin.post_entry(space_id="s1", entry_date="2026-12-01", memo="x",
                       lines=[{"account": "Assets:Cash", "amount": "10"},
                              {"account": "Income:Sales", "amount": "-9"}],
                       path=p)
    # 跨 Space：s2 看不到 s1 科目，入账拒
    assert fin.list_accounts(space_id="s2", path=p) == []
    with pytest.raises(fin.FinanceError):
        fin.post_entry(space_id="s2", entry_date="2026-12-01", memo="x",
                       lines=[{"account": "Assets:Cash", "amount": "10"},
                              {"account": "Income:Sales", "amount": "-10"}],
                       path=p)
    with pytest.raises(fin.FinanceError):
        fin.add_account(space_id="", name="X", account_type="asset", path=p)


def test_opinion_rule_isolation_and_analysis(tmp_path):
    p = tmp_path / "op.json"
    rule = op.add_rule(space_id="s1", name="brand",
                       keywords=["Jarvis"], path=p)
    assert op.list_rules(space_id="s2", path=p) == []
    assert op.delete_rule(rule["id"], space_id="s2", path=p) is False
    entries = [
        {"title": "Jarvis growth record", "summary": "great success",
         "link": "https://example.com/1", "fetched_at": 1},
        {"title": "Jarvis 暴雷危机", "summary": "用户投诉差评",
         "link": "https://example.com/2", "fetched_at": 2},
        {"title": "unrelated", "summary": "nothing",
         "link": "https://example.com/3", "fetched_at": 3},
    ]
    result = op.analyze_entries(entries, keywords=["jarvis"])
    assert result["hit_count"] == 2
    assert result["sentiment_counts"]["positive"] == 1
    assert result["sentiment_counts"]["negative"] == 1
    assert result["engine"] == "rule-lexicon-v1"
    assert op.surge(12, 4)["surge"] is True
    assert op.surge(3, 1)["surge"] is False
    with pytest.raises(op.OpinionError):
        op.add_rule(space_id="s1", name="empty", keywords=[], path=p)
