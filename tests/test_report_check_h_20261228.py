"""report-check-h guards: identity edge shapes, markdown
injection, verdict exact shapes, summary/eval consistency,
KPI identity/status judgement."""
import math

from src.common import report_value as R

TOK = "A" * 24


def test_identity_edge_traversal_entity_shapes_refused():
    bad = [".alice", "-alice", "(alice)", "_alice", "a..b",
           "alice//bob", "/alice", "alice/", "c:/alice",
           r"\\server\share", "&#97;lice", r"\u0061lice",
           "conin$", "clock$", "(null)", "[agent:alice]",
           "alice:ads.txt", "..;alice", "alice\\bob"]
    assert R.report_text_list(["alice", *bad]) == ["alice"]
    assert list(R.report_mapping(
        {"alice": 1, **{b: 2 for b in bad}})) == ["alice"]
    row = R.clean_kpi_report_row({
        "employee_name": "(alice)",
        "agent_types": ["researcher", ".bot", "llama3:8b"]})
    assert row["employee_name"] == ""
    assert row["agent_types"] == ["researcher", "llama3:8b"]
    seo = R.clean_seo_report_row(
        {"id": ".x", "space_id": "s1", "engine": "conin$",
         "title": "T"}, "s1")
    assert seo["id"] == "" and seo["engine"] == ""
    # Ordinary dotted / colon / accented identities keep.
    # ci39 dotted-principal strictness: jarvis.* is now a
    # reserved system namespace, refused as a report
    # identity; ordinary dotted names keep (report-check-i
    #配套, assertion not lowered).
    assert R.judged_report_identity("jarvis.memory") == ""
    assert R.report_text_list(
        ["memory.search", "llama3:8b", "café", "alice@example.com"]
    ) == ["memory.search", "llama3:8b", "café",
          "alice@example.com"]


def test_markdown_link_image_injection_escaped():
    from src.data_ops.report_render import _markdown
    content = _markdown(
        "[click](javascript:alert(1))",
        [{"name": "![t](https://evil.example/x.png)",
          "note": "[x](https://evil.example)"}],
        ["name", "note"])
    assert "[click](javascript:" not in content
    assert "![t](https://" not in content
    assert "[x](https://" not in content
    assert "\\[click\\]" in content
    # Plain markdown table shape keeps.
    plain = _markdown("Report", [{"name": "alice"}], ["name"])
    assert plain.startswith("# Report\n")
    assert "| alice |" in plain


def test_verdict_exact_action_shapes_and_summary_values():
    # TS raise_overflow carries op; it must not read malformed.
    assert R.judged_report_verdict(
        {"action": "raise_overflow", "op": "int_to_float"}
    ) == {"action": "raise_overflow", "op": "int_to_float"}
    assert R.judged_report_verdict(
        {"action": "raise_overflow", "op": "other"}) is None
    # Fields beside the wrong action are a second verdict.
    assert R.judged_report_verdict(
        {"action": "proceed", "prefixes": [True]}) is None
    assert R.judged_report_verdict(
        {"action": "proceed",
         "summary": {"count": 1}}) is None
    assert R.judged_report_verdict(
        {"action": "csv_prefixes"}) is None
    assert R.judged_report_verdict({"action": "summary"}) is None
    # Summary values are judged facts, never secret/container.
    assert R.judged_report_verdict(
        {"action": "summary", "summary": {
            "count": f"sk-{TOK}", "sum": {"value": 1},
            "avg": {"value": 1}, "min": {"value": 1},
            "max": {"value": 1}}}) is None
    assert R.judged_report_verdict(
        {"action": "summary", "summary": {
            "count": 1, "sum": {"x": 1}, "avg": {"value": 1},
            "min": {"value": 1}, "max": {"value": 1}}}) is None
    # fmt phase: non-member verdict carries fmt_class other.
    assert R.judged_report_verdict(
        {"action": "proceed", "fmt_class": "other"}) == {
            "action": "proceed", "fmt_class": "other"}
    ok = R.judged_report_verdict(
        {"action": "summary", "summary": {
            "count": 1,
            "sum": {"kind": "float", "value": 1, "special": None},
            "avg": {"kind": "float", "value": 1, "special": None},
            "min": {"kind": "float", "value": 1, "special": None},
            "max": {"kind": "float", "value": 1, "special": None}}})
    assert ok is not None and ok["summary"]["count"] == 1


