"""pci-check-b guards: consistency residuals fail-closed.

Probe-proven 2026-12-27 (temp dir only): deleting/tampering controls
shrank the report denominator to 100%, termination/banana reviews
counted as quarterly-current, a clean rescan never cleared open
vulns, a 5-year-old pen test counted as the annual one with
dateless retest, SAQ compensating control needed no worksheet
reference, CDE rows could be in-CDE yet out-of-scope and date
fields rode secret containers back to callers.
"""
import time

import pytest

from src.compliance.pci_dss import (
    CdeComponentType, CdeManager, PciAccessControlManager,
    PciDssComplianceManager, PciVulnerabilityManager, SaqManager,
    SaqType,
)

SECRET = "sk-" + "a" * 40
DAY = 86400


def test_report_denominator_never_shrinks():
    mgr = PciDssComplianceManager()
    mgr.controls.mark_implemented("req_01")
    for key in list(mgr.controls._controls):
        if key != "req_01":
            del mgr.controls._controls[key]
    report = mgr.generate_report()
    assert report.total_requirements == 12
    assert report.fully_implemented == 1
    assert report.not_implemented == 11
    assert report.overall_compliance_percentage == pytest.approx(100 / 12)
    assert sum(g["total"] for g in report.by_goal.values()) == 12
    assert report.by_goal["goal_2"] == {"total": 2, "implemented": 0}
    mgr2 = PciDssComplianceManager()
    mgr2.controls.mark_implemented("req_01")
    mgr2.controls._controls["req_02"].title = SECRET
    report2 = mgr2.generate_report()
    assert report2.total_requirements == 12
    assert report2.overall_compliance_percentage == pytest.approx(100 / 12)


def test_quarterly_review_only_periodic_types():
    for kind in ("termination", "on_change"):
        mgr = PciAccessControlManager()
        mgr.record_access_review(kind, total_users=5)
        assert mgr.is_quarterly_review_current() is False
    mgr = PciAccessControlManager()
    with pytest.raises(ValueError):
        mgr.record_access_review("banana", total_users=5)
    mgr.record_access_review("termination", total_users=5)
    mgr.record_access_review("periodic", total_users=5)
    assert mgr.is_quarterly_review_current() is True
    stale = PciAccessControlManager()
    review = stale.record_access_review("quarterly", total_users=5)
    review.conducted_at = time.time() - 91 * DAY
    assert stale.is_quarterly_review_current() is False
    tampered = PciAccessControlManager()
    review = tampered.record_access_review("periodic", total_users=5)
    review.review_type = "banana"
    assert tampered.is_quarterly_review_current() is False


def test_open_vulns_latest_completed_scan_per_component():
    vuln = PciVulnerabilityManager()
    vuln.record_scan("comp1", critical=5, high=2)
    vuln.record_scan("comp1", critical=0, high=0)  # clean rescan
    assert vuln.get_open_high_critical() == 0
    vuln.record_scan("comp2", critical=3)
    failed = vuln.record_scan("comp2", critical=0)
    failed.status = "failed"  # failed rescan never clears
    assert vuln.get_open_high_critical() == 3
    lone = PciVulnerabilityManager()
    scan = lone.record_scan("compX", critical=7)
    scan.status = "failed"  # no completed scan: fail-closed counts
    assert lone.get_open_high_critical() == 7
    mgr = PciDssComplianceManager()
    mgr.vulnerability.record_scan("comp1", critical=5, high=2)
    mgr.vulnerability.record_scan("comp1", critical=1, high=1)
    report = mgr.generate_report()
    assert report.open_vulnerabilities_critical == 1
    assert report.open_vulnerabilities_high == 1


def test_annual_pen_test_window_and_retest_consistency():
    vuln = PciVulnerabilityManager()
    old = vuln.record_penetration_test("network", critical=4)
    old.conducted_at = time.time() - 5 * 365 * DAY
    assert vuln.get_last_annual_pen_test() is None
    recent = vuln.record_penetration_test("network", critical=1)
    recent.retest_complete = True
    recent.retest_date = None
    last = vuln.get_last_annual_pen_test()
    assert last is recent and last.retest_complete is False
    recent.retest_complete = True
    recent.retest_date = recent.conducted_at - DAY
    assert vuln.get_last_annual_pen_test().retest_complete is False
    recent.retest_complete = True
    recent.retest_date = recent.conducted_at + DAY
    assert vuln.get_last_annual_pen_test().retest_complete is True


def test_saq_compensating_control_needs_reference():
    saq = SaqManager()
    saq.add_question("q1", "text?", "req_01", [SaqType.SAQ_D])
    assert saq.answer_question(
        "q1", False, compensation_control=True) is False
    assert saq.get_completion_percentage() == 0.0
    assert saq.answer_question(
        "q1", False, compensation_control=True,
        evidence="ccw-2026-01") is True
    row = saq.get_questions_for_saq()[0]
    assert row.compensation_control is True
    row.notes = ""
    row.evidence_reference = ""
    listed = saq.get_questions_for_saq()
    assert listed[0].compensation_control is False


def test_cde_scope_and_date_fields_judged():
    cde = CdeManager()
    comp = cde.add_component(
        "srv", CdeComponentType.SERVER, "10.0.0.1",
        in_cde=True, in_scope=False)
    summary = cde.get_cde_summary()
    assert summary["in_cde"] == 1 and summary["in_scope"] == 1
    comp.in_scope = False
    comp.last_scanned_at = {"api_key": SECRET}
    comp.last_patched_at = time.time() + 999 * DAY
    listed = cde.list_components()
    assert SECRET not in repr(listed)
    assert listed[0].in_scope is True
    assert listed[0].last_scanned_at is None
    assert listed[0].last_patched_at is None
    vuln = PciVulnerabilityManager()
    scan = vuln.record_scan("c1", critical=1)
    scan.scanned_at = {"api_key": SECRET}
    assert SECRET not in repr(vuln._scan_rows())
    pen = vuln.record_penetration_test("network")
    pen.conducted_at = {"api_key": SECRET}
    assert SECRET not in repr(vuln._pen_rows())
    access = PciAccessControlManager()
    review = access.record_access_review("periodic", total_users=1)
    review.conducted_at = {"api_key": SECRET}
    assert access.get_last_review() is None
    assert SECRET not in repr(review)
    mgr = PciDssComplianceManager()
    mgr.controls.mark_implemented("req_01")
    mgr.controls._controls["req_01"].last_assessed_at = (
        time.time() + 999 * DAY)
    assert mgr.controls.get_control("req_01").last_assessed_at is None
