"""figma-check 20261227 守卫：Figma 残留面判定。

登记 docs/FIGMA-CHECK-20261227.md。离线 stub urlopen/_api_call，
不发真请求；写面 stub 审批门。
"""
import hashlib
import hmac
import math
import time

import pytest

import src.integrations.figma_adapter as figma_mod
from src.integrations.base_adapter import (
    IntegrationConfig, IntegrationError,
)
from src.integrations.figma_adapter import (
    FigmaAdapter, FigmaNodeType, FigmaWebhookEvent,
)


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, base_url=""):
    ad = FigmaAdapter(IntegrationConfig(
        name="figma", base_url=base_url, access_token="tok"))
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def _real_adapter(monkeypatch, body=b'{"id":"u1"}', status=200):
    ad = FigmaAdapter(IntegrationConfig(
        name="figma", base_url="", access_token="tok"))
    ad.set_central_approval_gate(_Gate())
    seen = {}

    class Resp:
        def __init__(self):
            self.status = status

        def read(self, n=-1):
            return body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_open(req, timeout=None):
        seen["url"] = req.full_url
        seen["headers"] = dict(req.headers)
        seen["data"] = req.data
        seen["timeout"] = timeout
        return Resp()

    monkeypatch.setattr(
        figma_mod, "credential_safe_urlopen", fake_open)
    return ad, seen


def test_base_url_only_figma_https():
    for bad in ("https://evil.example/v1",
                "http://api.figma.com/v1",
                "https://api.figma.com.evil.example/v1",
                "https://api.figma.com:8443/v1",
                "https://api.figma.com/other",
                "https://user:pw@api.figma.com/v1"):
        with pytest.raises(ValueError):
            FigmaAdapter(IntegrationConfig(
                name="figma", base_url=bad, access_token="tok"))
    for good in ("", "https://api.figma.com",
                 "https://api.figma.com/v1",
                 "https://api.figma.com/v1/"):
        ad, _ = _adapter(base_url=good)
        assert ad.config.base_url.startswith(
            "https://api.figma.com")


def test_tampered_config_never_sends_token(monkeypatch):
    ad, seen = _real_adapter(monkeypatch)
    ad.config.base_url = "https://evil.example/v1"
    with pytest.raises((ValueError, IntegrationError)):
        ad._api_call("me")
    assert seen == {}
    ad2, seen2 = _real_adapter(monkeypatch)
    ad2.config.access_token = {"api_key": "SECRET"}
    ad2.config.api_key = None
    with pytest.raises((ValueError, IntegrationError)):
        ad2._api_call("me")
    assert seen2 == {}


def test_err_envelope_no_fake_success(monkeypatch):
    for body in (b'{"err":"Not found","status":404}',
                 b'{"error":"nope"}',
                 b'{"status":403,"message":"forbidden"}'):
        ad, _ = _real_adapter(monkeypatch, body=body)
        with pytest.raises(IntegrationError):
            ad._api_call("files/k")
    ad, _ = _real_adapter(
        monkeypatch, body=b'{"id":"w1","status":"ACTIVE"}')
    assert ad._api_call("webhooks")["status"] == "ACTIVE"


def test_response_strict_json(monkeypatch):
    for body in (b'{"id":"u1","id":"attacker"}',
                 b'{"id":NaN}', b'{"x":1e999}',
                 b'{"id":"u1"} trailing'):
        ad, _ = _real_adapter(monkeypatch, body=body)
        with pytest.raises(IntegrationError):
            ad._api_call("me")
    ad, _ = _real_adapter(monkeypatch, body=b'{"id":"u1"}')
    assert ad._api_call("me") == {"id": "u1"}


def test_api_call_params_data_judged(monkeypatch):
    ad, seen = _real_adapter(monkeypatch)
    for kw in ({"params": {"x": {"api_key": "SECRET"}}},
               {"params": {"x": ["a"]}},
               {"params": {1: "a"}},
               {"data": {"x": math.nan}, "http_method": "POST"},
               {"data": {"x": object()}, "http_method": "POST"}):
        with pytest.raises((ValueError, IntegrationError)):
            ad._api_call("me", **kw)
    assert seen == {}
    assert ad._api_call(
        "me", params={"depth": 2, "geometry": "paths"}) == {
            "id": "u1"}
    assert "SECRET" not in seen["url"]


def test_status_tampered_never_rides():
    ad, _ = _adapter()
    ad._handle = {"api_key": "SECRET"}
    ad._user_id = ["x"]
    ad._team_id = {"t": 1}
    ad._cached_files = "abc"
    ad._webhook_endpoints = "abc"
    extra = ad.get_status().extra
    assert "SECRET" not in repr(extra)
    assert extra["user_handle"] in ("", None)
    assert extra["user_id"] is None
    assert extra["team_id"] is None
    assert extra["cached_files"] == 0
    assert extra["webhooks"] == 0


def test_webhook_verify_freshness():
    ad, _ = _adapter()
    body = '{"x":1}'

    def sig(ts):
        return hmac.new(
            b"pass123", f"{ts}\n{body}".encode(),
            hashlib.sha256).hexdigest()

    now = str(int(time.time()))
    assert ad.verify_webhook(body, now, sig(now), "pass123") is True
    for ts in ("1000000000", "not-a-time", "",
               str(int(time.time()) + 100000)):
        assert ad.verify_webhook(
            body, ts, sig(ts), "pass123") is False


def test_webhook_endpoint_and_description_judged():
    ad, calls = _adapter(ret={"id": "w1", "status": "ACTIVE"})
    for ep in ("http://example.com/hook",
               "https://127.0.0.1/hook",
               "https://169.254.169.254/latest",
               "https://localhost/hook",
               "https://example.com/hook#frag",
               "https://[::1]/hook"):
        with pytest.raises(ValueError):
            ad.create_webhook(
                "t1", FigmaWebhookEvent.FILE_UPDATE, ep, "pass123")
    for desc in ([], {}, 0, False, 123):
        with pytest.raises(ValueError):
            ad.create_webhook(
                "t1", FigmaWebhookEvent.FILE_UPDATE,
                "https://example.com/hook", "pass123", desc)
    assert calls == []
    hook = ad.create_webhook(
        "t1", FigmaWebhookEvent.FILE_UPDATE,
        "https://example.com/hook", "pass123", "")
    assert hook.id == "w1"


def test_meta_depth_capped():
    ad, calls = _adapter(ret={"id": "c1", "message": "hi"})
    deep = {}
    cur = deep
    for _ in range(200):
        cur["a"] = {}
        cur = cur["a"]
    with pytest.raises(ValueError):
        ad.post_comment("k1", "hi", client_meta=deep)
    assert calls == []
    ok = ad.post_comment(
        "k1", "hi", client_meta={"x": 1, "y": 2})
    assert ok.id == "c1"


def test_node_type_slice_spelling():
    assert FigmaNodeType.SLICE.value == "SLICE"
    assert FigmaNodeType("SLICE") is FigmaNodeType.SLICE
