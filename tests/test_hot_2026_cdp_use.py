"""Hot-2026 batch2: cdp-use (browser-use family MIT) true install.

browser-use full stack is stealth/heavy and not taken; its light core
cdp-use (MIT, type-safe CDP client generated from the protocol spec)
is the sole authority for offline CDP method/parameter knowledge.
Single exit src.common.cdp_protocol validates a method name against
the generated commands modules; it never connects to a browser,
never controls a real Chrome, no stealth. Entry cdp-method-check.
Unknown domain/method/extra options fail closed 400.
REA (morluto/rea MIT) audited: own/authorized only, approval-gated,
not installed this batch. Firecrawl AGPL not taken.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_cdp_method_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "cdp-method-check" in tools
    tool = tools["cdp-method-check"]
    assert tool["library"] == "cdp-use"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert tool["frontend_entry"]["example_text"]


def test_cdp_method_check_runs_blind_and_fails_closed():
    pytest.importorskip("cdp_use")
    from src.common.cdp_protocol import check_cdp_method

    ok = run_tool("cdp-method-check", TextToolRunRequest(
        text="Page.navigate", options={}))
    assert ok["result"]["domain"] == "Page"
    assert ok["result"]["method"] == "navigate"
    assert "url" in ok["result"]["params"]

    rng = random.Random(2026)
    known = ["Page.navigate", "Runtime.evaluate", "DOM.getDocument",
             "Network.enable", "Browser.getVersion", "Input.dispatchKeyEvent",
             "Emulation.setDeviceMetricsOverride", "Target.createTarget"]
    for _ in range(50):
        name = rng.choice(known)
        want = check_cdp_method(name)
        got = run_tool("cdp-method-check", TextToolRunRequest(
            text=name, options={}))["result"]
        assert got == want
        assert got["known"] is True

    for bad_text, bad_options in [
        ("", {}), ("Page", {}), ("Page.nope", {}), ("Nope.navigate", {}),
        ("page.navigate", {}), ("Page.navigate.extra", {}),
        ("Page.navigate", {"url": "https://example.com"}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("cdp-method-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