def test_summary_fact_and_agg_consistency():
    def fact(v):
        return {"value": v}

    def spec(s):
        return {"special": s}

    base = {"count": 2, "sum": fact(10), "avg": fact(5),
            "min": fact(0), "max": fact(10)}
    assert R.judged_summary_agg(base, 2) is not None
    # Finite sum/avg cannot sit beside an infinite min/max.
    assert R.judged_summary_agg(
        dict(base, min=spec("-inf")), 2) is None
    assert R.judged_summary_agg(
        dict(base, max=spec("inf")), 2) is None
    # One row: sum/avg/min/max are the same number.
    assert R.judged_summary_agg(
        {"count": 1, "sum": fact(5), "avg": fact(5),
         "min": fact(0), "max": fact(10)}, 1) is None
    # Special beside a garbage value / wrong kind is tampered.
    assert R.judged_summary_agg(
        {"count": 1,
         "sum": {"kind": "int", "special": "nan",
                 "value": "secret"},
         "avg": spec("nan"), "min": spec("nan"),
         "max": spec("nan")}, 1) is None
    assert R.judged_summary_agg(
        {"count": 1, "sum": {"kind": "int", "value": 1.5},
         "avg": fact(1.5), "min": fact(1.5),
         "max": fact(1.5)}, 1) is None
    # Real infinite aggregate keeps.
    agg = R.judged_summary_agg(
        {"count": 2, "sum": spec("inf"), "avg": spec("inf"),
         "min": fact(5), "max": spec("inf")}, 2)
    assert agg is not None and math.isinf(agg["sum"])


def _eval(**over):
    base = {"total": 10,
            "outcomes": [{"code": 0, "count": 9},
                         {"code": 1, "count": 1}],
            "success_rate": 0.9, "avg_score": 50,
            "replan_rate": 0.1, "escalation_rate": 0.1,
            "human_checkpoint_rate": 0,
            "feedback_types": [{"code": 0, "count": 10}],
            "top_failures": [{"code": 0, "count": 1}],
            "by_goal": [{"code": 0, "total": 10, "success": 9,
                         "avg_score": 50}],
            "healthy": True}
    base.update(over)
    return R.judged_eval_report(
        base, outcomes=2, feedback_types=1, feedbacks=1,
        goals=1, staged_total=10)


def test_eval_verdict_consistency():
    assert _eval() is not None
    # Healthy fabrication / hidden unhealthy.
    assert _eval(healthy=False) is None
    assert _eval(success_rate=0.1, healthy=True) is None
    assert _eval(escalation_rate=0.9, healthy=True) is None
    # Rates derive from the counts beside them.
    assert _eval(replan_rate=0.33) is None
    assert _eval(avg_score=99) is None
    # Top failures cannot exceed the failures there were,
    # and zero-count rows are fake rows.
    assert _eval(top_failures=[{"code": 0, "count": 9}]) is None
    assert _eval(outcomes=[{"code": 0, "count": 10},
                           {"code": 1, "count": 0}]) is None
    # Empty window is the exact zero contract, healthy.
    empty = {"total": 0, "outcomes": [], "success_rate": 0,
             "avg_score": 0, "replan_rate": 0,
             "escalation_rate": 0, "human_checkpoint_rate": 0,
             "feedback_types": [], "top_failures": [],
             "by_goal": [], "healthy": False}
    assert R.judged_eval_report(
        empty, outcomes=0, feedback_types=0, feedbacks=0,
        goals=0, staged_total=0) is None
    empty["healthy"] = True
    assert R.judged_eval_report(
        empty, outcomes=0, feedback_types=0, feedbacks=0,
        goals=0, staged_total=0) is not None


def test_kpi_identity_and_status_vocab():
    # Producer identity fields judge as identity (the
    # stored-row cleaner already did); legit display
    # names with a trailing symbol keep.
    assert R.judged_report_identity("(alice)") == ""
    assert R.judged_report_identity(
        "alice", strict_colon=True) == "alice"
    assert R.judged_report_identity("café ★") == "café ★"
    assert R.judged_report_vocab(
        "ｒｕｎｎｉｎｇ", ("idle", "running")) == "running"
    assert R.judged_report_vocab(
        "bogus", ("idle", "running")) == ""
    row = R.clean_kpi_report_row({
        "employee_name": "café ★",
        "total_tasks_submitted": 1, "completed_tasks": 1,
        "pending_tasks": 3, "running_tasks": 2})
    assert row["employee_name"] == "café ★"
    assert row["pending_tasks"] == 3
    assert row["running_tasks"] == 2
