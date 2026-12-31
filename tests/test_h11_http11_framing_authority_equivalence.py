"""h11 HTTP/1.1 framing authority equivalence (global21 shard B).

The dual-engine sidecar client used to hand-serialize its request and
hand-parse the response (split on CRLFCRLF, partition header lines,
last-duplicate-wins dict).  That parser accepted garbage status lines,
header lines without a colon (silently dropped), whitespace before the
colon, conflicting/duplicate signature headers (last one wins),
Content-Length + Transfer-Encoding together, and trailing bytes after
the body.  src/common/http11_framing.py is now the single outlet:
h11 owns the HTTP/1.1 state machine, the shell keeps only the product
contract (HTTP/1.1 only, Content-Length framing only, no duplicate
headers, size caps, one response per connection).
"""

from __future__ import annotations

import pytest

from src.common.http11_framing import (
    Http11Exchange,
    Http11FramingError,
)

BODY = b'{"ok":true}'
HEADERS = [
    ("Host", "127.0.0.1:1234"),
    ("Connection", "close"),
    ("Content-Type", "application/json"),
    ("Content-Length", str(len(BODY))),
    ("x-jarvis-signature", "v1=abc"),
]


def exchange(**kwargs) -> Http11Exchange:
    return Http11Exchange(
        "POST", "/rpc", HEADERS, BODY, max_body_bytes=1024, **kwargs
    )


def ok_response(body: bytes = b"{}", extra: bytes = b"") -> bytes:
    return (
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Type: application/json\r\n"
        b"Content-Length: " + str(len(body)).encode() + b"\r\n"
        b"x-jarvis-signature: v1=deadbeef\r\n"
        b"\r\n" + body + extra
    )


# ---------------------------------------------------------------- request


def test_request_bytes_equivalent_to_old_hand_serialization():
    ex = exchange()
    assert ex.request_bytes == (
        b"POST /rpc HTTP/1.1\r\n"
        b"Host: 127.0.0.1:1234\r\n"
        b"Connection: close\r\n"
        b"Content-Type: application/json\r\n"
        b"Content-Length: " + str(len(BODY)).encode() + b"\r\n"
        b"x-jarvis-signature: v1=abc\r\n"
        b"\r\n" + BODY
    )


@pytest.mark.parametrize(
    "headers",
    [
        # header injection through value / name
        [("Host", "x"), ("Content-Length", "11"), ("X-A", "a\r\nInjected: 1")],
        [("Host", "x"), ("Content-Length", "11"), ("X-A\r\nInjected", "1")],
        [("Host", "x"), ("Content-Length", "11"), ("X A", "1")],
        # duplicate header names (case-insensitive)
        [("Host", "x"), ("host", "y"), ("Content-Length", "11")],
        # Content-Length must exist exactly once and match the body
        [("Host", "x")],
        [("Host", "x"), ("Content-Length", "3")],
        [("Host", "x"), ("Content-Length", "+11")],
        [("Host", "x"), ("Content-Length", "11"), ("Transfer-Encoding", "chunked")],
    ],
)
def test_request_shell_fail_closed(headers):
    with pytest.raises(Http11FramingError) as exc:
        Http11Exchange("POST", "/rpc", headers, BODY, max_body_bytes=1024)
    assert exc.value.kind == "invalid"


@pytest.mark.parametrize("method,target", [("PO ST", "/rpc"), ("POST", "/rpc x"), ("POST", "/rpc\r\nInjected: 1"), ("", "/rpc")])
def test_request_line_shell_fail_closed(method, target):
    with pytest.raises(Http11FramingError):
        Http11Exchange(method, target, HEADERS, BODY, max_body_bytes=1024)


# ---------------------------------------------------------------- response


def test_response_ok_single_chunk_and_byte_by_byte():
    resp = exchange().feed(ok_response())
    assert resp is not None
    assert resp.status == 200
    assert resp.body == b"{}"
    assert resp.headers["x-jarvis-signature"] == "v1=deadbeef"
    assert resp.headers["content-length"] == "2"

    ex = exchange()
    resp = None
    for i in range(len(ok_response())):
        resp = ex.feed(ok_response()[i : i + 1]) or resp
    assert resp is not None and resp.body == b"{}" and resp.status == 200


def test_response_error_status_still_framed():
    raw = ok_response().replace(b"200 OK", b"409 Conflict")
    resp = exchange().feed(raw)
    assert resp is not None and resp.status == 409


