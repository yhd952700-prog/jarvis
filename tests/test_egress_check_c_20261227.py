"""egress-check-c guards: embedded IPv4 / internal proxied / pin / shadow."""
import ipaddress
import socket
import time

import pytest

from src.ai import net_guard as ng
from src.common.admin_value import admin_text_or_none, pin_record_entries_or_none

SECRET = "sk-" + "A" * 30


@pytest.fixture(autouse=True)
def _no_allowlist(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_NET_GUARD_ALLOWLIST_FILE",
                       str(tmp_path / "none.json"))
    ng.refresh_owner_allowlist()
    ng._PIN_STATE.pins = {}
    yield
    ng.refresh_owner_allowlist()
    ng._PIN_STATE.pins = {}


def test_embedded_ipv4_classifies_by_embedded():
    for text in ("64:ff9b::a9fe:a9fe", "64:ff9b:1::a9fe:a9fe",
                 "2002:a9fe:a9fe::1", "::127.0.0.1", "64:ff9b::c0a8:101"):
        assert ng.classify_address(ipaddress.ip_address(text))[0] == "A", text
    assert ng.classify_address(
        ipaddress.ip_address("64:ff9b::808:808"))[0] == "C"
    assert ng.classify_address(
        ipaddress.ip_address("64:ff9b::6440:101"))[0] == "B"  # 100.64.1.1
    assert ng.is_loopback_target("https://[64:ff9b::7f00:1]/") is True
    assert ng.request_uses_proxy(
        "https://[64:ff9b::7f00:1]/",
        explicit_proxy="http://127.0.0.1:7890") is False


def test_trusted_dns_embedded_metadata_rejected(monkeypatch):
    def fake(host, port, proto=0):
        return [(socket.AF_INET6, socket.SOCK_STREAM, 6, "",
                 ("64:ff9b::a9fe:a9fe", port, 0, 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake)
    with pytest.raises(ng.RuntimeTargetRejected):
        ng.assert_safe_runtime_target("https://api.openai.com/v1")
    assert ng._live_pin_entries("api.openai.com") is None


def test_proxied_malformed_and_internal_hosts_rejected():
    for url in ("https://example..com/", "https://-bad-.example.com/",
                "https://exa_mple.com/", "https://.example.com/",
                "https://intranet/", "https://metadata.google.internal/",
                "https://instance-data/", "https://foo.local/",
                "https://foo.lan/", "https://foo.home.arpa/",
                "https://foo.onion/", "https://example.com\u200b/"):
        with pytest.raises(ng.RuntimeTargetRejected):
            ng.assert_safe_runtime_target(url, proxied=True)
    ng.assert_safe_runtime_target("https://example.com/", proxied=True)
    # Owner/caller explicitly trusting an internal name may proxy it.
    ng.assert_safe_runtime_target(
        "https://foo.local/", proxied=True, allowlist=["foo.local"])


def test_empty_pin_never_overwrites_and_tampered_record_judged():
    ng.pin_validated_resolution(
        "example.com", [ipaddress.ip_address("93.184.216.34")])
    ng.pin_validated_resolution("example.com", [])
    assert ng._live_pin_entries("example.com") == [
        (socket.AF_INET, "93.184.216.34")]

    class EvilInt(int):
        def __eq__(self, other):
            raise RuntimeError(SECRET)

        __hash__ = int.__hash__

    now = time.monotonic()
    assert pin_record_entries_or_none(
        (now + 60, [(EvilInt(2), "1.2.3.4")]), now) is None
    assert pin_record_entries_or_none((9e18, [(2, "1.2.3.4")]), now) is None
    assert pin_record_entries_or_none(
        (now + 60, [(2, "1.2.3.4"), (2, "1.2.3.4")]), now) == [
        (2, "1.2.3.4")]
    with pytest.raises(socket.gaierror):
        ng._pinned_getaddrinfo("example.com", 443, family=EvilInt(2))
    with pytest.raises(socket.gaierror):
        ng._pinned_getaddrinfo("example.com", SECRET)
    # egress-check-d: service-name port resolves numeric like system.
    assert ng._pinned_getaddrinfo("example.com", "https")[0][4][1] == 443


def test_admin_text_shadow_and_split_secret():
    for bad in (SECRET, "sk- " + "A" * 30, "sk-\u00a0" + "A" * 30,
                "x\u200by", "x\u2060y", "x\ufe0fy", "x\u034fy",
                "x\U000e0041y", "x\ufdd0y"):
        assert admin_text_or_none(bad, 200) is None, repr(bad)
    assert admin_text_or_none("家庭 ❤️", 200) == "家庭 ❤️"
    assert admin_text_or_none("می\u200cخواهم", 200) is not None
    entry, err = ng.validate_allowlist_entry(
        {"host": "a.example.com", "label": "sk- " + "A" * 30,
         "reason": "y"})
    assert entry is None and SECRET not in (err or "")
    entry, _ = ng.validate_allowlist_entry(
        {"host": "a\u200b.example.com", "label": "x", "reason": "y"})
    assert entry is None
