"""Audit-monetise wiring87: kml-check entry.

kml-check is new: lxml (BSD-3-Clause, already declared, sole XML
authority src.common.xml_parse) parses pasted KML, only placemark/
folder/coordinate counts return -- names, descriptions and
coordinates never echo. Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

KML = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
    '<Folder><name>Secret Folder</name>'
    '<Placemark><name>Secret Depot</name>'
    '<Point><coordinates>121.5,31.2,0</coordinates></Point>'
    '</Placemark>'
    '<Placemark><name>Secret Route</name><LineString>'
    '<coordinates>121.5,31.2,0 121.6,31.3,0</coordinates>'
    '</LineString></Placemark>'
    '</Folder></Document></kml>'
)


def test_entry_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "kml-check" in tools
    assert tools["kml-check"]["library"] == "lxml"
    assert tools["kml-check"]["api_connected"] is True
    assert tools["kml-check"]["frontend_connected"] is True
    assert tools["kml-check"]["frontend_entry"]["example_text"]
    # Anchor: sibling entries must survive this batch (no rollback).
    assert "gpx-check" in tools
    assert "nbib-check" in tools
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 164


def test_runs_blind_and_fails_closed():
    ok = run_tool("kml-check", TextToolRunRequest(
        text=KML, options={}))["result"]
    assert ok == {"placemark_count": 2, "coordinate_count": 3,
                  "folder_count": 1, "has_document": True}
    assert "Secret" not in str(ok) and "121.5" not in str(ok)

    rng = random.Random(87)
    for _ in range(50):
        marks = rng.randrange(1, 6)
        coords = rng.randrange(1, 5)
        parts = ['<kml xmlns="http://www.opengis.net/kml/2.2">'
                 '<Document>']
        for _i in range(marks):
            tuples = " ".join(["1,2,0"] * coords)
            parts.append(
                "<Placemark><Point><coordinates>"
                + tuples + "</coordinates></Point></Placemark>")
        parts.append("</Document></kml>")
        got = run_tool("kml-check", TextToolRunRequest(
            text="".join(parts), options={}))["result"]
        assert got["placemark_count"] == marks
        assert got["coordinate_count"] == marks * coords
        assert got["folder_count"] == 0
        assert got["has_document"] is True

    for bad_text, bad_options in [
        ("", {}),
        ("not xml", {}),
        ("<kml></kml>", {}),
        ("<kml><Document></Document></kml>", {}),
        ("<html><body/></html>", {}),
        (KML, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("kml-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
