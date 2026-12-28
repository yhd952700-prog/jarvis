"""pci-check guards: PCI residual surfaces beyond compliance-check-b.

Probe-proven 2026-12-27: fake/unknown controls inflated the report,
tampered row fields rode as containers/secrets, failed scans counted
as quarterly, access-review counts were inconsistent, SAQ accepted
empty types/bogus requirements, huge epochs crashed judgement.
"""
import time

import pytest

from src.common.compliance_value import compliance_exact_epoch
from src.compliance.pci_dss import (
    CdeComponentType, CdeManager, PciAccessControlManager,
    PciDssComplianceManager, PciDssControl, PciDssControls,
    PciDssGoal, PciVulnerabilityManager, SaqManager, SaqType,
)

SECRET = "sk-" + "a" * 32


def test_fake_controls_never_inflate_report_or_ride():
    mgr = PciDssComplianceManager()
    for i in range(5):
        mgr.controls._controls[f"fake_{i}"] = PciDssControl(
            requirement_id=f"fake_{i}", title={"api_key": SECRET},
            goal="goal_1", implemented=True)
    # key/identity mismatch row also fabricated nothing
    mgr.controls._controls["req_03"] = PciDssControl(
        requirement_id="req_04", title="x", goal=PciDssGoal.GOAL_2,
        implemented=True)
    report = mgr.generate_report()
    # pci-check-b: denominator is the canonical 12, never shrunk by
    # missing/tampered rows (missing reads not-implemented).
    assert report.total_requirements == 12
    assert report.fully_implemented == 0
    assert sum(v["total"] for v in report.by_goal.values()) == 12
    assert SECRET not in repr(report)
    assert len(mgr.controls.list_controls()) == 11
    # tampered state fields sanitized, row identity kept
    row = mgr.controls.get_control("req_01")
    row.implemented = "false"
    row.title = "Install and maintain a firewall"
    row.priority = {"api_key": SECRET}
    row.sub_requirements = "abc"
    row.evidence = [{"api_key": SECRET}]
    row.implementation_details = {"api_key": SECRET}
    row.assessor = {"api_key": SECRET}
    row.last_assessed_at = 10 ** 400
    listed = mgr.controls.list_controls()
    assert SECRET not in repr(listed)
    assert row.implemented is False
    assert row.evidence == []
    # tampered goal identity: row skipped, never counted for a goal
    row.goal = "banana"
    assert mgr.controls.get_control("req_01") is None
    assert len(mgr.controls.list_controls()) == 10


def test_huge_epoch_and_failed_scan_never_quarterly():
    assert compliance_exact_epoch(10 ** 400) is None
    assert compliance_exact_epoch(float("inf")) is None
    v = PciVulnerabilityManager()
    scan = v.record_scan("srv", critical=3)
    scan.status = "failed"
    assert v.get_last_quarterly_scans() == []
    scan.status = {"api_key": SECRET}
    assert v.get_last_quarterly_scans() == []
    assert SECRET not in repr(v._scan_rows())
    scan.status = "completed"
    scan.scanner = {"api_key": SECRET}
    scan.scan_report_location = {"api_key": SECRET}
    assert v.get_last_quarterly_scans() == [scan]
    assert SECRET not in repr(scan)
    pen = v.record_penetration_test("network", critical=1, high=2)
    pen.findings_count = {"api_key": SECRET}
    pen.test_type = {"api_key": SECRET}
    pen.retest_complete = "false"
    last = v.get_last_annual_pen_test()
    assert last is pen
    assert SECRET not in repr(last)
    assert pen.findings_count == 3
    assert pen.retest_complete is False


def test_access_review_counts_consistent_and_sanitized():
    a = PciAccessControlManager()
    review = a.record_access_review(
        "periodic", total_users=2, access_revoked=999,
        exceptions_found=999)
    assert review.access_revoked == 2
    assert review.exceptions_found == 2
    review.conducted_by = {"api_key": SECRET}
    review.scope = {"api_key": SECRET}
    review.report_location = {"api_key": SECRET}
    last = a.get_last_review()
    assert last is review
    assert SECRET not in repr(last)
    assert a.is_quarterly_review_current() is True


def test_saq_requires_types_and_known_requirement():
    q = SaqManager()
    with pytest.raises(ValueError):
        q.add_question("q1", "text", "req_01", [])
    with pytest.raises(ValueError):
        q.add_question("q1", "text", "banana", [SaqType.SAQ_D])
    with pytest.raises(ValueError):
        q.add_question("q1", "text", {"api_key": SECRET},
                       [SaqType.SAQ_D])
    q.add_question("q1", "text", "req_01", [SaqType.SAQ_D])
    assert q.answer_question("q1", True) is True
    row = q.get_questions_for_saq()[0]
    row.notes = {"api_key": SECRET}
    row.evidence_reference = {"api_key": SECRET}
    row.compensation_control = "false"
    listed = q.get_questions_for_saq()
    assert SECRET not in repr(listed)
    assert row.compensation_control is False
    assert q.get_yes_percentage() == 100.0
    # identity-mismatch stored question fabricated nothing
    q._questions["q2"] = type(row)(
        question_id="q3", question_text="t", requirement="req_02",
        saq_types=[SaqType.SAQ_D], answer=True)
    assert len(q.get_questions_for_saq()) == 1


def test_cde_tampered_fields_and_manager_properties():
    cde = CdeManager()
    comp = cde.add_component("srv", CdeComponentType.SERVER, "10.0.0.1")
    comp.metadata = {"api_key": SECRET}
    comp.owner = {"api_key": SECRET}
    comp.description = {"api_key": SECRET}
    comp.encryption_enabled = "false"
    comp.last_scanned_at = 10 ** 400
    comp.pci_dss_requirements = "req_01"
    listed = cde.list_components()
    assert SECRET not in repr(listed)
    assert comp.encryption_enabled is False
    assert comp.last_scanned_at is None
    assert comp.pci_dss_requirements == ["req_01"]
    assert cde.get_cde_summary()["in_cde"] == 1
    # identity mismatch row invisible
    cde._components["other"] = comp
    assert len(cde.list_components()) == 1
    mgr = PciDssComplianceManager()
    mgr._cde = object()
    mgr._controls = object()
    mgr._saq = object()
    assert type(mgr.cde) is CdeManager
    assert type(mgr.controls) is PciDssControls
    assert type(mgr.saq) is SaqManager
    report = mgr.generate_report()
    assert report.total_requirements == 12
    assert report.cde_components == 0
    assert time.time() - report.generated_at < 60
