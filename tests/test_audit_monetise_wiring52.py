"""Audit-monetise wiring52: dns-name entry.

dnspython (ISC) single exit src.common.dns_name was library-layer
only (patrol takeover25, its own docstring says daily entry owed);
Hughes cannot click it. Priority useful batch from the 155 countdown
(given 3 / restricted 19 / pending 133): paste a DNS name, get the
normalised absolute name plus optional record-type/code lookup.
Offline only -- never resolves or queries the network. Empty,
wildcard, non-ASCII, unknown record type/code and bad options fail
closed 400.
"""
import random
import string

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_dns_name_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "dns-name" in tools
    tool = tools["dns-name"]
    assert tool["library"] == "dnspython"
    assert tool["licence"] == "ISC"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 67
    assert tool["frontend_entry"]["example_text"]


def test_dns_name_runs_blind_and_fails_closed():
    pytest.importorskip("dns")
    from src.common.dns_name import (
        dns_name_normalize,
        dns_record_type_code,
        dns_record_type_name,
    )

    ok = run_tool("dns-name", TextToolRunRequest(
        text="Mail.Example.COM", options={"record_type": "mx"}))
    assert ok["result"]["normalized"] == "mail.example.com."
    assert ok["result"]["labels"] == ["mail", "example", "com"]
    assert ok["result"]["record_type"] == "MX"
    assert ok["result"]["record_code"] == dns_record_type_code("MX") == 15

    by_code = run_tool("dns-name", TextToolRunRequest(
        text="example.com", options={"record_code": 28}))
    assert by_code["result"]["record_type"] == dns_record_type_name(28) == "AAAA"
    assert by_code["result"]["record_code"] == 28

    rng = random.Random(52)
    for _ in range(50):
        labels = ["".join(rng.choices(string.ascii_lowercase, k=rng.randint(1, 10)))
                  for _ in range(rng.randint(1, 4))]
        sample = ".".join(labels)
        got = run_tool("dns-name", TextToolRunRequest(text=sample, options={}))
        assert got["result"]["normalized"] == dns_name_normalize(sample)
        assert got["result"]["labels"] == labels

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("*.example.com", {}),
        ("例子.com", {}),
        ("exa mple.com", {}),
        ("example.com", {"record_type": "NOPE"}),
        ("example.com", {"record_code": 99999}),
        ("example.com", {"record_code": "15"}),
        ("example.com", {"mode": "bogus"}),
        ("example.com", {"record_type": "MX", "record_code": 15}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("dns-name", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
