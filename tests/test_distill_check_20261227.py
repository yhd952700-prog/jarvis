"""distill-check guard: example store/ingest/harvest/fewshot/evaluator
shapes judged fail-closed (distill_value sole authority)."""
import math
import sqlite3

import pytest

from src.ai import distill
from src.ai.distill import (
    DistillEvaluator, ExampleStore, build_fewshot_block,
    fewshot_enabled_for, harvest_conversation_turns, ingest_example,
    normalize_level, retrieve_examples, sanitize_text,
)

SECRET = "sk-a" "bcdefgh12345678"


@pytest.fixture()
def store(tmp_path):
    return ExampleStore(str(tmp_path / "d.db"))


def test_level_and_ingest_shapes(store):
    assert normalize_level("SENSITIVE") == "sensitive"
    assert normalize_level(["sensitive"]) is None
    assert normalize_level({"level": "sensitive"}) is None
    for bad in (["sensitive"], {"level": "sensitive"}, "unknown-level", 1):
        out = ingest_example(store, question="q", answer="a",
                             classification=bad)
        assert out["stored"] is False, bad
    assert store.count() == 0
    out = ingest_example(store, question={"api_key": SECRET}, answer="a")
    assert out["stored"] is False
    out = ingest_example(store, question="q", answer="a",
                         teacher={"api_key": SECRET})
    assert out["stored"] is False
    out = ingest_example(store, question="q", answer="a",
                         source_id="x" * 5000)
    assert out["stored"] is False
    for bad_ts in (math.inf, math.nan, -1, "now", True):
        out = ingest_example(store, question="q", answer="a",
                             created_at=bad_ts)
        assert out["stored"] is False, bad_ts
    assert store.count() == 0
    ok = ingest_example(store, question="q", answer="a",
                        classification="internal", created_at=1.0)
    assert ok["stored"] is True


def test_sanitize_exact_and_secret_authority():
    assert sanitize_text({"api_key": SECRET}) == ("", 0)
    cleaned, hits = sanitize_text("key sk-\u200babcdefgh12345678 end")
    assert SECRET not in cleaned and "abcdefgh" not in cleaned and hits >= 1
    cleaned, _ = sanitize_text("hello world")
    assert cleaned == "hello world"


def test_harvest_shapes(store):
    assert harvest_conversation_turns(store, "user hi") == {
        "pairs": 0, "stored": 0, "rejected": []}
    out = harvest_conversation_turns(store, [
        {"role": "user", "content": {"api_key": SECRET}},
        {"role": "assistant", "content": "ok"},
        "garbage",
        {"role": "user", "content": "real q", "turn": {"x": SECRET}},
        {"role": "assistant", "content": "real a"},
    ])
    assert out["pairs"] == 2 and out["stored"] == 1
    rows = store.list_examples()
    assert len(rows) == 1 and SECRET not in str(rows)


def test_store_shapes_and_tampered_rows(store, tmp_path):
    with pytest.raises(ValueError):
        ExampleStore({"path": SECRET})
    with pytest.raises(ValueError):
        ExampleStore("")
    assert store.get({"api_key": SECRET}) is None
    assert store.delete(["x"]) is False
    assert store.list_examples(category={"x": SECRET}) == []
    assert store.count(category={"x": SECRET}) == 0
    ok = ingest_example(store, question="good q", answer="good a")
    assert ok["stored"] is True
    conn = sqlite3.connect(store.db_path)
    conn.execute(
        "INSERT INTO distill_examples VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        ("ex-bad", "other", f"q {SECRET}", "a", "", "", "",
         "sensitive", "false", -5, "", math.inf))
    conn.commit(); conn.close()
    rows = store.list_examples()
    assert [r["example_id"] for r in rows] == [ok["example"]["example_id"]]
    assert store.get("ex-bad") is None
    assert store.delete("ex-bad") is True  # owner can still true-delete


def test_fewshot_flags_and_verdict(store, monkeypatch):
    assert fewshot_enabled_for({"distill_fewshot_enabled": "false"}) is False
    assert fewshot_enabled_for({"distill_fewshot_enabled": False}) is False
    assert fewshot_enabled_for({}) is True
    assert fewshot_enabled_for("garbage") is True
    ingest_example(store, question="简报 q", answer="简报 a",
                   category="briefing")
    out = build_fewshot_block(store, "简报", enabled="false")
    assert out["used"] is False and out["context"] == ""
    out = build_fewshot_block(store, "简报", k="x")
    assert out["used"] is False
    out = build_fewshot_block(store, {"x": SECRET})
    assert out["used"] is False
    # tampered verdict: order index -1 must not wrap to last example
    real_judge = distill._judge

    def fake_judge(method, params):
        if method == "retrieve_order":
            return {"order": [-1, 999, 0, 0]}
        return real_judge(method, params)

    monkeypatch.setattr(distill, "_judge", fake_judge)
    got = retrieve_examples(store, "简报", category="briefing", k=3)
    assert len(got) == 1


def test_evaluator_shapes():
    ev = DistillEvaluator()
    out = ev.evaluate(
        exam_items=[{"question": "q", "expected_keywords": "abc"}],
        student_fn=lambda q: "a b c", teacher_fn=lambda q: "abc",
        student_cost_per_item=-1, teacher_cost_per_item=0)
    assert out["passed"] is False
    out = ev.evaluate(
        exam_items=[{"question": "q", "expected_keywords": ["x"]}],
        student_fn=lambda q: "x", teacher_fn=lambda q: "x",
        student_cost_per_item=math.nan, teacher_cost_per_item=math.inf)
    assert out["passed"] is False and out["student_cheaper"] is False
    out = ev.evaluate(
        exam_items=[{"question": "q", "expected_keywords": ["x"]}],
        student_fn=lambda q: "x", teacher_fn=lambda q: "x",
        student_cost_per_item=0.1, teacher_cost_per_item=1.0, limit="x")
    assert out["passed"] is False
    out = ev.evaluate(exam_items="garbage", student_fn=lambda q: "x",
                      teacher_fn=lambda q: "x")
    assert out["passed"] is False and out["status"] == "not_implemented"
    out = ev.evaluate(
        exam_items=[{"question": "q", "expected_keywords": ["x"]},
                    "garbage",
                    {"question": {"x": SECRET},
                     "expected_keywords": [{"x": SECRET}]}],
        student_fn=lambda q: {"x": SECRET}, teacher_fn=lambda q: "x",
        student_cost_per_item=0.1, teacher_cost_per_item=1.0)
    assert out["passed"] is False and SECRET not in str(out)
    ok = ev.evaluate(
        exam_items=[{"question": "q", "expected_keywords": ["x"]}],
        student_fn=lambda q: "x", teacher_fn=lambda q: "x",
        student_cost_per_item=0.1, teacher_cost_per_item=1.0)
    assert ok["passed"] is True
