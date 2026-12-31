"""Audit-monetise wiring67: url-check (yarl) entry.

yarl (Apache-2.0) single exit src.common.url_parse was library-layer
only (installed, Hughes cannot click it). Priority useful batch from
the 155 countdown (given 3 / restricted 19 / pending 133): paste a
supplier / buyer URL, get normalized form plus scheme/host/port/path
parts and fail-closed rejection of spoofing shapes (non-canonical IP,
bad port, whitespace/backslash, bad percent escape) -- checking a
link before clicking or quoting it. Userinfo is reported as a boolean
only, never echoed. Empty text, extra options and invalid URLs fail
closed 400; a missing library is an honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_url_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "url-check" in tools
    tool = tools["url-check"]
    assert tool["library"] == "yarl"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 82
    assert tool["frontend_entry"]["example_text"]


def test_url_check_runs_blind_and_fails_closed():
    pytest.importorskip("yarl")
    from src.common.url_parse import UrlParseError, parse_absolute_url

    ok = run_tool("url-check", TextToolRunRequest(
        text="HTTPS://WWW.Example.COM:443/path?q=1#frag", options={}))
    result = ok["result"]
    assert result["scheme"] == "https"
    assert result["host_ascii"] == "www.example.com"
    assert result["origin"] == "https://www.example.com"
    assert result["path"] == "/path"
    assert result["has_userinfo"] is False

    secret = run_tool("url-check", TextToolRunRequest(
        text="https://user:s3cr3t-value@example.com/a", options={}))
    assert secret["result"]["has_userinfo"] is True
    assert "s3cr3t-value" not in str(secret)

    rng = random.Random(67)
    hosts = ["example.com", "sub.example.co.uk", "127.0.0.1",
             "999.999.999.999", "2130706433", "exam ple.com"]
    for _ in range(50):
        scheme = rng.choice(["https", "http", "ftp", "javascript"])
        host = rng.choice(hosts)
        port = rng.choice(["", ":443", ":8080", ":99999", ":abc"])
        url = f"{scheme}://{host}{port}/p{rng.randint(0, 99)}?x=1"
        try:
            expected = parse_absolute_url(url)
        except UrlParseError:
            with pytest.raises(HTTPException) as excinfo:
                run_tool("url-check",
                         TextToolRunRequest(text=url, options={}))
            assert excinfo.value.status_code == 400
            continue
        got = run_tool("url-check",
                       TextToolRunRequest(text=url, options={}))
        assert got["result"]["normalized"] == expected.normalized
        assert got["result"]["host_ascii"] == expected.host_ascii
        assert got["result"]["origin"] == expected.origin

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("not a url", {}),
        ("example.com/no-scheme", {}),
        ("https://example.com:99999/", {}),
        ("https://999.999.999.999/", {}),
        ("https://example.com\\@evil.com/", {}),
        ("https://example.com/%zz", {}),
        ("https://example.com/", {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("url-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
