"""Server-check 2026-12-28 guards.

Legacy metrics server (src/api/server.py) had no Host/CSRF gate,
exposed /docs+/openapi.json, and accepted duplicate JSON keys /
extra fields / unbounded provider text on an unauthenticated
write route. Reference MCP server returned inf/nan as a
calculation result, echoed exception text, and echoed raw
secret/control paths. Judgement lives in
src/common/server_value.py (sole authority); Host parsing and
CSRF judgement delegate to http_headers/csrf_value.
"""
from __future__ import annotations

import json
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from src.common.server_value import (  # noqa: E402
    calculation_result_or_none,
    expression_or_none,
    file_path_or_none,
    legacy_host_allowed,
    metric_payload_or_none,
)

SECRET = "sk-" + "a" * 32


def test_legacy_host_loopback_only():
    for good in ("127.0.0.1", "127.0.0.1:8080", "localhost",
                 "LocalHost:5173", "localhost.", "[::1]", "[::1]:9000",
                 "ｌｏｃａｌｈｏｓｔ"):  # IDN 归一同一身份，网关同口径
        assert legacy_host_allowed(good), good
    for bad in ("evil.example.com", "evil.example.com:8080",
                "testserver", "0.0.0.0", "127.1", "0177.0.0.1",
                "", None, 123, ["127.0.0.1"], "127.0.0.1:bad",
                "user@127.0.0.1", "127.0.0.1/evil"):
        assert not legacy_host_allowed(bad), bad


def test_metric_payload_judged():
    good = json.dumps({"provider": "openai", "model": "gpt-x",
                       "latency_ms": 12.5, "success_rate": 0.9}).encode()
    assert metric_payload_or_none(good) == {
        "provider": "openai", "model": "gpt-x",
        "latency_ms": 12.5, "success_rate": 0.9}
    bad_bodies = [
        b'{"provider":"p","provider":"q","model":"m",'
        b'"latency_ms":1,"success_rate":0.5}',  # duplicate key
        json.dumps({"provider": "p", "model": "m", "latency_ms": 1,
                    "success_rate": 0.5, "admin": True}).encode(),
        json.dumps({"provider": "p", "model": "m",
                    "latency_ms": 1}).encode(),  # missing field
        b'{"provider":"p","model":"m","latency_ms":1e999,'
        b'"success_rate":0.5}',  # inf
        b'{"provider":"p","model":"m","latency_ms":NaN,'
        b'"success_rate":0.5}',
        json.dumps({"provider": "p", "model": "m", "latency_ms": True,
                    "success_rate": 0.5}).encode(),
        json.dumps({"provider": "p", "model": "m", "latency_ms": "1",
                    "success_rate": 0.5}).encode(),
        json.dumps({"provider": "x" * 100000, "model": "m",
                    "latency_ms": 1, "success_rate": 0.5}).encode(),
        json.dumps({"provider": SECRET, "model": "m",
                    "latency_ms": 1, "success_rate": 0.5}).encode(),
        json.dumps({"provider": "p", "model": "m", "latency_ms": -1,
                    "success_rate": 0.5}).encode(),
        json.dumps({"provider": "p", "model": "m", "latency_ms": 1,
                    "success_rate": 1.5}).encode(),
        b"[]", b"not json", b"", "text", None, 123,
        b'{"provider":"p","model":"m","latency_ms":1,'
        b'"success_rate":0.5}' + b" " * 70000,
    ]
    for body in bad_bodies:
        assert metric_payload_or_none(body) is None, body[:60]


def test_calculation_judged():
    assert expression_or_none("2 * (3 + 4)") == "2 * (3 + 4)"
    for bad in ("", "   ", "1+" * 1000 + "1", "1\n+2", "1\x00+2",
                SECRET, None, 123, ["1+1"], "1\u202e+2"):
        assert expression_or_none(bad) is None, repr(bad)[:40]
    assert calculation_result_or_none(7.0) == "7"
    assert calculation_result_or_none(-0.0) == "0"
    assert calculation_result_or_none(0.5) == "0.5"
    for bad in (float("inf"), float("-inf"), float("nan"), True,
                "7", None, [7], 10 ** 400):
        assert calculation_result_or_none(bad) is None, repr(bad)[:40]


def test_file_path_judged():
    assert file_path_or_none("/tmp/café-文件.txt") == "/tmp/café-文件.txt"
    assert file_path_or_none("relative/path.txt") == "relative/path.txt"
    for bad in ("", "   ", "a\x00b", "/tmp/a\nb", "/tmp/" + SECRET,
                "/tmp/\ue000x", "/tmp/a\u202eb", "x" * 5000,
                None, 123, ["/tmp"]):
        assert file_path_or_none(bad) is None, repr(bad)[:40]


def test_legacy_server_gates_and_no_docs(monkeypatch):
    from fastapi.testclient import TestClient

    from src.api import server

    calls = []

    class FakeApp:
        def health(self):
            return {"status": "ok"}

        def ready(self):
            return {"status": "ready"}

        def list_metrics(self, limit=10):
            return {"count": 0, "items": []}

        def record_metric(self, **kwargs):
            calls.append(kwargs)
            return {"status": "recorded", "metric": kwargs}

    monkeypatch.setattr(server, "metrics_app", FakeApp())
    client = TestClient(server.app, raise_server_exceptions=False)
    loopback = {"host": "127.0.0.1"}
    assert client.get("/health", headers=loopback).status_code == 200
    assert client.get(
        "/health", headers={"host": "evil.example.com"}).status_code == 400
    payload = {"provider": "p", "model": "m",
               "latency_ms": 1, "success_rate": 0.5}
    assert client.post("/metrics/provider", json=payload,
                       headers=loopback).status_code == 200
    assert len(calls) == 1
    cross = dict(loopback, origin="https://evil.example.com")
    assert client.post("/metrics/provider", json=payload,
                       headers=cross).status_code == 403
    assert len(calls) == 1
    dup = client.post(
        "/metrics/provider",
        content=b'{"provider":"p","provider":"q","model":"m",'
                b'"latency_ms":1,"success_rate":0.5}',
        headers=dict(loopback, **{"content-type": "application/json"}))
    assert dup.status_code == 422
    assert len(calls) == 1
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path, headers=loopback).status_code == 404, path


def test_reference_server_consumes_authority():
    from pathlib import Path

    source = Path("src/mcp_client/reference_server.py").read_text(
        encoding="utf-8")
    assert "server_value" in source
    assert "expression_or_none" in source
    assert "calculation_result_or_none" in source
    assert "file_path_or_none" in source
    assert "{exc}" not in source  # exception text never echoed
