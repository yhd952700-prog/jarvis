"""iso-check guards: ISO27001 residual surfaces fail closed."""
import pytest

from src.compliance.iso27001 import (
    AnnexAControl, AuditStatus, ControlImplementationStatus,
    CorrectiveActionStatus, InternalAudit, IsmsManager, Risk,
    RiskLevel, RiskTreatment,
)

SECRET = "sk-" + "a" * 40


def test_fake_and_tampered_controls_do_not_inflate_soa():
    m = IsmsManager()
    base = m.generate_soa()
    for i in range(5):
        m.annex_a._controls[f"X.{i}"] = AnnexAControl(
            f"X.{i}", SECRET, "X", SECRET, "Fake",
            status=ControlImplementationStatus.FULLY_IMPLEMENTED)
    m.annex_a._controls["mismatch"] = AnnexAControl(
        "A.9.9", "t", "c", "d", "cat",
        status=ControlImplementationStatus.FULLY_IMPLEMENTED)
    m.annex_a._controls["junk"] = "hello"
    row = m.annex_a._controls["A.5.1"]
    row.title = SECRET
    row.applicable = "false"
    row.status = "fully_implemented"
    soa = m.generate_soa(approved_by=SECRET)
    assert soa.total_controls == base.total_controls
    assert soa.applicable_controls + soa.not_applicable_controls == (
        soa.total_controls)
    assert soa.fully_implemented == 0
    assert soa.approved_by is None and soa.approved_at is None
    controls = m.annex_a.list_controls(
        status=ControlImplementationStatus.PLANNED)
    assert all(type(c) is AnnexAControl for c in controls)
    assert m.annex_a.get_control("A.5.1").title != SECRET
    assert m.annex_a.get_control("X.0") is None
    # planned/certified counted so applicable reconciles
    cid = m.annex_a.list_controls()[0].control_id
    assert m.annex_a.update_status(cid, "planned") is True
    soa = m.generate_soa()
    assert soa.planned_controls == 1
    assert (soa.fully_implemented + soa.partially_implemented
            + soa.not_started + soa.planned_controls
            + soa.certified_controls) == soa.applicable_controls


def test_risk_secret_closed_and_tampered_rows():
    m = IsmsManager()
    with pytest.raises(ValueError):
        m.risk_manager.identify_risk(SECRET, "a", "t", "v")
    risk = m.risk_manager.identify_risk("d", "a", "t", "v", 5, 5)
    risk.status = "closed"
    assert m.risk_manager.assess_risk(risk.risk_id, 1, 1) is None
    assert risk.risk_level is RiskLevel.VERY_HIGH
    assert m.risk_manager.set_treatment(
        risk.risk_id, RiskTreatment.ACCEPT) is None
    assert m.risk_manager.set_residual_risk(
        risk.risk_id, RiskLevel.LOW) is None
    m.risk_manager._risks["junk"] = "hello"
    m.risk_manager._risks["fake"] = Risk(
        "other", SECRET, "a", "t", "v", risk_level=RiskLevel.VERY_HIGH)
    summary = m.risk_manager.get_risk_summary()
    assert summary["total_risks"] == 1
    assert sum(summary["by_level"].values()) == 1
    assert m.risk_manager.get_risk("fake") is None
    assert len(m.risk_manager.list_risks()) == 1
    # tampered level recomputed from scale, secret fields cleaned
    risk.status = "open"
    risk.risk_level = "very_low"
    risk.description = SECRET
    got = m.risk_manager.get_risk(risk.risk_id)
    assert got.risk_level is RiskLevel.VERY_HIGH
    assert got.description != SECRET


