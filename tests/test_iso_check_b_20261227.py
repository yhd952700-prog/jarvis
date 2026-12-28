"""iso-check-b: ISO27001 residual consistency surfaces fail-closed."""
import time

import pytest

from src.compliance.iso27001 import (
    AnnexAControl, AuditStatus, ControlImplementationStatus,
    CorrectiveActionStatus, IsmsManager, RiskLevel, RiskTreatment,
)

SECRET = "sk-" + "a" * 24
FULLY = ControlImplementationStatus.FULLY_IMPLEMENTED


def test_canonical_denominator_and_tamper():
    m = IsmsManager()
    fw = m.annex_a
    for cid in list(fw._controls)[1:]:
        del fw._controls[cid]
    assert fw.update_status("A.5.1", FULLY) is True
    soa = m.generate_soa()
    assert (soa.total_controls, soa.fully_implemented,
            soa.not_started) == (38, 1, 37)
    # deleted control rebuilds on write
    assert fw.update_status("A.5.2", FULLY) is True
    assert m.generate_soa().fully_implemented == 2
    # tampered instance canonical never rides
    fw._canonical["A.99.9"] = ("Fake", "A.99", "d", "Cat", ["e"])
    fw._controls["A.99.9"] = AnnexAControl(
        "A.99.9", "Fake", "A.99", "d", "Cat", status=FULLY)
    fw._canonical["A.5.1"] = (SECRET, "A.5", "d", "Policies", ["e"])
    assert m.generate_soa().total_controls == 38
    assert fw.get_control("A.99.9") is None
    assert fw.get_control("A.5.1").title == "Information Security Policy"
    # exclusion without justification reads applicable, never hides
    row = fw.get_control("A.6.1")
    row.applicable = False
    row.status = FULLY
    row.justification = ""
    cleaned = fw.get_control("A.6.1")
    assert cleaned.applicable is True
    assert cleaned.status is ControlImplementationStatus.NOT_STARTED


def test_status_bypass_and_soa_reconcile():
    m = IsmsManager()
    fw = m.annex_a
    na = ControlImplementationStatus.NOT_APPLICABLE
    assert fw.update_status("A.5.1", na) is False
    assert fw.get_control("A.5.1").applicable is True
    assert fw.update_status("A.5.1", na, method="out of scope") is True
    assert fw.get_control("A.5.1").justification == "out of scope"
    certified = ControlImplementationStatus.CERTIFIED
    assert fw.update_status("A.5.2", certified) is False
    assert fw.update_status("A.5.2", FULLY) is True
    assert fw.update_status("A.5.2", certified) is True
    soa = m.generate_soa()
    assert m.get_soa() is soa
    soa.total_controls = 2
    soa.applicable_controls = 2
    soa.not_applicable_controls = 0
    soa.fully_implemented = 2
    soa.not_started = 0
    soa.planned_controls = 0
    soa.certified_controls = 0
    soa.partially_implemented = 0
    assert m.get_soa() is None
    m2 = IsmsManager()
    m2.generate_soa()
    m2.annex_a.update_status("A.5.1", FULLY)
    assert m2.get_soa() is None  # stale SoA never presented current


def test_risk_consistency():
    rm = IsmsManager().risk_manager
    risk = rm.identify_risk("d", "a", "t", "v", 1, 1)
    assert rm.set_treatment(risk.risk_id, RiskTreatment.ACCEPT) is None
    assert risk.status == "open"
    assert rm.set_treatment(
        risk.risk_id, RiskTreatment.MITIGATE, ["A.99.9", "banana"]) is None
    out = rm.set_treatment(
        risk.risk_id, RiskTreatment.MITIGATE, ["A.9.1", "A.99.9"])
    assert out.controls == ["A.9.1"]
    assert rm.set_residual_risk(risk.risk_id, RiskLevel.VERY_HIGH) is None
    assert rm.set_residual_risk(
        risk.risk_id, RiskLevel.VERY_LOW) is not None
    accepted = rm.identify_risk("d", "a", "t", "v", 5, 5)
    out = rm.set_treatment(
        accepted.risk_id, RiskTreatment.ACCEPT, justification="board ok")
    assert out.status == "accepted"
    assert rm.assess_risk(accepted.risk_id, 1, 1) is None
    assert accepted.risk_level is RiskLevel.VERY_HIGH
    # stock accepted without justification / residual above inherent
    accepted.acceptance_justification = ""
    accepted.residual_risk_level = RiskLevel.VERY_HIGH
    accepted.likelihood = accepted.impact = 1
    cleaned = rm.get_risk(accepted.risk_id)
    assert cleaned.status == "open"
    assert cleaned.residual_risk_level is None


