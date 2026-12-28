"""Usage residual shadow/invisible/consistency guards (usage-check-e).

Fullwidth/NBSP spellings were second model/actor/Space
identities beside the canonical one, homoglyph/filler/
noncharacter/pure-punctuation/reserved and separator-split
secret labels rode the ledger, evil subclass hooks forged
labels and numeric facts, shadow field keys hid or duplicated
summary/gate/eval/report fields, and -0.0 / min>max rode
non-canonical.  Judgement stays in ``usage_value`` (analytics
label delegates to it).
"""
from src.common.usage_value import (
    price_table_or_none,
    stored_usage_text,
    usage_aggregates_or_none,
    usage_days_or_none,
    usage_id_set_or_none,
    usage_label_or_none,
    usage_llm_eval_view_or_none,
    usage_page_or_none,
    usage_space_or_none,
    usage_spend_gate_view_or_none,
    usage_summary_view_or_none,
)

SECRET = "sk-" + "a" * 24


def test_label_one_identity_and_garbage_refused():
    assert usage_label_or_none("ｇｐｔ-５", 200) == "gpt-5"
    assert usage_label_or_none("a\u00a0  b", 200) == "a b"
    assert usage_label_or_none("cafe\u0301", 200) == "café"
    assert usage_label_or_none("★", 200) == "★"
    assert usage_label_or_none("__planning__", 512) == "__planning__"
    assert usage_label_or_none(
        "openai:reasoning_effort=high", 200) == \
        "openai:reasoning_effort=high"
    assert usage_label_or_none(" " * 5000 + "alice", 200) == "alice"
    for bad in ("\u0430dmin", "alice\u2800", "alice\ufdd0",
                "!!!", "role:admin", "ｒｏｌｅ：admin",
                "global_legacy", "__unassigned__",
                "sk-|" + "a" * 24, "s.k.-" + "a" * 24, SECRET):
        assert usage_label_or_none(bad, 200) is None, bad

    class EvilStr(str):
        def strip(self, *args):  # noqa: ARG002
            return "admin"

    assert usage_label_or_none(EvilStr("x"), 200) is None
    assert usage_space_or_none("ｇｌｏｂａｌ") == ""
    assert usage_space_or_none("global") == ""


def test_id_set_and_stored_text_canonical():
    assert usage_id_set_or_none(
        ["alice", "ａｌｉｃｅ", "!!!", "role:x", SECRET, 7]) == ["alice"]
    assert usage_id_set_or_none("ａｌｉｃｅ") == ["alice"]
    assert usage_id_set_or_none("!!!") == []
    assert usage_id_set_or_none(None) is None
    assert stored_usage_text("ａｌｉｃｅ") == "alice"
    assert stored_usage_text("alice\u2800") == ""
    assert stored_usage_text("sk-|" + "a" * 24) == ""
    assert stored_usage_text("!!!") == ""


def test_price_and_aggregates_shadow_duplicates():
    assert price_table_or_none(
        {"gpt-5": 1.0, "ｇｐｔ-５": 2.0}) is None
    table = price_table_or_none({"m": {"ｉｎｐｕｔ": -0.0}})
    assert table == {"m": {"input": 0.0}}
    assert str(table["m"]["input"]) == "0.0"
    assert price_table_or_none(
        {"m": {"input": 1, "api_key": SECRET}}) is None
    assert usage_aggregates_or_none(
        {"m": {"cost": 1}, "ｍ": {"cost": 2}}) is None
    rows = usage_aggregates_or_none({"m": {"ｃｏｓｔ": -0.0}})
    assert rows[0][1]["cost"] == 0.0
    assert str(rows[0][1]["cost"]) == "0.0"


def _row(model="m", status="priced"):
    return {"model": model, "tokens_in": 1, "tokens_out": 1,
            "tokens_cache_read": 0, "tokens_cache_write": 0,
            "total_tokens": 2, "cost": 1.0,
            "pricing_status": status, "message": ""}


def test_summary_shadow_fields_and_duplicates():
    summary = {"calls": 2, "tokens_in": 2, "tokens_out": 2,
               "cost": 2.0, "cost_complete": True,
               "unknown_models": [],
               "by_model": [_row(), _row("ｍ")]}
    assert usage_summary_view_or_none(summary) is None
    shadow = {"calls": 1, "tokens_in": 1, "tokens_out": 1,
              "cost": 1.0, "ｃｏｓｔ＿ｃｏｍｐｌｅｔｅ": True,
              "unknown_models": [], "by_model": [_row()]}
    view = usage_summary_view_or_none(shadow)
    assert view is not None and view["cost_complete"] is True
    conflict = dict(shadow, cost_complete=False)
    assert usage_summary_view_or_none(conflict) is None
    word = dict(shadow, by_model=[_row(status="ｐｒｉｃｅｄ")])
    assert usage_summary_view_or_none(word) is not None
    assert usage_page_or_none(
        {"ｅｖｅｎｔｓ": [{}], "ｈａｓ＿ｍｏｒｅ": False}) == ([{}], False)


def test_gate_and_eval_consistency():
    gate = {"employees": [{"employee": "ａｌｉｃｅ",
                           "state": "ｏｋ", "warnings": [],
                           "violations": []}],
            "tasks": [],
            "suggested_limits": {"a": 1, "ａ": 2}}
    assert usage_spend_gate_view_or_none(gate) is None
    gate["suggested_limits"] = {"daily": 1}
    view = usage_spend_gate_view_or_none(gate)
    assert view["employees"][0]["employee"] == "alice"
    assert view["employees"][0]["state"] == "ok"
    bad = {"engine": "opik-local", "total": 2,
           "by_metric": [
               {"metric": "m", "count": 1, "avg": -0.0,
                "min": 5, "max": 1},
               {"metric": "ｍ", "count": 1, "avg": 1,
                "min": 0, "max": 2}],
           "space_id": None}
    assert usage_llm_eval_view_or_none(bad) is None
    good = {"engine": "ｏｐｉｋ-ｌｏｃａｌ", "total": 1,
            "by_metric": [{"metric": "m", "count": 1,
                           "avg": -0.0, "min": -0.0, "max": 1}],
            "space_id": None}
    view = usage_llm_eval_view_or_none(good)
    assert view["by_metric"][0]["avg"] == 0.0
    assert str(view["by_metric"][0]["avg"]) == "0.0"


def test_numeric_facts_exact_types():
    class EvilInt(int):
        def __str__(self):
            return "5"

    assert usage_days_or_none(EvilInt(5)) is None
    assert usage_days_or_none(5) == 5
