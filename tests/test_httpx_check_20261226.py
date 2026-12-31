"""httpx-check 2026-12-26 守卫（探针先实证）。

单出口此前不判形状：timeout=None 无限挂、NaN/inf/负数/bool/
巨值照收，空 method 照发，ftp/userinfo URL 照发，头 CRLF/坏名/
重复 Authorization 合并照发，params NaN 照发，transport 垃圾
迟崩。多处生产面直用 httpx.Client/get/post 绕过单出口。
登记 docs/HTTPX-CHECK-20261226.md。
"""
import pytest

httpx = pytest.importorskip("httpx")


def _mt(seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(200, json={"ok": True})
    return httpx.MockTransport(handler)


def test_timeout_garbage_never_hangs():
    from src.common.http_client import httpx_client

    for bad in (None, float("nan"), float("inf"), -1, 0, "20", True,
                [], 1e18, httpx.Timeout(None),
                httpx.Timeout(connect=5, read=None, write=5, pool=5)):
        with pytest.raises((ValueError, TypeError)):
            httpx_client(_mt(), timeout=bad, trust_env=False)
    with httpx_client(_mt(), timeout=httpx.Timeout(5),
                      trust_env=False) as client:
        assert client.timeout.connect == 5


def test_method_url_shape_judged():
    from src.common.http_client import http_request

    for method, url in ((["GET"], "https://example.com/"),
                        ("", "https://example.com/"),
                        ("GE T", "https://example.com/"),
                        ("GET", ["https://example.com/"]),
                        ("GET", ""),
                        ("GET", "ftp://example.com/"),
                        ("GET", "https://user:secret@example.com/"),
                        ("GET", "https://example.com:99999/"),
                        ("GET", "https://exa mple.com/")):
        with pytest.raises((ValueError, TypeError)):
            http_request(method, url, transport=_mt(), trust_env=False)
    seen = []
    resp = http_request("get", "https://example.com/x",
                        transport=_mt(seen), trust_env=False)
    assert resp.status_code == 200 and seen[0].method == "GET"


def test_headers_judged_no_merge_no_crlf():
    from src.common.http_client import http_request

    for headers in ("X-A: 1", {"X-A": 123}, {"Bad Name": "v"},
                    {"X-A": "a\r\nInjected: 1"},
                    {"Authorization": "a", "authorization": "b"},
                    [("X-A", "1"), ("x-a", "2")]):
        with pytest.raises((ValueError, TypeError)):
            http_request("GET", "https://example.com/", headers=headers,
                         transport=_mt(), trust_env=False)
    seen = []
    http_request("GET", "https://example.com/",
                 headers={"Authorization": "a", "authorization": "a"},
                 transport=_mt(seen), trust_env=False)
    assert seen[0].headers["authorization"] == "a"


def test_params_and_body_shape_judged():
    from src.common.http_client import http_request

    for kw in ({"params": "a=1"}, {"params": {"a": None}},
               {"params": {"a": float("nan")}},
               {"params": {"a": float("inf")}},
               {"content": 123}, {"data": 123},
               {"json": {"a": float("nan")}}):
        with pytest.raises((ValueError, TypeError)):
            http_request("GET", "https://example.com/", transport=_mt(),
                         trust_env=False, **kw)


def test_transport_and_client_options_judged():
    from src.common.http_client import httpx_client

    with pytest.raises((ValueError, TypeError)):
        httpx_client(object(), trust_env=False)
    with pytest.raises((ValueError, TypeError)):
        httpx_client(_mt(), trust_env=False, auth=("user", 123))
    with pytest.raises((ValueError, TypeError)):
        httpx_client(_mt(), trust_env=False,
                     base_url="ftp://example.com")
    with httpx_client(_mt(), trust_env=False, auth=("u", "p"),
                      base_url="https://example.com/api",
                      headers={"X-A": "1"}) as client:
        resp = client.get("/x")
        assert resp.status_code == 200


def test_direct_httpx_surfaces_use_single_exit():
    from pathlib import Path

    repo = Path(__file__).resolve().parents[1]
    for rel in ("src/ai/channels.py", "src/x/client.py",
                "src/kernels/network/__init__.py",
                "src/integrations/google_sheets_adapter.py",
                "src/integrations/meta_social_adapter.py",
                "src/media/providers.py",
                "src/gateway/be_suggest_c.py",
                "src/gateway/models.py",
                "src/adapters/mcp/mcp_adapter.py"):
        text = (repo / rel).read_text(encoding="utf-8")
        for needle in ("httpx.Client(", "httpx.get(", "httpx.post("):
            assert needle not in text, (rel, needle)