@pytest.mark.parametrize(
    "raw",
    [
        # garbage / wrong version status line (old parser accepted)
        b"XYZ 200 OK\r\nContent-Length: 2\r\n\r\n{}",
        b"HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\n{}",
        b"HTTP/1.1 999 Weird\r\nContent-Length: 2\r\n\r\n{}",
        b"HTTP/1.1 099 Weird\r\nContent-Length: 2\r\n\r\n{}",
        # informational response is not a final answer here
        b"HTTP/1.1 100 Continue\r\n\r\n" + ok_response(),
        # header line without colon (old parser silently dropped it)
        b"HTTP/1.1 200 OK\r\nGarbageLine\r\nContent-Length: 2\r\n\r\n{}",
        # whitespace before colon
        b"HTTP/1.1 200 OK\r\nContent-Length : 2\r\n\r\n{}",
        # conflicting Content-Length
        b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nContent-Length: 3\r\n\r\n{}x",
        # duplicate signature header: last-wins in the old parser
        b"HTTP/1.1 200 OK\r\nx-jarvis-signature: v1=bad\r\n"
        b"x-jarvis-signature: v1=good\r\nContent-Length: 2\r\n\r\n{}",
        # Content-Length + Transfer-Encoding (smuggling shape)
        b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n"
        b"Transfer-Encoding: chunked\r\n\r\n2\r\n{}\r\n0\r\n\r\n",
        # chunked-only / close-delimited: product contract is CL only
        b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n2\r\n{}\r\n0\r\n\r\n",
        b"HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{}",
        # bad Content-Length spellings
        b"HTTP/1.1 200 OK\r\nContent-Length: +2\r\n\r\n{}",
        b"HTTP/1.1 200 OK\r\nContent-Length: 2 2\r\n\r\n{}",
        # control byte inside a header value
        b"HTTP/1.1 200 OK\r\nX-A: a\x01b\r\nContent-Length: 2\r\n\r\n{}",
        # trailing bytes after the one response (old parser ignored)
        ok_response(extra=b"EXTRA"),
        ok_response(extra=b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n"),
        # 204 must not carry a body; CL says 2, framing ends empty
        b"HTTP/1.1 204 No Content\r\nContent-Length: 2\r\n\r\n{}",
    ],
)
def test_response_shell_fail_closed(raw):
    with pytest.raises(Http11FramingError) as exc:
        exchange().feed(raw)
    assert exc.value.kind == "invalid"


def test_identical_duplicate_content_length_accepted_by_h11():
    raw = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nContent-Length: 2\r\n\r\n{}"
    resp = exchange().feed(raw)
    assert resp is not None and resp.body == b"{}"


def test_body_over_limit_is_too_large():
    ex = Http11Exchange("POST", "/rpc", HEADERS, BODY, max_body_bytes=4)
    with pytest.raises(Http11FramingError) as exc:
        ex.feed(ok_response(body=b"12345"))
    assert exc.value.kind == "too_large"


def test_declared_length_over_limit_rejected_before_body():
    ex = Http11Exchange("POST", "/rpc", HEADERS, BODY, max_body_bytes=4)
    with pytest.raises(Http11FramingError) as exc:
        ex.feed(b"HTTP/1.1 200 OK\r\nContent-Length: 9999\r\n\r\n")
    assert exc.value.kind == "too_large"


def test_headers_over_limit_is_too_large():
    ex = exchange(max_header_bytes=1024)
    with pytest.raises(Http11FramingError) as exc:
        ex.feed(b"HTTP/1.1 200 OK\r\nX-A: " + b"a" * 4096)
    assert exc.value.kind == "too_large"


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n{}",
        b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n",
    ],
)
def test_eof_before_complete_is_incomplete(raw):
    ex = exchange()
    if raw:
        assert ex.feed(raw) is None
    with pytest.raises(Http11FramingError) as exc:
        ex.feed_eof()
    assert exc.value.kind == "incomplete"


def test_no_hand_parser_left_in_sidecar_client():
    from pathlib import Path

    src = Path("src/dual_engine/client.py").read_text(encoding="utf-8")
    assert "http11_framing" in src
    assert 'find(b"\\r\\n\\r\\n")' not in src
    assert 'partition(":")' not in src
    assert '"\\r\\n".join(request_lines)' not in src
