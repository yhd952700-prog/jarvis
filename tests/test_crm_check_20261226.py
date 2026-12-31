"""crm-check 20261226 guards. 登记 docs/CRM-CHECK-20261226.md"""
import hashlib
import hmac
import time

import pytest

from src.common.crm_value import crm_webhook_timestamp_ok
from src.integrations.base_adapter import IntegrationConfig
from src.integrations.hubspot_adapter import HubSpotAdapter


def _adapter(resp=None):
    a = object.__new__(HubSpotAdapter)
    a.calls = []
    a._approval_gate = type("Gate", (), {"require": lambda self, *a, **k: True})()  # 自有门让行中央门（测形状判定）
    a._resp = resp if resp is not None else {"results": [], "paging": {}}
    a._api_call = lambda m, p, **kw: a.calls.append((m, p, kw)) or a._resp
    a._delete_bool = lambda p: a.calls.append(("DELETE", p, {})) or True
    return a


def test_list_search_shapes():
    a = _adapter()
    a.list_contacts(limit=10, properties="email")
    assert a.calls[-1][2]["params"] == {"limit": 10, "properties": "email"}
    for kw in ({"limit": "x"}, {"limit": -5}, {"limit": True},
               {"limit": 101}, {"archived": "false"},
               {"properties": ["email,phone"]}, {"after": ["x"]}):
        with pytest.raises(ValueError):
            a.list_contacts(**kw)
    with pytest.raises(ValueError):
        a.search_contacts(["q"])
    with pytest.raises(ValueError):
        a.list_objects("../../oauth")
    with pytest.raises(ValueError):
        a.search_objects("contacts", "abc")
    with pytest.raises(ValueError):
        a.search_objects("contacts", [{"filters": [
            {"propertyName": "email; DROP", "operator": "EQ",
             "value": "x"}]}])
    a.search_objects("contacts", [{"filters": [
        {"propertyName": "email", "operator": "EQ", "value": "x"}]}],
        properties="email", sorts=[{"propertyName": "createdate"}])
    assert a.calls[-1][2]["json_body"]["properties"] == ["email"]


def test_create_update_shapes():
    a = _adapter({"id": "1", "properties": {}})
    for fn in (lambda: a.create_contact("not-an-email"),
               lambda: a.create_contact("a@b.c", firstname="EVIL",
                                        first_name="A"),
               lambda: a.create_contact("a@b.c", score=float("nan")),
               lambda: a.create_company(["n"]),
               lambda: a.create_deal("d", amount=float("nan")),
               lambda: a.create_deal("d", closedate="garbage"),
               lambda: a.create_ticket("s", hs_pipeline="EVIL"),
               lambda: a.create_ticket(["s"]),
               lambda: a.update_contact("1", {}),
               lambda: a.update_contact(["1"], {"x": 1}),
               lambda: a.update_deal("1", {"x": object()}),
               lambda: a.delete_contact(""),
               lambda: a.create_object("contacts", {}),
               lambda: a.create_form("f", "ab"),
               lambda: a.create_form("f", [{"name": "email"}],
                                     formFieldGroups=[])):
        with pytest.raises(ValueError):
            fn()
    assert a.calls == []
    a.create_contact("a@b.c", first_name="A", score=0)
    props = a.calls[-1][2]["json_body"]["properties"]
    assert props == {"email": "a@b.c", "firstname": "A", "score": 0}
    a.create_deal("d", amount="1200.50", closedate="2027-01-01")
    props = a.calls[-1][2]["json_body"]["properties"]
    assert props["amount"] == "1200.50" and props["closedate"] == "2027-01-01"


def test_parse_cleaning():
    a = _adapter({"results": "abc", "paging": "x"})
    assert a.list_contacts() == ([], None, False)
    a = _adapter({"results": [{"id": "1", "properties": {}}],
                  "paging": {"next": "false"}})
    rows, cursor, has_more = a.list_contacts()
    assert len(rows) == 1 and cursor is None and has_more is False
    a = _adapter({"id": ["1"], "archived": "false",
                  "properties": {"email": ["e"], "firstname": "Bob"}})
    contact = a.get_contact("1")
    assert contact.id == "" and contact.email == ""
    assert contact.first_name == "Bob" and contact.archived is False
    a = _adapter({"id": "2", "properties": {
        "numberofemployees": "abc", "revenue": "nan"}})
    company = a.get_company("2")
    assert company.numberofemployees == 0 and company.revenue == 0.0
    a = _adapter({"emails": [{"id": "7", "name": ["x"]}], "total": "many"})
    emails, total = a.list_emails()
    assert emails[0].id == 7 and emails[0].name == "" and total == 0
    with pytest.raises(ValueError):
        a.list_emails(offset=-1)
    # extra/properties 不别名
    resp = {"id": "3", "properties": {"email": "a@b.c"}}
    a = _adapter(resp)
    contact = a.get_contact("3")
    contact.properties["email"] = "evil"
    contact.extra["id"] = "evil"
    assert resp["properties"]["email"] == "a@b.c" and resp["id"] == "3"


def test_analytics_forms_webhook():
    a = _adapter({"results": [{"x": 1}, "bad"]})
    report = a.get_analytics_report("sessions", "2026-12-01", "2026-12-02",
                                    metrics="sessions")
    assert report.total == 1 and a.calls[-1][2]["json_body"]["metrics"] == [
        "sessions"]
    for args in (("sessions", "garbage", "2026-12-02"),
                 ("sessions", "2026-12-03", "2026-12-02"),
                 (["sessions"], "2026-12-01", "2026-12-02")):
        with pytest.raises(ValueError):
            a.get_analytics_report(*args)
    a = _adapter()
    a.config = IntegrationConfig(
        name="h", base_url="https://api.hubapi.com/", webhook_secret="s")
    for ts in ("garbage", "nan", "inf", "0"):
        sig = hmac.new(b"s", f"{ts}body".encode(),
                       hashlib.sha256).hexdigest()
        assert a.verify_webhook_signature("body", sig, ts) is False
    now = time.time()
    for ts in (str(int(now)), str(int(now * 1000))):
        sig = hmac.new(b"s", f"{ts}body".encode(),
                       hashlib.sha256).hexdigest()
        assert a.verify_webhook_signature("body", sig, ts) is True
    assert crm_webhook_timestamp_ok("nan", now) is False
