"""Deep research judgement: TS sole authority (dual150 A)."""
from __future__ import annotations

import pytest

from src.ai.deep_research import decompose, run
from src.dual_engine import deep_research as contract


def test_contract_methods_and_envelope():
    assert frozenset({
        "plan_research", "pick_followups", "collect_sources",
        "deep_read_limit", "judge_finalize",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"


def test_decompose_and_run_through_core():
    assert decompose("太阳能和风能的成本对比") == [
        "太阳能和风能的成本对比", "太阳能", "风能的成本对比",
    ]

    def search(query, limit=6):
        if "fall" in query:
            return [{"title": "Solar fall", "url": "https://e.example/2"}]
        return [{"title": "Solar costs fall fall",
                 "url": "https://e.example/1"}]

    report = run("太阳能", search_fn=search,
                 read_fn=lambda url: {"text": "正文"})
    assert report.ok is True
    assert [s["url"] for s in report.sources] == [
        "https://e.example/1", "https://e.example/2",
    ]
    assert report.rounds[1]["queries"] == ["太阳能 fall"]
    assert report.unconfirmed == []


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.DeepResearchContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.DeepResearchContractError):
        decompose("太阳能和风能")
    with pytest.raises(contract.DeepResearchContractError):
        run("太阳能", search_fn=lambda q, limit=6: [],
            read_fn=lambda url: {"text": ""})
