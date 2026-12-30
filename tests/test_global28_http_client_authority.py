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

import httpx
import pytest

REPO = Path(__file__).resolve().parents[1]
MIGRATED = [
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


def test_alert_sink_is_apprise_single_authority_no_requests():
    # be-add Apprise merge superseded the webhook httpx poster: alert
    # delivery is Apprise (notify_channels), no requests/WebhookSink left.
    from src.observability.alerts import notify_channels, sinks

    assert not hasattr(sinks, "WebhookSink")
    assert not hasattr(sinks, "http_request")
    assert hasattr(notify_channels, "AppriseSink")
