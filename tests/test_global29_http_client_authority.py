"""global29 B16: remaining requests clusters converge onto httpx single exit.

Clusters: ai/providers (Ollama + OpenAI-compatible mixin, incl. streaming),
ai/model_discovery, voice/providers, tasks/webpush. Equivalence points
pinned against old ``requests`` behaviour:

* ``allow_redirects=False`` surfaces stay no-redirect (SSRF guard);
* ``proxies={"http": None, "https": None}`` surfaces stay direct
  (``trust_env=False``), env-proxy surfaces keep reading the environment;
* streaming responses expose ``iter_lines``/``close``/``status_code`` and
  closing the response releases the client;
* timeout exceptions classify as ``timeout`` (not ``unreachable``);
* multipart ``files=``/form ``data=`` (voice STT) and raw ``content=``
  (webpush body) pass through unchanged.
"""

from __future__ import annotations

import ast
from pathlib import Path

import httpx
import pytest

REPO = Path(__file__).resolve().parents[1]
MIGRATED = [
    "src/ai/providers.py",
    "src/ai/model_discovery.py",
    "src/voice/providers.py",
    "src/tasks/webpush.py",
    "src/common/link_header.py",
]


def test_migrated_files_have_no_requests_surface():
    for rel in MIGRATED:
        tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert all(
                    a.name.split(".")[0] != "requests" for a in node.names
                ), rel
            if isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] != "requests", rel
            if isinstance(node, ast.Name):
                assert node.id != "requests", rel


def test_http_request_no_redirect_and_raw_content():
    from src.common.http_client import http_request

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(302, headers={"Location": "/elsewhere"})

    resp = http_request(
        "POST",
        "http://example.test/push",
        headers={"TTL": "86400"},
        content=b"\x00\x01body",
        follow_redirects=False,
        transport=httpx.MockTransport(handler),
    )
    assert resp.status_code == 302
    assert len(seen) == 1
    assert seen[0].content == b"\x00\x01body"


def test_http_request_form_and_files_passthrough():
    from src.common.http_client import http_request

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"text": "hi"})

    resp = http_request(
        "POST",
        "http://example.test/audio/transcriptions",
        data={"model": "whisper-1", "language": "zh"},
        files={"file": ("recording.webm", b"audio-bytes")},
        trust_env=False,
        transport=httpx.MockTransport(handler),
    )
    assert resp.json() == {"text": "hi"}
    body = seen[0].content
    assert b"whisper-1" in body
    assert b"audio-bytes" in body
    assert b"recording.webm" in body


def test_http_stream_lines_close_and_status():
    from src.common.http_client import http_stream

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, content=b'{"message":{"content":"a"}}\n{"done":true}\n'
        )

    with http_stream(
        "POST",
        "http://example.test/api/chat",
        json={"stream": True},
        follow_redirects=False,
        trust_env=False,
        transport=httpx.MockTransport(handler),
    ) as resp:
        assert resp.status_code == 200
        lines = [line for line in resp.iter_lines() if line]
    assert lines[0].startswith('{"message"')
    assert lines[-1] == '{"done":true}'


def test_http_stream_error_status_visible_before_read():
    from src.common.http_client import http_stream

    with http_stream(
        "POST",
        "http://example.test/api/chat",
        json={},
        transport=httpx.MockTransport(
            lambda r: httpx.Response(500, json={"error": "boom"})
        ),
    ) as resp:
        assert resp.status_code == 500
        resp.read()
        assert resp.json() == {"error": "boom"}


def test_provider_timeout_classification_httpx():
    from src.ai.providers import _requests_exception_error

    req = httpx.Request("POST", "http://example.test/")
    timeout = _requests_exception_error(
        "X ", httpx.ReadTimeout("slow", request=req)
    )
    assert timeout.upstream_kind == "timeout"
    connect_timeout = _requests_exception_error(
        "X ", httpx.ConnectTimeout("slow", request=req)
    )
    assert connect_timeout.upstream_kind == "timeout"
    unreachable = _requests_exception_error(
        "X ", httpx.ConnectError("down", request=req)
    )
    assert unreachable.upstream_kind == "unreachable"
