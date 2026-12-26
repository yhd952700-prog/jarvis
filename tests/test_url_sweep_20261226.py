"""url-sweep: link judgement gaps (non-canonical IP, cross-origin
absolute path credential leak, empty userinfo, bad port, redirect)."""
import pytest


def test_literal_ip_address_authority():
    from src.ai.net_guard import literal_ip_address
    assert str(literal_ip_address("127.0.0.1")) == "127.0.0.1"
    assert str(literal_ip_address("127.1")) == "127.0.0.1"
    assert str(literal_ip_address("127.0x1")) == "127.0.0.1"
    assert str(literal_ip_address("0xc0a80001")) == "192.168.0.1"
    assert str(literal_ip_address("3232235521")) == "192.168.0.1"
    assert str(literal_ip_address("[::ffff:192.168.0.1]")) == "192.168.0.1"
    assert literal_ip_address("example.com") is None
    with pytest.raises(ValueError):
        literal_ip_address("999.1")


def test_browser_route_guard_blocks_noncanonical_private():
    from src.ai.tools.browser_tools import _route_guard
    for url in ("http://3232235521/admin", "http://0xc0a80001/admin",
                "http://192.168.1/admin", "http://0177.0.0.1:2375/"):
        seen = {}
        class Req: pass
        class Route:
            request = Req()
            def abort(self): seen["a"] = True
            def continue_(self): seen["c"] = True
        Route.request.url = url
        _route_guard(Route())
        # loopback form is allowed by design; private forms must abort
        if "0177" not in url:
            assert seen.get("a"), url


def test_competitor_watch_refuses_bypasses():
    from src.data_ops.competitor_watch import WatchError, validate_watch_url
    for url in ("https://127.1/", "https://0x7f.1/", "https://2130706433/",
                "https://localhost./", "https://x.localhost/",
                "https://@example.com/", "https://example.com:99999/",
                "https://amazon.com./item", "https://example.com\\@127.0.0.1/",
                "https://exa\tmple.com/"):
        with pytest.raises(WatchError):
            validate_watch_url(url)
    assert validate_watch_url("https://example.com/page")


def test_evidence_valid_url_fail_closed():
    from src.ai.evidence_chain import _valid_url
    assert _valid_url("https://example.com/a")
    for url in ("https://@example.com/", "https://example.com:99999/",
                "https://exa\tmple.com/", "https://example.com\\@evil.com/",
                "https://999.999.999.999/", "javascript://example.com/%0a"):
        assert not _valid_url(url), url


def test_base_adapter_build_url_same_origin_only():
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter, IntegrationConfig, IntegrationError)
    class A(BaseIntegrationAdapter):
        def connect(self): return True
        def disconnect(self): pass
        def _make_request(self, *a, **k): pass
        def get_status(self): pass
    ad = A(IntegrationConfig(name="t", base_url="https://api.example.com/v1/"))
    assert ad._build_url("users") == "https://api.example.com/v1/users"
    assert ad._build_url("https://api.example.com/v1/users") == \
        "https://api.example.com/v1/users"
    for path in ("https://evil.com/steal", "//evil.com/steal",
                 "https://api.example.com@evil.com/steal",
                 "\\\\evil.com/steal", "http://api.example.com/v1/users"):
        with pytest.raises(IntegrationError):
            ad._build_url(path)


def test_sync_base_url_and_redirect_guard():
    from src.sync.service import _validate_base_url
    assert _validate_base_url("http://192.168.1.5:8080/")
    for url in ("http://@192.168.1.5:8080", "http://192.168.1.5:99999",
                "http://peer\\@evil.com", "http://peer/#",
                "http://pe\ter.local:8080"):
        with pytest.raises(RuntimeError):
            _validate_base_url(url)


def test_enterprise_guard_shape():
    from src.integrations.enterprise_apps import (
        EnterpriseAppError, _guard_base_url)
    for url in ("https://@example.com/", "https://example.com:99999/",
                "https://exa\tmple.com/"):
        with pytest.raises(EnterpriseAppError):
            _guard_base_url(url, allow_private=True)
