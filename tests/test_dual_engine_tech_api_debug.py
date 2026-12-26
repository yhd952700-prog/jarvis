"""Api debug judgement TS sole authority (dual318 A)."""
from __future__ import annotations

import httpx
import pytest

import src.dual_engine.tech_api_debug_judgement as contract
from src.tech_ops import api_debug


@pytest.fixture(autouse=True)
def _resident_core(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def _transport(handler):
    return httpx.MockTransport(handler)


def test_loopback_assertions_and_cookie_filter():
    def handler(request):
        return httpx.Response(
            200, json={"ok": True},
            headers={"Set-Cookie": "sid=secret",
                     "X-Trace": "t1"})

    out = api_debug.execute(
        "sp-a",
        {"method": "GET", "url": "http://127.0.0.1:8765/health"},
        expect={"status": 200, "json_path": "ok",
                "json_equals": True, "body_contains": "ok"},
        transport=_transport(handler))
    assert out["assertions_passed"] is True
    assert [a["name"] for a in out["assertions"]] == [
        "status", "json:ok", "body_contains"]
    assert "set-cookie" not in {
        k.lower() for k in out["headers"]}
    assert out["headers"]["x-trace"] == "t1"
    assert out["body_truncated"] is False


def test_refusal_texts_backfilled():
    cases = [
        ("", {"method": "GET", "url": "http://127.0.0.1/"},
         {}, "space_id 必填"),
        ("sp-a", {"method": "FETCH", "url": "http://127.0.0.1/"},
         {}, "不支持的方法: FETCH"),
        ("sp-a", {"method": "GET", "url": "file:///etc/passwd"},
         {}, "只许 http/https URL"),
        ("sp-a",
         {"method": "GET", "url": "http://user:pass@127.0.0.1/"},
         {}, "URL 不许内嵌凭据"),
        ("sp-a", {"method": "GET", "url": "https://evil.example.com/"},
         {}, "目标主机不在白名单: evil.example.com"
             "（仅 localhost 或白名单可调试）"),
    ]
    for space, spec, kwargs, text in cases:
        with pytest.raises(api_debug.ApiDebugError) as err:
            api_debug.execute(
                space, spec,
                transport=_transport(
                    lambda r: httpx.Response(200)), **kwargs)
        assert str(err.value) == text


def test_approval_and_rebinding(monkeypatch):
    spec = {"method": "GET", "url": "https://api.example.com/v1"}
    with pytest.raises(api_debug.ApprovalRequired) as err:
        api_debug.execute(
            "sp-a", spec, allowlist=("api.example.com",),
            transport=_transport(lambda r: httpx.Response(200)))
    assert str(err.value) == "外发调试 api.example.com 须先经审批"
    monkeypatch.setattr(api_debug, "_resolve",
                        lambda host: ["93.184.216.34", "10.1.2.3"])
    with pytest.raises(api_debug.ApiDebugError) as err:
        api_debug.execute(
            "sp-a", spec, allowlist=("api.example.com",),
            approved=True,
            transport=_transport(lambda r: httpx.Response(200)))
    assert str(err.value) == (
        "目标解析到非公网地址，已拒绝: api.example.com")


def test_body_cap_and_assertion_failure():
    out = api_debug.execute(
        "sp-a", {"method": "GET", "url": "http://localhost:9/x"},
        expect={"status": 200, "json_path": "missing.deep",
                "body_contains": "nope"},
        transport=_transport(
            lambda r: httpx.Response(500, text="x" * 70000)))
    assert out["body_truncated"] is True
    assert len(out["body"]) == api_debug.MAX_BODY_BYTES
    assert out["assertions_passed"] is False
    assert [a["passed"] for a in out["assertions"]] == [
        False, False, False]
