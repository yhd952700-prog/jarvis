"""Real-job wiring148: http-response-check entry via h11 single exit.

h11 (MIT) HTTP/1.1 framing single exit src/common/http11_framing.py
had no daily entry. Paste a raw HTTP/1.1 response (supplier/buyer API
debugging), get status + header names + body byte count; header
values and body are never echoed (may carry tokens). Malformed,
chunked, duplicate-header, incomplete or extra-options input fails
closed 400; missing library is honest 503 upstream. (First picks
diskcache and pyasn1 OID were already landed by sibling lines
mid-batch; yielded, not duplicated.)
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_http_response_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "http-response-check" in tools
    tool = tools["http-response-check"]
    assert tool["library"] == "h11"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 101
    assert tool["frontend_entry"]["example_text"]


def test_http_response_check_runs_blind_and_fails_closed():
    pytest.importorskip("h11")

    ok = run_tool("http-response-check", TextToolRunRequest(
        text="HTTP/1.1 200 OK\nContent-Type: text/plain\n"
             "Content-Length: 5\n\nhello", options={}))
    assert ok["result"]["status"] == 200
    assert ok["result"]["header_names"] == [
        "content-length", "content-type"]
    assert ok["result"]["body_bytes"] == 5

    rng = random.Random(148)
    for _ in range(50):
        status = rng.choice([200, 201, 301, 404, 500])
        body = "x" * rng.randint(0, 200)
        text = (f"HTTP/1.1 {status} R\nContent-Length: {len(body)}\n"
                f"X-Test: v\n\n{body}")
        got = run_tool("http-response-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got["status"] == status
        assert got["body_bytes"] == len(body)
        assert "x-test" in got["header_names"]

    for bad_text, bad_options in [
            ("", {}), ("garbage", {}),
            ("HTTP/1.1 200 OK\nTransfer-Encoding: chunked\n\n0", {}),
            ("HTTP/1.1 200 OK\nContent-Length: 5\n\nhel", {}),
            ("HTTP/1.1 200 OK\nX-A: 1\nX-A: 2\nContent-Length: 0\n\n",
             {}),
            ("HTTP/1.1 200 OK\nContent-Length: 0\n\n", {"x": 1})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("http-response-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
