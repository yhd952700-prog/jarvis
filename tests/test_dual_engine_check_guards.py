"""dual-engine-check guards: protocol/client residual shapes fail closed.

Prior dual batches locked parity/method schemas/wrappers; this batch
covers the residual protocol+client face. Garbage must raise typed
errors or read False, never crash raw, never repr-ride containers
(sensitive fields) into errors, never fake a loopback/port/token.
"""
import json

import pytest

from src.dual_engine.client import SidecarClient
from src.dual_engine.protocol import (
    ErrorCode,
    SidecarError,
    build_request,
    is_loopback_host,
    parse_node_version,
    parse_response,
    require_supported_node,
    sign_request,
    sign_response,
    verify_response_signature,
)

SECRET = "s3cr3t-value"
TOKEN = "x" * 40


def test_loopback_only_literal_string_ip():
    assert is_loopback_host("127.0.0.1") is True
    assert is_loopback_host("::1") is True
    for bad in (2130706433, b"127.0.0.1", {"token": SECRET}, None, True,
                "localhost", "127.0.0.1 ", " 127.0.0.1", "0.0.0.0",
                "192.168.1.1", "", "127.1"):
        assert is_loopback_host(bad) is False


def test_client_identity_shapes_judged():
    ok = SidecarClient("127.0.0.1", 8080, TOKEN)
    assert (ok.host, ok.port) == ("127.0.0.1", 8080)
    assert TOKEN not in repr(ok)
    for host, port, token in (
            (2130706433, 8080, TOKEN), ("127.0.0.1", True, TOKEN),
            ("127.0.0.1", 8080.5, TOKEN), ("127.0.0.1", "8080", TOKEN),
            ("127.0.0.1", 0, TOKEN), ("127.0.0.1", 65536, TOKEN),
            ("127.0.0.1", 8080, {"token": SECRET}),
            ("127.0.0.1", 8080, b"x" * 40),
            ("127.0.0.1", 8080, "short"),
            ({"token": SECRET}, 8080, TOKEN)):
        with pytest.raises((SidecarError, ValueError)) as err:
            SidecarClient(host, port, token)
        assert SECRET not in str(err.value)
    for bad_timeout in (0, -1, float("nan"), float("inf"), True, "5",
                        {"x": SECRET}, 1e308):
        with pytest.raises(ValueError):
            SidecarClient("127.0.0.1", 8080, TOKEN,
                          default_timeout_s=bad_timeout)


def test_sidecar_error_shapes_judged_no_repr():
    err = SidecarError(ErrorCode.INTERNAL, "boom", retryable=True,
                       status=500)
    assert err.code is ErrorCode.INTERNAL and err.retryable is True
    assert err.status == 500
    assert SidecarError("INTERNAL", "boom").code is ErrorCode.INTERNAL
    for code, message, kwargs in (
            ({"token": SECRET}, "m", {}), ("NOPE", "m", {}),
            (ErrorCode.INTERNAL, {"token": SECRET}, {}),
            (ErrorCode.INTERNAL, "m", {"retryable": "false"}),
            (ErrorCode.INTERNAL, "m", {"retryable": 1}),
            (ErrorCode.INTERNAL, "m", {"status": {"token": SECRET}}),
            (ErrorCode.INTERNAL, "m", {"status": True}),
            (ErrorCode.INTERNAL, "m", {"status": 99})):
        with pytest.raises((SidecarError, ValueError)) as caught:
            SidecarError(code, message, **kwargs)
        assert SECRET not in str(caught.value)
    # overlong internal text is bounded, never crashes the error path
    assert len(SidecarError(ErrorCode.INTERNAL, "x" * 5000).message) <= 2048


def test_node_version_shapes_judged():
    assert parse_node_version("v24.16.0") == (24, 16, 0)
    assert require_supported_node("v24.24.0") == (24, 24, 0)
    for bad in ({"token": SECRET}, None, 24, b"v24.16.0",
                "v" + "9" * 5000 + ".0.0", "v24.16", "24.16.0",
                "v24.16.0\n", "v024.016.00", ""):
        with pytest.raises(SidecarError) as err:
            parse_node_version(bad)
        assert SECRET not in str(err.value)


def test_signing_shapes_judged_no_repr():
    sig = sign_request(TOKEN, b"{}", 123, "n" * 16)
    assert sig.startswith("v1=")
    assert verify_response_signature(
        TOKEN, "id1", b"{}", sign_response(TOKEN, "id1", b"{}"))
    for fn in (
            lambda: sign_request(TOKEN, "{}", 123, "n" * 16),
            lambda: sign_request(TOKEN, b"{}", True, "n" * 16),
            lambda: sign_request(TOKEN, b"{}", -1, "n" * 16),
            lambda: sign_request(TOKEN, b"{}", 123, {"token": SECRET}),
            lambda: sign_request({"token": SECRET}, b"{}", 123, "n" * 16),
            lambda: sign_response(TOKEN, {"token": SECRET}, b"{}"),
            lambda: sign_response(TOKEN, "", b"{}"),
            lambda: sign_response(TOKEN, "id1", "{}")):
        with pytest.raises(SidecarError) as err:
            fn()
        assert SECRET not in str(err.value)
    assert verify_response_signature(TOKEN, "id1", b"{}", b"v1=abc") is False
    assert verify_response_signature(TOKEN, {"x": 1}, b"{}", sig) is False
    assert verify_response_signature(TOKEN, "id1", "{}", sig) is False


def _signed_body(envelope, request_id="id1"):
    body = json.dumps(envelope).encode()
    return body, sign_response(TOKEN, request_id, body)


def test_parse_response_envelope_shapes_judged():
    result = {"status": "ok", "uptime_ms": 0, "in_flight": 0,
              "rss_bytes": 0}
    body, sig = _signed_body(
        {"protocol": 1, "id": "id1", "ok": True, "result": result})
    assert parse_response(body, expected_id="id1", token=TOKEN,
                          signature_header=sig, status=200,
                          method="health") == result
    # bool protocol is not protocol 1; garbage status/id/method typed
    body, sig = _signed_body(
        {"protocol": True, "id": "id1", "ok": True, "result": result})
    with pytest.raises(SidecarError):
        parse_response(body, expected_id="id1", token=TOKEN,
                       signature_header=sig, status=200, method="health")
    body, sig = _signed_body(
        {"protocol": 1, "id": "id1", "ok": True, "result": result})
    for kwargs in ({"status": {"token": SECRET}}, {"status": True},
                   {"status": "200"}, {"expected_id": {"token": SECRET}},
                   {"method": {"token": SECRET}}):
        call = dict(expected_id="id1", token=TOKEN, signature_header=sig,
                    status=200, method="health")
        call.update(kwargs)
        with pytest.raises(SidecarError) as err:
            parse_response(body, **call)
        assert SECRET not in str(err.value)
    with pytest.raises(SidecarError):
        parse_response(body.decode(), expected_id="id1", token=TOKEN,
                       signature_header=sig, status=200, method="health")


def test_build_request_token_judged():
    signed = build_request("health", {}, TOKEN)
    assert signed.request_id and signed.body
    for token in ({"token": SECRET}, b"x" * 40, "", None, "short"):
        with pytest.raises(SidecarError) as err:
            build_request("health", {}, token)
        assert SECRET not in str(err.value)
