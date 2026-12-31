"""report-check-e guards: secret/exact/unbounded residuals."""
from src.common import report_value as R
from src.data_ops.report_render import _cell, _num_fact

S = "sk-" + "a" * 40


def test_text_secret_bidi_giant():
    assert R.report_text(S) == ""
    assert R.report_text("abc\u202edef") == ""
    assert R.report_text(None, S) == ""
    assert R.report_text(" " * 2000000 + "x") == ""
    assert R.report_text_list([S, "ok"]) == ["ok"]
    assert list(R.report_mapping({S: 1, "ok": 2})) == ["ok"]
    assert R.judged_report_title(S) == ""
    assert R.judged_report_title("x" * 2000000) == ""
    assert R.judged_report_columns([S]) is None
    row = R.clean_seo_report_row(
        {"space_id": "s1", "title": S,
         "issues": [{"code": S, "detail": "d"}]}, "s1")
    assert row["title"] == "" and row["issues"] == [
        {"code": "", "detail": "d"}]


def test_giant_int_no_crash():
    assert R.report_avg_latency(10 ** 400, 1, 0) == 0
    row = R.clean_seo_report_row(
        {"space_id": "s1", "score": 10 ** 400}, "s1")
    assert row["score"] == 0
    assert R.judged_summary_agg(
        {"count": 1, "sum": {"value": 10 ** 400},
         "avg": {"value": 1}, "min": {"value": 1},
         "max": {"value": 1}}, 1) is None
    base = {"total": 1, "outcomes": [{"code": 0, "count": 1}],
            "success_rate": 1, "avg_score": 10 ** 400,
            "replan_rate": 0, "escalation_rate": 0,
            "human_checkpoint_rate": 0,
            "feedback_types": [{"code": 0, "count": 1}],
            "top_failures": [],
            "by_goal": [{"code": 0, "total": 1, "success": 1,
                         "avg_score": 1}],
            "healthy": True}
    assert R.judged_eval_report(
        base, outcomes=2, feedback_types=2, feedbacks=2,
        goals=2, staged_total=1) is None


def test_verdict_and_summary_consistency():
    assert R.judged_report_verdict(
        {"action": "raise", "source": S}) is None
    assert R.judged_report_verdict(
        {"action": "proceed", "extra": S}) is None
    verdict = {"action": "proceed"}
    out = R.judged_report_verdict(verdict)
    out["action"] = "raise"
    assert verdict["action"] == "proceed"
    assert R.judged_summary_agg(
        {"count": 2, "sum": {"value": 100},
         "avg": {"value": 1}, "min": {"value": 50},
         "max": {"value": 10}}, 2) is None
    ok = R.judged_summary_agg(
        {"count": 2, "sum": {"value": 30},
         "avg": {"value": 15}, "min": {"value": 10},
         "max": {"value": 20}}, 2)
    assert ok == {"count": 2, "sum": 30.0, "avg": 15.0,
                  "min": 10.0, "max": 20.0}
    assert R.judged_report_indices(list(range(200000)), 200000) is None


def test_cell_exact_bounded():
    class EvilInt(int):
        def __str__(self):
            return S

    class EvilFloat(float):
        def __str__(self):
            return S

    class Obj:
        def isoformat(self):
            return S

    assert _cell(EvilInt(1)) == ""
    assert _cell(EvilFloat(1.5)) == ""
    assert _cell(10 ** 5000) == ""
    assert _cell(Obj()) == ""
    assert _cell(S) == ""
    assert _cell("a\u202eb") == ""
    try:
        _num_fact(10 ** 5000)
        raise AssertionError("giant int fact must overflow")
    except OverflowError:
        pass
    assert _cell("plain") == "plain"
    assert _cell(3) == "3"
