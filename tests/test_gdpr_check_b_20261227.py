"""GDPR residual guards (gdpr-check-b 20261227): exact/secret/
unbounded shapes, identity-mismatch stores, terminal mutation."""
import pytest

from src.compliance.gdpr import (
    ConsentManager, DataBreachManager, DataCategory,
    DataSubjectRight, DataSubjectRightsManager, DpiaManager,
    DpiaStatus, PrivacyByDesignChecker, ProcessingActivityType,
    ProcessingRecordsManager)

SECRET = "sk-" + "x" * 30


class EvilStr(str):
    def strip(self, *a, **k):
        return "alice"


class EvilEq(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_exact_secret_bidi_write_faces_and_details():
    m = DataSubjectRightsManager()
    with pytest.raises(ValueError):
        m.submit_request(EvilStr("mallory"), DataSubjectRight.ACCESS)
    with pytest.raises(ValueError):
        m.submit_request(SECRET, DataSubjectRight.ACCESS)

    class EvilRight(str):
        def strip(self, *a, **k):
            return "access"

    with pytest.raises(ValueError):
        m.submit_request("carol", EvilRight("bogus"))
    req = m.submit_request(
        "alice", DataSubjectRight.ACCESS,
        {"note": SECRET, "ok": "fine"})
    assert req.details == {"note": None, "ok": "fine"}
    assert m.process_request(req.request_id, "\u202eevil") is False
    assert m.get_request(req.request_id).handler is None
    assert m.complete_request(req.request_id, SECRET) is False
    assert m.get_request(req.request_id).status == "pending"

    class EvilDict(dict):
        def items(self):
            raise RuntimeError(SECRET)

    with pytest.raises(ValueError):
        m.submit_request("erin", DataSubjectRight.ACCESS, EvilDict())
    with pytest.raises(ValueError):
        m.submit_request(
            "erin", DataSubjectRight.ACCESS, {"big": "y" * 200000})
    # huge epoch never OverflowError; garbage detected_at reads now
    breach = DataBreachManager().record_breach(
        "leak", detected_at=10**400)
    assert breach.detected_at > 0
    with pytest.raises(ValueError):
        DataBreachManager().record_breach(SECRET)


def test_dsr_identity_status_store_and_erasure_scope():
    m = DataSubjectRightsManager()
    req = m.submit_request("alice", DataSubjectRight.ACCESS)
    m._requests["other"] = req  # identity mismatch fabricates nothing
    assert [r.request_id for r in m.list_requests()] == [req.request_id]
    assert m.get_request("other") is None
    assert m.complete_request(req.request_id, "done") is True
    m.get_request(req.request_id).status = EvilEq("completed")
    assert m.reject_request(req.request_id, "no") is False
    req2 = m.submit_request("bob", DataSubjectRight.ACCESS)
    req2.deadline = 10**400
    assert m.get_overdue_requests() == []
    del req2.status  # tampered/deleted field never crashes gates
    assert m.process_request(req2.request_id, "handler") is False
    assert m.list_requests(status="pending") == []

    m2 = DataSubjectRightsManager()
    m2.register_user_data("alice", {"a": [1], "b": [2]})

    class EvilList(list):
        def __iter__(self):
            yield "a"

    assert m2.erase_data("alice", EvilList()) == {}
    assert m2._user_data["alice"] == {"a": [1], "b": [2]}
    assert m2.erase_data("alice", EvilStr("bogus")) == {}
    assert m2._user_data["alice"] == {"a": [1], "b": [2]}

    class EvilStore(dict):
        def get(self, key, default=None):
            return {"profile": {"name": "mallory"}}

    m2._user_data = EvilStore()
    assert m2.get_data_for_access("alice")["data"] == {}
    with pytest.raises(ValueError):
        m2.register_user_data("alice", EvilList())


def test_processing_ended_immutable_and_report_identity():
    p = ProcessingRecordsManager()
    with pytest.raises(ValueError):
        p.add_record(SECRET, ProcessingActivityType.COLLECTION,
                     [DataCategory.CONTACT], ["users"], ["support"])
    rec = p.add_record(
        "Acme Corp", ProcessingActivityType.COLLECTION,
        [DataCategory.CONTACT], [SECRET, "users"], ["support"])
    assert rec.data_subjects == ["users"]
    p._records["other"] = rec
    report = p.generate_article30_report()
    assert report["total_records"] == 1
    assert report["records"][0]["controller"] == "Acme Corp"
    rec.started_at = 10**400
    rec.description = SECRET
    report = p.generate_article30_report()  # no crash, no secret
    assert report["records"][0]["started_at"] is None
    assert report["records"][0]["description"] is None
    rec.started_at = 0
    assert p.end_processing(rec.record_id) is True
    p.update_record(rec.record_id, controller="New Corp",
                    description="changed")
    assert rec.controller == "Acme Corp"
    assert rec.description != "changed"
    assert p.end_processing(rec.record_id) is False


def test_dpia_completed_immutable_and_tampered_status():
    d = DpiaManager()
    with pytest.raises(ValueError):
        d.create_dpia(SECRET)
    dpia = d.create_dpia("proj", processing_purposes=[SECRET, "billing"])
    assert dpia.processing_purposes == ["billing"]
    assert d.update_status(dpia.dpia_id, DpiaStatus.COMPLETED) is True
    assert d.assess_risk(dpia.dpia_id, "h", "h", "h") is False
    assert d.add_mitigation(dpia.dpia_id, "fix") is False
    assert dpia.risk_assessment == {} and dpia.mitigation_measures == []
    dpia2 = d.create_dpia("p2")
    dpia2.status = "completed"  # tampered string status never moves
    assert d.update_status(dpia2.dpia_id, DpiaStatus.DRAFT) is False
    d._dpias["other"] = dpia2
    assert len(d.list_dpias()) == 2


def test_breach_exact_status_pending_identity_and_secret():
    b = DataBreachManager()
    breach = b.record_breach("leak", nature_of_breach="records")
    breach.risk_level = "high"
    b._breaches["other"] = breach
    assert len(b.get_pending_notifications()) == 1
    assert b.assess_breach(
        breach.breach_id, "high", SECRET, ["fix"]) is False
    assert b.assess_breach(
        breach.breach_id, "high", "harm", [SECRET, "fix"]) is True
    assert breach.measures_taken == ["fix"]
    breach2 = b.record_breach("leak2")
    breach2.status = EvilEq("detected")
    assert b.resolve_breach(breach2.breach_id) is False
    assert b.notify_supervisory_authority(breach2.breach_id) is False
    assert b.close_breach(breach2.breach_id) is False


def test_checklist_and_consent_tampered_rows():
    checker = PrivacyByDesignChecker()
    with pytest.raises(ValueError):
        checker.create_checklist(SECRET)
    checklist = checker.create_checklist("p")

    class EvilKey(str):
        def strip(self, *a, **k):
            return "encryption"

    assert checker.mark_item(checklist, EvilKey("bogus"), True) is False
    assert checklist.items["encryption"] is False

    consent = ConsentManager()
    consent.grant_consent("alice", "marketing")

    class EvilDict(dict):
        def items(self):
            raise RuntimeError(SECRET)

    consent._consents["alice"][0].metadata = EvilDict()
    history = consent.get_consent_history("alice")
    assert history[0].metadata == {}
    assert consent.has_consent("alice", "marketing") is True
    del consent._consents["alice"][0].status
    assert consent.get_consent_history("alice") == []
    assert consent.has_consent("alice", "marketing") is False
