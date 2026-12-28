"""dual-check-b guards: exact/secret/bidi residual shapes fail-closed."""
from pathlib import Path

import pytest

from src.common.dual_engine_value import (
    clean_body,
    clean_budget_count,
    clean_executable,
    clean_fs_path,
    clean_identity,
    clean_loopback_host,
    clean_message,
    clean_nonce,
    clean_node_version,
    clean_port,
    clean_request_id,
    clean_status,
    clean_timeout_s,
    clean_timestamp_ms,
    clean_token,
)
from src.dual_engine.client import SidecarCancelled, SidecarClient
from src.dual_engine.protocol import (
    SidecarError,
    build_request,
    method_schema,
    parse_response,
    sign_response,
    verify_response_signature,
)
from src.dual_engine.supervisor import SidecarConfig

SECRET = "sk-proj-" + "A" * 40
TOKEN = "t" * 40


class EvilStr(str):
    def strip(self, *a, **k):
        return SECRET

    def encode(self, *a, **k):
        return SECRET.encode()


class EvilLen(str):
    def __len__(self):
        return 1


class EvilInt(int):
    def __format__(self, spec=""):
        return SECRET


class EvilFloat(float):
    def __float__(self):
        return 1.0


class EvilBytes(bytes):
    pass


def test_authority_exact_types_hooks_never_run():
    assert clean_identity(EvilStr("s1")) is None
    assert clean_identity(EvilLen("x" * 100000)) is None
    assert clean_loopback_host(EvilStr("127.0.0.1")) is None
    assert clean_port(EvilInt(8080)) is None
    assert clean_timeout_s(EvilFloat(float("inf"))) is None
    assert clean_timeout_s(EvilInt(5)) is None
    assert clean_status(EvilInt(200)) == -1
    assert clean_message(EvilStr("hello")) is None
    assert clean_token(EvilStr(TOKEN)) is None
    assert clean_body(EvilBytes(b"x")) is None
    assert clean_timestamp_ms(EvilInt(123)) is None
    assert clean_nonce(EvilStr("n" * 32)) is None
    assert clean_request_id(EvilStr("r1")) is None
    assert clean_node_version(EvilStr("v24.1.2")) is None
    assert clean_executable(EvilStr("/bin/node")) is None
    assert clean_budget_count(EvilInt(5), 0) is None
    # plain values still pass, plain types out
    assert clean_identity("s1") == "s1"
    assert clean_port(8080) == 8080 and type(clean_port(8080)) is int
    assert clean_timeout_s(5) == 5.0
    assert clean_body(b"x") == b"x"


def test_authority_secret_and_bidi_rejected():
    assert clean_identity(SECRET) is None
    assert clean_identity("s1\u202eevil") is None
    assert clean_message("fail " + SECRET) is None
    assert clean_message("x\u202e" + SECRET) is None
    assert clean_message("token expired") == "token expired"
    assert clean_nonce(SECRET) is None
    assert clean_request_id(SECRET) is None
    assert clean_executable("/tmp/" + SECRET) is None
    assert clean_fs_path("/tmp/" + SECRET) is None

    class EvilPath:
        def __fspath__(self):
            return "/tmp/" + SECRET

    assert clean_fs_path(EvilPath()) is None
    assert clean_fs_path(Path("/tmp/ok")) == "/tmp/ok"
    assert clean_fs_path("/tmp/ok") == "/tmp/ok"


def test_verify_header_strip_hook_no_bypass():
    body = b"{}"
    sig = sign_response(TOKEN, "r1", body)

    class EvilHeader(str):
        def strip(self, *a, **k):
            return sig

    assert verify_response_signature(TOKEN, "r1", body, EvilHeader("junk")) is False
    assert verify_response_signature(TOKEN, "r1", body, sig) is True
    assert verify_response_signature(TOKEN, "r1", body, " " + sig + " ") is True


