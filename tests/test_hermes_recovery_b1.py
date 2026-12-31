"""Hermes B1 管道负测：reason/hints 挂载、本地覆写同步、unknown 不编造。"""
import pytest
from src.ai.providers import (
    ProviderHTTPError, _neutralize_http_error, _raise_embedded_upstream_error,
    _raise_invalid_response, _raise_upstream_http, _requests_exception_error,
)


class Resp:
    def __init__(self, status, text):
        self.status_code = status; self.text = text; self.headers = {}


def test_waf_403_reason_no_rotate():
    with pytest.raises(ProviderHTTPError) as e:
        _raise_upstream_http("x", Resp(403, "not available in your region"))
    assert e.value.upstream_reason == "region_blocked"
    assert e.value.upstream_hints["should_rotate_credential"] is False
    assert e.value.upstream_hints["should_fallback"] is True


def test_billing_rotate_fallback_embedded():
    with pytest.raises(ProviderHTTPError) as e:
        _raise_embedded_upstream_error("x", {"error": "insufficient_quota"}, status=402)
    assert e.value.upstream_reason == "billing"
    assert e.value.upstream_hints["should_rotate_credential"] is True
    assert e.value.upstream_hints["should_fallback"] is True


def test_hints_copy_isolated_and_default_unknown():
    h = {"retryable": True}
    err = ProviderHTTPError("m", upstream_hints=h); h["retryable"] = False
    assert err.upstream_hints["retryable"] is True
    assert set(err.upstream_hints) == {"retryable", "should_compress",
        "should_rotate_credential", "should_fallback"}
    assert ProviderHTTPError("m").upstream_reason == "unknown"
    assert not any(ProviderHTTPError("m").upstream_hints.values())


def test_local_unreachable_override_clears_hints():
    class E(Exception):
        status_code = 502
    with pytest.raises(ProviderHTTPError) as e:
        _neutralize_http_error(E("insufficient_quota"), "x", local_target=True)
    assert e.value.upstream_kind == "local_unreachable"
    assert e.value.upstream_reason == "unknown"
    assert not any(e.value.upstream_hints.values())


def test_html_redirect_override_fallback_only():
    class E(Exception):
        status_code = 403
        body = "<html>login</html>"
    with pytest.raises(ProviderHTTPError) as e:
        _neutralize_http_error(E("x"), "x")
    assert e.value.upstream_kind == "redirect_blocked"
    assert e.value.upstream_reason == "upstream_blocked"
    assert e.value.upstream_hints["should_fallback"] is True
    assert e.value.upstream_hints["should_rotate_credential"] is False


def test_local_construction_points():
    import httpx
    err = _requests_exception_error("x", httpx.ReadTimeout("t"))
    assert err.upstream_reason == "timeout" and err.upstream_hints["retryable"]
    with pytest.raises(ProviderHTTPError) as e:
        _raise_invalid_response("x", kind="redirect_blocked")
    assert e.value.upstream_reason == "upstream_blocked"
    with pytest.raises(ProviderHTTPError) as e2:
        _raise_invalid_response("x")
    assert e2.value.upstream_reason == "invalid_response"
