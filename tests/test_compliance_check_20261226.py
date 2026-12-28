"""compliance-check guards: GDPR/SOC2/ISO residual shapes fail closed."""
import pytest

from src.compliance.gdpr import (
    DataBreachManager, DataCategory, DataSubjectRight, DataSubjectRightsManager,
    DpiaManager, DpiaStatus, PrivacyByDesignChecker, ProcessingActivityType,
    ProcessingRecordsManager,
)
from src.compliance.iso27001 import (
    ControlImplementationStatus, IsmsManager, RiskLevel, RiskTreatment,
)
from src.compliance.soc2 import (
    EvidenceType, Soc2ComplianceManager, Soc2ControlStatus, TrustPrinciple,
)

BAD = {"token": "x"}


def test_soc2_evidence_and_status_judged():
    m = Soc2ComplianceManager()
    cid = m.framework.list_controls()[0].control_id
    with pytest.raises(ValueError):
        m.evidence.add_evidence(cid, BAD, "t")
    with pytest.raises(ValueError):
        m.evidence.add_evidence(cid, EvidenceType.REPORT, BAD)
    with pytest.raises(ValueError):
        m.evidence.add_evidence(BAD, EvidenceType.REPORT, "t")
    rec = m.evidence.add_evidence(cid, "report", "ok", collected_by=BAD if False else "a")
    assert rec.evidence_type is EvidenceType.REPORT
    assert m.framework.get_control(["x"]) is None
    assert m.evidence.get_evidence(["x"]) is None
    # string status judged to enum; garbage refused, no state change
    assert m.framework.update_control_status(cid, "implemented") is True
    assert m.framework.get_control(cid).status is Soc2ControlStatus.IMPLEMENTED
    assert m.framework.update_control_status(cid, BAD) is False
    assert m.framework.get_control(cid).status is Soc2ControlStatus.IMPLEMENTED
    assert m.framework.set_control_owner(cid, BAD) is False
    assert m.framework.get_control(cid).owner is None


def test_soc2_testing_gap_report_judged():
    m = Soc2ComplianceManager()
    cid = m.framework.list_controls()[0].control_id
    with pytest.raises(ValueError):
        m.testing.create_test(cid, BAD)
    test = m.testing.create_test(cid, "proc", sample_size="x")
    assert test.sample_size == 0
    assert m.testing.complete_test(test.test_id, BAD, exceptions="x") is False
    assert m.testing.complete_test(
        test.test_id, "implemented", exceptions=-3) is True
    assert test.exceptions_found == 0
    gap = m.add_gap(cid, "d", severity=BAD, remediation_steps="abc")
    assert gap.severity == "medium"
    assert gap.remediation_steps == ["abc"]
    with pytest.raises(ValueError):
        m.add_gap(cid, BAD)
    assert m.close_gap(["x"]) is False
    # bare-string principle is one principle; garbage dropped, no crash
    report = m.generate_report("security")
    assert report.trust_principles == [TrustPrinciple.SECURITY]
    report = m.generate_report([BAD, TrustPrinciple.PRIVACY])
    assert report.trust_principles == [TrustPrinciple.PRIVACY]
    m.set_audit_period(float("nan"), "x", BAD)
    assert m._audit_period_start is None and m._auditor is None
    # tampered rows do not crash or inflate
    c = m.framework.list_controls()[1]
    c.status = "implemented"
    c.category = "x"
    c.principle = "security"
    report = m.generate_report()
    assert report.implemented == 1  # only the truly implemented one


