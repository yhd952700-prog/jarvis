"""compliance-check guards: GDPR residual shapes fail closed."""
import pytest

from src.compliance.gdpr import (
    DataBreachManager, DataCategory, DataSubjectRight, DataSubjectRightsManager,
    DpiaManager, DpiaStatus, PrivacyByDesignChecker, ProcessingActivityType,
    ProcessingRecordsManager,
)

BAD = {"token": "x"}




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
