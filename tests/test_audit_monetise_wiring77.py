"""Audit-monetise wiring77: psutil-check (psutil) entry.

psutil (BSD-3-Clause) single exit src.common.system_metrics had no
daily entry. Type "status" and learn whether the host/process
metrics sampler is installed and its version -- status only, never
samples CPU/memory and never reads any process. Malformed input
fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_psutil_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "psutil-check" in tools
    tool = tools["psutil-check"]
    assert tool["library"] == "psutil"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 122
    assert tool["frontend_entry"]["example_text"]


def test_psutil_check_runs_blind_and_fails_closed():
    from src.common.system_metrics import system_metrics_status

    ok = run_tool("psutil-check", TextToolRunRequest(
        text="status", options={}))
    assert ok["result"] == system_metrics_status()
    assert ok["result"]["engine"] == "psutil"
    assert set(ok["result"]) == {"engine", "available", "version"}

    rng = random.Random(77)
    for _ in range(50):
        text = rng.choice(["status", " status ", "STATUS", "Status"])
        got = run_tool("psutil-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got == system_metrics_status()

    for bad_text, bad_options in [
        ("", {}),
        ("cpu", {}),
        ("1234", {}),
        ("status", {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("psutil-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