def test_iso_controls_and_risk_judged():
    i = IsmsManager()
    cid = i.annex_a.list_controls()[0].control_id
    assert i.annex_a.get_control(["x"]) is None
    assert i.annex_a.update_status(cid, "fully_implemented") is True
    assert i.annex_a.get_control(cid).status is (
        ControlImplementationStatus.FULLY_IMPLEMENTED)
    assert i.annex_a.update_status(cid, BAD) is False
    # "false" must not read applicable; only real bool
    assert i.annex_a.set_applicability(cid, "false", "j") is False
    assert i.annex_a.get_control(cid).applicable is True
    assert i.annex_a.set_applicability(cid, False, BAD) is False
    assert i.annex_a.set_applicability(cid, False, "why") is True
    with pytest.raises(ValueError):
        i.risk_manager.identify_risk(BAD, "a", "t", "v")
    risk = i.risk_manager.identify_risk(
        "d", "a", "t", "v", likelihood="x", impact=float("nan"))
    assert (risk.likelihood, risk.impact) == (3, 3)
    risk = i.risk_manager.identify_risk("d", "a", "t", "v", likelihood=99, impact=0)
    assert (risk.likelihood, risk.impact) == (5, 1)
    assert i.risk_manager.assess_risk(risk.risk_id, "x", None) is not None
    assert (risk.likelihood, risk.impact) == (3, 3)
    # iso-check-b: fake controls refused, accept needs justification
    assert i.risk_manager.set_treatment(
        risk.risk_id, "mitigate", controls="abc") is None
    assert i.risk_manager.set_treatment(risk.risk_id, "accept") is None
    assert i.risk_manager.set_residual_risk(risk.risk_id, "low").residual_risk_level is RiskLevel.LOW
    out = i.risk_manager.set_treatment(
        risk.risk_id, "accept", controls=["A.9.1"], justification="ok")
    assert out.treatment is RiskTreatment.ACCEPT
    assert out.controls == ["A.9.1"] and out.status == "accepted"
    assert i.risk_manager.set_treatment(risk.risk_id, BAD) is None
    assert i.risk_manager.set_residual_risk(risk.risk_id, BAD) is None
    risk.risk_level = "high"
    risk.treatment = "accept"
    summary = i.risk_manager.get_risk_summary()
    assert summary["total_risks"] >= 1  # tampered row skipped, no crash


def test_iso_audit_review_soa_judged():
    i = IsmsManager()
    with pytest.raises(ValueError):
        i.schedule_audit(BAD, 0, 1)
    with pytest.raises(ValueError):
        i.schedule_audit("t", "x", None)
    audit = i.schedule_audit("t", 0, 1, lead_auditor="a")
    assert i.complete_audit(audit.audit_id, "abc", major_nc="x") is False
    assert audit.major_nonconformities == 0
    assert i.complete_audit(
        audit.audit_id, [{"k": "v"}, BAD, "x"], major_nc=1, minor_nc=-2) is True
    assert audit.findings == [{"k": "v"}]
    assert audit.nonconformities == 1
    assert i.get_audit(["x"]) is None
    with pytest.raises(ValueError):
        i.create_corrective_action(BAD, "d")
    action = i.create_corrective_action("t", "d", due_date="x")
    assert action.due_date is None
    assert i.update_corrective_action_status(action.action_id, BAD) is False
    assert i.update_corrective_action_status(action.action_id, "closed") is True
    review = i.create_management_review("t", "alice", {"x": BAD, "y": "ok"})
    assert review.attendees == ["alice"]
    assert review.topics == {"y": "ok"}
    assert i.complete_review(review.review_id, "decide", [BAD, "act"]) is True
    assert review.decisions == ["decide"] and review.action_items == ["act"]
    soa = i.generate_soa(approved_by=BAD)
    assert soa.approved_by is None and soa.approved_at is None
    # tampered applicable/status rows: "false" string is not applicable-true
    c = i.annex_a.list_controls()[0]
    c.applicable = "false"
    c.status = "fully_implemented"
    soa = i.generate_soa()
    assert soa.fully_implemented == 0


