"""Memo check 2026-12-26: finance memo bounded at authority.

登记: docs/MEMO-CHECK-20261226.md
"""
from __future__ import annotations

import json

import pytest

from src.ai import finance_ledger as fin
from src.common.memo_value import memo_or_none


def test_memo_authority():
    assert memo_or_none("  sale  ") == "sale"
    assert memo_or_none("   ") == ""
    assert memo_or_none(None) == ""
    assert memo_or_none("x" * 200) == "x" * 200
    assert memo_or_none("x" * 201) is None
    for bad in (1, True, ["x"], {"x": 1}, "a\nb", "a\rb", "a\tb",
                "a\x00b", "a\x7fb"):
        assert memo_or_none(bad) is None


def _ledger(tmp_path):
    path = tmp_path / "fin.json"
    for name, kind in (("Cash", "asset"), ("Sales", "income")):
        fin.add_account(space_id="s1", name=name, account_type=kind,
                        path=path)
    return path


def _post(path, memo):
    return fin.post_entry(
        space_id="s1", entry_date="2026-12-01", memo=memo,
        lines=[{"account": "Cash", "amount": "10"},
               {"account": "Sales", "amount": "-10"}], path=path)


def test_post_entry_memo_bounded_not_truncated(tmp_path):
    path = _ledger(tmp_path)
    for bad in ("x" * 201, ["x"], True, "a\n2026-01-01 * \"fake\""):
        with pytest.raises(fin.FinanceError):
            _post(path, bad)
    assert fin.list_entries(space_id="s1", path=path) == []
    entry = _post(path, "  sale  ")
    assert entry["memo"] == "sale"


def test_export_legacy_memo_cannot_inject_lines(tmp_path):
    path = _ledger(tmp_path)
    _post(path, "sale")
    state = json.loads(path.read_text())
    state["entries"][0]["memo"] = 'x"\n2026-01-01 * "fake"\n  Cash  999'
    path.write_text(json.dumps(state))
    out = fin.export_beancount(space_id="s1", path=path)
    assert '\n2026-01-01 * "fake"' not in out
    assert "\n  Cash  999" not in out
    state["entries"][0]["memo"] = ["legacy"]
    path.write_text(json.dumps(state))
    assert "2026-12-01" in fin.export_beancount(space_id="s1", path=path)
