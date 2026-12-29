"""Chrome DevTools MCP audit guard (2026-12-29).

Lesson: its network tools return Cookie/Set-Cookie headers to the
model unless --redactNetworkHeaders is opted in; a request to make
redaction the default was closed not-planned. Jarvis verdict:
sensitive network headers are redacted by default in the sole
browser authority, shadow spellings included, and garbage input
refuses (None) instead of passing through unredacted.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.browser_value import judged_network_headers  # noqa: E402


def test_sensitive_headers_redacted_by_default():
    out = judged_network_headers({
        "Cookie": "session=abc",
        "Set-Cookie": "id=1; HttpOnly",
        "Authorization": "Bearer xyz",
        "Content-Type": "text/html",
    })
    assert out["Cookie"] == "[redacted]"
    assert out["Set-Cookie"] == "[redacted]"
    assert out["Authorization"] == "[redacted]"
    assert out["Content-Type"] == "text/html"


def test_shadow_spellings_redacted():
    out = judged_network_headers({
        "c00kie": "a",
        "X-Api-Key": "k",
        "ｃｏｏｋｉｅ": "b",
        "Proxy_Authorization": "p",
        "x-auth-token": "t",
    })
    assert set(out.values()) == {"[redacted]"}


def test_garbage_refuses_never_passes_through():
    assert judged_network_headers(None) is None
    assert judged_network_headers([("Cookie", "a")]) is None
    assert judged_network_headers({1: "a"}) is None
    assert judged_network_headers({"Cookie": 123}) is None
    assert judged_network_headers({"Bad\x00Name": "a"}) is None


def test_bounds_and_empty():
    assert judged_network_headers({}) == {}
    big = {f"X-H-{i}": "v" for i in range(501)}
    assert judged_network_headers(big) is None
    assert judged_network_headers({"X-Long": "v" * 8193}) is None
