"""figma-check-b 20261228 守卫：Figma 残留新形状判定。

登记 docs/FIGMA-CHECK-B-20261228.md。离线 stub _api_call，
不发真请求；探针只临时目录先实证。
"""
import pytest

from src.common import figma_value as fv
from src.integrations.base_adapter import IntegrationConfig
from src.integrations.figma_adapter import (
    FigmaAdapter, FigmaWebhookEvent,
)

SECRET = "sk-" + "A" * 24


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


def test_id_second_spellings_rejected():
    ad, calls = _adapter(ret={"name": "x"})
    for bad in ("%61lice", "&#97;lice", "alice:ads.txt",
                "(alice)", ".alice", "human:alice", "alice,bob",
                "alice?x=1", "..", "ａｌｉｃｅ", SECRET,
                "conin$", "(null)", "alice#frag"):
        with pytest.raises(ValueError):
            ad.get_file(bad)
    assert calls == []
    assert ad.get_file("AbC123_-x").key == "AbC123_-x"
    assert fv.figma_id_value(123) == "123"
    assert fv.figma_id_value("w1") == "w1"


def test_secret_text_never_sends_or_rides():
    ad, calls = _adapter(ret={"id": "c1", "message": "hi"})
    for msg in (f"key is {SECRET}", "s,k-" + "A" * 24,
                "&#115;k-" + "A" * 24):
        with pytest.raises(ValueError):
            ad.post_comment("k1", msg)
    assert calls == []
    ad2, calls2 = _adapter(ret={"id": "w1", "status": "ACTIVE"})
    with pytest.raises(ValueError):
        ad2.create_webhook(
            "t1", FigmaWebhookEvent.FILE_UPDATE,
            "https://example.com/hook", "pass123",
            f"desc {SECRET}")
    assert calls2 == []
    hook = ad2.create_webhook(
        "t1", FigmaWebhookEvent.FILE_UPDATE,
        "https://example.com/hook", SECRET, "ok")
    assert hook.id == "w1" and hook.passcode == ""
    ad3, _ = _adapter(ret={
        "name": f"file {SECRET}",
        "thumbnailUrl": "http://169.254.169.254/latest",
        "schemaVersion": "１２３", "role": "\ue000admin"})
    fig_file = ad3.get_file("k1")
    assert fig_file.name == "" and fig_file.thumbnail_url == ""
    assert fig_file.schema_version == 0 and fig_file.role == ""
    assert SECRET not in repr(fig_file.extra)


def test_garbage_prefix_rows_and_images():
    rows = [{"junk": i} for i in range(1000)] + [
        {"id": "p1", "name": "real"}]
    ad, _ = _adapter(ret={"projects": rows})
    projects = ad.get_team_projects("t1")
    assert [p.id for p in projects] == ["p1"]
    images = {f"junk{i}": "noturl" for i in range(1000)}
    images["1:2"] = "https://example.com/a.png"
    assert fv.figma_image_map_value(images) == {
        "1:2": "https://example.com/a.png"}


def test_shadow_digits_and_timestamp():
    for bad in ("１２３", "١٢٣", "00123", "+123", " 123 ", "-0"):
        assert fv.figma_int_value(bad) == 0
    assert fv.figma_int_value("123") == 123
    assert fv.figma_int_value(-5) == -5
    assert not fv.figma_timestamp_fresh(
        "１７００００００００", 1700000000)
    assert fv.figma_timestamp_fresh("1700000000", 1700000000)


def test_endpoint_shadow_hosts_and_url_read():
    ad, calls = _adapter(ret={"id": "w1", "status": "ACTIVE"})
    for ep in ("https://2130706433/hook",
               "https://0x7f000001/hook",
               "https://0177.0.0.1/hook",
               "https://example.local/hook",
               "https://intranet/hook"):
        with pytest.raises(ValueError):
            ad.create_webhook(
                "t1", FigmaWebhookEvent.FILE_UPDATE, ep,
                "pass123")
    assert calls == []
    assert fv.figma_url_value(
        "http://127.0.0.1/x.png") == ""
    assert fv.figma_url_value(
        "https://cdn.example/a.png") == \
        "https://cdn.example/a.png"


def test_err_envelope_new_shapes():
    for result in ({"err": ["x"]}, {"err": 404},
                   {"error": True},
                   {"errors": [{"message": "x"}]},
                   {"Err": "x"}, {"ERROR": "x"},
                   {"status": 404.0}, {"status": "0404"}):
        assert fv.figma_error_envelope(result) is True
    for result in ({"err": "  "}, {"errors": []},
                   {"status": "ACTIVE"}, {"status": 200},
                   {"id": "w1", "status": "ACTIVE"}):
        assert fv.figma_error_envelope(result) is False


def test_params_body_secret_and_shadow():
    for params in ({"access_token": SECRET},
                   {"x": SECRET},
                   {"geometry": "paths", "Geometry": "outline"}):
        with pytest.raises(ValueError):
            fv.figma_params_or_raise(params)
    assert fv.figma_params_or_raise(
        {"geometry": "paths", "depth": 2}) == {
            "geometry": "paths", "depth": 2}
    for data in ({"api_key": SECRET}, {"message": SECRET},
                 {"nested": [{"note": SECRET}]}):
        with pytest.raises(ValueError):
            fv.figma_body_or_raise(data)
    assert fv.figma_body_or_raise(
        {"passcode": SECRET, "message": "hi"}) is not None


def test_evil_tamper_and_webhook_rows():
    class EvilStr(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("alice")

    ad, calls = _adapter(ret={"name": "x"})
    with pytest.raises(ValueError):
        ad.get_file(EvilStr("zzz"))
    assert calls == []
    assert fv.figma_text_value("\ue000admin") == ""
    ad2, _ = _adapter(ret={"name": "x"})
    ad2._cached_files = "abc"
    assert ad2.get_file("k1").key == "k1"
    ad3, _ = _adapter(ret={"id": "w1"})
    ad3._webhook_endpoints = "abc"
    assert ad3.delete_webhook("w1") is True
    ad4, _ = _adapter(ret={"webhooks": [
        {"id": "w1", "team_id": "OTHER",
         "event_type": "FILE_UPDATE",
         "endpoint": "https://example.com/h"},
        {"id": "w1", "team_id": "t1",
         "event_type": "FILE_UPDATE",
         "endpoint": "https://example.com/h"},
        {"id": "w1", "team_id": "t1",
         "event_type": "FILE_UPDATE",
         "endpoint": "https://example.com/h"}]})
    hooks = ad4.list_webhooks("t1")
    assert [(w.id, w.team_id) for w in hooks] == [("w1", "t1")]
