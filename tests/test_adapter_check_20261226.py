"""adapter-check 2026-12-26 守卫：适配器基类残留。

integration-check 已覆盖 registry/approval_gate/config+status
框架面；本批查 base_adapter 本体残留（config 地址/凭据、
error 形状、状态身份、探活/断开声明、call_bool 假成功、
build_url/auth/log、限流重试、path-json、写方法描述符绕门）。
登记 docs/ADAPTER-CHECK-20261226.md。
"""
from __future__ import annotations

import hashlib
import hmac
import io
import json

import pytest

from src.integrations import base_adapter as ba
from src.integrations.base_adapter import (
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    RateLimitError,
    RateLimitState,
)


class _Fake(BaseIntegrationAdapter):
    def connect(self):
        return True

    def get_status(self):
        return self._build_status()

    def _token(self):
        return "false"


def _fake(**kw):
    kw.setdefault("name", "x")
    kw.setdefault("base_url", "https://e.example/api")
    return _Fake(IntegrationConfig(**kw))


def test_config_base_url_credentials_extra():
    for bad in ("javascript:alert(1)", "file:///etc/passwd",
                "https://user:pass@e.example",
                "https://e.example/?token=SECRET",
                "https://e.example/#frag", "not a url",
                "https://e.example/\u202eevil"):
        with pytest.raises(ValueError):
            IntegrationConfig(name="x", base_url=bad)
    assert IntegrationConfig(name="x", base_url="").base_url == ""
    with pytest.raises(ValueError):
        IntegrationConfig(name="x", base_url="https://e.example",
                          api_key="ab\u202ecd ef")
    extra = {"a": [1], "nested": {"b": [2]}}
    cfg = IntegrationConfig(name="x", base_url="https://e.example",
                            extra=extra)
    extra["a"].append(9)
    extra["nested"]["b"].append(9)
    assert cfg.extra == {"a": [1], "nested": {"b": [2]}}
    state = RateLimitState(requests_this_minute="3",
                           minute_window_start="x",
                           retry_after=float("inf"))
    assert state.requests_this_minute == 0
    assert state.minute_window_start == 0.0
    assert state.retry_after == 0.0
    with pytest.raises(TypeError):
        _Fake(None)  # type: ignore[arg-type]


def test_error_shapes_cleaned():
    err = IntegrationError(["token=SECRET"], status_code="false",
                           response_body="token=SECRET" * 500,
                           adapter_name=["x"])
    assert "SECRET" not in str(err)
    assert err.status_code is None
    assert "SECRET" not in (err.response_body or "")
    assert len(err.response_body or "") <= 4000
    assert err.adapter_name is None
    ok = IntegrationError("Something failed", status_code=500,
                          response_body='{"error": "fail"}',
                          adapter_name="test")
    assert str(ok) == "Something failed"
    assert ok.response_body == '{"error": "fail"}'
    assert RateLimitError("x", retry_after=True).retry_after == 0.0
    assert RateLimitError("x", retry_after="5").retry_after == 0.0
    assert RateLimitError("x", retry_after=30.5).retry_after == 30.5


def test_status_identity_disconnect_probe():
    a = _fake()
    a._status = "connected"  # type: ignore[assignment]
    assert a.is_connected() is False
    assert "disconnected" in repr(a) or "error" in repr(a)
    status = a._build_status()
    assert status.is_connected is False
    assert status.status is not ConnectionStatus.CONNECTED

    class _D(_Fake):
        _disconnect_label = ["SECRET"]  # type: ignore[assignment]
        _disconnect_resets = {"_session": ["shared"],
                              "_cache": {"k": [1]}}

    d = _D(IntegrationConfig(name="d", base_url="https://e.example"))
    d._connected_at = 123.0
    assert d.disconnect() is True
    assert d._connected_at is None
    d._session.append("mut")
    d._cache["k"].append(9)
    d2 = _D(IntegrationConfig(name="d", base_url="https://e.example"))
    d2.disconnect()
    assert d2._session == ["shared"]
    assert d2._cache == {"k": [1]}

    a = _fake()
    with pytest.raises(IntegrationError):
        a._connect_via_token()
    assert a.is_connected() is False
    assert a._test_connection_via_token() is False
    a._status = ConnectionStatus.CONNECTED
    assert a._probe_connection(lambda: 0) is False
    assert a._probe_connection(lambda: 0.0) is False
    assert a._probe_connection(lambda: []) is True

    class _P(_Fake):
        _probe_via_token = "false"  # type: ignore[assignment]
        _probe_args = ("GET", "/me")
        _probe_key = "id"

        def _api_call(self, *args, **kw):
            return {"id": 0}

    p = _P(IntegrationConfig(name="p", base_url="https://e.example"))
    p._status = ConnectionStatus.CONNECTED
    assert p.test_connection() is False


def test_call_bool_and_hmac():
    a = _fake()
    a._api_call = lambda *x, **k: {"ok": False, "error": "no"}
    assert a._call_bool("DELETE", "/x") is False
    a._api_call = lambda *x, **k: False
    assert a._call_bool("DELETE", "/x") is False
    a._api_call = lambda *x, **k: "false"
    assert a._call_bool("DELETE", "/x") is False
    a._api_call = lambda *x, **k: {}
    assert a._call_bool("DELETE", "/x") is True
    sig = hmac.new(b"s", b"body", hashlib.sha256).hexdigest()
    verify = BaseIntegrationAdapter._verify_hmac_hex
    assert verify(b"body", sig, "s") is True
    assert verify("body", sig.upper(), b"s") is True
    assert verify("body", "sha256=" + sig, "s") is True
    assert verify("body", sig, "") is False
    assert verify(["body"], sig, "s") is False


