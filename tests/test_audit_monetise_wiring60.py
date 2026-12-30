"""Audit-monetise wiring60: sortable-id (ULID) entry.

python-ulid (MIT) single exit src.common.sortable_id was library-layer
only (its docstring states daily entry owed); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted 19 /
pending 133): type a unix timestamp (or now) to mint a time-sortable
ID, or mode=decode a ULID back to its embedded time. Garbage/empty/
negative/overflow/bad mode/extra options fail closed 400.
"""
import random
from datetime import datetime, timezone

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_sortable_id_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "sortable-id" in tools
    tool = tools["sortable-id"]
    assert tool["library"] == "python-ulid"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 75
    assert tool["frontend_entry"]["example_text"]


def test_sortable_id_runs_blind_and_fails_closed():
    pytest.importorskip("ulid")
    from src.common.sortable_id import new_sortable_id, sortable_id_timestamp

    ok = run_tool("sortable-id", TextToolRunRequest(text="1798651385"))
    assert len(ok["result"]["id"]) == 26
    assert sortable_id_timestamp(ok["result"]["id"]) == pytest.approx(
        1798651385, abs=0.001)
    assert ok["result"]["timestamp"] == pytest.approx(1798651385, abs=0.001)
    assert ok["result"]["datetime"] == datetime.fromtimestamp(
        1798651385, tz=timezone.utc).isoformat()

    now = run_tool("sortable-id", TextToolRunRequest(text="now"))
    assert len(now["result"]["id"]) == 26
    assert sortable_id_timestamp(now["result"]["id"]) is not None

    rng = random.Random(60)
    for _ in range(50):
        ts = rng.randint(0, 4102444800)
        minted = new_sortable_id(float(ts))
        got = run_tool("sortable-id", TextToolRunRequest(
            text=minted, options={"mode": "decode"}))
        assert got["result"]["timestamp"] == pytest.approx(ts, abs=0.001)
        assert got["result"]["timestamp"] == sortable_id_timestamp(minted)
        gen = run_tool("sortable-id", TextToolRunRequest(text=str(ts)))
        assert sortable_id_timestamp(gen["result"]["id"]) == pytest.approx(
            ts, abs=0.001)

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("garbage!!!", {}),
        ("-1", {}),
        ("999999999999999999", {}),
        ("1798651385", {"mode": "bogus"}),
        ("1798651385", {"extra": True}),
        ("not-a-ulid", {"mode": "decode"}),
        ("01arz3ndektsv4rrffq69g5fav", {"mode": "decode"}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("sortable-id", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
