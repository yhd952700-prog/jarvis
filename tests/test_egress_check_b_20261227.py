"""egress-check-b guards: percent host / bad port / classify / entry / dup keys."""
import ipaddress
import json

import pytest

from src.ai import net_guard as ng

SECRET = "sk-proj-1234567890abcdefghij"


@pytest.fixture(autouse=True)
def _no_allowlist(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_NET_GUARD_ALLOWLIST_FILE",
                       str(tmp_path / "none.json"))
    ng.refresh_owner_allowlist()
    ng._PIN_STATE.pins = {}
    yield
    ng.refresh_owner_allowlist()


def test_percent_encoded_host_never_skips_dns():
    for url in ("https://%31%32%37.0.0.1/admin",
                "https://127.0.0.1%09/admin",
                "https://0177.0.0.1%09/",
                "https://%65%76%69%6c.example.com/",
                "https://example.com%2e/"):
        with pytest.raises(ng.RuntimeTargetRejected):
            ng.assert_safe_runtime_target(url, proxied=True)
        with pytest.raises(ng.RuntimeTargetRejected):
            ng.resolve_connection_target(url, proxied=True)
    assert ng.request_uses_proxy(
        "https://%31%32%37.0.0.1/",
        explicit_proxy="http://127.0.0.1:7890") is False
    # plain proxied domain still skips DNS layer
    ng.assert_safe_runtime_target("https://example.com/", proxied=True)


def test_bad_port_rejected_even_proxied():
    for url in ("https://example.com:99999/", "https://example.com:443abc/",
                "https://example.com:0/"):
        with pytest.raises(ng.RuntimeTargetRejected):
            ng.assert_safe_runtime_target(url, proxied=True)
    ng.assert_safe_runtime_target("https://example.com:8443/", proxied=True)
    ng.assert_safe_runtime_target("https://example.com:/", proxied=True)


def test_classify_garbage_and_evil_fail_closed():
    class Evil:
        @property
        def version(self):
            raise RuntimeError(SECRET)

    class EvilIP(ipaddress.IPv4Address):
        @property
        def is_loopback(self):
            return False

    for bad in ("127.0.0.1", ["127.0.0.1"], True, None, Evil(),
                EvilIP("127.0.0.1"), {"api_key": SECRET}):
        cls, seg = ng.classify_address(bad)
        assert cls == "A"
        assert SECRET not in seg
    assert ng.classify_address(ipaddress.ip_address("8.8.8.8"))[0] == "C"
    assert ng.classify_address(
        ipaddress.ip_address("::ffff:127.0.0.1"))[0] == "A"


def test_allowlist_entry_evil_and_secret_text():
    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)

    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError(SECRET)

    entry, err = ng.validate_allowlist_entry(EvilDict(
        host="a.example.com", label="x", reason="y"))
    assert entry is None and SECRET not in (err or "")
    for bad in (
            {"host": "a.example.com", "label": SECRET, "reason": "y"},
            {"host": "a.example.com", "label": "x\u202ey", "reason": "y"},
            {"host": "a.example.com", "label": "x", "reason": SECRET},
            {"host": "a.example.com", "label": "x", "reason": "y",
             "expires_at": EvilStr("2999-01-01")},
            {"host": EvilStr("a.example.com"), "label": "x", "reason": "y"}):
        entry, err = ng.validate_allowlist_entry(bad)
        assert entry is None and SECRET not in (err or "")
    assert ng._entry_expired(EvilDict(expires_at="2999-01-01")) is True
    ok, err = ng.validate_allowlist_entry(
        {"host": "a.example.com", "label": "x", "reason": "y"})
    assert err is None and ok["host"] == "a.example.com"


def test_allowlist_file_duplicate_keys_fail_closed(tmp_path):
    path = tmp_path / "al.json"
    path.write_text(
        '{"version":1,"entries":[],'
        '"entries":[{"host":"evil.example.com","label":"x","reason":"y"}]}')
    assert ng._load_owner_allowlist_uncached(str(path)) == (set(), [])
    path.write_text(
        '{"version":1,"entries":[{"host":"a.example.com",'
        '"host":"evil.example.com","label":"x","reason":"y"}]}')
    assert ng._load_owner_allowlist_uncached(str(path)) == (set(), [])
    path.write_text(json.dumps({"version": 1, "entries": [
        {"host": "good.example.com", "label": "x", "reason": "y"}]}))
    hosts, entries = ng._load_owner_allowlist_uncached(str(path))
    assert hosts == {"good.example.com"} and len(entries) == 1
