"""gateway-check g: filler/secret/variant residual shapes."""
from __future__ import annotations

from src.common import gateway_value as g

F = "\u3164"  # Hangul filler
SECRET = "sk-" + "a" * 20
QP_SECRET = "=73k-" + "a" * 20


def test_filler_glyphs_never_ride_labels_paths_or_console():
    assert g.path_label("/api" + F + "/x") == ""
    assert g.path_label("/" + F) == ""
    assert g.field_name_label("na" + F + "me") == ""
    assert g.message_type({"type": "http" + F + ".request"}) == ""
    assert g.console_text("/x" + F) is None
    assert g.console_text("/x\u200e") is None
    assert g.console_text("/x\ufffc") is None
    assert g.log_filename_or_none("/tmp/" + F + "/a.log") is None
    assert g.prefixes_or_default(["/" + F + "api"], ("/d",)) == ("/d",)
    verdict = g.license_verdict_parts(
        {"allowed": True, "status": {"status": "ok" + F, "reason": "fine"}})
    assert verdict[1] == "invalid"
    # Real text keeps.
    assert g.path_label("/café/x") == "/café/x"
    assert g.field_name_label("password") == "password"
    assert g.console_text("/index.html") == "/index.html"


def test_secret_shapes_never_ride_path_license_or_logfile():
    assert g.path_label("/x/" + SECRET) == ""
    assert g.path_label("/x/" + QP_SECRET) == ""
    assert g.path_echo("/x/" + QP_SECRET) == ""
    assert g.path_echo("/x/s k-" + "a" * 20) == ""
    verdict = g.license_verdict_parts(
        {"allowed": False,
         "status": {"status": "expired", "reason": QP_SECRET}})
    assert verdict == (False, "expired", "许可证无效")
    assert g.log_filename_or_none("/tmp/" + QP_SECRET + "/a.log") is None
    assert g.field_name_label(SECRET) == ""
    assert g.path_label("/v1/files") == "/v1/files"


def test_variant_punctuation_is_not_a_second_route():
    assert g.path_label("/api\u2044admin") == ""
    assert g.path_label("/api\uff0fadmin") == ""
    assert g.path_label("/api\u3002admin") == ""
    assert g.prefixes_or_default(["/api\u2044"], ("/d",)) == ("/d",)
    assert g.path_label("/v1/chat") == "/v1/chat"


def test_threshold_shadow_spellings_and_signal_bounds():
    assert g.threshold_or_default("\uff11.\uff15") == 2.0
    assert g.threshold_or_default("1_0") == 2.0
    assert g.threshold_or_default("+1.5") == 2.0
    assert g.threshold_or_default("1.5") == 1.5
    assert g.threshold_or_default(1.5) == 1.5
    assert g.signal_count(10 ** 30) == 2 ** 63 - 1
    assert g.signal_count(5) == 5
    assert repr(g.trust_unit(-0.0)) == "0.0"


def test_transport_endpoint_must_be_a_real_endpoint():
    assert not g.transport_configured(
        {"enabled": True, "endpoint": "javascript:alert(1)"})
    assert not g.transport_configured(
        {"enabled": True, "endpoint": SECRET})
    assert not g.transport_configured(
        {"enabled": True, "endpoint": "https://x" + F})
    assert g.transport_configured(
        {"enabled": True, "endpoint": "https://example.com/hook"})
    assert g.transport_configured(
        {"enabled": True, "endpoint": "wss://example.com/socket"})