def test_build_url_and_auth_headers():
    a = _fake()
    for bad in (b"/me", ["/me"], 42, "/me#frag",
                "/%2e%2e%2fadmin", "/..;/admin", "/%2e%2e/admin"):
        with pytest.raises(IntegrationError):
            a._build_url(bad)  # type: ignore[arg-type]
    assert a._build_url("me") == "https://e.example/api/me"
    assert a._build_url("") == "https://e.example/api/"
    a.config.base_url = ["https://e.example"]  # type: ignore[assignment]
    with pytest.raises(IntegrationError):
        a._build_url("me")

    a = _fake(auth_type=AuthType.API_KEY, api_key="k")
    a.config.api_key = ["SECRET"]  # type: ignore[assignment]
    assert a._get_auth_headers() == {}
    with pytest.raises(Exception):
        a._validate_credentials()
    a = _fake(auth_type=AuthType.BASIC_AUTH)
    assert a._get_auth_headers() == {}
    a = _fake(auth_type=AuthType.BEARER_TOKEN, access_token="t")
    a.config.access_token = "tok\r\nX-Evil: 1"
    assert a._get_auth_headers() == {}
    a = _fake()
    a.config.auth_type = "none"  # type: ignore[assignment]
    with pytest.raises(Exception):
        a._validate_credentials()


def test_log_handle_status_repr_garbage(caplog):
    a = _fake()
    with caplog.at_level("DEBUG"):
        a._log_request("GET\nFAKE",
                       "https://e.example/me?token=SECRET",
                       {"X-Api-Key-2": "SECRET2",
                        "Api-Key": "SECRET3",
                        "X-Auth-Token": "SECRET4", 42: "v"},
                       {"password": "hunter2"})
        a._log_response("GET", "https://e.example/?token=SECRET",
                        "200", b"token=SECRET")  # type: ignore[arg-type]
    text = caplog.text
    for secret in ("SECRET", "SECRET2", "SECRET3", "SECRET4",
                   "hunter2"):
        assert secret not in text
    assert "\nFAKE" not in text
    err = a._handle_error(["token=SECRET"], status_code="false",
                          response_body="token=SECRET")
    assert "SECRET" not in str(err)
    assert "SECRET" not in str(a._last_error)
    a._connected_at = "yesterday"  # type: ignore[assignment]
    assert a._build_status().uptime_seconds == 0.0
    a._status = ["connected"]  # type: ignore[assignment]
    assert "error" in repr(a) or "disconnected" in repr(a)


def test_rate_retry_cooldown_path_json(monkeypatch):
    import time as _time

    a = _fake(auth_type=AuthType.API_KEY, api_key="k")
    a._rate_limit.minute_window_start = _time.time()
    a._rate_limit.requests_this_minute = "3"  # type: ignore[assignment]
    a._check_rate_limit()
    a._mark_request()
    assert a._rate_limit.requests_this_minute == 1
    a._rate_limit.retry_after = "9999999999"  # type: ignore[assignment]
    a._check_rate_limit()
    a._mark_request()
    assert a._set_rate_limit_cooldown(True) == 0.0
    assert a._set_rate_limit_cooldown("5", global_limit="false") == 0.0  # type: ignore[arg-type]
    assert not hasattr(a, "_global_rate_limit")

    def raiser():
        err = RateLimitError("x", retry_after=0)
        err.retry_after = "5"  # type: ignore[assignment]
        raise err

    a.config.max_retries = 0
    with pytest.raises(RateLimitError):
        a._call_with_rate_limit_retry(raiser, _retry_count="x")  # type: ignore[arg-type]

    seen = {}

    class _Resp(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_open(req, timeout=None):
        seen["url"] = req.full_url
        seen["method"] = req.get_method()
        seen["data"] = req.data
        return _Resp(json.dumps({"ok": True}).encode())

    monkeypatch.setattr(ba, "credential_safe_urlopen", fake_open)
    a = _fake(auth_type=AuthType.BEARER_TOKEN, access_token="t")
    out = a._path_json_api_call(
        "/me?x=1", params={"q": ["a", "b"]}, data={},
        http_method="post", label="x", rate_limit_retry_after=1)
    assert out == {"ok": True}
    assert seen["method"] == "POST"
    assert seen["data"] == b"{}"
    assert "x=1&q=a&q=b" in seen["url"]
    with pytest.raises(IntegrationError):
        a._path_json_api_call(
            "/me", http_method=["GET"], label="x",  # type: ignore[arg-type]
            rate_limit_retry_after=1)

    def bad_open(req, timeout=None):
        return _Resp(b"not json")

    monkeypatch.setattr(ba, "credential_safe_urlopen", bad_open)
    with pytest.raises(IntegrationError):
        a._path_json_api_call("/me", label="x",
                              rate_limit_retry_after=1)


def test_write_descriptor_methods_gated():
    from src.integrations.approval_gate import ApprovalRequiredError
    from src.integrations.write_registry import write_methods_of

    class _W(_Fake):
        @staticmethod
        def delete_static():
            return "deleted"

        @classmethod
        def create_class(cls):
            return "created"

    assert "delete_static" in write_methods_of(_W)
    assert "create_class" in write_methods_of(_W)
    w = _W(IntegrationConfig(name="w", base_url="https://e.example"))
    with pytest.raises(ApprovalRequiredError):
        w.delete_static()
    with pytest.raises(ApprovalRequiredError):
        _W.create_class()
    with pytest.raises(TypeError):
        w.set_central_approval_gate("false")
    w.set_central_approval_gate(None)
