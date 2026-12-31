"""Audit-monetise wiring88: tcx-check entry.

tcx-check is new: lxml (BSD-3-Clause, already declared, sole XML
authority src.common.xml_parse) parses pasted TCX, only activity/
lap/trackpoint counts, presence flags and whitelisted sport return
-- heart-rate values, coordinates and timestamps never echo.
Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

TCX = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<TrainingCenterDatabase '
    'xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2">'
    '<Activities><Activity Sport="Running">'
    '<Id>2026-12-30T08:00:00Z</Id>'
    '<Lap StartTime="2026-12-30T08:00:00Z"><Track>'
    '<Trackpoint><Time>2026-12-30T08:00:01Z</Time>'
    '<Position><LatitudeDegrees>31.2</LatitudeDegrees>'
    '<LongitudeDegrees>121.5</LongitudeDegrees></Position>'
    '<HeartRateBpm><Value>187</Value></HeartRateBpm></Trackpoint>'
    '<Trackpoint><Time>2026-12-30T08:00:02Z</Time></Trackpoint>'
    '</Track></Lap></Activity></Activities>'
    '</TrainingCenterDatabase>'
)


def test_entry_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "tcx-check" in tools
    assert tools["tcx-check"]["library"] == "lxml"
    assert tools["tcx-check"]["api_connected"] is True
    assert tools["tcx-check"]["frontend_connected"] is True
    assert tools["tcx-check"]["frontend_entry"]["example_text"]
    # Anchor: sibling entries must survive this batch (no rollback).
    assert "kml-check" in tools
    assert "gemtext-check" in tools
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 165


def test_runs_blind_and_fails_closed():
    ok = run_tool("tcx-check", TextToolRunRequest(
        text=TCX, options={}))["result"]
    assert ok == {"activity_count": 1, "lap_count": 1,
                  "trackpoint_count": 2, "has_heart_rate": True,
                  "has_position": True, "sport": "Running"}
    assert "187" not in str(ok) and "121.5" not in str(ok)
    assert "2026-12-30" not in str(ok)

    rng = random.Random(88)
    sports = ["Running", "Biking", "Swimming", "Walking", "Other"]
    for _ in range(50):
        acts = rng.randrange(1, 4)
        laps = rng.randrange(1, 4)
        points = rng.randrange(1, 6)
        sport = rng.choice(sports + ["SecretSport"])
        parts = ['<TrainingCenterDatabase '
                 'xmlns="http://www.garmin.com/xmlschemas/'
                 'TrainingCenterDatabase/v2"><Activities>']
        for _a in range(acts):
            parts.append('<Activity Sport="%s">' % sport)
            for _l in range(laps):
                parts.append("<Lap><Track>")
                for _p in range(points):
                    parts.append("<Trackpoint/>")
                parts.append("</Track></Lap>")
            parts.append("</Activity>")
        parts.append("</Activities></TrainingCenterDatabase>")
        got = run_tool("tcx-check", TextToolRunRequest(
            text="".join(parts), options={}))["result"]
        assert got["activity_count"] == acts
        assert got["lap_count"] == acts * laps
        assert got["trackpoint_count"] == acts * laps * points
        assert got["has_heart_rate"] is False
        assert got["has_position"] is False
        assert got["sport"] == (sport if sport in sports else "Other")
        assert "SecretSport" not in str(got)

    for bad_text, bad_options in [
        ("", {}),
        ("not xml", {}),
        ("<TrainingCenterDatabase></TrainingCenterDatabase>", {}),
        ("<TrainingCenterDatabase><Activities>"
         "<Activity Sport=\"Running\"/></Activities>"
         "</TrainingCenterDatabase>", {}),
        ("<html><body/></html>", {}),
        (TCX, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("tcx-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
