"""Difficulty judgement: TS sole authority (dual133 A)."""
from __future__ import annotations

import pytest

from src.ai.reasoned_reply import classify_difficulty
from src.dual_engine import difficulty as contract


def test_contract_methods_and_envelope():
    assert frozenset({"classify"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_daily_for_simple_question():
    out = classify_difficulty("今天天气怎么样")
    assert out["level"] == "daily"
    assert out["matched_explicit"] == []
    assert out["matched_keywords"] == []
    assert out["reasons"] == ["没命中难度规则，走日常模型"]
    assert out["length"] == 7


def test_hard_on_explicit_deep_request():
    out = classify_difficulty("请深入分析这份财报的现金流问题")
    assert out["level"] == "hard"
    assert out["matched_explicit"] == ["深入分析"]
    assert out["reasons"][0] == "明确要求深度思考：深入分析"


def test_hard_on_two_reasoning_keywords():
    out = classify_difficulty("比较这两种方案的优劣，并推导成本变化的原因")
    assert out["level"] == "hard"
    assert out["matched_keywords"] == ["比较", "推导"]
    assert "含多个推理关键词：比较,推导" in out["reasons"]


def test_long_with_one_keyword_boundary():
    hard = classify_difficulty("背" * 397 + "请比较")  # 400 字 + 1 推理词
    assert hard["length"] == 400
    assert hard["level"] == "hard"
    assert hard["reasons"] == ["问题较长（400 字）且含推理关键词：比较"]
    daily = classify_difficulty("背" * 396 + "请比较")  # 399 字
    assert daily["length"] == 399
    assert daily["level"] == "daily"


def test_empty_and_none_are_daily():
    assert classify_difficulty("")["level"] == "daily"
    out = classify_difficulty(None)
    assert out["level"] == "daily"
    assert out["length"] == 0


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        classify_difficulty("请深入分析这个问题")
