"""export-check e: GDPR access/portability + Article30 report export."""
import json
import math

from src.compliance.gdpr import (
    DataCategory, DataSubjectRightsManager, ProcessingActivityType,
    ProcessingRecordsManager,
)


def test_register_and_export_no_live_alias_or_secret():
    m = DataSubjectRightsManager()
    data = {"profile": {"name": "A", "api_key": "SECRET1"}}
    m.register_user_data("alice", data)
    data["profile"]["name"] = "MUTATED"
    out = m.export_for_portability("alice")
    assert out["data"] == {"profile": {"name": "A"}}
    assert out["portable_fields"] == ["profile"]
    out["data"]["profile"]["name"] = "HACKED"
    assert m.get_data_for_access("alice")["data"] == {
        "profile": {"name": "A"}}


def test_tampered_store_export_json_safe_no_secret():
    m = DataSubjectRightsManager()
    m._user_data["bob"] = {
        "api_key": "S2", "x": float("nan"), "obj": object(),
        "ok": [1, "y"]}
    out = m.export_for_portability("bob")
    assert out["data"] == {"x": None, "obj": None, "ok": [1, "y"]}
    assert "api_key" not in out["portable_fields"]
    json.dumps(out, allow_nan=False)
    access = m.get_data_for_access("bob")
    assert access["data"] == out["data"]
    assert "api_key" not in access["data_categories"]


def test_garbage_store_reads_empty_not_crash():
    m = DataSubjectRightsManager()
    m._user_data = "garbage"
    assert m.export_for_portability("alice")["data"] == {}
    assert m.get_data_for_access("alice")["data"] == {}


def test_article30_report_no_live_alias_secret_or_enum_repr():
    m = ProcessingRecordsManager()
    r = m.add_record("ctrl", ProcessingActivityType.COLLECTION,
                     [DataCategory.CONTACT], ["users"], ["p"])
    r.description = {"api_key": "S"}
    r.controller = ["x"]
    rep = m.generate_article30_report()
    rec = rep["records"][0]
    assert rec["controller"] is None
    assert rec["description"] == {}
    assert rec["activity_type"] == "collection"
    assert rec["data_categories"] == ["contact"]
    json.dumps(rep, allow_nan=False)
    rec["purposes"].append("HACK")
    assert r.purposes == ["p"]


def test_article30_garbage_store_reads_empty():
    m = ProcessingRecordsManager()
    m._records = "garbage"
    rep = m.generate_article30_report()
    assert rep["total_records"] == 0
    assert rep["records"] == []
    assert math.isfinite(rep["generated_at"])
