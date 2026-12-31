"""referer-check 20261228 guard: Referer residual shapes.

WS handshake ignored Referer entirely (no-Origin + evil Referer
allowed while HTTP write rejects); NBSP/ideographic shadow-empty
Referer/Origin/Sec-Fetch read absent (BOM/ZWSP rejected);
same-origin Referer with Cf / secret / split-secret in path or
query passed (only host secret judged); gateway duplicate
conflict list missed the ``referrer`` spelling.
"""
from pathlib import Path

from src.common.csrf_value import csrf_write_rejected, sec_fetch_cross_site
from src.common.relay_value import origin_is_own
from src.common.websocket_value import websocket_handshake_allowed

HOST = "127.0.0.1:19052"
OWN = "http://127.0.0.1:19052/console"


def test_websocket_referer_cross_site_rejected():
    assert not websocket_handshake_allowed(
        None, HOST, None, referer="https://evil.example/attack")
    assert not websocket_handshake_allowed(
        None, HOST, "same-origin", referer="not a url")
    assert not websocket_handshake_allowed(
        None, HOST, None, referer="http://127.0.0.1:19052@evil.example/")
    # referrer spelling is the same signal, not a bypass
    assert not websocket_handshake_allowed(
        None, HOST, None, referrer="https://evil.example/")
    assert csrf_write_rejected(
        "POST", None, OWN, None, HOST,
        referrer="https://evil.example/")
    # own / absent referer and allowlisted origin preserved
    assert websocket_handshake_allowed(None, HOST, None, referer=OWN)
    assert websocket_handshake_allowed(None, HOST, None)
    assert websocket_handshake_allowed(
        "https://trusted.example", HOST, "cross-site",
        referer="https://trusted.example/app", allowlisted=True)


def test_shadow_empty_signals_not_absent():
    for value in ("\u00a0", "\u3000", "\u2007", "\u202f", "\ufeff",
                  "\u200b"):
        assert csrf_write_rejected("POST", None, value, None, HOST), value
        assert csrf_write_rejected("POST", value, None, None, HOST), value
        assert sec_fetch_cross_site(value), value
        assert not origin_is_own([], [HOST], [], [value]), value
        assert not origin_is_own([], [HOST], [value], []), value
    # plain OWS / absent stays absent (local client)
    for value in (None, "", "  ", "\t"):
        assert not csrf_write_rejected("POST", None, value, None, HOST)
        assert not sec_fetch_cross_site(value)
    assert origin_is_own([], [HOST], [], ["  "])


def test_referer_secret_and_cf_path_rejected():
    secret = "sk-" + "a" * 40
    for value in (
            f"http://127.0.0.1:19052/{secret}",
            f"http://127.0.0.1:19052/?k={secret}",
            "http://127.0.0.1:19052/?k=s.k-" + "a" * 40,
            "http://127.0.0.1:19052/con\u200bsole",
            "http://127.0.0.1:19052/\u00a0"):
        assert csrf_write_rejected("POST", None, value, None, HOST), value
        assert not origin_is_own([], [HOST], [], [value]), value
    # legitimate own referer preserved (incl. non-Latin path)
    for value in (OWN, "https://127.0.0.1:19052/console",
                  "http://127.0.0.1:19052/café",
                  "http://127.0.0.1:19052/控制台?tab=1"):
        assert not csrf_write_rejected("POST", None, value, None, HOST)


def test_gateway_referrer_spelling_wiring():
    main = Path("src/gateway/main.py").read_text(encoding="utf-8")
    assert '"referrer"' in main  # duplicate referrer conflict-checked
    assert 'headers.get("referer")' in main
    # WS handshake receives the Referer signal too
    ws_block = main.split("websocket_handshake_allowed(")[1][:400]
    assert "referer" in ws_block
