"""Discovery-check d guard: alternate IP/localhost forms, secret
display/model shapes, giant timeout, encoded key echo, bad ports."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.discovery_value import (
    display_name_or_none, protocol_or_empty, string_set_or_empty,
)
from src.common.provider_value import (
    base_url_or_none, database_url_for_display, latency_ms_or_none,
    price_or_none, timeout_or_none,
)
from src.model_hub.discovery import discover_models

SECRET = "sk-" + "a" * 40


def _transport(payload, sent):
    def send(method, url, **kw):
        sent.append(url)
        return type("R", (), {"status_code": 200, "json_data": payload})()
    return send


def test_private_alternate_forms_blocked_loopback_forms_classified():
    payload = {"data": [{"id": "m1"}]}
    for host in ("3232235521", "2852039166", "192.168.1", "10.1",
                 "172.16.1", "0xc0a80001", "030052000001", "192.168.0.1.",
                 "999.1.1.1"):
        sent = []
        r = discover_models(
            protocol="openai_chat", base_url=f"http://{host}:11434",
            api_key="sk-testkey123456", provider_type="openai",
            transport=_transport(payload, sent), validate_target=None)
        assert not sent, host
        # Numeric garbage (999.1.1.1) is refused even earlier as
        # invalid_config by base-URL judgement; both fail closed
        # before any credential is sent (discovery-check-f).
        expected = "invalid_config" if host == "999.1.1.1" \
            else "ssrf_blocked"
        assert r["error"]["code"] == expected, host
    # Alternate loopback spellings are the owner's explicit local
    # endpoint, same as 127.0.0.1: classified loopback, not private.
    for host in ("2130706433", "0x7f000001", "0177.0.0.1", "127.1",
                 "localhost.", "sub.localhost", "127.0.0.1."):
        sent = []
        r = discover_models(
            protocol="openai_chat", base_url=f"http://{host}:11434",
            api_key="sk-testkey123456", provider_type="openai",
            transport=_transport(payload, sent), validate_target=None)
        assert sent and r["error"] is None, host


def test_giant_numeric_never_crashes():
    assert timeout_or_none(10 ** 400) is None
    assert latency_ms_or_none(10 ** 400) is None
    assert price_or_none(10 ** 400) is None
    assert timeout_or_none(5) == 5.0
    sent = []
    r = discover_models(
        protocol="ollama", base_url="http://127.0.0.1:11434",
        timeout=10 ** 400, validate_target=None,
        transport=_transport({"models": []}, sent))
    assert r["error"] is None and sent


def test_secret_and_unbounded_shapes_rejected():
    assert display_name_or_none(SECRET) is None
    assert display_name_or_none(" " * 200000 + "Name") is None
    assert display_name_or_none("Real Name") == "Real Name"
    assert protocol_or_empty(SECRET) == ""
    assert protocol_or_empty(" " * 200000 + "ollama") == ""
    assert protocol_or_empty(" Ollama ") == "ollama"
    got = string_set_or_empty([" clip ", "x" * 200000, SECRET, "generateContent"])
    assert got == {"clip", "generateContent"}


def test_secret_model_rows_skipped_capability_variants_judged():
    sent = []
    r = discover_models(
        protocol="ollama", base_url="http://127.0.0.1:11434",
        validate_target=None,
        transport=_transport({"models": [
            {"name": "llava", "details": {"families": [" CLIP "]}},
            {"name": SECRET, "details": {}},
        ]}, sent))
    assert [m["upstream_model_id"] for m in r["models"]] == ["llava"]
    assert r["models"][0]["capabilities"]["vision"] is True

    r = discover_models(
        protocol="gemini_generate", base_url="https://example.com",
        validate_target=None,
        transport=_transport({"models": [{
            "name": "models/gemini-x", "displayName": SECRET,
            "supportedGenerationMethods": ["generateContent "]}]}, []))
    assert r["models"][0]["display_name"] == "gemini-x"
    assert r["models"][0]["capabilities"]["text"] is True


def test_encoded_key_echo_and_bad_ports():
    key = "sk-live+abc/def=="
    sent = []

    def send(method, url, **kw):
        sent.append(url)
        return type("R", (), {
            "status_code": 401,
            "json_data": {"error": {"message":
                "bad key sk-live%2babc%2Fdef%3D%3d rejected"}}})()

    r = discover_models(
        protocol="openai_chat", base_url="https://example.com",
        api_key=key, provider_type="openai", transport=send,
        validate_target=None)
    assert "sk-live" not in r["error"]["message"]
    assert "%2b" not in r["error"]["message"].lower()

    for base in ("https://example.com:99999", "https://example.com:0",
                 "https://example.com:abc"):
        assert base_url_or_none(base) is None, base
        sent.clear()
        r = discover_models(
            protocol="openai_chat", base_url=base,
            transport=_transport({"data": []}, sent),
            validate_target=None)
        assert not sent and r["error"]["code"] == "invalid_config"
    assert base_url_or_none("https://example.com:8443/v1")
    assert database_url_for_display("postgres://h:99999/db") == ""
