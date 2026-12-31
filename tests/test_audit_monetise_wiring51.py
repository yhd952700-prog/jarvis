"""Audit-monetise wiring51: china-id-check entry.

id-validator (MIT) single exit src.common.china_id was library-layer
only (patrol takeover99); Hughes cannot click it. Priority useful
batch from the 155 countdown (given 3 / restricted 19 / pending 133):
paste an ID number, get validity + derived fields only; the full
number is never echoed. Empty/garbage/bad options fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

SAMPLE = "11010519491231002X"


def test_china_id_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "china-id-check" in tools
    tool = tools["china-id-check"]
    assert tool["library"] == "id-validator"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 66
    assert tool["frontend_entry"]["example_text"]


def test_china_id_check_runs_blind_and_fails_closed():
    pytest.importorskip("id_validator")
    from src.common.china_id import china_id_info, is_valid_china_id

    ok = run_tool("china-id-check", TextToolRunRequest(text=SAMPLE, options={}))
    assert ok["result"]["valid"] is True
    assert ok["result"]["info"] == china_id_info(SAMPLE)
    assert SAMPLE not in str(ok["result"].values())

    bad = run_tool("china-id-check",
                   TextToolRunRequest(text="110105194912310021", options={}))
    assert bad["result"]["valid"] is False
    assert bad["result"]["info"] is None

    rng = random.Random(51)
    for _ in range(50):
        sample = "".join(rng.choice("0123456789X") for _ in range(18))
        got = run_tool("china-id-check",
                       TextToolRunRequest(text=sample, options={}))
        assert got["result"]["valid"] is bool(is_valid_china_id(sample))
        assert got["result"]["info"] == china_id_info(sample)
        assert sample not in str(got["result"].values())

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        (SAMPLE, {"mode": "bogus"}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("china-id-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
