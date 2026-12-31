"""report-check-f guards: shadow/invisible/consistency residuals."""
import math

from src.common import report_value as R

TOK = "A" * 24


def test_text_shadow_identity_and_invisible():
    assert R.report_text("Ａｌｉｃｅ") == "Alice"
    assert R.report_text("a\u00a0b") == "a b"
    assert R.report_text("a  b") == "a b"
    assert R.report_text("\u0430dmin") == ""
    assert R.report_text("Москва") == "Москва"
    assert R.report_text("café") == "café"
    for bad in ("a\u2800", "a\u3164", "a\ufffc", "\u2800",
                "!!!", "\ufdd0a", "a\ufffe", "\u0301",
                f"sk-|{TOK}", f"s.k.-{TOK}", f"sk_-{TOK}"):
        assert R.report_text(bad) == "", repr(bad)
    assert R.report_text_list(
        ["Ａ", "A", "a\u00a0b", "a b"]) == ["A", "a b"]
    assert R.report_text_list([None] * 100 + ["real"]) == ["real"]
    mapping = R.report_mapping(
        {"Ａ": 1, "A": 2, "a\u00a0b": 3, "a b": 4, "!!!": 5})
    assert mapping == {"A": 1, "a b": 3}
    big = {f"!!!{i}\u2800": i for i in range(10000)}
    big["real"] = 1
    assert R.report_mapping(big).get("real") == 1


def test_title_columns_fmt_shadow():
    assert R.judged_report_title("Ａ title") == "A title"
    assert R.judged_report_title("a\u00a0b") == "a b"
    for bad in ("!!!", "a\u2800", "\ufdd0a", f"sk-|{TOK}"):
        assert R.judged_report_title(bad) == "", repr(bad)
    assert R.judged_report_columns(["Ａ", "B"]) == ["A", "B"]
    assert R.judged_report_columns(["Ａ", "A"]) is None
    assert R.judged_report_columns(["a\u00a0b", "a b"]) is None
    for bad in (["!!!"], ["a\u2800"], [f"sk-|{TOK}"]):
        assert R.judged_report_columns(bad) is None
    assert R.judged_report_fmt("ｍａｒｋｄｏｗｎ") == "markdown"
    assert R.judged_report_fmt("markdown\u200b") == "markdown"


def test_verdict_seo_shadow_fields_evil_keys():
    assert R.judged_report_verdict(
        {"ａｃｔｉｏｎ": "proceed"}) == {"action": "proceed"}
    assert R.judged_report_verdict(
        {"action": "ｐｒｏｃｅｅｄ"}) == {"action": "proceed"}
    assert R.judged_report_verdict(
        {"action": "proceed", "ａｃｔｉｏｎ": "raise"}) is None

    class Evil(str):
        def __eq__(self, other):
            raise AssertionError("evil key hook ran")

        def __hash__(self):
            return hash("action")

    assert R.judged_report_verdict({Evil("action"): "proceed"}) is None
    row = R.clean_seo_report_row(
        {"ｓｐａｃｅ＿ｉｄ": "ｓ１", "ｉｄ": "x1",
         "title": "Ａ title"}, "s1")
    assert row["space_id"] == "s1" and row["id"] == "x1"
    assert row["title"] == "A title"
    assert R.clean_seo_report_row(
        {"space_id": "s1", "ｓｐａｃｅ＿ｉｄ": "s2"}, "s1") is None


def test_summary_eval_cell_consistency():
    agg = R.judged_summary_agg(
        {"ｃｏｕｎｔ": 1, "ｓｕｍ": {"value": -0.0},
         "avg": {"value": -0.0}, "min": {"value": -0.0},
         "max": {"value": -0.0}}, 1)
    assert agg is not None
    assert all(math.copysign(1, agg[k]) > 0
               for k in ("sum", "avg", "min", "max"))
    assert math.copysign(1, R.report_avg_latency(-0.0, 1, 0)) > 0
    ev = {"ｔｏｔａｌ": 0, "outcomes": [], "success_rate": -0.0,
          "avg_score": -0.0, "replan_rate": 0,
          "escalation_rate": 0, "human_checkpoint_rate": 0,
          "feedback_types": [], "top_failures": [], "by_goal": [],
          "healthy": True}
    out = R.judged_eval_report(
        ev, outcomes=0, feedback_types=0, feedbacks=0, goals=0,
        staged_total=0)
    assert out is not None and out["total"] == 0
    assert math.copysign(1, out["success_rate"]) > 0
    for bad in ("a\u2800", "\ufdd0a", f"sk-|{TOK}"):
        assert R.judged_report_cell(bad) == "", repr(bad)
    assert R.judged_report_cell("!!!") == "!!!"
    assert R.judged_report_cell(-0.0) == "0.0"