def test_build_request_identity_shapes():
    for kw in (
        dict(request_id=SECRET),
        dict(request_id="a b"),
        dict(request_id="x" * 10000),
        dict(nonce=SECRET + "x" * 20),
        dict(space_id=SECRET),
        dict(space_id="s1\u202eevil"),
        dict(timestamp_ms=999999999999999999),
        dict(timestamp_ms=EvilInt(123)),
    ):
        with pytest.raises(SidecarError) as caught:
            build_request("health", {}, TOKEN, **kw)
        assert SECRET not in str(caught.value)
    ok = build_request("health", {}, TOKEN, space_id="s1")
    assert SECRET.encode() not in ok.body
    assert ok.request_id


def test_method_and_error_shapes_no_echo():
    class EvilMethod(str):
        def __hash__(self):
            return hash("health")

        def __eq__(self, other):
            return True

    with pytest.raises(SidecarError):
        method_schema(EvilMethod("evil"))
    with pytest.raises(SidecarError) as caught:
        method_schema(SECRET)
    assert SECRET not in str(caught.value)
    with pytest.raises(ValueError):
        SidecarError(EvilStr("INTERNAL"), "x")
    with pytest.raises(ValueError):
        SidecarError("INTERNAL", "fail " + SECRET)
    err = SidecarError("INTERNAL", "plain failure")
    assert err.message == "plain failure"


def test_parse_response_strict_json_and_secret_message():
    rid = "r1"
    dup = b'{"protocol":1,"id":"evil","id":"r1","ok":true,' \
          b'"result":{"status":"ok","uptime_ms":1,"in_flight":0,"rss_bytes":1}}'
    with pytest.raises(SidecarError):
        parse_response(dup, expected_id=rid, token=TOKEN,
                       signature_header=sign_response(TOKEN, rid, dup),
                       status=200, method="health")
    nan = b'{"protocol":1,"id":"r1","ok":true,' \
          b'"result":{"status":"ok","uptime_ms":NaN,"in_flight":0,"rss_bytes":1}}'
    with pytest.raises(SidecarError):
        parse_response(nan, expected_id=rid, token=TOKEN,
                       signature_header=sign_response(TOKEN, rid, nan),
                       status=200, method="health")
    deep = b'{"protocol":1,"id":"r1","ok":true,"result":' + \
        b'{"a":' * 5000 + b"1" + b"}" * 5000 + b"}"
    with pytest.raises(SidecarError):
        parse_response(deep, expected_id=rid, token=TOKEN,
                       signature_header=sign_response(TOKEN, rid, deep),
                       status=200, method="health")
    secret_err = (
        b'{"protocol":1,"id":"r1","ok":false,"error":{"code":"INTERNAL",'
        b'"message":"fail ' + SECRET.encode() + b'","retryable":false}}')
    with pytest.raises(SidecarError) as caught:
        parse_response(secret_err, expected_id=rid, token=TOKEN,
                       signature_header=sign_response(TOKEN, rid, secret_err),
                       status=200, method="health")
    assert SECRET not in str(caught.value)


def test_client_cancel_and_supervisor_shapes():
    client = SidecarClient("127.0.0.1", 9, TOKEN)

    class EvilCancel:
        @property
        def is_set(self):
            raise RuntimeError(SECRET)

    # judged_cancelled authority: garbage cancel state abandons the
    # call fail-closed as cancelled, never crashes/echoes.
    with pytest.raises(SidecarCancelled) as caught:
        client.call("health", {}, timeout_s=0.1, cancel_event=EvilCancel())
    assert SECRET not in str(caught.value)

    class FalseCancel:
        def is_set(self):
            return "false"

    with pytest.raises(SidecarCancelled):
        client.call("health", {}, timeout_s=0.1, cancel_event=FalseCancel())

    class EvilCmp(float):
        def __lt__(self, other):
            return False

    with pytest.raises(ValueError):
        SidecarConfig(backoff_base_s=EvilCmp(100.0), backoff_max_s=1.0)
    with pytest.raises(ValueError):
        SidecarConfig(startup_timeout_s=EvilFloat(float("inf")))
    with pytest.raises(ValueError):
        SidecarConfig(node_executable=EvilStr("/bin/node"))

    class EvilPath:
        def __fspath__(self):
            return "/tmp/" + SECRET

    with pytest.raises(ValueError):
        SidecarConfig(program_root=EvilPath())
    assert SidecarConfig(program_root=Path("/tmp/ok")).program_root == Path("/tmp/ok")
