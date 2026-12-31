"""csrf-check-b 20261228 guard: residual CSRF faces.

Relay write gate ignored the ``referrer`` spelling (gateway/WS/
legacy fixed in referer-check, relay missed; pair POST is local
to the relay so no gateway backstop) and forwarded it upstream;
local-session minting ignored Referer/Referrer/Sec-Fetch-Site;
a2a ``_ws_viewer`` ignored Sec-Fetch/Referer; legacy metrics
guard crashed on malformed ASGI header shapes and scanned
unbounded headers; non-canonical safe-method spellings
(``" GET"``/``"get"``/NBSP-padded) read safe with evil signals.
"""
import asyncio
from pathlib import Path

from src.common.csrf_value import csrf_write_rejected
from src.common.relay_value import origin_is_own, strip_upstream_header

HOST = "127.0.0.1:19052"
OWN = "http://127.0.0.1:19052/console"
EVIL = "https://evil.example/attack"


def test_relay_referrer_spelling_judged_and_stripped():
    assert not origin_is_own([], [HOST], [], [], [EVIL])
    assert not origin_is_own([], [HOST], [], [OWN], [EVIL])
    assert not origin_is_own([], [HOST], [], [], [OWN, EVIL])
    assert origin_is_own([], [HOST], [], [], [OWN])
    assert origin_is_own([], [HOST], [], [], [])
    assert strip_upstream_header("referrer")
    assert strip_upstream_header("Referrer")
    relay = Path("scripts/ops/lan_relay.py").read_text(encoding="utf-8")
    assert 'get_all("referrer")' in relay


def test_noncanonical_safe_method_not_safe():
    for method in (" GET", "GET\t", "get", "Get", "GET\u00a0",
                   "\u3000HEAD", "options"):
        assert csrf_write_rejected(method, None, EVIL, None, HOST), method
        assert csrf_write_rejected(
            method, None, None, "cross-site", HOST), method
    for method in ("GET", "HEAD", "OPTIONS"):
        assert not csrf_write_rejected(
            method, None, EVIL, "cross-site", HOST), method
    # no-signal local client unchanged whatever the spelling
    assert not csrf_write_rejected("get", None, None, None, HOST)


def test_local_session_cross_site_signals_rejected():
    from starlette.requests import Request

    from src.gateway.auth import local_session_allowed

    def req(headers):
        scope = {
            "type": "http", "method": "POST",
            "path": "/v1/auth/local-session",
            "headers": [(k.lower().encode(), v.encode())
                        for k, v in headers],
            "client": ("127.0.0.1", 1234),
        }
        return Request(scope)

    base = [("host", HOST)]
    assert local_session_allowed(req(base))
    assert local_session_allowed(
        req(base + [("origin", "http://127.0.0.1:19052")]))
    assert local_session_allowed(req(base + [("referer", OWN)]))
    for headers in (
            [("referer", EVIL)], [("referrer", EVIL)],
            [("sec-fetch-site", "cross-site")],
            [("sec-fetch-site", "same-site")],
            [("referer", OWN), ("referer", EVIL)],
            [("sec-fetch-site", "same-origin"),
             ("sec-fetch-site", "cross-site")]):
        assert not local_session_allowed(req(base + headers)), headers


def test_ws_viewer_cross_site_signals_rejected():
    a2a = Path("src/gateway/a2a.py").read_text(encoding="utf-8")
    viewer = a2a.split("def _ws_viewer")[1][:2000]
    assert "websocket_handshake_allowed" in viewer
    assert "sec-fetch-site" in viewer
    assert "referrer" in viewer


def test_legacy_guard_malformed_headers_no_crash():
    from src.api.server import _LegacyServerGuard

    async def run(headers):
        sent = []

        async def inner(scope, receive, send):
            sent.append("inner")

        async def recv():
            return {"type": "http.request", "body": b""}

        async def send(message):
            sent.append(message.get("status") or message.get("type"))

        scope = {"type": "http", "method": "POST",
                 "path": "/metrics/provider", "headers": headers}
        await _LegacyServerGuard(inner)(scope, recv, send)
        return sent

    host = (b"host", b"127.0.0.1:9000")
    for headers in (
            [b"host: 127.0.0.1"], [(b"host",)],
            [(b"host", b"127.0.0.1:9000", b"x")],
            {b"host": b"127.0.0.1:9000"}, "host: x",
            [host] + [(b"x-a%d" % i, b"v") for i in range(5000)],
            [host, (b"origin", b"https://evil.example"),
             (b"Origin", b"http://127.0.0.1:9000")]):
        sent = asyncio.run(run(headers))
        assert "inner" not in sent, headers
        assert 400 in sent or 403 in sent, sent
    # same-value duplicate + own origin preserved (gateway口径)
    sent = asyncio.run(run(
        [host, (b"origin", b"http://127.0.0.1:9000"),
         (b"Origin", b"http://127.0.0.1:9000")]))
    assert "inner" in sent
