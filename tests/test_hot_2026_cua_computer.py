"""Hot-2026 batch4: cua computer-use interface, telemetry hard-off.

trycua/cua 37458 stars MIT. Native cua wheel 63-68MB quota-heavy;
light core cua-computer 0.5.19 (MIT, 119793-byte wheel) declared
as optional extra cua. cua-core hard-depends posthog and computer
import records telemetry unless DO_NOT_TRACK/CUA_TELEMETRY=0, so
single exit src.common.cua_status never imports computer: find_spec
+ metadata only, telemetry env hard-off documented, live desktop
control stays approval-gated and is not enabled here.
HyperFrames 29MB puppeteer-heavy, cc-switch desktop app no
library, freefall desktop agent + security advisory, REA
own/authorized approval-gated: not taken this batch, stated.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_cua_check_in_catalog_and_telemetry_hard_off():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "cua-check" in tools
    tool = tools["cua-check"]
    assert tool["library"] == "cua-computer"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert catalog["api_pending"] == 0
    assert tool["frontend_entry"]["example_text"]

    from src.common.cua_status import PINNED_VERSION, TELEMETRY_ENV

    assert PINNED_VERSION == "0.5.19"
    assert TELEMETRY_ENV == {"DO_NOT_TRACK": "1", "CUA_TELEMETRY": "0"}


def test_cua_check_runs_blind_and_fails_closed():
    from src.common.cua_status import cua_status

    ok = run_tool("cua-check", TextToolRunRequest(text="status", options={}))
    assert ok["result"]["pinned_version"] == "0.5.19"
    assert ok["result"]["controls_desktop"] is False
    assert ok["result"]["telemetry"] is False
    assert ok["result"]["imports_computer"] is False

    rng = random.Random(2026)
    for _ in range(50):
        text = rng.choice(["status", "STATUS", " status "])
        got = run_tool("cua-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got == cua_status()

    for bad_text, bad_options in [
        ("", {}), ("launch", {}), ("status", {"vm": "x"}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("cua-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
