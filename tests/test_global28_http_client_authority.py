"""global28 B16: HTTP client convergence onto src.common.http_client (httpx).

The four migrated production call sites (pipelines APISource/APISink,
observability WebhookSink, distribution etcd adapter) must not import
``requests`` any more; they go through the single httpx exit. Equivalence
points pinned here against the old ``requests`` behaviour:

* redirects are followed by default (requests default; httpx default is
  NOT to follow, so the single exit must opt in explicitly);
* APISink non-batch ``response.ok`` meant ``status_code < 400`` (a 3xx
  counts as written, a 4xx as failed) -- httpx has no ``.ok``;
* failures stay fail-closed at each caller (PipelineError / swallowed
  webhook / CoordinationUnavailableError), never silently succeed.
"""

from __future__ import annotations

import ast
from pathlib import Path
from unittest.mock import MagicMock

import httpx
import pytest

REPO = Path(__file__).resolve().parents[1]
MIGRATED = [
    "src/pipelines/sources.py",
    "src/pipelines/sinks.py",
    "src/observability/alerts/sinks.py",
    "src/distribution/coordination.py",
]


def test_migrated_files_have_no_requests_surface():
    for rel in MIGRATED:
        tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert all(a.name.split(".")[0] != "requests" for a in node.names), rel
            if isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] != "requests", rel
            if isinstance(node, ast.Name):
                assert node.id != "requests", rel


def test_httpx_client_redirect_default_preserved_and_opt_in():
    from src.common.http_client import httpx_client

    assert httpx_client().follow_redirects is False
    assert httpx_client(follow_redirects=True).follow_redirects is True


def test_http_request_follows_redirects_and_passes_payload():
    from src.common.http_client import http_request

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/start":
            return httpx.Response(302, headers={"Location": "/final"})
        return httpx.Response(200, json={"ok": True})

    resp = http_request(
        "POST",
        "http://example.test/start",
        headers={"X-Test": "1"},
        params={"page": 2},
        json={"a": 1},
        timeout=7,
        transport=httpx.MockTransport(handler),
    )
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}
    assert len(seen) == 2
    assert seen[0].headers["x-test"] == "1"
    assert seen[0].url.params["page"] == "2"
    assert b'"a":1' in seen[0].content.replace(b" ", b"")


def test_http_request_error_status_and_transport_failure_propagate():
    from src.common.http_client import http_request

    resp = http_request(
        "GET",
        "http://example.test/err",
        transport=httpx.MockTransport(lambda r: httpx.Response(500, text="bad")),
    )
    with pytest.raises(httpx.HTTPStatusError):
        resp.raise_for_status()

    def boom(request):
        raise httpx.ConnectError("down", request=request)

    with pytest.raises(httpx.ConnectError):
        http_request(
            "GET", "http://example.test/", transport=httpx.MockTransport(boom)
        )


def test_api_source_and_sink_use_single_exit(monkeypatch):
    import src.pipelines.sinks as sinks_mod
    import src.pipelines.sources as sources_mod
    from src.pipelines import APISink, APISource

    calls = []

    def fake_request(method, url, **kwargs):
        calls.append((method, url, kwargs))
        resp = MagicMock()
        resp.json.return_value = [{"id": 1}]
        resp.content = b"[{}]"
        resp.status_code = 200
        resp.raise_for_status.return_value = None
        return resp

    monkeypatch.setattr(sources_mod, "http_request", fake_request)
    src = APISource(url="http://example.test/api", headers={"A": "b"})
    src.open()
    assert src.read() == [{"id": 1}]
    assert calls[0][0] == "GET"
    assert calls[0][2]["headers"] == {"A": "b"}
    assert calls[0][2]["timeout"] == 30

    monkeypatch.setattr(sinks_mod, "http_request", fake_request)
    sink = APISink(url="http://example.test/collect", batch_mode=True)
    sink.open()
    assert sink.write_batch([{"a": 1}, {"a": 2}]) == 2
    assert calls[-1][2]["json"] == [{"a": 1}, {"a": 2}]


def test_api_sink_non_batch_ok_means_status_below_400(monkeypatch):
    import src.pipelines.sinks as sinks_mod
    from src.pipelines import APISink

    statuses = iter([302, 404, 201])

    def fake_request(method, url, **kwargs):
        resp = MagicMock()
        resp.status_code = next(statuses)
        return resp

    monkeypatch.setattr(sinks_mod, "http_request", fake_request)
    sink = APISink(url="http://example.test/collect", batch_mode=False)
    sink.open()
    assert sink.write_batch([{"a": 1}, {"a": 2}, {"a": 3}]) == 2
    assert sink._stats.records_failed == 1


def test_webhook_sink_default_poster_is_single_exit(monkeypatch):
    from src.observability.alerts import sinks
    from src.observability.alerts.models import Alert, AlertSeverity, AlertType

    calls = []

    def fake_request(method, url, **kwargs):
        calls.append((method, url, kwargs))
        return MagicMock(status_code=204)

    monkeypatch.setattr(sinks, "http_request", fake_request)
    alert = Alert(
        id="a1",
        alert_type=AlertType.CUSTOM,
        name="n",
        severity=AlertSeverity.HIGH,
        message="m",
        source="test",
    )
    sinks.WebhookSink("http://hook.test/x", timeout=3.0).send(alert)
    assert calls[0][0] == "POST"
    assert calls[0][1] == "http://hook.test/x"
    assert calls[0][2]["json"]["id"] == "a1"
    assert calls[0][2]["timeout"] == 3.0


def test_etcd_adapter_uses_httpx_client_and_fails_closed():
    from src.distribution.coordination import (
        CoordinationUnavailableError,
        _EtcdHttpAdapter,
    )

    adapter = _EtcdHttpAdapter("http://127.0.0.1:2379/", connect_timeout=0.5)
    assert isinstance(adapter._client, httpx.Client)
    assert adapter._client.follow_redirects is True
    adapter._client.close()

    class _Gateway:
        def post(self, url, json=None, timeout=None):
            resp = MagicMock()
            resp.status_code = 500
            resp.text = "etcd down"
            return resp

        def close(self):
            pass

    adapter._client = _Gateway()
    assert adapter.ping() is False
    with pytest.raises(CoordinationUnavailableError):
        adapter.get("k")


def test_httpx_client_survives_malformed_no_proxy_env(monkeypatch):
    """requests/urllib tolerate ``NO_PROXY=[::1]``; httpx raises InvalidURL
    while building proxy mounts. The single exit must not crash every
    migrated caller in such an environment (mcp_adapter precedent:
    fall back to a direct, trust_env=False client)."""
    from src.common.http_client import httpx_client

    monkeypatch.setenv("NO_PROXY", "localhost,[::1]")
    monkeypatch.setenv("no_proxy", "localhost,[::1]")
    client = httpx_client(follow_redirects=True)
    try:
        assert client.follow_redirects is True
    finally:
        client.close()
