"""intel-check-c guards: residual exact/secret/unbounded shapes.

Probe-proven 2026-12-27 (temp dir only): secret-shaped text rode
capability/gap/change verdicts and scan payload faces, evil-eq
objects forged budget/action verdicts, https URLs carried secret
query params and invalid ports, package names traversed, report
verdict rows were unjudged (allowed_code=-1 wrapped, 99 crashed,
counts/rows mismatch silently dropped rows), report header /
quota / proposal text injected markdown lines, giant ints crashed
the table, and ScanBudget accepted evil-int subclasses.
"""
import pytest

S = "sk-" + "a" * 40


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


def test_intel_value_secret_and_evil_faces():
    from src.common.intel_value import (
        base_url, budget_verdict, clean_text, https_url,
        judged_action, judged_capability_rows, judged_change_decision,
        judged_gap_records, judged_indices, judged_summary_branch,
        package_name, timeout_or_none,
    )
    # secret-shaped display text never rides a judged verdict
    assert clean_text("key " + S, 500) is None
    assert judged_capability_rows({"rows": [{
        "row_id": "r1", "layer": "l", "title": S, "state": "missing",
        "state_label": "x", "evidence": "e", "file_paths": []}]}) is None
    assert judged_capability_rows({"rows": [{
        "row_id": "r1", "layer": "l", "title": "t", "state": "missing",
        "state_label": "x", "evidence": "e",
        "file_paths": ["../escape"]}]}) is None
    assert judged_gap_records({"records": [{
        "repo_url": "https://github.com/a/b", "capability": "c",
        "status": "missing", "file_paths": [], "assessed_at": "t",
        "note": S, "relevant": True}]},
        repo_url="https://github.com/a/b", assessed_at="t",
        count=1) is None
    assert judged_change_decision({"decision": {
        "changed": True, "first_capture": False,
        "previous_version": "1", "current_version": "2",
        "previous_commit": "a", "current_commit": "b",
        "reason": S}}, current_version="2",
        current_commit="b") is None
    # evil-eq never forges a verdict / action / branch
    assert budget_verdict({"action": EvilEq(), "source": EvilEq()}) is None
    assert judged_action({"action": EvilEq()}, ("scan",)) is None
    assert judged_summary_branch(
        {"action": "scan"}, tracked_count=EvilEq()) is None
    assert judged_indices({"indices": [0]}, EvilEq()) is None
    # URLs: no secret query, no spaces, no invalid port, judged hosts
    assert https_url("https://example.com/x?token=" + S) is None
    assert https_url("https://example.com:99999/a b") is None
    assert https_url("https://example.com/ok") == "https://example.com/ok"

    class EvilHosts:
        def __contains__(self, item):
            return True
    assert base_url("https://evil.example", EvilHosts()) is None
    assert base_url(
        "https://api.github.com", {"api.github.com"}) == \
        "https://api.github.com"
    # package names cannot traverse or double-slash; legit shapes stay
    assert package_name("@a/../../etc") is None
    assert package_name("a//b") is None
    assert package_name("a/@b") is None
    assert package_name("@scope/pkg") == "@scope/pkg"
    assert package_name("github.com/foo/bar") == "github.com/foo/bar"
    assert package_name("requests") == "requests"
    # giant timeout reads None, never OverflowError
    assert timeout_or_none(10 ** 400) is None
    assert timeout_or_none(5) == 5.0


def test_scan_value_secret_bounded_faces():
    from src.common.scan_value import (
        payload_topics, repo_urls_clean, single_line,
    )
    assert single_line(S) == ""
    assert "\u202e" not in single_line("a\u202eb")
    assert single_line("abc", EvilEq()) == ""
    assert len(single_line("x" * 100000, 10)) == 10
    assert payload_topics([S, "ai", "ai"]) == ["ai"]
    assert repo_urls_clean([S, 123, None]) == ["invalid"]
    assert repo_urls_clean(["https://github.com/a/b"]) == [
        "https://github.com/a/b"]
    assert repo_urls_clean(["a"], cap=EvilEq()) == []


def _plan(**over):
    plan = {
        "counts": [1, 0, 0], "relevant": [], "adoptable": [0],
        "rejected": [], "unfetched": [], "quota_has_notes": True,
        "has_candidates": True,
        "candidate_rows": [{"lang_dash": True, "stars_dash": True,
                            "commit_dash": True, "label": 0,
                            "error_suffix": False}],
        "has_licenses": True, "license_rows": [{"allowed_code": 0}],
        "has_advisories": False, "advisory_rows": [],
        "has_changes": False, "change_rows": [],
        "capability_custom": False, "gaps_has": False, "gap_rows": [],
        "relevant_empty_note": False, "has_provenance": False,
        "provenance_rows": [],
    }
    plan.update(over)
    return plan


def _render(monkeypatch, plan):
    import src.intel.report as report
    from src.intel.models import (
        Candidate, LicenseRecord, ProposalRecord, ScanBudget,
    )
    cand = Candidate(
        repo_url="https://github.com/a/b", name="a/b",
        first_seen_at="t", last_assessed_at="t", last_status="fetched")
    lic = LicenseRecord(
        repo_url=cand.repo_url, license_id="MIT", source_url="u",
        verdict="permissive", category="runtime", allowed=True,
        captured_at="t", reason="ok")
    prop = ProposalRecord(
        repo_url=cand.repo_url, strategy="x\n# forged", effort="e",
        risk="r", license_conclusion="c", adoptable=True,
        summary="s", created_at="t")
    monkeypatch.setattr(report, "_judge", lambda m, p: plan)
    return report.render_report(
        candidates=[cand], snapshots=[], licenses=[lic], advisories=[],
        gaps=[], proposals=[prop], provenance=[], budget=ScanBudget(),
        category="runtime\n# forgedcat", repo_urls=[cand.repo_url],
        quota_notes=["note\n# forgednote"],
        generated_at="2026\n# forgedtime " + S)


def test_report_injection_and_table(monkeypatch):
    from src.intel.report import _table
    out = _render(monkeypatch, _plan())
    assert not any(line.startswith("# forged")
                   for line in out.splitlines())
    assert S not in out
    assert _table(["h"], [(10 ** 5000,)])[2] == "| - |"
    assert S not in _table(["h"], [(S,)])[2]


def test_report_verdict_rows_judged(monkeypatch):
    for bad in (
        _plan(counts=[0, 0, 0]),
        _plan(candidate_rows=[]),
        _plan(license_rows=[{"allowed_code": -1}]),
        _plan(license_rows=[{"allowed_code": 99}]),
        _plan(has_candidates=False),
        _plan(rejected=[0]),
        _plan(quota_has_notes=False),
        _plan(candidate_rows=[{"lang_dash": True, "stars_dash": True,
                               "commit_dash": True, "label": "x",
                               "error_suffix": False}]),
    ):
        with pytest.raises(ValueError):
            _render(monkeypatch, bad)


def test_budget_exact_bounded():
    from src.intel.models import ScanBudget

    class EvilInt(int):
        def __lt__(self, other):
            return False
    with pytest.raises(ValueError):
        ScanBudget(max_repos=EvilInt(5))
    with pytest.raises(ValueError):
        ScanBudget(max_repos=10 ** 100)
    budget = ScanBudget()
    with pytest.raises(ValueError):
        budget.consume_tokens(EvilInt(1))
    budget.max_repos = 10 ** 5000
    with pytest.raises((ValueError, TypeError)):
        budget.as_dict()
