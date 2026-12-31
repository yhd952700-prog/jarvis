"""Rebuttal judgement: TS sole authority (dual135 A)."""
from __future__ import annotations

import pytest

from src.ai.reasoned_reply import (
    assess_risk,
    check_fact_conflict,
    evaluate_rebuttal,
    format_rebuttal,
    summarize_group_discussion,
)
from src.dual_engine import rebuttal as contract

_FACTS = [{"subject": "预算", "value": "5000 元", "source": "台账"}]


def test_contract_methods_and_envelope():
    assert frozenset({
        "risk", "conflict", "evaluate", "format", "group",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_assess_risk_flags():
    flags = assess_risk(
        "把全部文件删掉，花 8000 元，走老路",
        budget=5000,
        known_bad_paths=[{"pattern": "老路", "why": "走不通"}],
    )
    assert [f["kind"] for f in flags] == [
        "delete_important", "overspend", "known_wrong_path"]
    assert flags[1]["detail"] == "提到的 8000 元 超过预算 5000 元"
    assert flags[2]["detail"] == "走不通"
    assert flags[2]["alternative"] == "换一条路走"
    assert assess_risk("按计划推进", budget=5000) == []


def test_fact_conflict_and_evaluate():
    hit = check_fact_conflict("预算是 8000 元对吧", _FACTS)
    assert hit["user_value"] == "8000"
    assert hit["source"] == "台账"
    assert check_fact_conflict("预算是 5000 元", _FACTS) is None
    decision = evaluate_rebuttal("预算是 8000 元", facts=_FACTS)
    assert decision.triggered is True
    assert decision.condition == "fact_conflict"
    assert "这不对" in format_rebuttal(decision)
    quiet = evaluate_rebuttal("预算是 5000 元，按计划推进", facts=_FACTS)
    assert quiet.triggered is False
    assert format_rebuttal(quiet) == ""


def test_group_discussion():
    out = summarize_group_discussion([
        {"bot": "甲", "subject": "预算", "value": "5000",
         "sources": ["台账"]},
        {"bot": "乙", "subject": "预算", "value": "8000"},
    ])
    assert out["rebuttals"][0]["from_bot"] == "甲"
    assert out["rebuttals"][0]["winner_value"] == "5000"
    assert out["unresolved"] == []
    quiet = summarize_group_discussion([
        {"bot": "甲", "subject": "预算", "value": "5000"},
        {"bot": "乙", "subject": "预算", "value": "5000"},
    ])
    assert quiet["conclusion"] == "没有真实冲突，没有互相反驳。"


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        assess_risk("删掉全部文件")
