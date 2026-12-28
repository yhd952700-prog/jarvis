"""compliance-check-b guards: HIPAA/PCI residual surfaces.

Probe-proven 2026-12-27: garbage shapes crashed managers, rode in
containers/secrets, false-strings read true, terminated BAAs
resurrected, tampered rows crashed/inflated reports.
"""
import time

import pytest

from src.compliance.hipaa import (
    BaaManager, BaaStatus, BreachClassification, HipaaBreachManager,
    MinimumNecessityEnforcer, PhiType, SecurityRuleChecker,
)
from src.compliance.pci_dss import (
    PciAccessControlManager, PciDssComplianceManager, PciDssControls,
    PciDssGoal, PciVulnerabilityManager, SaqManager, SaqType,
)

SECRET = "sk-probe-secret-1234567890abcdef"


def test_minimum_necessity_garbage_never_compliant_or_crash():
    m = MinimumNecessityEnforcer()
    assert m.evaluate_request(
        "doc", "physician", PhiType.DIAGNOSIS, "treatment",
        ["name"]).is_compliant is True
    for args in [
        ("doc", ["physician"], PhiType.DIAGNOSIS, "treatment", []),
        ("doc", {"k": SECRET}, PhiType.DIAGNOSIS, "treatment", []),
        ("doc", "physician", "banana", "treatment", []),
        ("doc", "physician", PhiType.SSN, "treatment", []),
    ]:
        ev = m.evaluate_request(*args)
        assert ev.is_compliant is False
        assert SECRET not in repr(ev)
    ev = m.evaluate_request(
        {"api_key": SECRET}, "physician", PhiType.DIAGNOSIS,
        "treatment", "name")
    assert ev.requested_fields == ["name"]
    assert ev.approved_fields == ["name"]
    assert SECRET not in repr(ev)
    m.add_role_profile({"k": SECRET}, [PhiType.SSN])
    m.add_role_profile("physician", {"k": SECRET})
    assert PhiType.DIAGNOSIS in m.get_allowed_phi_types(
        "physician", "treatment")
    m._role_profiles["physician"] = "diagnosis"
    assert m.evaluate_request(
        "doc", "physician", PhiType.DIAGNOSIS, "treatment",
        []).is_compliant is False


def test_baa_lifecycle_and_tampered_rows():
    bm = BaaManager()
    with pytest.raises(ValueError):
        bm.create_baa({"api_key": SECRET}, "BA", [PhiType.NAME], ["svc"])
    baa = bm.create_baa("Acme", "BA", "name", "hosting")
    assert baa.phi_types_involved == [PhiType.NAME]
    assert baa.services_provided == ["hosting"]
    assert bm.get_baa(["x"]) is None
    now = time.time()
    assert bm.sign_baa(baa.baa_id, now - 10, now + 1000) is True
    assert bm.has_baa("Acme") is True
    assert bm.sign_baa(baa.baa_id, now - 10, now + 2000) is False
    assert bm.terminate_baa(baa.baa_id, {"api_key": SECRET}) is False
    assert baa.status is BaaStatus.SIGNED
    assert bm.terminate_baa(baa.baa_id, "done") is True
    assert bm.terminate_baa(baa.baa_id, "again") is False
    assert bm.sign_baa(baa.baa_id, now - 10, now + 1000) is False
    assert baa.status is BaaStatus.TERMINATED
    bm._baas["junk"] = "hello"
    baa.status = "signed"
    assert bm.get_active_baas() == []
    assert bm.list_baas() == [baa]
    assert bm.has_baa({"api_key": SECRET}) is False
    assert SECRET not in repr(baa)


def test_security_rule_tampered_rows_never_inflate_or_crash():
    s = SecurityRuleChecker()
    assert s.mark_control_implemented(
        "access_control", "rbac") is True
    s._controls["junk"] = "hello"
    s._controls["bad"] = {"category": {"api_key": SECRET},
                          "implemented": "false", "evidence": []}
    s._controls["audit_controls"]["implemented"] = "false"
    s._controls["integrity"]["evidence"] = "tampered"
    status = s.get_compliance_status()
    assert status["implemented_controls"] == 1
    assert SECRET not in repr(status)
    assert list(s.list_controls(implemented_only=True)) == [
        "access_control"]
    assert s.list_controls(category={"k": SECRET}) == {}
    assert s.mark_control_implemented("integrity", "hash") is True
    assert s._controls["integrity"]["evidence"] == ["hash"]


