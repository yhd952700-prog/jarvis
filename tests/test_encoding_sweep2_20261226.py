"""encoding-sweep2 2026-12-26: registered residuals from sweep1.

1. subprocess text=True without encoding (locale-dependent decode)
2. direct b64decode call sites without validate (junk silently dropped)
3. JSON lone-surrogate inbound (encode crash downstream)
"""
import ast
import asyncio
import pathlib
import re

import pytest

SRC = pathlib.Path(__file__).resolve().parents[1] / "src"


def _calls():
    for path in SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                yield path, node


def test_no_subprocess_text_mode_without_encoding():
    bad = []
    for path, node in _calls():
        func = ast.unparse(node.func)
        if not re.search(r"(subprocess|\.run$|Popen|check_output)", func):
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        text = kw.get("text") or kw.get("universal_newlines")
        if isinstance(text, ast.Constant) and text.value \
                and "encoding" not in kw:
            bad.append(f"{path.relative_to(SRC)}:{node.lineno}")
    assert bad == [], f"text=True without encoding: {bad[:10]} ({len(bad)})"


def test_no_direct_b64decode_outside_authority():
    # host_command/validate is a detection scanner: lenient decode is
    # intentional there (strict would let junk-padded payloads evade).
    allowed = {"common/base64_codec.py", "ai/host_command/validate.py"}
    bad = []
    for path, node in _calls():
        func = ast.unparse(node.func)
        if re.search(r"(^|\.)(b64decode|urlsafe_b64decode)$", func):
            rel = str(path.relative_to(SRC))
            if rel not in allowed:
                bad.append(f"{rel}:{node.lineno}")
    assert bad == [], f"direct b64decode: {bad[:10]} ({len(bad)})"


def test_b64_authority_bytes_and_urlsafe_strict():
    from src.common.base64_codec import b64_decode, b64_decode_urlsafe

    assert b64_decode(b"AP8=\n") == b"\x00\xff"
    assert b64_decode_urlsafe("-_8=") == b"\xfb\xff"
    assert b64_decode_urlsafe("-_8") == b"\xfb\xff"  # missing pad ok
    assert b64_decode_urlsafe(b"-_8=\n") == b"\xfb\xff"
    for junk in ("-_8=!!!", "+/8=", "-_8=AP8=", "-"):
        with pytest.raises(Exception):
            b64_decode_urlsafe(junk)
    with pytest.raises(Exception):
        b64_decode(b"AP8=!!!")


def _run_guard(body: bytes):
    from src.gateway.http_limits import JsonBodyGuardMiddleware

    seen = {}

    async def app(scope, receive, send):
        seen["called"] = True
        await send({"type": "http.response.start", "status": 200,
                    "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    scope = {"type": "http", "method": "POST", "path": "/v1/chat",
             "headers": [(b"content-type", b"application/json")]}
    messages = [{"type": "http.request", "body": body,
                 "more_body": False}]
    sent = []

    async def receive():
        return messages.pop(0) if messages else {
            "type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(JsonBodyGuardMiddleware(app)(scope, receive, send))
    status = next(m["status"] for m in sent
                  if m["type"] == "http.response.start")
    return status, seen.get("called", False)


def test_json_guard_rejects_lone_surrogate():
    status, called = _run_guard(b'{"message": "\\ud800"}')
    assert status == 400 and not called
    status, called = _run_guard(b'{"\\udc00": 1}')
    assert status == 400 and not called
    status, called = _run_guard(b'{"a": [{"b": "\\ud800x"}]}')
    assert status == 400 and not called


def test_json_guard_allows_valid_surrogate_pair_and_cjk():
    status, called = _run_guard(
        '{"message": "\\ud83d\\ude00 \\u4e2d\\u6587"}'.encode())
    assert status == 200 and called
