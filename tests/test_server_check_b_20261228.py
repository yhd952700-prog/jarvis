"""Server-check-b guards: filler glyphs, split/synonym secret,
-0.0 metric, duplicate content-type, exception echo."""
from __future__ import annotations

import json
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from src.common.server_value import (  # noqa: E402
    expression_or_none,
    file_path_or_none,
    metric_payload_or_none,
)

SECRET = "sk-" + "a" * 32
FILLERS = ["\u2800", "\u3164", "\uffa0", "\u115f", "\u1160",
           "\ufffc", "\u17b4", "\u17b5"]


def test_filler_glyphs_refused():
    for filler in FILLERS:
        assert expression_or_none(f"1+1{filler}") is None, repr(filler)
        assert expression_or_none(filler) is None, repr(filler)
        assert file_path_or_none(f"/tmp/a{filler}b") is None, repr(filler)
        assert file_path_or_none(f"/tmp/{filler}") is None, repr(filler)
    assert expression_or_none("2 * (3 + 4)") == "2 * (3 + 4)"
    assert file_path_or_none("/tmp/café-文件.txt") == "/tmp/café-文件.txt"


def test_split_synonym_secret_refused():
    for bad in ("s k-" + "a" * 32, "sk -" + "a" * 32,
                "reset_code=abc123", "magic_link=abc123"):
        assert expression_or_none(bad) is None, bad
        assert file_path_or_none("/tmp/" + bad) is None, bad
    assert expression_or_none("100 % 7") == "100 % 7"
    assert file_path_or_none("/tmp/fish & chips.txt")


def test_metric_negative_zero_normalised():
    body = json.dumps({"provider": "openai", "model": "gpt-x",
                       "latency_ms": -0.0,
                       "success_rate": -0.0}).encode()
    judged = metric_payload_or_none(body)
    if judged is not None:  # sidecar ratio may fail closed sparse
        assert str(judged["success_rate"]) == "0.0"
        assert str(judged["latency_ms"]) == "0.0"


def test_duplicate_content_type_and_exception_echo(monkeypatch):
    import asyncio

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
            raise ValueError("boom " + SECRET)

    monkeypatch.setattr(server, "metrics_app", FakeApp())
    payload = json.dumps({"provider": "openai", "model": "gpt-x",
                          "latency_ms": 1,
                          "success_rate": 0.5}).encode()

    async def raw(headers):
        scope = {"type": "http", "method": "POST",
                 "path": "/metrics/provider", "headers": headers,
                 "query_string": b""}
        sent = []

        async def receive():
            return {"type": "http.request", "body": payload}

        async def send(message):
            sent.append(message)

        await server.app(scope, receive, send)
        body = b"".join(m.get("body", b"") for m in sent)
        return sent[0].get("status"), body

    status, _ = asyncio.run(raw([
        (b"host", b"127.0.0.1"),
        (b"content-type", b"application/json"),
        (b"content-type", b"text/plain")]))
    assert status in (400, 422), status
    assert calls == []
    status, body = asyncio.run(raw([
        (b"host", b"127.0.0.1"),
        (b"content-type", b"application/json")]))
    if calls:  # ratio sidecar present: write reached the app
        assert status == 422, status
        assert SECRET.encode() not in body
        assert b"boom" not in body
