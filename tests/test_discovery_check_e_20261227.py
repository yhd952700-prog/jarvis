"""Discovery-check e guard: embedded-IPv4 host forms, invisible
shadow spellings, hex-word hostnames, invisible-inserted key echo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.discovery_value import (
    display_name_or_none, host_class_or_none, model_id_or_none,
    numeric_host_ok, protocol_or_empty, string_set_or_empty,
)
from src.model_hub.discovery import discover_models


def _transport(payload, sent):
    def send(method, url, **kw):
        sent.append(url)
        return type("R", (), {"status_code": 200, "json_data": payload})()
    return send


def test_embedded_ipv4_hosts_classified_by_embedded_address():
    # NAT64 well-known prefix embedding metadata/private/loopback
    # read "public" and passed the private-literal gate.
    assert host_class_or_none("http://[64:ff9b::a9fe:a9fe]/") == "private"
    assert host_class_or_none("http://[64:ff9b::c0a8:101]/") == "private"
    assert host_class_or_none("http://[64:ff9b::7f00:1]/") == "loopback"
    assert host_class_or_none("http://[64:ff9b::808:808]/") == "public"
    # IPv4-compatible and IPv4-mapped spellings classify the same
    # as the embedded address, loopback included.
    assert host_class_or_none("http://[::127.0.0.1]/") == "loopback"
    assert host_class_or_none("http://[::192.168.1.1]/") == "private"
    assert host_class_or_none("http://[::ffff:127.0.0.1]/") == "loopback"
    assert host_class_or_none("http://[::ffff:8.8.8.8]/") == "public"
    sent = []
    r = discover_models(
        protocol="openai_chat",
        base_url="http://[64:ff9b::a9fe:a9fe]:11434",
        api_key="sk-testkey123456", validate_target=None,
        transport=_transport({"data": [{"id": "m1"}]}, sent))
    assert not sent and r["error"]["code"] == "ssrf_blocked"


def test_invisible_shadow_spellings_rejected_or_folded():
    assert display_name_or_none("GPT\u2028Pro") is None
    assert display_name_or_none("GPT\u034f") is None
    assert display_name_or_none("\u0301") is None
    assert display_name_or_none("GPT\u00a0Pro") == "GPT Pro"
    assert display_name_or_none("\u2764\ufe0f GPT") == "\u2764\ufe0f GPT"
    assert protocol_or_empty("openai\u2028chat") == ""
    assert protocol_or_empty("openai\u034f_chat") == ""
    assert string_set_or_empty(
        ["clip\u034f", "cafe\u0301", "caf\u00e9"]) == {"caf\u00e9"}
    # NFD/NFC model ids are one identity; NBSP shadow id rejected.
    assert model_id_or_none("cafe\u0301-1") == "caf\u00e9-1"
    assert model_id_or_none("gpt\u00a04") is None
    sent = []
    r = discover_models(
        protocol="openai_chat", base_url="https://example.com",
        validate_target=None,
        transport=_transport({"data": [
            {"id": "cafe\u0301-1"}, {"id": "caf\u00e9-1"}]}, sent))
    assert [m["upstream_model_id"] for m in r["models"]] == ["caf\u00e9-1"]


def test_hex_word_hostnames_are_names_numeric_garbage_fails_closed():
    # Bare hex-letter labels are DNS names, not inet_aton numbers:
    # cafe/deadbeef/abc123 read private and were refused.
    for host in ("cafe", "deadbeef", "abc123", "123abc"):
        assert numeric_host_ok(host) is True, host
        assert host_class_or_none(f"http://{host}/") == "public", host
    for host in ("999.1.1.1", "1.2.3.4.5", "4294967296", "0xzz"):
        assert numeric_host_ok(host) is False, host
        assert host_class_or_none(f"http://{host}/") == "private", host
    assert numeric_host_ok("127.0.0.1") is True
    assert numeric_host_ok("0.0.0.0") is True


def test_invisible_inserted_key_echo_redacted():
    key = "mykey123456"
    for ins in ("\u200b", "\u034f", "\u2028", "\u2029", "\ufe0f"):
        sent = []

        def send(method, url, **kw):
            sent.append(url)
            return type("R", (), {
                "status_code": 401,
                "json_data": {"error": {
                    "message": f"bad {key[:5]}{ins}{key[5:]} end"}}})()

        r = discover_models(
            protocol="openai_chat", base_url="https://example.com",
            api_key=key, validate_target=None, transport=send)
        message = r["error"]["message"]
        assert key not in message, repr(ins)
        assert key[:5] not in message and key[5:] not in message, repr(ins)


def test_gemini_method_case_variant_judged():
    sent = []
    r = discover_models(
        protocol="gemini_generate", base_url="https://example.com",
        validate_target=None,
        transport=_transport({"models": [{
            "name": "models/gemini-x",
            "supportedGenerationMethods": ["GenerateContent"]}]}, sent))
    assert r["models"][0]["capabilities"]["text"] is True
