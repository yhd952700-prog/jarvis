"""Audit-monetise wiring31: interval-overlap entry.

intervaltree (Apache-2.0) single exit src.common.interval_overlap was
library-layer only; Hughes cannot click it. Priority useful batch
from the 155 countdown (given 3 / restricted 19 / pending 133):
each line "begin end label", options.point hits or options
begin/end overlap query (half-open). Invalid input fails closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_interval_overlap_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "interval-overlap" in tools
    tool = tools["interval-overlap"]
    assert tool["library"] == "intervaltree"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 52
    assert tool["frontend_entry"]["example_text"]


def test_interval_overlap_runs_blind_and_fails_closed():
    pytest.importorskip("intervaltree")
    from src.common.interval_overlap import overlapping, point_hits

    text = "9 11 meeting\n10 12 focus\n13 14 lunch"
    ok = run_tool("interval-overlap", TextToolRunRequest(
        text=text, options={"point": 10.5}))
    assert ok["result"]["hits"] == [
        {"begin": 9.0, "end": 11.0, "label": "meeting"},
        {"begin": 10.0, "end": 12.0, "label": "focus"},
    ]
    # half-open: point == end does not hit
    edge = run_tool("interval-overlap", TextToolRunRequest(
        text=text, options={"point": 11}))
    assert [h["label"] for h in edge["result"]["hits"]] == ["focus"]

    rng = random.Random(31)
    for _ in range(50):
        rows = []
        for i in range(rng.randint(1, 8)):
            begin = rng.randint(0, 20)
            rows.append((begin, begin + rng.randint(1, 6), "L%d" % i))
        body = "\n".join("%s %s %s" % r for r in rows)
        point = rng.randint(0, 26)
        got = run_tool("interval-overlap", TextToolRunRequest(
            text=body, options={"point": point}))
        want = point_hits([list(r) for r in rows], point)
        assert [(h["begin"], h["end"], h["label"])
                for h in got["result"]["hits"]] == want
        qb, qe = rng.randint(0, 20), rng.randint(21, 30)
        got2 = run_tool("interval-overlap", TextToolRunRequest(
            text=body, options={"begin": qb, "end": qe}))
        want2 = overlapping([list(r) for r in rows], qb, qe)
        assert [(h["begin"], h["end"], h["label"])
                for h in got2["result"]["hits"]] == want2

    from fastapi import HTTPException
    bad_calls = [
        ("", {"point": 1}),
        ("   ", {"point": 1}),
        ("9 11", {"point": 10}),
        ("11 9 backwards", {"point": 10}),
        ("a b label", {"point": 1}),
        ("9 11 meeting", {}),
        ("9 11 meeting", {"point": "10"}),
        ("9 11 meeting", {"begin": 12, "end": 10}),
        ("9 11 meeting", {"begin": 9}),
    ]
    for bad_text, options in bad_calls:
        with pytest.raises(HTTPException) as exc:
            run_tool("interval-overlap",
                     TextToolRunRequest(text=bad_text, options=options))
        assert exc.value.status_code == 400
