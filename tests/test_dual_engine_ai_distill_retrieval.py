"""Dual-engine 291st batch A: distill category /
retrieval / few-shot judgement sole authority is
the TS core (ai.distill_retrieval)."""
import pytest

from src.ai.distill import (
    build_fewshot_block,
    classify_text,
    fewshot_enabled_for,
    normalize_category,
    retrieve_examples,
    score_example,
)


class _Store:
    def __init__(self, rows):
        self.rows = rows

    def list_examples(self, limit=100):
        return list(self.rows[:limit])


def _row(eid, category, question, answer, created):
    return {
        "example_id": eid, "category": category,
        "question": question, "answer": answer,
        "created_at": created,
    }


def test_classify_priority_email_over_briefing():
    assert classify_text("写邮件做简报摘要") == "email_draft"
    assert classify_text("今日简报") == "briefing"
    assert classify_text("请总结") == "summary"
    assert classify_text("hello") == "other"
    assert classify_text("") == "other"


def test_normalize_category_code_label_fallback():
    assert normalize_category(" summary ") == "summary"
    assert normalize_category("邮件草稿") == "email_draft"
    assert normalize_category(
        "nope", fallback_text="日报") == "briefing"
    assert normalize_category(
        None, fallback_text="") == "other"


def test_score_and_retrieve_ranking():
    rows = [
        _row("b", "other", "alpha beta", "gamma", 2.0),
        _row("a", "summary", "alpha", "delta", 1.0),
        _row("c", "other", "zzz", "yyy", 0.5),
    ]
    assert score_example(
        {"alpha", "beta"}, rows[0], "other") == 12.0
    got = retrieve_examples(
        _Store(rows), "alpha beta", category="other", k=1)
    assert [r["example_id"] for r in got] == ["b"]
    got = retrieve_examples(
        _Store(rows), "alpha", category="summary", k=10)
    assert [r["example_id"] for r in got] == ["a", "b"]


def test_build_fewshot_disabled_and_no_examples():
    store = _Store([])
    block = build_fewshot_block(
        store, "简报", enabled=False)
    assert block["used"] is False
    assert block["reason"] == "disabled"
    assert block["category"] == "briefing"
    block = build_fewshot_block(store, "简报")
    assert block["reason"] == "no_examples"


def test_build_fewshot_truncation_and_over_limit():
    rows = [
        _row("a", "briefing", "简报 alpha", "答" * 300, 1.0),
        _row("b", "briefing", "简报 beta", "答" * 300, 2.0),
    ]
    block = build_fewshot_block(
        _Store(rows), "简报", max_chars=500)
    assert block["used"] is True
    assert block["truncated"] is True
    assert block["example_ids"] == ["a"]
    block = build_fewshot_block(
        _Store(rows), "简报", max_chars=60)
    assert block["used"] is False
    assert block["reason"] == "over_limit"
    assert block["truncated"] is True


def test_fewshot_enabled_for_default():
    assert fewshot_enabled_for(None) is True
    assert fewshot_enabled_for({}) is True
    assert fewshot_enabled_for(
        {"distill_fewshot_enabled": False}) is False
    assert fewshot_enabled_for({"other": 1}) is True


def test_core_outage_fails_closed(monkeypatch):
    import src.dual_engine.ai_distill_retrieval_judgement as contract  # noqa: E501

    def down():
        raise contract.AiDistillRetrievalContractError(
            "core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(
            contract.AiDistillRetrievalContractError):
        classify_text("简报")
