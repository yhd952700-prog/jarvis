"""Websocket-check: cross-site Origin handshake, duplicate
handshake headers, evil shapes (docs/WEBSOCKET-CHECK-20261228.md)."""
from src.common.http_headers import scope_header_conflicts
from src.common.websocket_value import (
    WS_CONFLICT_HEADERS, websocket_handshake_allowed)

HOST = "127.0.0.1:19052"


def test_cross_site_origin_rejected():
    for origin in ("https://evil.example", "http://evil.example:19052",
                   "null", "http://127.0.0.1:9999", "garbage",
                   "http://127.0.0.1:19052@evil.example"):
        assert websocket_handshake_allowed(origin, HOST) is False, origin
    assert websocket_handshake_allowed(
        "http://127.0.0.1:19052", HOST) is True
    assert websocket_handshake_allowed(
        "https://evil.example", HOST, allowlisted=True) is True
    # evil truthy allowlisted never counts
    assert websocket_handshake_allowed(
        "https://evil.example", HOST, allowlisted=1) is False


def test_no_origin_token_client_and_cross_site_fetch():
    assert websocket_handshake_allowed(None, HOST) is True
    assert websocket_handshake_allowed("", HOST) is True
    assert websocket_handshake_allowed(
        None, HOST, "same-origin") is True
    assert websocket_handshake_allowed(
        None, HOST, "cross-site") is False
    assert websocket_handshake_allowed(
        "", HOST, " Cross-Site ") is False


def test_duplicate_handshake_headers_conflict():
    def hdrs(name, a, b):
        return [(b"host", b"127.0.0.1"),
                (name.encode(), a.encode()),
                (name.encode(), b.encode())]
    for name in WS_CONFLICT_HEADERS:
        assert scope_header_conflicts(
            hdrs(name, "a", "b"), WS_CONFLICT_HEADERS), name
        # same-value repeat (proxy) is not a conflict
        assert scope_header_conflicts(
            hdrs(name, "a", "a"), WS_CONFLICT_HEADERS) == (), name


def test_evil_shapes_fail_closed():
    class EvilStr(str):
        def strip(self, *a):
            return "http://127.0.0.1:19052"

    assert websocket_handshake_allowed(EvilStr("x"), HOST) is False
    assert websocket_handshake_allowed(b"http://127.0.0.1:19052",
                                       HOST) is False
    assert websocket_handshake_allowed(None, HOST, EvilStr("x")) is False
    assert websocket_handshake_allowed("x" * 513, HOST) is False