def test_gdpr_requests_and_erasure_judged():
    g = DataSubjectRightsManager()
    with pytest.raises(ValueError):
        g.submit_request(BAD, DataSubjectRight.ACCESS)
    req = g.submit_request("u1", "access", details=BAD if False else {"a": 1})
    assert req.right is DataSubjectRight.ACCESS
    with pytest.raises(ValueError):
        g.submit_request("u1", BAD)
    with pytest.raises(ValueError):
        g.submit_request("u1", "access", details=["x"])
    assert g.get_request(["x"]) is None
    assert g.process_request(req.request_id, BAD) is False
    assert req.status == "pending"
    assert g.complete_request(req.request_id, BAD) is False
    assert g.reject_request(req.request_id, BAD) is False
    g.register_user_data("u1", {"profile": [1, 2], "prefs": [3]})
    with pytest.raises(ValueError):
        g.register_user_data(BAD, {"x": 1})
    with pytest.raises(ValueError):
        g.register_user_data("u2", ["x"])
    assert g.get_data_for_access(BAD)["data"] == {}
    assert g.export_for_portability("u1", format=BAD)["export_format"] == "json"
    # bare-string scope is one category, never char-split erasure
    assert g.erase_data("u1", scope="profile") == {"profile": 2}
    assert g.erase_data(BAD) == {}
    assert g.list_requests(user_id=BAD) == []


def test_gdpr_records_dpia_breach_checklist_judged():
    pm = ProcessingRecordsManager()
    with pytest.raises(ValueError):
        pm.add_record(BAD, ProcessingActivityType.COLLECTION, [], [], [])
    rec = pm.add_record(
        "ctrl", "collection", "health", "customers", "billing",
        processor=BAD if False else "proc")
    assert rec.activity_type is ProcessingActivityType.COLLECTION
    assert rec.data_categories == [DataCategory.HEALTH]
    assert rec.data_subjects == ["customers"] and rec.purposes == ["billing"]
    assert pm.get_record(["x"]) is None
    # update_record must not smuggle garbage into typed fields
    pm.update_record(rec.record_id, activity_type="x", controller=BAD,
                     data_categories="health", started_at="x", bogus=BAD)
    assert rec.activity_type is ProcessingActivityType.COLLECTION
    assert rec.controller == "ctrl" and not hasattr(rec, "bogus")
    report = pm.generate_article30_report()
    assert report["by_activity_type"] == {"collection": 1}
    rec.activity_type = "collection"
    rec.data_categories = "health"
    report = pm.generate_article30_report()  # tampered: no crash/inflate
    assert report["by_activity_type"] == {}

    dp = DpiaManager()
    with pytest.raises(ValueError):
        dp.create_dpia(BAD)
    dpia = dp.create_dpia("p", data_categories="health",
                          processing_purposes="billing")
    assert dpia.data_categories == [DataCategory.HEALTH]
    assert dpia.processing_purposes == ["billing"]
    assert dp.update_status(dpia.dpia_id, BAD) is False
    assert dp.update_status(dpia.dpia_id, "completed") is True
    assert dpia.status is DpiaStatus.COMPLETED
    assert dp.assess_risk(dpia.dpia_id, BAD, "s", "o") is False
    assert dp.add_mitigation(dpia.dpia_id, BAD) is False
    # "false" flags must not trigger DPIA requirement
    assert dp.is_dpia_required([], [], at_scale="false",
                               systematic_monitoring="false") is False
    assert dp.is_dpia_required("health", "profiling") is True

    bm = DataBreachManager()
    with pytest.raises(ValueError):
        bm.record_breach(BAD)
    breach = bm.record_breach("d", categories_of_data="health",
                              approx_data_subjects="x", detected_at=float("nan"))
    assert breach.categories_of_data == [DataCategory.HEALTH]
    assert breach.approx_data_subjects == 0
    assert breach.detected_at > 0
    assert bm.get_breach(["x"]) is None
    assert bm.assess_breach(breach.breach_id, BAD, "c", "measure") is False
    assert bm.assess_breach(breach.breach_id, "high", "c", "measure") is True
    assert breach.measures_taken == ["measure"]

    pb = PrivacyByDesignChecker()
    with pytest.raises(ValueError):
        pb.create_checklist(BAD)
    checklist = pb.create_checklist("p")
    key = next(iter(pb.list_all_items()))
    assert pb.mark_item(checklist, key, "false") is False
    assert checklist.items[key] is False
    assert pb.mark_item(checklist, key, True) is True
    checklist.items[key] = "false"
    assert pb.get_completion_percentage(checklist) == 0.0
    assert pb.get_item_description(["x"]) is None
