"""GDPR residual guards (gdpr-check-c 20261227): future dates,
pending-notification consistency, report dedupe, consent dedupe."""
import time

from src.compliance.gdpr import (
    BreachStatus, ConsentManager, ConsentStatus, DataBreachManager,
    DataCategory, DataSubjectRight, DataSubjectRightsManager,
    DpiaManager, PrivacyByDesignChecker, ProcessingActivityType,
    ProcessingRecordsManager)

SECRET = "sk-" + "FAKE" * 8 + "123456"


def test_breach_future_detected_and_pending_consistency():
    now = time.time()
    b = DataBreachManager()
    br = b.record_breach("future leak", detected_at=now + 10 * 365 * 86400)
    assert br.detected_at <= now + 300
    assert br.notification_deadline <= now + 300 + 72 * 3600
    # Tampered future detection: not pending, cannot notify yet.
    br.detected_at = now + 86400
    assert br not in b.get_pending_notifications()
    assert b.notify_supervisory_authority(br.breach_id) is False
    assert b.notify_data_subjects(br.breach_id) is False
    # NOTIFIED/RESOLVED status with no authority notification is
    # still pending (notification duty survives resolution).
    x = b.record_breach("x")
    x.status = BreachStatus.NOTIFIED
    assert x in b.get_pending_notifications()
    y = b.record_breach("y")
    assert b.resolve_breach(y.breach_id) is True
    assert y in b.get_pending_notifications()
    # Flag-only "notified" with no timestamp proves nothing: still
    # pending, and a real notification can still be recorded.
    z = b.record_breach("z")
    z.supervisory_authority_notified = True
    assert z in b.get_pending_notifications()
    assert b.notify_supervisory_authority(z.breach_id) is True
    assert z.supervisory_authority_notified_at is not None
    assert z not in b.get_pending_notifications()
    w = b.record_breach("w")
    w.subjects_notified = True
    assert b.notify_data_subjects(w.breach_id) is True
    assert w.subjects_notified_at is not None


def test_processing_future_end_and_report_dedupe():
    now = time.time()
    p = ProcessingRecordsManager()
    r = p.add_record("ctrl", ProcessingActivityType.COLLECTION,
                     [DataCategory.HEALTH], ["users"], ["billing"])
    p.update_record(r.record_id, ended_at=now + 10 * 365 * 86400)
    assert r.ended_at is None
    r.data_categories = [DataCategory.HEALTH] * 50
    rep = p.generate_article30_report()
    assert rep["by_data_category"] == {"health": 1}
    assert rep["records"][0]["data_categories"] == ["health"]
    # Ending before it started is refused.
    r.started_at = now + 86400
    assert p.end_processing(r.record_id) is False
    assert r.ended_at is None


def test_dsr_future_submitted_and_empty_response():
    now = time.time()
    m = DataSubjectRightsManager()
    q = m.submit_request("alice", DataSubjectRight.ACCESS)
    q.submitted_at = now + 86400
    q.deadline = now - 10
    assert q not in m.get_overdue_requests()
    assert m.process_request(q.request_id, "handler") is False
    assert m.complete_request(q.request_id, "done") is False
    assert m.reject_request(q.request_id, "no") is False
    q.submitted_at = now - 86400
    q.deadline = now - 90000  # deadline before submission: not overdue
    assert q not in m.get_overdue_requests()
    q.deadline = now + 86400
    assert m.complete_request(q.request_id, "") is False
    assert m.complete_request(q.request_id, "   ") is False
    assert q.status == "pending"
    assert m.complete_request(q.request_id, "Data provided") is True


def test_consent_expired_dedupe_and_withdrawn_timestamp():
    now = time.time()
    c = ConsentManager()
    c.grant_consent("bob", "marketing", expires_in=3600)
    stored = c._consents["bob"][0]
    stored.expires_at = now - 10
    c._consents[" bob "] = c._consents["bob"]
    assert len(c.get_expired_consents()) == 1
    stored.status = ConsentStatus.WITHDRAWN
    stored.withdrawn_at = None
    history = c.get_consent_history("bob")
    assert history[0].status is ConsentStatus.WITHDRAWN
    assert history[0].withdrawn_at is not None
    assert c.has_consent("bob", "marketing") is False


def test_checklist_secret_identity_and_dpia_risk_levels():
    chk = PrivacyByDesignChecker()
    cl = chk.create_checklist("proj")
    cl.project_name = SECRET
    assert chk.mark_item(cl, "encryption", True) is False
    assert cl.items["encryption"] is False
    cl2 = chk.create_checklist("proj2")
    cl2.reviewer = SECRET
    assert chk.mark_item(cl2, "encryption", True) is False
    d = DpiaManager()
    dp = d.create_dpia("proj")
    assert d.assess_risk(dp.dpia_id, "banana", "banana", "low") is False
    assert dp.risk_assessment == {}
    assert d.assess_risk(dp.dpia_id, "low", "high", "medium") is True
    assert dp.risk_assessment["overall"] == "medium"
