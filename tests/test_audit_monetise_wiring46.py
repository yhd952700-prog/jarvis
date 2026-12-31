"""Audit-monetise wiring46: plus-code entry.

openlocationcode 1.0.1 (Apache-2.0) single exit
src.common.plus_code was library-layer only (patrol takeover94);
Hughes cannot click it. Priority useful batch from the 155
countdown (given 3 / restricted 19 / pending 133): paste
"lat,lng" to get a Plus Code (options mode=decode reverses a
full code to centre coordinates). Empty/bad coords/short code/
bad mode fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_plus_code_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "plus-code" in tools
    tool = tools["plus-code"]
    assert tool["library"] == "openlocationcode"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 61
    assert tool["frontend_entry"]["example_text"]


def test_plus_code_runs_blind_and_fails_closed():
    pytest.importorskip("openlocationcode")
    from src.common.plus_code import decode_plus_code, encode_plus_code

    ok = run_tool("plus-code", TextToolRunRequest(
        text="22.5431,114.0577", options={}))
    assert ok["result"]["plus_code"] == encode_plus_code(22.5431, 114.0577)
    assert ok["result"]["plus_code"] == "7PJPG3V5+63"

    back = run_tool("plus-code", TextToolRunRequest(
        text=ok["result"]["plus_code"], options={"mode": "decode"}))
    lat, lng = decode_plus_code(ok["result"]["plus_code"])
    assert back["result"]["lat"] == lat
    assert back["result"]["lng"] == lng
    assert abs(lat - 22.5431) < 0.001
    assert abs(lng - 114.0577) < 0.001

    rng = random.Random(46)
    for _ in range(50):
        la = rng.uniform(-85, 85)
        ln = rng.uniform(-180, 180)
        got = run_tool("plus-code", TextToolRunRequest(
            text=f"{la},{ln}", options={}))
        assert got["result"]["plus_code"] == encode_plus_code(la, ln)
        dec = run_tool("plus-code", TextToolRunRequest(
            text=got["result"]["plus_code"], options={"mode": "decode"}))
        assert (dec["result"]["lat"], dec["result"]["lng"]) == \
            decode_plus_code(got["result"]["plus_code"])

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("hello", {}),
        ("22.5", {}),
        ("91,114", {}),
        ("22,181", {}),
        ("nan,114", {}),
        ("22,114,extra", {}),
        ("G3V5+63", {"mode": "decode"}),
        ("not-a-code", {"mode": "decode"}),
        ("22,114", {"mode": "bogus"}),
    ]:
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as excinfo:
            run_tool("plus-code", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
