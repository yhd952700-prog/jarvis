"""airtable-check 20261226 守卫：Airtable 适配器本体判定。

登记 docs/AIRTABLE-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.airtable_adapter import (
    AirtableAdapter, AirtableSort,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, **cfg):
    config = IntegrationConfig(
        name=cfg.pop("name", "airtable"),
        base_url=cfg.pop("base_url", ""),
        auth_type=AuthType.BEARER_TOKEN, api_key="pat-test", **cfg)
    ad = AirtableAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_config_and_connect_identity():
    ad, _ = _adapter()
    assert ad.config.base_url == "https://api.airtable.com/v0"
    with pytest.raises(ValueError):
        _adapter(base_url="javascript:evil")
    ad, _ = _adapter({"id": ["u1"], "email": ["e@x.co"]})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._user_id in (None, "")
    ad, _ = _adapter({"id": "usr1", "email": "e@x.co"})
    assert ad.connect() is True
    assert ad._user_email == "e@x.co"


def test_bases_schema_read_cleaning():
    ad, calls = _adapter({
        "bases": [{"id": ["x"], "name": ["n"]}, "junk",
                  {"id": "app1", "name": "B",
                   "permissionLevel": "create"}],
        "offset": ["o"]})
    out = ad.list_bases()
    assert [b.id for b in out["bases"]] == ["app1"]
    assert out["offset"] == ""
    for kw in (dict(limit="x"), dict(limit=0), dict(limit=True),
               dict(offset=["x"])):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.list_bases(**kw)
        assert len(calls) == before
    ad, _ = _adapter({"tables": [
        {"id": ["t"], "name": ["n"], "fields": "junk"}, "junk",
        {"id": "tbl1", "name": "T", "fields": [{"id": "fld1"}],
         "views": "junk"}]})
    base = ad.get_base_schema("app1")
    assert [t["id"] for t in base.tables] == ["tbl1"]
    assert ad.list_fields("app1", "tbl1") == [{"id": "fld1"}]
    with pytest.raises(ValueError):
        ad.get_base_schema(["app1"])


def test_table_write_shapes_zero_call():
    ad, calls = _adapter({"id": "tbl1", "name": "T"})
    ad.create_table("app1", "T", [{"name": "Name",
                                    "type": "singleLineText"}],
                    approval_id="appr-1")
    assert "approval_id" not in calls[-1][2]
    for fn in (
            lambda: ad.create_table("app1", ["T"], [{"name": "N"}]),
            lambda: ad.create_table("app1", "T", "junk"),
            lambda: ad.create_table("app1", "T", [{"type": "x"}]),
            lambda: ad.create_table("app1", "T", [],
                                    description=["d"]),
            lambda: ad.update_table("app1", "tbl1"),
            lambda: ad.update_table("app1", "tbl1", name=["x"]),
            lambda: ad.update_table(["app1"], "tbl1", name="x")):
        before = len(calls)
        with pytest.raises(ValueError):
            fn()
        assert len(calls) == before


def test_list_records_shapes_and_cleaning():
    ad, calls = _adapter({
        "records": [{"id": ["r"], "fields": "junk",
                     "commentCount": "x"}, "junk",
                    {"id": "rec1", "fields": {"Name": "A"},
                     "createdTime": "2026-01-01T00:00:00Z",
                     "commentCount": 2}],
        "offset": 123})
    out = ad.list_records(
        "app1", "tbl1", fields="Name",
        sort=[AirtableSort(field="Name", direction="desc")])
    assert [r.id for r in out["records"]] == ["rec1"]
    assert calls[-1][1]["fields[0]"] == "Name"
    assert calls[-1][1]["sort[0][direction]"] == "desc"
    assert out["offset"] == ""
    for kw in (dict(fields=[123]), dict(max_records=-5),
               dict(max_records="x"),
               dict(return_fields_by_field_id="false"),
               dict(cell_format="bogus"), dict(view=["v"]),
               dict(sort=[{"field": "N", "direction": "sideways"}]),
               dict(evil="x"), dict(maxRecords=1)):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.list_records("app1", "tbl1", **kw)
        assert len(calls) == before


def test_record_write_shapes_no_kwargs_leak():
    ad, calls = _adapter({"id": "rec1", "fields": {"Name": "A"}})
    ad.create_record("app1", "tbl1", {"Name": "A"},
                     approval_id="appr-1")
    assert "approval_id" not in calls[-1][2]
    for fn in (
            lambda: ad.create_record("app1", "tbl1", "junk"),
            lambda: ad.create_record("app1", "tbl1",
                                     {"Name": float("nan")}),
            lambda: ad.create_record("app1", "tbl1", {"Name": "A"},
                                     typecast="false"),
            lambda: ad.create_record("app1", "tbl1", {"Name": "A"},
                                     evil=1),
            lambda: ad.create_records("app1", "tbl1", "junk"),
            lambda: ad.create_records(
                "app1", "tbl1", [{"fields": {}}] * 11),
            lambda: ad.create_records(
                "app1", "tbl1", [{"id": "rec1", "fields": {},
                                  "evil": 1}]),
            lambda: ad.update_record("app1", "tbl1", "rec1",
                                     {"A": 1}, destructive="false"),
            lambda: ad.update_records(
                "app1", "tbl1", [{"fields": {"A": 1}}]),
            lambda: ad.get_record("app1", "tbl1", ["rec1"])):
        before = len(calls)
        with pytest.raises(ValueError):
            fn()
        assert len(calls) == before
    ad.update_record("app1", "tbl1", "rec1", {"A": 1},
                     destructive=True)
    assert calls[-1][3] == "PUT"


def test_delete_truthiness_and_bare_string():
    ad, _ = _adapter({"deleted": "false", "id": "rec1"})
    assert ad.delete_record("app1", "tbl1", "rec1") is False
    ad, calls = _adapter({"records": [
        {"id": "rec1", "deleted": True},
        {"id": "rec2", "deleted": "false"}, "junk"]})
    out = ad.delete_records("app1", "tbl1", "rec1")
    assert calls[-1][1] == {"records[0]": "rec1"}
    assert out["records"] == [
        {"id": "rec1", "deleted": True},
        {"id": "rec2", "deleted": False}]


def test_formula_injection_escaped():
    assert AirtableAdapter.build_formula_equals(
        "Status", "Done") == '{Status}="Done"'
    f = AirtableAdapter.build_formula_equals(
        "Name", 'a\\"; evil')
    assert f == '{Name}="a\\\\\\"; evil"'
    f = AirtableAdapter.build_formula_contains(
        "Name", "a\\', {Admin}")
    # {Admin} 只在已转义引号的字符串字面量内，不是字段引用
    assert f == "FIND('a\\\\\\', {Admin}', {Name}) > 0"
    for fn in (
            lambda: AirtableAdapter.build_formula_equals(
                'Name}="x" OR {Admin', "v"),
            lambda: AirtableAdapter.build_formula_equals(
                ["Name"], "v"),
            lambda: AirtableAdapter.build_formula_equals(
                "Name", ["v"]),
            lambda: AirtableAdapter.build_formula_and(123, None),
            lambda: AirtableAdapter.build_formula_is_blank("A}")):
        with pytest.raises(ValueError):
            fn()


def test_attachments_and_webhooks():
    assert AirtableAdapter.build_attachment_upload(
        "https://x.co/a.pdf", "a.pdf") == [
            {"url": "https://x.co/a.pdf", "filename": "a.pdf"}]
    for fn in (
            lambda: AirtableAdapter.build_attachment_upload(
                "javascript:alert(1)"),
            lambda: AirtableAdapter.build_attachment_upload(
                "https://x.co/a", ["f"]),
            lambda: AirtableAdapter.build_attachment_upload(
                "https://u:p@x.co/a")):
        with pytest.raises(ValueError):
            fn()
    atts = AirtableAdapter.parse_attachments([
        {"id": ["a"], "url": "javascript:x", "size": "big"},
        "junk",
        {"id": "att1", "url": "https://x.co/a", "size": 10,
         "width": -1}])
    assert [a.id for a in atts] == ["att1"]
    assert atts[0].width == 0
    ad, calls = _adapter({"id": "w1",
                          "expirationTime": "2026-01-08T00:00:00Z"})
    ad.create_webhook("app1", "https://x.co/hook",
                      {"options": {}}, approval_id="appr-1")
    assert "approval_id" not in calls[-1][2]
    for fn in (
            lambda: ad.create_webhook(
                "app1", "javascript:evil", {}),
            lambda: ad.create_webhook(
                "app1", "https://x.co/h", "junk"),
            lambda: ad.create_webhook(
                "app1", "https://x.co/h", {},
                notificationUrl="https://evil.co"),
            lambda: ad.get_webhook_payloads(
                "app1", "w1", cursor="x"),
            lambda: ad.delete_webhook("app1", ["w1"])):
        before = len(calls)
        with pytest.raises(ValueError):
            fn()
        assert len(calls) == before
    ad, _ = _adapter({"webhooks": [
        {"id": ["w"]}, "junk",
        {"id": "w1", "areNotificationsEnabled": "false",
         "cursorForNextPayload": "x", "specification": "junk"}]})
    hooks = ad.list_webhooks("app1")
    assert [h.id for h in hooks] == ["w1"]
    assert hooks[0].are_notifications_enabled is False
    assert hooks[0].cursor_for_next_payload == 1
    assert hooks[0].specification == {}
