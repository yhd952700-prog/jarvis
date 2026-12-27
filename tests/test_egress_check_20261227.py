"""egress-check 20261227 guards: runtime egress target shapes fail-closed."""
import ipaddress
import socket

import pytest

from src.ai import net_guard as ng


@pytest.fixture
def fake_dns(monkeypatch):
    mapping = {}

    def _fake(host, port, family=0, type=0, proto=0, flags=0):
        ip = mapping[host]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]

    monkeypatch.setattr(socket, "getaddrinfo", _fake)
    ng._PIN_STATE.pins = {}
    return mapping


def test_permit_flags_only_exact_true(fake_dns, monkeypatch):
    fake_dns["127.0.0.1"] = "127.0.0.1"
    for bad in ("false", 1, "yes", ["x"]):
        with pytest.raises(ng.RuntimeTargetRejected):
            ng.assert_safe_runtime_target(
                "https://127.0.0.1:9999", allow_loopback=bad)
    ng.assert_safe_runtime_target(
        "https://127.0.0.1:9999", allow_loopback=True)
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://192.168.1.5:11434")
    fake_dns["192.168.1.5"] = "192.168.1.5"
    with pytest.raises(ng.RuntimeTargetRejected):
        ng.assert_safe_runtime_target(
            "http://192.168.1.5:11434", allow_private_service="false")
    ng.assert_safe_runtime_target(
        "http://192.168.1.5:11434", allow_private_service=True)


def test_garbage_url_and_context_neutral(fake_dns):
    class Evil(str):
        def strip(self, *a):
            raise RuntimeError("SECRETX")

    for bad in ({"api_key": "SECRETX"}, 123, Evil("https://example.com"),
                "https://example.com/" + "a" * 20000,
                "https://exa mple.com"):
        with pytest.raises(ng.RuntimeTargetRejected) as exc:
            ng.assert_safe_runtime_target(bad)
        assert "SECRETX" not in str(exc.value)
    with pytest.raises(ng.RuntimeTargetRejected) as exc:
        ng.assert_safe_runtime_target(
            "ftp://example.com", context={"api_key": "SECRETX"})
    assert "SECRETX" not in str(exc.value)
    with pytest.raises(ng.RuntimeTargetRejected) as exc:
        ng.assert_safe_runtime_target(
            "ftp://example.com", context="x\nFAKELOG")
    assert "\n" not in str(exc.value)
    # exact empty / None keep legacy no-op
    ng.assert_safe_runtime_target("")
    ng.assert_safe_runtime_target(None)


def test_local_targets_garbage_and_loopback_forms():
    for fn in (ng.is_loopback_target, ng.is_local_inference_port,
               ng.is_local_ollama, ng.is_local_service_target):
        assert fn({"api_key": "SECRETX"}) is False
        assert fn(123) is False
    assert ng.is_loopback_target("https://foo.localhost:9999") is True
    assert ng.is_loopback_target("https://2130706433:9999") is True
    assert ng.request_uses_proxy(
        "https://foo.localhost:9999",
        explicit_proxy="http://proxy.example:8080") is False
    assert ng.request_uses_proxy(
        "https://2130706433:9999",
        explicit_proxy="http://proxy.example:8080") is False


def test_pin_garbage_and_tampered_state(fake_dns):
    ng.pin_validated_resolution("example.com", ["1.2.3.4"])  # no crash
    assert ng._live_pin_entries("example.com") is None
    ng.pin_validated_resolution({"api_key": "SECRETX"},
                                [ipaddress.ip_address("1.2.3.4")])
    assert ng._live_pin_entries({"api_key": "SECRETX"}) is None
    ng._PIN_STATE.pins = {"example.com": "garbage"}
    assert ng._live_pin_entries("example.com") is None
    ng._PIN_STATE.pins = {"example.com": ("999", [(999, "SECRETX")])}
    assert ng._live_pin_entries("example.com") is None
    ng._PIN_STATE.pins = {"example.com": (9e18, [(socket.AF_INET, "999.1.1.1")])}
    assert ng._live_pin_entries("example.com") is None
    ng.pin_validated_resolution(
        "example.com", [ipaddress.ip_address("93.184.216.34")])
    assert ng._live_pin_entries("example.com") == [
        (socket.AF_INET, "93.184.216.34")]


def test_garbage_dns_infos_rejected(monkeypatch):
    ng._PIN_STATE.pins = {}
    for infos in ([("x",)], "garbage", [], [(2, 1, 6, "", ("SECRETX", 443))]):
        monkeypatch.setattr(socket, "getaddrinfo",
                            lambda *a, _i=infos, **k: _i)
        with pytest.raises(ng.RuntimeTargetRejected) as exc:
            ng.assert_safe_runtime_target("https://example.com")
        assert "SECRETX" not in str(exc.value)


def test_research_toggle_strict_bool():
    from pydantic import ValidationError

    from src.gateway.networks import ResearchToggle

    assert ResearchToggle(enabled=True).enabled is True
    assert ResearchToggle(enabled=False).enabled is False
    for bad in (1, 0, "yes", "on", "true", "false"):
        with pytest.raises(ValidationError):
            ResearchToggle(enabled=bad)
