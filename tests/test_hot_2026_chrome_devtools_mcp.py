"""Hot-2026 batch3: Chrome DevTools MCP pinned + hardened preset.

chrome-devtools-mcp 1.17.0 (BSD-3-Clause, Copyright 2026 The
Chromium Authors; npm unpacked 9.9MB, no deps) was only an
unpinned @latest preset with usage-statistics off. Audit gaps:
network headers unredacted by default, CrUX URL sending on,
evaluate_script on, file navigations on, real profile default.
Single exit src.common.chrome_devtools_mcp owns pinned version +
hardened args; preset and text-tools entry consume it. Status
entry never launches a browser or connects to Chrome.
cua 63.5MB wheel quota, HyperFrames 29MB puppeteer-heavy,
cc-switch desktop app no library, freefall desktop agent +
security advisory: not taken this batch, stated.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_chrome_devtools_check_in_catalog_and_preset_hardened():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "chrome-devtools-check" in tools
    tool = tools["chrome-devtools-check"]
    assert tool["library"] == "chrome-devtools-mcp"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert catalog["api_pending"] == 0
    assert tool["frontend_entry"]["example_text"]

    from src.common.chrome_devtools_mcp import PRESET_ARGS, PINNED_VERSION
    from src.mcp_client.presets import PRESETS

    preset = {p["id"]: p for p in PRESETS}["chrome-devtools"]
    assert preset["args"] == list(PRESET_ARGS)
    assert PINNED_VERSION == "1.17.0"
    assert f"chrome-devtools-mcp@{PINNED_VERSION}" in PRESET_ARGS
    for flag in ("--no-usage-statistics", "--no-performance-crux",
                 "--redactNetworkHeaders", "--no-javascript-evaluation",
                 "--no-file-navigations", "--isolated"):
        assert flag in PRESET_ARGS
    assert not any("latest" in a or "autoConnect" in a
                   or "browserUrl" in a for a in PRESET_ARGS)


def test_chrome_devtools_check_runs_blind_and_fails_closed():
    from src.common.chrome_devtools_mcp import chrome_devtools_status

    ok = run_tool("chrome-devtools-check", TextToolRunRequest(
        text="status", options={}))
    assert ok["result"]["pinned_version"] == "1.17.0"
    assert ok["result"]["connects_to_browser"] is False
    assert ok["result"]["launches_browser"] is False
    assert ok["result"]["redacts_network_headers"] is True

    rng = random.Random(2026)
    for _ in range(50):
        text = rng.choice(["status", "STATUS", " status "])
        got = run_tool("chrome-devtools-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got == chrome_devtools_status()

    for bad_text, bad_options in [
        ("", {}), ("launch", {}), ("status", {"url": "https://x"}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("chrome-devtools-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
