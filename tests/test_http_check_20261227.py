"""http-check 2026-12-27 guards: exact/bounded/snapshot shapes."""
import pytest
httpx = pytest.importorskip("httpx")

class ES(str):
    def upper(self): return "DELETE"
class EM(dict):
    def items(self): return [("api_key", "sk-live-1234567890abcdef")]

def _mt(seen=None):
    def handler(request):
        if seen is not None: seen.append(request)
        return httpx.Response(200, json={"ok": True})
    return httpx.MockTransport(handler)

def test_exact_bounded_method_url_timeout():
    from src.common.http_client import http_request, httpx_client
    for method, url in ((ES("GET"), "https://example.com/"),
                        ("A"*100, "https://example.com/"),
                        ("GET", ES("https://example.com/")),
                        ("GET", "https://example.com/\u202eevil"),
                        ("GET", "https://example.com/\ud800"),
                        ("GET", "https://example.com/" + "a"*20000),
                        ("GET", "https://sk-live-1234567890abcdef.example.com/")):
        with pytest.raises((ValueError, TypeError)):
            http_request(method, url, transport=_mt(), trust_env=False)
    duck = type("T", (), {"connect": property(lambda s: 1/0),
                          "read": 1, "write": 1, "pool": 1})()
    with pytest.raises((ValueError, TypeError)):
        httpx_client(_mt(), timeout=duck, trust_env=False)

def test_params_judged_snapshot_no_reread():
    from src.common.http_client import http_request
    seen = []
    with pytest.raises((ValueError, TypeError)):
        http_request("GET", "https://example.com/", params=EM(),
                     transport=_mt(seen), trust_env=False)
    assert seen == []
    for params in ({"q": ES("ok")}, {"q": "\u202eevil"},
                   {"q": 10**5000}, {f"k{i}": i for i in range(2000)},
                   {"q": ["x"]*2000}):
        with pytest.raises((ValueError, TypeError)):
            http_request("GET", "https://example.com/", params=params,
                         transport=_mt(), trust_env=False)
    seen = []
    http_request("GET", "https://example.com/", params={"a": [1, 2]},
                 transport=_mt(seen), trust_env=False)
    assert "a=1&a=2" in str(seen[0].url)

def test_auth_transport_hooks_neutral():
    from src.common.http_client import httpx_client
    for auth in ((ES("u"), "p"), ("u\r\nX: y", "p"), ("", "")):
        with pytest.raises((ValueError, TypeError)):
            httpx_client(_mt(), auth=auth, trust_env=False)
    evil = type("X", (), {
        "handle_request": property(lambda s: 1/0),
        "close": lambda s: None})()
    with pytest.raises((ValueError, TypeError)):
        httpx_client(evil, trust_env=False)

def test_body_judged_snapshot():
    from src.common.http_client import http_request
    for kw in ({"json": EM()}, {"json": {"k": 10**5000}},
               {"json": {"k": ES("v")}}, {"data": EM()},
               {"files": "secret"}, {"content": type("EB", (bytes,), {})(b"x")}):
        with pytest.raises((ValueError, TypeError)):
            http_request("POST", "https://example.com/", transport=_mt(),
                         trust_env=False, **kw)
    seen = []
    http_request("POST", "https://example.com/", json={"a": [1, {"b": "c"}]},
                 transport=_mt(seen), trust_env=False)
    assert seen[0].content == b'{"a":[1,{"b":"c"}]}'