def test_assessment_and_audit_lifecycle():
    m = IsmsManager()
    a = m.risk_manager.create_assessment("t")
    assert m.risk_manager.close_assessment(a.assessment_id, "one") is True
    end = a.end_date
    assert m.risk_manager.close_assessment(a.assessment_id, SECRET) is False
    assert a.summary == "one" and a.end_date == end
    with pytest.raises(ValueError):
        m.schedule_audit("t", 2000, 1000)
    audit = m.schedule_audit("t", 1000, 2000)
    assert m.complete_audit(
        audit.audit_id, [{"finding": "x"}],
        major_nc=999, minor_nc=999, observations=999) is True
    assert audit.nonconformities == audit.major_nonconformities + (
        audit.minor_nonconformities)
    assert audit.major_nonconformities <= 1
    assert m.complete_audit(audit.audit_id, [], 0, 0, 0) is False
    assert audit.nonconformities == 1
    audit.status = AuditStatus.CLOSED
    assert m.complete_audit(audit.audit_id, [{"x": "y"}], 1, 0, 0) is False
    m._audits["junk"] = "hello"
    m._audits["k"] = InternalAudit("other", "t", 1, 2)
    assert m.get_audit("k") is None
    assert len(m.list_audits(AuditStatus.PLANNED)) == 0
    assert len(m.list_audits()) == 1


def test_corrective_and_review_lifecycle():
    m = IsmsManager()
    with pytest.raises(ValueError):
        m.create_corrective_action(SECRET, "d")
    ca = m.create_corrective_action("t", "d")
    assert m.update_corrective_action_status(
        ca.action_id, CorrectiveActionStatus.CLOSED) is True
    assert m.update_corrective_action_status(
        ca.action_id, CorrectiveActionStatus.IDENTIFIED) is False
    assert ca.status is CorrectiveActionStatus.CLOSED
    ca2 = m.create_corrective_action("t", "d")
    assert m.update_corrective_action_status(
        ca2.action_id, CorrectiveActionStatus.VERIFIED) is True
    assert m.update_corrective_action_status(
        ca2.action_id, CorrectiveActionStatus.IMPLEMENTING) is False
    assert ca2.effectiveness_verified is True
    with pytest.raises(ValueError):
        m.create_management_review(SECRET, ["alice"], {"y": "ok"})
    rv = m.create_management_review(
        "t", [SECRET, "alice"], {SECRET: SECRET, "y": "ok"})
    assert SECRET not in rv.attendees
    assert rv.topics == {"y": "ok"}
    assert m.complete_review(rv.review_id, [SECRET, "go"], ["act"]) is True
    assert rv.decisions == ["go"]
    assert m.complete_review(rv.review_id, ["new"], []) is False
    assert rv.decisions == ["go"]


def test_manager_attrs_tamper():
    m = IsmsManager()
    m._annex_a = "evil"
    m._risk = {"x": 1}
    with pytest.raises((TypeError, ValueError)):
        _ = m.annex_a
    with pytest.raises((TypeError, ValueError)):
        _ = m.risk_manager
    m2 = IsmsManager()
    from src.compliance.iso27001 import StatementOfApplicability
    m2._soa = StatementOfApplicability(
        "x", approved_by=SECRET, total_controls=9999)
    assert m2.get_soa() is None


def test_stores_bounded():
    m = IsmsManager()
    m._corrective_actions = {str(i): "x" for i in range(10000)}
    with pytest.raises(ValueError):
        m.create_corrective_action("t", "d")
    m.risk_manager._risks = {str(i): "x" for i in range(10000)}
    with pytest.raises(ValueError):
        m.risk_manager.identify_risk("d", "a", "t", "v")
    m._audits = {str(i): "x" for i in range(10000)}
    with pytest.raises(ValueError):
        m.schedule_audit("t", 1000, 2000)
    m._reviews = {str(i): "x" for i in range(10000)}
    with pytest.raises(ValueError):
        m.create_management_review("t", ["a"], {"y": "ok"})
    m.risk_manager._assessments = {str(i): "x" for i in range(10000)}
    with pytest.raises(ValueError):
        m.risk_manager.create_assessment("t")
