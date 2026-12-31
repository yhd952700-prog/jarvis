"""adapter-check-b 20261227 守卫：Figma 适配器本体判定。

登记 docs/ADAPTER-CHECK-B-20261227.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import math

import pytest

from src.integrations.base_adapter import (
    ConnectionStatus, IntegrationConfig, IntegrationError,
)
from src.integrations.figma_adapter import (
    FigmaAdapter, FigmaWebhookEvent,
)


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    ad = FigmaAdapter(IntegrationConfig(
        name="figma", base_url="", access_token="tok"))
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_connect_no_fake_connected():
    ad, _ = _adapter(ret={})
    with pytest.raises(IntegrationError):
        ad.connect()
    assert ad._status is not ConnectionStatus.CONNECTED
    ad2, _ = _adapter(ret={"id": {"api_key": "SECRET"},
                           "handle": ["x"]})
    with pytest.raises(IntegrationError):
        ad2.connect()
    ad3, _ = _adapter(ret={"id": "123", "handle": "hughes"})
    assert ad3.connect() is True
    assert ad3._user_id == "123" and ad3._handle == "hughes"


def test_get_file_garbage_never_rides_or_sends():
    ad, calls = _adapter(ret={
        "name": {"api_key": "SECRET"}, "nodes": "abc",
        "schemaVersion": True, "role": ["r"],
        "thumbnailUrl": "javascript:alert(1)"})
    f = ad.get_file("k")
    assert f.name == "" and f.nodes == {} and f.schema_version == 0
    assert f.role == "" and f.thumbnail_url == ""
    assert "SECRET" not in repr(f.extra)
    for bad in ({"depth": -1}, {"depth": True},
                {"geometry": {"x": 1}}, {"geometry": "bogus"},
                {"plugin_data": "yes"}, {"branch_data": 1},
                {"version": {"x": 1}}, {"ids": {"x": 1}}):
        with pytest.raises(ValueError):
            ad.get_file("k", **bad)
    assert len(calls) == 1


def test_ids_bare_string_is_one_and_images_judged():
    ad, calls = _adapter(ret={"nodes": {"1:2": {"id": "1:2"}}})
    assert ad.get_file_nodes("k", "1:2") == {"1:2": {"id": "1:2"}}
    assert calls[0][1]["ids"] == "1:2"
    ad2, calls2 = _adapter(ret={"images": {
        "1:2": "https://cdn.example/a.png",
        "3:4": "javascript:alert(1)", "5:6": {"api_key": "S"}}})
    imgs = ad2.get_file_images("k", ["1:2"], scale=2)
    assert imgs == {"1:2": "https://cdn.example/a.png"}
    for bad in ({"scale": math.nan}, {"scale": 0},
                {"scale": True}, {"format": "png"},
                {"svg_include_id": "false"}):
        with pytest.raises(ValueError):
            ad2.get_file_images("k", ["1:2"], **bad)
    assert len(calls2) == 1
    ad3, _ = _adapter(ret={"meta": "nope"})
    assert ad3.get_image_fills("k") == {}


def test_comments_garbage_rows_skip_and_write_judged():
    ad, _ = _adapter(ret={"comments": "abc"})
    assert ad.get_comments("k") == []
    ad2, _ = _adapter(ret={"comments": [
        {"id": {"api_key": "SECRET"}, "message": ["m"],
         "user": "nope", "client_meta": {"api_key": "SECRET"}},
        {"id": "c1", "message": "hi",
         "user": {"id": 7, "handle": "h",
                  "img_url": "javascript:x"},
         "client_meta": {"x": 1, "api_key": "SECRET"}}]})
    rows = ad2.get_comments("k")
    assert len(rows) == 1 and rows[0].id == "c1"
    assert rows[0].user_id == "7" and rows[0].user_img_url == ""
    assert "SECRET" not in repr(rows[0].extra)
    assert "SECRET" not in repr(rows[0].client_meta)
    with pytest.raises(ValueError):
        ad2.get_comments("k", as_md="false")
    ad3, calls3 = _adapter(ret={"id": "c2", "message": "yo",
                                "user": {}})
    for bad in ({"message": {"api_key": "S"}},
                {"message": ""},
                {"message": "yo", "client_meta": {"api_key": "S"},
                 "comment_id": {"x": 1}}):
        with pytest.raises((ValueError, TypeError)):
            ad3.post_comment("k", **bad)
    assert calls3 == []
    ok = ad3.post_comment("k", "yo", client_meta={"x": 1})
    assert ok.id == "c2"
    assert calls3[0][2] == {"message": "yo",
                            "client_meta": {"x": 1}}


def test_delete_comment_no_fake_success():
    ad, _ = _adapter(ret={})
    assert ad.delete_comment("k", "c1") is False
    ad2, _ = _adapter(ret={"id": "c1"})
    assert ad2.delete_comment("k", "c1") is True
    ad3, calls3 = _adapter(ret={"id": "other"})
    assert ad3.delete_comment("k", "c1") is False
    with pytest.raises(ValueError):
        ad3.delete_comment("k", {"api_key": "S"})
    assert len(calls3) == 1


def test_projects_components_styles_garbage():
    ad, _ = _adapter(ret={"projects": "ab"})
    assert ad.get_team_projects("t") == []
    ad2, calls2 = _adapter(ret={"files": "ab"})
    assert ad2.get_project_files("p") == []
    with pytest.raises(ValueError):
        ad2.get_project_files("p", branch_data="false")
    assert len(calls2) == 1
    ad3, _ = _adapter(ret={"meta": "nope"})
    comp = ad3.get_component("ck")
    assert comp.key == "ck" and comp.name == ""
    ad4, _ = _adapter(ret={"meta": {
        "key": {"api_key": "SECRET"}, "name": ["n"],
        "user": "nope", "thumbnail_url": "file:///etc/passwd"}})
    style = ad4.get_style("sk")
    assert style.key == "sk" and style.name == ""
    assert style.user == {} and style.thumbnail_url == ""
    assert "SECRET" not in repr(style.extra)


def test_webhooks_judged_and_passcode_not_stored():
    ad, calls = _adapter(ret={"id": "w1", "status": "ACTIVE"})
    for bad in (
            {"endpoint": "javascript:alert(1)", "passcode": "p"},
            {"endpoint": "https://example.com/hook",
             "passcode": ""},
            {"endpoint": "https://user:pw@example.com/hook",
             "passcode": "p"},
            {"endpoint": "https://example.com/hook",
             "passcode": "p", "description": {"x": 1}},
            {"endpoint": "https://example.com/hook",
             "passcode": "p", "event_type": "FILE_UPDATE"}):
        kw = {"team_id": "t",
              "event_type": FigmaWebhookEvent.FILE_UPDATE}
        kw.update(bad)
        with pytest.raises(ValueError):
            ad.create_webhook(**kw)
    assert calls == []
    hook = ad.create_webhook(
        "t", FigmaWebhookEvent.FILE_UPDATE,
        "https://example.com/hook", "passcode-value")
    assert hook.id == "w1" and hook.passcode == ""
    assert "passcode-value" not in repr(hook.extra)
    assert calls[0][2]["passcode"] == "passcode-value"
    ad2, _ = _adapter(ret={"webhooks": [
        {"id": "w1", "event_type": "BOGUS",
         "endpoint": {"api_key": "SECRET"}},
        {"id": "w2", "event_type": "FILE_COMMENT",
         "endpoint": "https://example.com/h",
         "passcode": "leaked"}]})
    rows = ad2.list_webhooks("t")
    assert len(rows) == 1 and rows[0].id == "w2"
    assert rows[0].passcode == ""
    assert "leaked" not in repr(rows[0].extra)
    assert "SECRET" not in repr(rows)


def test_versions_and_status_garbage():
    ad, _ = _adapter(ret={"versions": "ab"})
    assert ad.get_file_versions("k") == []
    ad2, _ = _adapter(ret={"versions": [
        {"id": "v1", "api_key": "SECRET"}, "bad"]})
    rows = ad2.get_file_versions("k")
    assert rows == [{"id": "v1"}]
