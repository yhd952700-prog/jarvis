"""Audit-monetise wiring86: nbib-check restore + gpx-check entry.

nbib-check (wiring85, biopython) was dropped twice by stale-base
CAS rollbacks; restore it. gpx-check is new: lxml (BSD-3-Clause,
already declared, sole XML authority src.common.xml_parse) parses
pasted GPX, only point/track counts return -- names, coordinates
and timestamps never echo. Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

NBIB = (
    "PMID- 11111111\nTI  - Secret Title\nAU  - Doe J\n"
    "PT  - Journal Article\nAID - 10.1000/secret [doi]\n\n"
    "PMID- 22222222\nTI  - Secret Two\nPT  - Review\n\n"
)
GPX = (
    '<?xml version="1.0"?>\n'
    '<gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1">'
    '<wpt lat="31.2" lon="121.5"><name>Secret Depot</name></wpt>'
    '<trk><name>Secret Route</name><trkseg>'
    '<trkpt lat="31.2" lon="121.5"><ele>4</ele></trkpt>'
    '<trkpt lat="31.3" lon="121.6"><ele>5</ele></trkpt>'
    '</trkseg></trk>'
    '<rte><rtept lat="31.4" lon="121.7"/></rte>'
    '</gpx>'
)


def test_entries_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    for tid, lib in [("nbib-check", "biopython"),
                     ("gpx-check", "lxml")]:
        assert tid in tools
        assert tools[tid]["library"] == lib
        assert tools[tid]["api_connected"] is True
        assert tools[tid]["frontend_connected"] is True
        assert tools[tid]["frontend_entry"]["example_text"]
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 158


def test_runs_blind_and_fails_closed():
    ok = run_tool("nbib-check", TextToolRunRequest(
        text=NBIB, options={}))["result"]
    assert ok == {"entry_count": 2, "journal_count": 1,
                  "review_count": 1, "has_doi": True}
    assert "Secret" not in str(ok) and "11111111" not in str(ok)

    ok = run_tool("gpx-check", TextToolRunRequest(
        text=GPX, options={}))["result"]
    assert ok == {"waypoint_count": 1, "track_count": 1,
                  "trackpoint_count": 2, "route_count": 1,
                  "routepoint_count": 1, "has_elevation": True}
    assert "Secret" not in str(ok) and "121.5" not in str(ok)

    rng = random.Random(86)
    for _ in range(50):
        wpt = rng.randrange(0, 4)
        trkpt = rng.randrange(1, 6)
        parts = ['<gpx xmlns="http://www.topografix.com/GPX/1/1">']
        parts += ['<wpt lat="1" lon="2"/>'] * wpt
        parts.append("<trk><trkseg>")
        parts += ['<trkpt lat="1" lon="2"/>'] * trkpt
        parts.append("</trkseg></trk></gpx>")
        got = run_tool("gpx-check", TextToolRunRequest(
            text="".join(parts), options={}))["result"]
        assert got["waypoint_count"] == wpt
        assert got["trackpoint_count"] == trkpt
        assert got["has_elevation"] is False

    for tid, bad_text, bad_options in [
        ("nbib-check", "", {}),
        ("nbib-check", "not nbib", {}),
        ("nbib-check", NBIB, {"x": 1}),
        ("gpx-check", "", {}),
        ("gpx-check", "not xml", {}),
        ("gpx-check", "<gpx></gpx>", {}),
        ("gpx-check", "<html><body/></html>", {}),
        ("gpx-check", GPX, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool(tid, TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
