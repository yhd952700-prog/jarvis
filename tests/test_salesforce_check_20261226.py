"""salesforce-check 20261226 guards. 登记 docs/SALESFORCE-CHECK-20261226.md"""
import pytest

from src.common.salesforce_value import sf_api_version_or_raise
from src.integrations.base_adapter import IntegrationConfig, IntegrationError
from src.integrations.salesforce_adapter import SalesforceAdapter, SObjectRecord


def _adapter(resp=None):
    a = object.__new__(SalesforceAdapter)
    a.calls = []
    a._approval_gate = type("Gate", (), {"require": lambda self, *a, **k: True})()  # 自有门让行中央门（测形状判定）
    a._resp = resp if resp is not None else {}
    a._api_call = lambda m, p, **kw: a.calls.append((m, p, kw)) or a._resp
    a._call_bool = lambda m, p, **kw: a.calls.append((m, p, kw)) or True
    a._delete_bool = lambda p: a.calls.append(("DELETE", p, {})) or True
    a._handle_error = lambda msg, **kw: IntegrationError(msg)
    return a


def test_crud_write_shapes_and_fake_success():
    a = _adapter({"success": "false", "id": ["x"], "errors": []})
    with pytest.raises(IntegrationError):
        a.create_record("Account", {"Name": "n"})
    a = _adapter({"success": True, "id": "001x"})
    for obj, fields in [([], {"Name": "n"}), ("A\nB", {"Name": "n"}),
                        ("Account", ["Name"]), ("Account", {}),
                        ("Account", {"Bad Field": 1}),
                        ("Account", {"Name": float("nan")}),
                        ("Account", {"Name": object()})]:
        with pytest.raises(ValueError):
            a.create_record(obj, fields)
    assert a.calls == []
    assert a.create_record("Account", {"Name": "n"}) == "001x"
    a = _adapter({"id": "001x", "created": "false"})
    assert a.upsert_record("Account", "Ext__c", "v1", {"Name": "n"}) == ("001x", False)
    with pytest.raises(ValueError):
        a.update_record("Account", ["1"], {"Name": "n"})
    with pytest.raises(ValueError):
        a.delete_record("Account", "")
    with pytest.raises(ValueError):
        a.create_opportunity("n", "not-a-date", amount=float("nan"))
    with pytest.raises(ValueError):
        a.create_account("n", Name="override")
    with pytest.raises(ValueError):
        a.create_case(["s"])


def test_query_shapes_and_parse_cleaning():
    a = _adapter({"records": [], "totalSize": 0, "done": True})
    a.get_record("Account", "001x", fields="Name")
    assert a.calls[-1][2]["params"] == {"fields": "Name"}
    with pytest.raises(ValueError):
        a.get_record("Account", "001x", fields=["Id FROM Account"])
    with pytest.raises(ValueError):
        a.query("SELECT Id FROM Account", include_all="false")
    with pytest.raises(ValueError):
        a.query(["SELECT"])
    with pytest.raises(ValueError):
        a.query_more("../../sobjects/User/1")
    with pytest.raises(ValueError):
        a.query_more("https://evil.example/services/data/v59.0/query/abc")
    with pytest.raises(ValueError):
        a.query_all("SELECT Id FROM Account", max_pages="x")
    r = a._parse_query_result({"records": [{"Id": "1", "attributes": "bad"},
                                           "junk",
                                           {"Id": ["x"], "attributes": {"type": "Account"}}],
                               "totalSize": "x", "done": "false",
                               "nextRecordsUrl": "../../etc"})
    assert r.total_size == 2 and r.done is False and r.next_records_url is None
    assert [x.id for x in r.records] == ["1", ""]
    assert a._parse_query_result(None).records == []
    assert a._parse_sobject(["x"], "Account").id == ""
    a = _adapter({"records": [{"Id": "1", "attributes": {"type": "Account"},
                               "expr0": "7"}], "totalSize": 1, "done": True})
    assert a.count_query("SELECT COUNT() FROM Account") == 0
    a = _adapter({"records": [], "totalSize": 0, "done": True})
    with pytest.raises(ValueError):
        a.query_users(fields=["Id FROM User WHERE Name!=null --"])
    a.query_users(fields="Name")
    assert "SELECT Name FROM User" in a.calls[-1][2]["params"]["q"]
    with pytest.raises(ValueError):
        a.search_users(["x"])


def test_feed_user_metadata_parse_cleaning():
    a = _adapter({"elements": [{"id": ["x"], "body": "bad", "parent": "bad"},
                               "junk",
                               {"id": "f1", "type": "FeedItem",
                                "body": {"messageSegments": [
                                    {"type": "Text", "text": "hi"},
                                    {"type": "Text", "text": ["x"]}]},
                                "parent": {"id": "p1", "type": "Account"},
                                "createdBy": {"id": "u1", "name": "Ann"}}]})
    items = a.get_feed_items(page_size=20)
    assert len(items) == 2 and items[0].id == "" and items[1].body == "hi"
    items[1].extra["id"] = "mutated"
    assert a._resp["elements"][2]["id"] == "f1"
    for kw in [dict(page_size="x"), dict(page_size=0), dict(page_size=10000),
               dict(sort=["y"]), dict(feed_type=["news"])]:
        with pytest.raises(ValueError):
            a.get_feed_items(**kw)
    with pytest.raises(ValueError):
        a.post_to_feed(["p"], "hi")
    with pytest.raises(ValueError):
        a.post_to_feed("p1", ["hi"])
    with pytest.raises(ValueError):
        a.post_to_feed("p1", "hi", feed_type="garbage")
    user = a._parse_user(SObjectRecord(
        id=["x"], object_type="User",
        fields={"Username": ["u"], "IsActive": "false", "Name": "Ann"}))
    assert user.id == "" and user.username == "" and user.is_active is False
    assert user.name == "Ann"
    user.extra["Name"] = "mutated"
    a = _adapter({"sobjects": "bad"})
    assert a.describe_global() == []
    a = _adapter({"fields": ["bad", {"name": "Stage", "picklistValues": "bad"},
                             {"name": "Type", "picklistValues": [{"value": "A"}, "x"]}]})
    assert a.get_picklist_values("Opportunity", "Stage") == []
    assert a.get_picklist_values("Opportunity", "Type") == [{"value": "A"}]
    with pytest.raises(ValueError):
        a.describe_object(["Account"])


def test_api_version_and_config_shapes():
    assert sf_api_version_or_raise("59.0") == "59.0"
    assert sf_api_version_or_raise(59) == "59.0"
    for bad in [["../x"], "59", "v59.0", "../59.0", None, True, 59.5]:
        with pytest.raises(ValueError):
            sf_api_version_or_raise(bad)
    cfg = IntegrationConfig(name="sf", base_url="https://na1.salesforce.com/",
                            access_token="tok", extra={"api_version": 60})
    assert SalesforceAdapter(cfg)._api_version == "60.0"
    cfg = IntegrationConfig(name="sf", base_url="https://na1.salesforce.com/",
                            access_token="tok", extra=["bad"])
    assert SalesforceAdapter(cfg)._api_version == "59.0"
