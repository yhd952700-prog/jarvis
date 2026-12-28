"""GDPR residual guards (gdpr-check 20261227): lifecycle terminal
states, tampered store/row shapes, erasure counts, Article 30
evil categories, privacy-by-design fake completion."""
from src.compliance.gdpr import (
    BreachStatus, DataBreachManager, DataCategory,
    DataSubjectRequest, DataSubjectRight,
    DataSubjectRightsManager, DpiaManager, DpiaStatus,
    PrivacyByDesignChecker, ProcessingActivityType,
    ProcessingRecordsManager)

SECRET = "sk-" + "x" * 30


def test_dsr_terminal_states_and_tampered_rows():
    m = DataSubjectRightsManager()
    req = m.submit_request("alice", DataSubjectRight.ACCESS)
    assert m.complete_request(req.request_id, "done") is True
    assert m.reject_request(req.request_id, "no") is False
    assert m.process_request(req.request_id, "bob") is False
    assert m.complete_request(req.request_id, "again") is False
    stored = m.get_request(req.request_id)
    assert stored.status == "completed" and stored.response == "done"
    req2 = m.submit_request("alice", DataSubjectRight.ERASURE)
    assert m.reject_request(req2.request_id, "excessive") is True
    assert m.complete_request(req2.request_id, "done") is False
    # evil exported data: no partial mutation, no secret crash
    req3 = m.submit_request("alice", DataSubjectRight.ACCESS)

    class EvilData(dict):
        def items(self):
            raise RuntimeError(SECRET)

    assert m.complete_request(req3.request_id, "done", EvilData()) is False
    assert m.get_request(req3.request_id).status == "pending"
    # tampered store/rows never fabricate, crash, or read overdue
    m._requests["bad"] = object()
    m._requests["bad2"] = DataSubjectRequest(
        "x", "u", DataSubjectRight.ACCESS, status="pending",
        deadline="garbage")
    assert m.get_overdue_requests() == []
    assert all(type(r) is DataSubjectRequest for r in m.list_requests())

    class EvilStore(dict):
        def get(self, key, default=None):
            return DataSubjectRequest(
                "fake", "mallory", DataSubjectRight.ACCESS)

    m._requests = EvilStore()
    assert m.get_request("anything") is None
    assert m.list_requests() == []


def test_erasure_evil_counts_and_secret_category():
    m = DataSubjectRightsManager()

    class EvilLen:
        def __len__(self):
            raise RuntimeError(SECRET)

    m._user_data = {"alice": {"profile": EvilLen(), SECRET: [1, 2],
                              "ok": [1]}}
    erased = m.erase_data("alice")
    assert erased["profile"] == 1 and erased["ok"] == 1
    assert SECRET not in erased
    assert m._user_data["alice"] == {}


def test_processing_end_once_and_article30_evil_categories():
    p = ProcessingRecordsManager()
    rec = p.add_record("ctrl", ProcessingActivityType.COLLECTION,
                       [DataCategory.CONTACT], ["users"], ["support"])
    assert p.end_processing(rec.record_id) is True
    ended = p.get_record(rec.record_id).ended_at
    assert p.end_processing(rec.record_id) is False
    assert p.get_record(rec.record_id).ended_at == ended
    p.update_record(rec.record_id, ended_at=None)
    assert p.get_record(rec.record_id).ended_at == ended

    class EvilList(list):
        def __iter__(self):
            yield DataCategory.HEALTH
            raise RuntimeError(SECRET)

    stored = p._records[rec.record_id]
    stored.ended_at = None
    stored.data_categories = EvilList()
    report = p.generate_article30_report()
    assert report["by_data_category"] == {}
    assert report["active_records"] == 0


def test_dpia_completed_terminal():
    d = DpiaManager()
    dpia = d.create_dpia("proj")
    assert d.update_status(dpia.dpia_id, DpiaStatus.COMPLETED) is True
    completed_at = d.get_dpia(dpia.dpia_id).completed_at
    assert d.update_status(dpia.dpia_id, DpiaStatus.DRAFT) is False
    assert d.update_status(dpia.dpia_id, DpiaStatus.COMPLETED) is False
    stored = d.get_dpia(dpia.dpia_id)
    assert stored.status is DpiaStatus.COMPLETED
    assert stored.completed_at == completed_at


def test_breach_closed_terminal_and_notify_once():
    b = DataBreachManager()
    breach = b.record_breach("leak")
    assert b.notify_supervisory_authority(breach.breach_id) is True
    notified_at = b.get_breach(breach.breach_id).supervisory_authority_notified_at
    assert b.notify_supervisory_authority(breach.breach_id) is False
    assert b.get_breach(breach.breach_id).supervisory_authority_notified_at == notified_at
    assert b.close_breach(breach.breach_id) is True
    assert b.resolve_breach(breach.breach_id) is False
    assert b.notify_data_subjects(breach.breach_id) is False
    assert b.assess_breach(breach.breach_id, "high", "bad", ["fix"]) is False
    assert b.get_breach(breach.breach_id).status is BreachStatus.CLOSED

    class EvilEq(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    breach2 = b.record_breach("leak2")
    stored = b._breaches[breach2.breach_id]
    stored.risk_level = EvilEq("low")
    assert b.get_pending_notifications() == []


def test_privacy_by_design_no_fake_completion():
    checker = PrivacyByDesignChecker()
    checklist = checker.create_checklist("p")
    checklist.items = {"encryption": True}
    assert checker.get_completion_percentage(checklist) < 10
    assert checker.mark_item(checklist, "encryption", True) is True
    assert checklist.completed is False
    assert len(checker.get_incomplete_items(checklist)) == 14
    # extra keys never count toward completion
    checklist2 = checker.create_checklist("p")
    for key in list(checklist2.items):
        checker.mark_item(checklist2, key, True)
    assert checklist2.completed is True
    assert checker.get_completion_percentage(checklist2) == 100.0
    assert checker.mark_item(checklist2, "bogus", True) is False
