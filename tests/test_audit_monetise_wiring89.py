"""Audit-monetise wiring89: osm-check entry.

osm-check is new: lxml (BSD-3-Clause, already declared, sole XML
authority src.common.xml_parse) parses pasted OSM, only node/way/
relation/tag counts and bounds presence return -- coordinates, tag
values, usernames and generator strings never echo. Unparseable
input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

OSM = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<osm version="0.6" generator="SecretGen">'
    '<bounds minlat="31.0" minlon="121.0" maxlat="31.5" maxlon="121.9"/>'
    '<node id="1" lat="31.2" lon="121.5" user="SecretUser">'
    '<tag k="name" v="SecretPlace"/></node>'
    '<node id="2" lat="31.3" lon="121.6"/>'
    '<way id="3"><nd ref="1"/><nd ref="2"/>'
    '<tag k="highway" v="residential"/></way>'
    '<relation id="4"><member type="way" ref="3" role="outer"/>'
    '<tag k="type" v="multipolygon"/></relation>'
    '</osm>'
)


def test_entry_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "osm-check" in tools
    assert tools["osm-check"]["library"] == "lxml"
    assert tools["osm-check"]["api_connected"] is True
    assert tools["osm-check"]["frontend_connected"] is True
    assert tools["osm-check"]["frontend_entry"]["example_text"]
    # Anchor: sibling entries must survive this batch (no rollback).
    assert "tcx-check" in tools
    assert "kml-check" in tools
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 166


def test_runs_blind_and_fails_closed():
    ok = run_tool("osm-check", TextToolRunRequest(
        text=OSM, options={}))["result"]
    assert ok == {"node_count": 2, "way_count": 1,
                  "relation_count": 1, "tag_count": 3,
                  "has_bounds": True}
    for secret in ("SecretGen", "SecretUser", "SecretPlace",
                   "31.2", "121.5", "residential"):
        assert secret not in str(ok)

    rng = random.Random(89)
    for _ in range(50):
        nodes = rng.randrange(0, 6)
        ways = rng.randrange(0, 4)
        rels = rng.randrange(0, 3)
        if not nodes + ways + rels:
            nodes = 1
        bounds = rng.random() < 0.5
        parts = ['<osm version="0.6">']
        if bounds:
            parts.append('<bounds minlat="0" minlon="0" '
                         'maxlat="1" maxlon="1"/>')
        tags = 0
        for i in range(nodes):
            t = rng.randrange(0, 3)
            tags += t
            parts.append('<node id="%d" lat="1" lon="2">%s</node>'
                         % (i, '<tag k="a" v="SecretVal"/>' * t))
        for i in range(ways):
            t = rng.randrange(0, 3)
            tags += t
            parts.append('<way id="%d">%s</way>'
                         % (i, '<tag k="a" v="SecretVal"/>' * t))
        for i in range(rels):
            t = rng.randrange(0, 3)
            tags += t
            parts.append('<relation id="%d">%s</relation>'
                         % (i, '<tag k="a" v="SecretVal"/>' * t))
        parts.append('</osm>')
        got = run_tool("osm-check", TextToolRunRequest(
            text="".join(parts), options={}))["result"]
        assert got == {"node_count": nodes, "way_count": ways,
                       "relation_count": rels, "tag_count": tags,
                       "has_bounds": bounds}
        assert "SecretVal" not in str(got)

    for bad_text, bad_options in [
        ("", {}),
        ("not xml", {}),
        ("<osm></osm>", {}),
        ("<osm><bounds minlat=\"0\" minlon=\"0\" "
         "maxlat=\"1\" maxlon=\"1\"/></osm>", {}),
        ("<html><body/></html>", {}),
        (OSM, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("osm-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
