"""egress-check-d guards: embedded forms / combining secret / pin enum."""
import ipaddress
import socket

import pytest

from src.ai import net_guard as ng
from src.common.admin_value import (
    admin_text_or_none,
    extra_host_items,
    host_text_or_none,
    url_text_or_none,
)

SECRET = "sk-" + "A" * 24


@pytest.fixture(autouse=True)
def _no_allowlist(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_NET_GUARD_ALLOWLIST_FILE",
                       str(tmp_path / "none.json"))
    ng.refresh_owner_allowlist()
    ng._PIN_STATE.pins = {}
    yield
    ng.refresh_owner_allowlist()
    ng._PIN_STATE.pins = {}


def test_embedded_isatap_translated_teredo_classify_by_embedded():
    # ISATAP interface id embedding loopback read class C (global).
    assert ng.classify_address(ipaddress.ip_address(
        "2606:4700:4700::0:5efe:127.0.0.1"))[0] == "A"
    assert ng.classify_address(ipaddress.ip_address(
        "2606:4700:4700::0:5efe:808:808"))[0] == "C"
    # SIIT translated embedding metadata read B (trusted could ride).
    assert ng.classify_address(ipaddress.ip_address(
        "::ffff:0:169.254.169.254"))[0] == "A"
    # Teredo: external IPv4 is low 32 bits XOR all-ones; server IPv4
    # is bits 32-64. Either embedding metadata/private reads A.
    assert ng.classify_address(ipaddress.ip_address(
        "2001:0:0:0:0:0:5601:5601"))[0] == "A"  # external 169.254.169.254
    assert ng.classify_address(ipaddress.ip_address(
        "2001:0:c0a8:101:0:0:808:808"))[0] == "A"  # server 192.168.1.1
    assert ng.is_loopback_target(
        "https://[2606:4700:4700::0:5efe:127.0.0.1]/") is True


def test_admin_text_combining_split_secret_and_no_substance():
    assert admin_text_or_none("sk-\u0301" + "A" * 24, 200) is None
    assert admin_text_or_none("\u0301\u0301", 200) is None
    assert admin_text_or_none("!!!", 200) is None
    assert admin_text_or_none("café 端点", 200) == "café 端点"
    normalized, error = ng.validate_allowlist_entry(
        {"host": "x.example.com", "label": "sk-\u0301" + "A" * 24,
         "reason": "r"})
    assert normalized is None and error


def test_pinned_getaddrinfo_accepts_socketkind_and_judges_flags():
    ng.pin_validated_resolution(
        "pin.example.com", [ipaddress.ip_address("93.184.216.34")])
    # socket.create_connection passes SOCK_STREAM (SocketKind enum).
    results = ng._pinned_getaddrinfo(
        "pin.example.com", 443, 0, socket.SOCK_STREAM, 0, 0)
    assert results[0][4] == ("93.184.216.34", 443)
    # Service-name port resolves to the numeric port like the real one.
    results = ng._pinned_getaddrinfo(
        "pin.example.com", "https", socket.AF_INET, 1, 6, 0)
    assert results[0][4] == ("93.184.216.34", 443)
    assert ng._pinned_getaddrinfo(
        "pin.example.com", None, socket.AF_INET, 1, 6, 0)[0][4][1] == 0

    class EvilInt(int):
        def __eq__(self, other):
            raise RuntimeError(SECRET)

        __hash__ = int.__hash__

    for bad_flags in (EvilInt(0), 10 ** 30, -1):
        with pytest.raises(socket.gaierror):
            ng._pinned_getaddrinfo(
                "pin.example.com", 443, socket.AF_INET, 1, 6, bad_flags)


def test_huge_padding_and_extra_hosts_bounded():
    assert host_text_or_none(" " * 100000 + "api.openai.com") is None
    assert url_text_or_none(
        " " * 100000 + "https://example.com") is None
    assert host_text_or_none(" api.openai.com ") == "api.openai.com"
    big = {f"h{i}.example.com" for i in range(5000)}
    assert len(extra_host_items(big)) == 1000


def test_local_inference_scheme_and_empty_userinfo():
    assert ng.is_local_inference_port("ftp://127.0.0.1:11434") is False
    assert ng.is_local_inference_port("http://127.0.0.1:11434") is True
    for url in ("https://@example.com/", "https://:@example.com/"):
        with pytest.raises(ng.RuntimeTargetRejected):
            ng.assert_safe_runtime_target(url, proxied=True)
    ng.assert_safe_runtime_target("https://example.com/", proxied=True)
