"""distill-check-b guard: residual shapes judged fail-closed
(distill_value sole authority; split-secret delegates to grant)."""
import math
import sqlite3

import pytest

from src.ai import distill
from src.ai.distill import (
    DistillEvaluator, ExampleStore, build_fewshot_block,
    fewshot_enabled_for, harvest_conversation_turns, ingest_example,
    normalize_level, retrieve_examples, sanitize_text,
)
from src.common import distill_value as dv

SPLIT = "s,k-" "abcdefgh12345678"
ENTITY = "&#115;k-" "abcdefgh12345678"
PCT = "%73k-" "abcdefgh12345678"


@pytest.fixture()
def store(tmp_path):
    return ExampleStore(str(tmp_path / "d.db"))


def test_giant_int_never_crashes(store):
    assert dv.epoch_or_none(10 ** 400) is None
    assert dv.cost_or_none(10 ** 400) is None
    assert dv.judged_scores([10 ** 400], 1) is None
    out = ingest_example(store, question="q hello", answer="a hello",
                         created_at=10 ** 400)
    assert out["stored"] is False
    ev = DistillEvaluator().evaluate(
        exam_items=[{"question": "q", "expected_keywords": ["x"]}],
        student_fn=lambda q: "x", teacher_fn=lambda q: "x",
        student_cost_per_item=10 ** 400, teacher_cost_per_item=1)
    assert ev["passed"] is False
    ingest_example(store, question="hello briefing", answer="hello answer",
                   category="briefing")
    out = build_fewshot_block(store, "hello briefing",
                              max_chars=10 ** 400)
    assert out["used"] in (True, False)  # judged, never OverflowError


def test_split_secret_never_stored_or_served(store):
    for shaped in (SPLIT, ENTITY, PCT, "s.k-" "abcdefgh12345678"):
        cleaned, hits = sanitize_text(f"key {shaped} end")
        assert "abcdefgh12345678" not in cleaned and hits >= 1, shaped
        assert dv.meta_text(shaped) is None, shaped
    assert sanitize_text("docs/guide: intro, rock & roll, 100% coverage") \
        == ("docs/guide: intro, rock & roll, 100% coverage", 0)
    assert dv.meta_text("alice\u202eevil") is None
    out = ingest_example(store, question=f"what {SPLIT}",
                         answer=f"answer {SPLIT}",
                         classification="internal")
    assert out["stored"] is True
    rows = store.list_examples()
    assert rows and "abcdefgh12345678" not in str(rows)
    out = ingest_example(store, question="q hello", answer="a hello",
                         teacher=SPLIT)
    assert out["stored"] is False
    conn = sqlite3.connect(store.db_path)
    conn.execute(
        "INSERT INTO distill_examples VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        ("splitsec", "briefing", f"q {SPLIT}", f"a {SPLIT}", "", "", "",
         "internal", 0, 0, "", 2000))
    conn.commit(); conn.close()
    assert store.get("splitsec") is None
    assert "splitsec" not in [r["example_id"]
                               for r in store.list_examples(limit=100)]


def test_shadow_category_and_level_canonical(store):
    assert normalize_level("ｓｅｎｓｉｔｉｖｅ") == "sensitive"
    assert normalize_level("sensitiv\u0435") == "sensitive"
    out = ingest_example(store, question="q hello", answer="a hello",
                         classification="ｓｅｎｓｉｔｉｖｅ")
    assert out["stored"] is False
    assert out["reason"] == "sensitive_never_stored"
    ingest_example(store, question="hello briefing", answer="hello answer",
                   category="briefing")
    assert len(store.list_examples(category="ｂｒｉｅｆｉｎｇ")) == 1
    assert store.count(category="ｂｒｉｅｆｉｎｇ") == 1
    conn = sqlite3.connect(store.db_path)
    conn.execute(
        "INSERT INTO distill_examples VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        ("shadowcat", "ｂｒｉｅｆｉｎｇ", "shadow q hello",
         "shadow a hello", "", "", "", "internal", 0, 0, "", 2000))
    conn.commit(); conn.close()
    row = store.get("shadowcat")
    assert row["category"] == "briefing"
    assert row["category_label"] == "简报"
    assert store.count(category="briefing") == 2


def test_garbage_prefix_never_hides_examples(store):
    conn = sqlite3.connect(store.db_path)
    for i in range(5):
        conn.execute(
            "INSERT INTO distill_examples VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"bad-{i}", "briefing", "q", "a", "", "", "",
             "sensitive", 0, 0, "", 1000 + i))
    conn.commit(); conn.close()
    ingest_example(store, question="good q hello", answer="good a hello",
                   category="briefing", created_at=3000)
    rows = store.list_examples(limit=3)
    assert [r["example_id"] for r in rows] == [
        r["example_id"] for r in store.list_examples(limit=100)]
    assert len(rows) == 1
    assert store.count() == 1
    assert store.count(category="briefing") == 1


def test_harvest_shadow_roles_and_garbage_prefix(store):
    turns = ["garbage"] * 10001 + [
        {"role": "Ｕｓｅｒ", "content": "real q hello"},
        {"role": " Assistant ", "content": "real a hello"},
        {"role": "user", "content": "second q hello"},
        {"role": "аssistant", "content": "second a hello"},
    ]
    out = harvest_conversation_turns(store, turns)
    assert out["pairs"] == 2 and out["stored"] == 2


def test_fewshot_shadow_setting_and_verdict_bounds(store, monkeypatch):
    assert fewshot_enabled_for(
        {"ｄｉｓｔｉｌｌ＿ｆｅｗｓｈｏｔ＿ｅｎａｂｌｅｄ": False}) is False
    assert fewshot_enabled_for(
        {"distillFewshotEnabled": False}) is False
    ingest_example(store, question="hello briefing please now",
                   answer="hello answer world today", category="briefing")
    real_judge = distill._judge

    def fake(method, params):
        if method == "retrieve_scores":
            return {"scores": [1.0] * len(params["items"])}
        if method == "retrieve_order":
            return {"order": list(range(len(params["entries"])))}
        if method == "build_fewshot":
            return {"used": True, "was_cut": False,
                    "category": "briefing", "reason": "ok",
                    "included": [{"index": 0, "slice": math.inf}]}
        return real_judge(method, params)

    monkeypatch.setattr(distill, "_judge", fake)
    out = build_fewshot_block(store, "hello briefing", max_chars=10)
    assert out["used"] is False
    # fullwidth query tokens fold to the one spelling
    got = retrieve_examples(store, "ｈｅｌｌｏ ｂｒｉｅｆｉｎｇ",
                            category="ｂｒｉｅｆｉｎｇ")
    assert len(got) == 1
