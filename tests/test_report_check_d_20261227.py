"""Report-check-d guards: exact shapes, intel write/table, eval refill."""
import pytest

SECRET = ["sk-SECRET123"]


class EvilStr(str):
    def strip(self, *a):
        return "sk-SECRET123"

    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_report_value_exact_types():
    from src.common.report_value import (
        clean_seo_report_row, judged_report_columns,
        judged_summary_agg, report_count, report_mapping,
        report_text, report_text_list)
    assert report_text(EvilStr("x")) == ""
    assert report_text(" ok ") == "ok"
    assert report_count(True) == 0 and report_count(3) == 3
    assert report_text_list([EvilStr("x"), "y"]) == ["y"]
    assert report_mapping({EvilStr("k"): 1, "a": 2}) == {"a": 2}
    assert clean_seo_report_row(
        {"space_id": EvilStr("zzz"), "id": "1"}, "s1") is None
    assert clean_seo_report_row(
        {"space_id": "s1", "id": EvilStr("x")}, "s1")["id"] == ""
    agg = {"count": 1, "sum": {"special": EvilStr("nan")},
           "avg": {"special": None, "value": 1},
           "min": {"special": None, "value": 1},
           "max": {"special": None, "value": 1}}
    assert judged_summary_agg(agg, 1) is None
    assert judged_report_columns(["a"] * 100000) is None
    assert judged_report_columns(["", "b"]) is None
    assert judged_report_columns(["a", "a"]) is None
    assert judged_report_columns(["a", "b"]) == ["a", "b"]


def test_intel_table_and_codes():
    from src.intel.report import (
        _gap_code, _pick, _status_code, _status_label, _table)
    lines = _table(["h|1"], [["a|b\n# inj", SECRET, 5]])
    assert "SECRET123" not in "\n".join(lines)
    assert "# inj" not in "\n".join(lines).splitlines()[2].split("|")[1]
    assert all("\n" not in line for line in lines)
    assert _status_code(EvilStr("zzz")) == 3
    assert _gap_code(EvilStr("zzz")) == 4
    assert _status_code("fetched") == 0
    assert _status_label(-1, "raw") == "raw"
    assert _status_label(999, "raw") == "raw"
    assert _pick(-1, "a", "b", "-") == "-"
    assert _pick(999, "a", "b", "-") == "-"
    assert _pick(0, "a", "b", "-") == "a"


def test_intel_write_symlink_and_path(tmp_path, monkeypatch):
    import src.intel.report as rep
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIG", encoding="utf-8")
    link = tmp_path / "link.md"
    link.symlink_to(victim)
    rep.write_report("new report", link)
    assert victim.read_text(encoding="utf-8") == "ORIG"
    assert link.read_text(encoding="utf-8") == "new report"
    monkeypatch.setattr(
        rep, "_judge", lambda m, p: {"take": p["length"]})
    path = rep.default_report_path("../../evil")
    assert path.parent.name == "reports"
    assert "/" not in path.name and ".." not in path.name
    monkeypatch.setattr(rep, "_judge", lambda m, p: {"take": -1})
    path = rep.default_report_path("2026-12-24T01:02:03+00:00")
    assert path.parent.name == "reports" and path.name.endswith(".md")


def _eval_result():
    from src.kernels.evaluation import (
        EvaluationOutcome, EvaluationResult, FeedbackType)
    return EvaluationResult(
        evaluation_id="e1", goal_id="g1", task_id=None,
        outcome=EvaluationOutcome.SUCCESS, overall_score=0.9,
        criteria_results=[], feedback="ok",
        feedback_type=FeedbackType.POSITIVE)


_BASE = {
    "total": 1, "outcomes": [{"code": 0, "count": 1}],
    "success_rate": 1.0, "avg_score": 0.9, "replan_rate": 0,
    "escalation_rate": 0, "human_checkpoint_rate": 0,
    "feedback_types": [{"code": 0, "count": 1}],
    "top_failures": [],
    "by_goal": [{"code": 0, "total": 1, "success": 1,
                 "avg_score": 0.9}],
    "healthy": True,
}


def test_eval_verdict_refill_judged(monkeypatch):
    import src.ai.eval_report as er
    import src.dual_engine.eval_report as der

    class Fake:
        def __init__(self, res):
            self.res = res

        def call(self, *a):
            return self.res

    bads = [
        {"healthy": "false"},
        {"outcomes": [{"code": -1, "count": 1}]},
        {"outcomes": [{"code": 999, "count": 1}]},
        {"outcomes": [{"code": 0, "count": SECRET}]},
        {"success_rate": float("nan")},
        {"success_rate": 9},
        {"total": -3},
        {"total": SECRET},
        {"top_failures": ["x"]},
        {"by_goal": [{"code": -1, "total": 1, "success": 1,
                      "avg_score": 1}]},
        {"api_key": "sk-SECRET123"},
    ]
    for mut in bads:
        res = dict(_BASE)
        res.update(mut)
        monkeypatch.setattr(
            der, "default_client", lambda r=res: Fake(r))
        with pytest.raises((RuntimeError, ValueError)) as exc:
            er.build_evaluation_report([_eval_result()])
        assert "SECRET123" not in str(exc.value)
    monkeypatch.setattr(
        der, "default_client", lambda: Fake("garbage"))
    with pytest.raises((RuntimeError, ValueError)):
        er.build_evaluation_report([_eval_result()])
    monkeypatch.setattr(
        der, "default_client", lambda: Fake(dict(_BASE)))
    out = er.build_evaluation_report([_eval_result()])
    assert out.total == 1 and out.healthy is True
    assert out.outcome_distribution == {"success": 1}
