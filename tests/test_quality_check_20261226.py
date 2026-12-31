"""quality-check guards: garbage shapes fail-closed, no repr ride."""
import pytest

from src.dual_engine import employee_quality as eq
from src.dual_engine import eval_report as er


def test_space_garbage_not_repr():
    for mod, err in ((eq, eq.EmployeeQualityContractError),
                     (er, er.EvalReportContractError)):
        assert mod.envelope_space_id("") == "global_legacy"
        assert mod.envelope_space_id(None) == "global_legacy"
        assert mod.envelope_space_id(" sp ") == "sp"
        for bad in ({"api_key": "SECRET"}, ["SECRET"], "a\nb", 123, True):
            with pytest.raises(err):
                mod.envelope_space_id(bad)


def test_build_request_garbage():
    with pytest.raises(eq.EmployeeQualityContractError):
        eq.build_request(["quality"], "global_legacy", {})
    with pytest.raises(eq.EmployeeQualityContractError) as e:
        eq.build_request({"k": "SECRET"}, "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(eq.EmployeeQualityContractError):
        eq.build_request("quality", "global_legacy", "ab")
    with pytest.raises(er.EvalReportContractError):
        er.build_request("report", "global_legacy", [("x", 1)])


def test_unwrap_garbage_no_repr():
    for bad in (["x"], "x", {"ok": False, "error": "boom"},
                {"ok": "true", "result": 1}):
        with pytest.raises(eq.EmployeeQualityContractError):
            eq.unwrap_response(bad)
    with pytest.raises(eq.EmployeeQualityContractError) as e:
        eq.unwrap_response({"ok": False, "error": {
            "name": {"k": "SECRET"}, "message": {"k": "SECRET2"}}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(eq.EmployeeQualityRefusalError) as e2:
        eq.unwrap_response({"ok": False, "error": {
            "name": "EmployeeQualityCoreError", "reason": "r",
            "message": "m", "params": [1]}})
    assert e2.value.params == {}
    assert eq.unwrap_response({"ok": True, "result": 3}) == 3


def test_takeover_container_name_no_match():
    fact = eq.takeover_fact(
        '{"previous_assignee": {"name": {"k": "SECRET"}}}',
        "{'k': 'SECRET'}")
    assert fact == {"kind": "match", "matched": False}
    assert eq.takeover_fact(
        '{"previous_assignee": {"name": "Mia"}}', "Mia")["matched"] is True
    assert eq.takeover_fact("[1,2]", "Mia")["kind"] in ("skip", "error")


def test_eval_adapter_garbage():
    from src.ai.eval_report import (
        EvaluationReport, build_evaluation_report, generate_report,
        render_report_markdown, to_metrics)
    with pytest.raises((TypeError, ValueError)):
        build_evaluation_report("abc")
    with pytest.raises((TypeError, ValueError)):
        build_evaluation_report([], top_n=10 ** 18)
    with pytest.raises((TypeError, ValueError)):
        build_evaluation_report([], top_n=-1)

    class FakeEv:
        def __bool__(self):
            return False

        def get_evaluation_history(self, limit=1000):
            return []

    # falsy injected evaluator must not silently widen to global;
    # empty history still needs core, so only check it is used via limit error
    with pytest.raises((TypeError, ValueError)):
        generate_report(FakeEv(), limit="abc")
    m = to_metrics(EvaluationReport(success_rate=float("nan"),
                                    avg_score=float("inf"), total=True))
    assert all(v == v and abs(v) != float("inf") for v in m.values())
    md = render_report_markdown(EvaluationReport(
        total=1, top_failures=[{"feedback": "x\n# hacked", "count": 1}]))
    assert "\n# hacked" not in md


def test_quality_ids_bare_string_not_widened():
    from src.common.quality_value import employee_ids
    assert employee_ids("", "abc") == ["abc"]
    assert employee_ids("s1", ["a", "a", {"k": "SECRET"}, "", " b "]) == [
        "s1", "a", "b"]
    assert employee_ids({"k": "SECRET"}, None) == []
