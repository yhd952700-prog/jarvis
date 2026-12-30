"""Audit-monetise wiring80: hosts-check (python-hosts) entry.

python-hosts (MIT) is the declared hosts-file parsing authority
(src/documents/hosts_job.py) with no daily entry. Paste hosts text
and learn its address/hostname entries -- parsed by python-hosts,
never hand-rolled, never written to any system hosts file.
Comments are stripped and never echoed, so notes or tokens in a
comment cannot leak. Unparseable lines fail closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

EXAMPLE = "127.0.0.1 localhost\n192.168.1.10 printer.local # office\n"


def test_hosts_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "hosts-check" in tools
    tool = tools["hosts-check"]
    assert tool["library"] == "python-hosts"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 137
    assert tool["frontend_entry"]["example_text"]


def test_hosts_check_runs_blind_and_fails_closed():
    ok = run_tool("hosts-check", TextToolRunRequest(
        text=EXAMPLE, options={}))["result"]
    assert ok == {
        "entries": [
            {"address": "127.0.0.1", "family": "ipv4",
             "hostnames": ["localhost"]},
            {"address": "192.168.1.10", "family": "ipv4",
             "hostnames": ["printer.local"]},
        ],
        "entry_count": 2,
    }
    assert "office" not in str(ok)

    rng = random.Random(80)
    for _ in range(50):
        count = rng.randrange(1, 6)
        lines = []
        want = []
        for i in range(count):
            addr = ".".join(str(rng.randrange(256)) for _ in range(4))
            name = f"host{i}.example.com"
            lines.append(f"{addr} {name}")
            want.append({"address": addr, "family": "ipv4",
                         "hostnames": [name]})
        got = run_tool("hosts-check", TextToolRunRequest(
            text="\n".join(lines) + "\n", options={}))["result"]
        assert got["entries"] == want
        assert got["entry_count"] == count

    for bad_text, bad_options in [
        ("", {}),
        ("# only a comment\n", {}),
        ("999.1.1.1 bad.example.com\n", {}),
        ("127.0.0.1 localhost\nnot-an-address line\n", {}),
        (EXAMPLE, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("hosts-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