def test_assessment_and_audit_consistency():
    m = IsmsManager()
    rm = m.risk_manager
    risk = rm.identify_risk("d", "a", "t", "v")
    assessment = rm.create_assessment("t")
    assessment.risks = [risk.risk_id, "fake1", "fake2"]
    assert rm.close_assessment(assessment.assessment_id, "") is False
    assert assessment.risks == [risk.risk_id]
    assert rm.close_assessment(assessment.assessment_id, "done") is True
    now = time.time()
    audit = m.schedule_audit("t", now - 100, now - 50)
    assert m.complete_audit(audit.audit_id, [{"x": "y"}], 1, 0, 1) is True
    assert (audit.major_nonconformities, audit.observations) == (1, 0)
    future = m.schedule_audit("t2", now + 100000, now + 200000)
    assert m.complete_audit(future.audit_id, [], 0, 0, 0) is False
    assert future.status is AuditStatus.PLANNED
    future.start_date, future.end_date = now, now - 1000
    cleaned = m.get_audit(future.audit_id)
    assert cleaned.end_date >= cleaned.start_date
    # stock counts clamp to findings; completed future audit reopens
    stock = m.schedule_audit("t3", now - 100, now + 100000)
    stock.status = AuditStatus.COMPLETED
    stock.findings = [{"x": "y"}]
    stock.major_nonconformities = 5
    stock.observations = 5
    cleaned = m.get_audit(stock.audit_id)
    assert cleaned.status is AuditStatus.IN_PROGRESS
    assert cleaned.major_nonconformities + cleaned.observations <= 1


def test_review_and_action_consistency():
    m = IsmsManager()
    with pytest.raises(ValueError):
        m.create_management_review("t", [], {"y": "ok"})
    with pytest.raises(ValueError):
        m.create_management_review("t", ["alice"], {"x": SECRET})
    review = m.create_management_review("t", ["alice"], {"y": "ok"})
    assert m.complete_review(review.review_id, [], []) is False
    assert m.complete_review(
        review.review_id, ["go"], [], time.time() - 1000) is False
    assert review.completed_at is None and review.decisions == []
    assert m.complete_review(
        review.review_id, ["go"], ["act"], time.time() + 100000) is True
    action = m.create_corrective_action("t", "d")
    action.effectiveness_verified = True
    action.verified_at = time.time()
    action.completed_at = time.time()
    cleaned = m.get_corrective_action(action.action_id)
    assert cleaned.effectiveness_verified is False
    assert cleaned.verified_at is None and cleaned.completed_at is None
    assert m.update_corrective_action_status(
        action.action_id, CorrectiveActionStatus.VERIFIED) is True
    assert action.effectiveness_verified is True


def test_future_dates_never_ride():
    m = IsmsManager()
    future = time.time() + 10 ** 7
    risk = m.risk_manager.identify_risk("d", "a", "t", "v")
    risk.identified_at = future
    assert m.risk_manager.get_risk(risk.risk_id).identified_at == 0.0
    control = m.annex_a.get_control("A.5.1")
    control.last_reviewed_at = future
    assert m.annex_a.get_control("A.5.1").last_reviewed_at is None
    soa = m.generate_soa(approved_by="CISO")
    soa.approved_at = future
    assert m.get_soa().approved_at is None
