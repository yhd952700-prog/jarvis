"""csrf-check 20261228 guard: no-Origin write must not ignore
Referer / Sec-Fetch-Site cross-site signals (gateway never read
Referer; same-site and shadow spellings passed)."""
from pathlib import Path

from src.common.csrf_value import csrf_write_rejected, sec_fetch_cross_site
from src.common.websocket_value import websocket_handshake_allowed

HOST = "127.0.0.1:19052"


def test_evil_referer_no_origin_rejected():
    assert csrf_write_rejected(
        "POST", None, "https://evil.example/attack", None, HOST)
    assert csrf_write_rejected(
        "POST", "", "https://evil.example/", None, HOST)
    assert csrf_write_rejected(
        "POST", None, "http://127.0.0.1:19052@evil.example/", None, HOST)
    assert csrf_write_rejected(
        "POST", None, "not a url", None, HOST)
    # local client / same-origin referer still allowed
    assert not csrf_write_rejected("POST", None, None, None, HOST)
    assert not csrf_write_rejected(
        "POST", None, "http://127.0.0.1:19052/console", "same-origin", HOST)
    assert not csrf_write_rejected(
        "POST", None, "https://127.0.0.1:19052/console", None, HOST)


def test_sec_fetch_same_site_and_shadow_rejected():
    for value in ("cross-site", "same-site", "ｃｒｏｓｓ-site",
                  "cross\u200b-site", "SAME-SITE", "garbage"):
        assert csrf_write_rejected("POST", None, None, value, HOST), value
        assert sec_fetch_cross_site(value), value
    for value in (None, "", "same-origin", "none"):
        assert not csrf_write_rejected("POST", None, None, value, HOST)
        assert not sec_fetch_cross_site(value)


def test_origin_allowlist_and_safe_methods_preserved():
    # trusted cross-origin app: cross-site signals are legitimate
    assert not csrf_write_rejected(
        "POST", "https://trusted.example", "https://trusted.example/app",
        "cross-site", HOST, origin_allowlisted=True)
    assert csrf_write_rejected(
        "POST", "https://evil.example", None, None, HOST)
    assert csrf_write_rejected(
        "POST", "null", None, None, HOST)
    assert not csrf_write_rejected(
        "GET", None, "https://evil.example/", "cross-site", HOST)
    # evil method subclass / garbage method fail-closed on signals
    class Evil(str):
        def strip(self, *a):
            return "GET"
    assert csrf_write_rejected(
        Evil("POST"), None, "https://evil.example/", None, HOST)
    assert csrf_write_rejected(
        "BREW", None, None, "cross-site", HOST)


def test_websocket_and_gateway_wiring():
    assert not websocket_handshake_allowed(None, HOST, "same-site")
    assert not websocket_handshake_allowed(None, HOST, "ｃｒｏｓｓ-site")
    assert websocket_handshake_allowed(None, HOST, None)
    assert websocket_handshake_allowed(None, HOST, "same-origin")
    main = Path("src/gateway/main.py").read_text(encoding="utf-8")
    assert "csrf_write_rejected" in main
    assert '"referer"' in main  # duplicate Referer conflict-checked