def test_hipaa_breach_garbage_and_notify_once():
    h = HipaaBreachManager()
    with pytest.raises(ValueError):
        h.report_breach({"api_key": SECRET}, [PhiType.NAME], 10)
    with pytest.raises(ValueError):
        h.report_breach("desc", [PhiType.NAME], 10,
                        detected_at="yesterday")
    with pytest.raises(ValueError):
        h.report_breach("desc", [PhiType.NAME], 10,
                        detected_at=time.time() + 10 * 365 * 86400)
    br = h.report_breach("desc", "name", "600", unsecured_phi="false")
    assert br.phi_types_affected == [PhiType.NAME]
    assert br.individuals_affected == 0
    assert br.unsecured_phi is True
    assert br.classification is BreachClassification.BREACH
    assert h.classify_breach(br.breach_id, "not_a_breach",
                             {"k": {"api_key": SECRET}}) is False
    assert br.classification is BreachClassification.BREACH
    assert h.classify_breach(
        br.breach_id, BreachClassification.BREACH,
        {"note": "assessed"}) is True
    assert h.notify_hhs(["x"]) is False
    assert h.notify_hhs(br.breach_id) is True
    notified_at = br.hhs_notified_at
    assert h.notify_hhs(br.breach_id) is False
    assert br.hhs_notified_at == notified_at
    h._breaches["junk"] = "x"
    br.notification_required = "false"
    br.hhs_notified = "false"
    assert h.get_pending_notifications() == [br]
    assert SECRET not in repr(br)


def test_pci_controls_vuln_access_tampered_rows():
    c = PciDssControls()
    assert c.get_control(["req_01"]) is None
    assert len(c.list_controls(goal=PciDssGoal.GOAL_1)) == 2
    assert c.list_controls(goal="banana") == []
    assert len(c.list_controls(implemented_only="false")) == 12
    assert c.list_controls(implemented_only=True) == []
    c._controls["junk"] = "x"
    c._controls["req_01"].implemented = "false"
    assert c.list_controls(implemented_only=True) == []
    assert len(c.get_requirements_for_goal("goal_1")) == 2
    c._controls["req_02"].evidence = "tampered"
    assert c.mark_implemented("req_02", "done", "ev") is True
    assert c._controls["req_02"].evidence == ["ev"]

    v = PciVulnerabilityManager()
    with pytest.raises(ValueError):
        v.record_scan({"api_key": SECRET}, critical=1)
    scan = v.record_scan("srv", scanner="nessus", critical="5",
                         high=-3, medium=float("nan"))
    assert (scan.critical_count, scan.high_count,
            scan.medium_count) == (0, 0, 0)
    scan2 = v.record_scan("srv", critical=2, high=3)
    scan2.remediated = "false"
    assert v.get_open_high_critical() == 5
    scan2.scanned_at = "yesterday"
    assert v.get_last_quarterly_scans() == [scan]
    assert v.mark_scan_remediated(["x"]) is False
    assert v.mark_scan_remediated(scan2.scan_id) is True
    assert v.mark_scan_remediated(scan2.scan_id) is False
    with pytest.raises(ValueError):
        v.record_penetration_test({"t": SECRET}, critical="5")
    pen = v.record_penetration_test("network", critical=1, high=2)
    assert pen.findings_count == 3
    pen.conducted_at = "x"
    assert v.get_last_annual_pen_test() is None

    a = PciAccessControlManager()
    with pytest.raises(ValueError):
        a.record_access_review({"t": SECRET}, total_users="10")
    review = a.record_access_review("quarterly", total_users=50,
                                    access_revoked=-1)
    assert review.access_revoked == 0
    review.conducted_at = time.time() + 10 * 365 * 86400
    assert a.get_last_review() is None
    assert a.is_quarterly_review_current() is False


def test_saq_and_report_garbage_never_yes_or_crash():
    q = SaqManager(saq_type="banana")
    with pytest.raises(ValueError):
        q.add_question({"api_key": SECRET}, "text", "req_01",
                       [SaqType.SAQ_D])
    q.add_question("q1", "text", "req_01", "D")
    with pytest.raises(ValueError):
        q.add_question("q1", "other", "req_01", [SaqType.SAQ_D])
    assert q.answer_question("q1", "false",
                             notes={"api_key": SECRET}) is False
    assert q.get_completion_percentage() == 0.0
    assert q.answer_question("q1", True, compensation_control="false",
                             notes="ok") is True
    assert q.get_yes_percentage() == 100.0
    assert q.get_questions_for_saq("banana") == []
    q._questions["junk"] = "x"
    assert q.get_completion_percentage() == 100.0

    mgr = PciDssComplianceManager()
    mgr.vulnerability.record_scan("srv", critical=2, high=1)
    mgr._controls._controls["junk"] = "x"
    mgr._controls._controls["req_01"].implemented = "false"
    report = mgr.generate_report()
    assert report.total_requirements == 12
    assert report.fully_implemented == 0
    assert report.open_vulnerabilities_critical == 2
    assert SECRET not in repr(report)
