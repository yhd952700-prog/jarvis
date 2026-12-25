"""Dual-engine 307A: opinion monitor judgement TS sole authority."""
from __future__ import annotations

import json

import pytest

from src.ai.opinion_monitor import (
    OpinionError,
    add_rule,
    analyze_entries,
    delete_rule,
    list_rules,
    sentiment,
    surge,
)


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import src.dual_engine.opinion_monitor_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def test_space_gate_and_rule_lifecycle(tmp_path):
    path = tmp_path / "opinion.json"
    with pytest.raises(OpinionError, match="space_id"):
        add_rule(space_id="  ", name="x", keywords=["acme"], path=path)
    with pytest.raises(OpinionError, match="至少一个关键词"):
        add_rule(space_id="s1", name="x", keywords=[" ", ""],
                 path=path)
    rule = add_rule(space_id=" s1 ", name="n" * 100,
                    keywords=[" Acme "] + [f"k{i}" for i in range(25)],
                    path=path)
    assert rule["space_id"] == "s1"
    assert len(rule["name"]) == 80
    assert len(rule["keywords"]) == 20
    assert rule["keywords"][0] == "Acme"
    other = add_rule(space_id="s2", name="", keywords=["beta"],
                     path=path)
    assert other["name"] == "beta"
    assert [r["id"] for r in list_rules(space_id="s1", path=path)] \
        == [rule["id"]]
    # Cross-Space delete is invisible.
    assert delete_rule(rule["id"], space_id="s2", path=path) is False
    assert delete_rule(rule["id"], space_id="s1", path=path) is True
    assert list_rules(space_id="s1", path=path) == []


def test_corrupt_ledger_fail_closed(tmp_path):
    path = tmp_path / "opinion.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(OpinionError, match="JSON 无法解析"):
        list_rules(space_id="s1", path=path)
    path.write_text(json.dumps([1, 2]), encoding="utf-8")
    with pytest.raises(OpinionError, match="根节点不是对象"):
        list_rules(space_id="s1", path=path)
    path.write_text(json.dumps({"rules": {}}), encoding="utf-8")
    with pytest.raises(OpinionError, match="rules 形状非法"):
        list_rules(space_id="s1", path=path)
    # Missing file is an empty ledger, not corruption.
    assert list_rules(space_id="s1",
                      path=tmp_path / "missing.json") == []


def test_sentiment_bands():
    assert sentiment("") == {
        "score": 0.0, "label": "neutral", "engine": "rule-lexicon-v1",
        "pos_hits": 0, "neg_hits": 0}
    out = sentiment("Great growth and success, 好评 增长")
    assert out["label"] == "positive"
    assert out["score"] == 1.0
    out = sentiment("crisis fraud lawsuit 危机 暴雷")
    assert out["label"] == "negative"
    assert out["score"] == -1.0
    # Repeated English words count once (token set).
    out = sentiment("good good good bad")
    assert out["pos_hits"] == 1 and out["neg_hits"] == 1
    assert out["score"] == 0.0 and out["label"] == "neutral"


def test_analyze_and_surge():
    entries = [
        {"title": "Acme growth record", "summary": "great",
         "link": "https://example.test/1", "fetched_at": "t1"},
        {"title": "Other news", "summary": "nothing",
         "link": "https://example.test/2", "fetched_at": "t2"},
        {"title": "ACME crisis", "summary": "fraud lawsuit",
         "link": "https://example.test/3", "fetched_at": "t3"},
    ]
    out = analyze_entries(entries, keywords=[" Acme ", "acme"])
    assert out["keywords"] == ["acme", "acme"]
    assert out["hit_count"] == 2
    assert out["hits"][0]["matched"] == ["acme", "acme"]
    assert out["sentiment_counts"] == {
        "positive": 1, "negative": 1, "neutral": 0}
    assert surge(10, 5) == {
        "surge": True, "current": 10, "previous": 5, "factor": 2.0}
    assert surge(4, 0)["surge"] is False  # below minimum
    assert surge(5, 0)["surge"] is True
