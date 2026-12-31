"""Audit-monetise wiring90: musicxml-check entry.

musicxml-check is new: lxml (BSD-3-Clause, already declared, sole
XML authority src.common.xml_parse) parses pasted MusicXML, only
part/measure/note counts and lyric/rest presence return -- work
titles, part names, lyrics and pitches never echo. Unparseable
input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

SCORE = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<score-partwise version="4.0">'
    '<work><work-title>SecretTitle</work-title></work>'
    '<part-list><score-part id="P1">'
    '<part-name>SecretPart</part-name></score-part></part-list>'
    '<part id="P1"><measure number="1">'
    '<note><pitch><step>C</step><octave>4</octave></pitch>'
    '<lyric><text>SecretLyric</text></lyric></note>'
    '<note><rest/></note>'
    '</measure><measure number="2"><note><pitch><step>D</step>'
    '</pitch></note></measure></part></score-partwise>'
)


def test_entry_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "musicxml-check" in tools
    assert tools["musicxml-check"]["library"] == "lxml"
    assert tools["musicxml-check"]["api_connected"] is True
    assert tools["musicxml-check"]["frontend_connected"] is True
    assert tools["musicxml-check"]["frontend_entry"]["example_text"]
    # Anchor: sibling entries must survive this batch (no rollback).
    assert "osm-check" in tools
    assert "tcx-check" in tools
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 183


def test_runs_blind_and_fails_closed():
    ok = run_tool("musicxml-check", TextToolRunRequest(
        text=SCORE, options={}))["result"]
    assert ok == {"part_count": 1, "measure_count": 2,
                  "note_count": 3, "has_lyrics": True,
                  "has_rest": True}
    for secret in ("SecretTitle", "SecretPart", "SecretLyric"):
        assert secret not in str(ok)

    rng = random.Random(90)
    for _ in range(50):
        parts = rng.randrange(1, 4)
        measures = rng.randrange(1, 5)
        notes = rng.randrange(0, 6)
        lyrics = rng.random() < 0.5
        rest = rng.random() < 0.5
        body = []
        for p in range(parts):
            body.append('<part id="P%d">' % p)
            for m in range(measures):
                body.append('<measure number="%d">' % m)
                for _n in range(notes):
                    body.append('<note><pitch><step>E</step></pitch>')
                    if lyrics:
                        body.append(
                            '<lyric><text>SecretVal</text></lyric>')
                    body.append('</note>')
                if rest:
                    body.append('<note><rest/></note>')
                body.append('</measure>')
            body.append('</part>')
        text = ('<score-partwise>' + "".join(body)
                + '</score-partwise>')
        got = run_tool("musicxml-check", TextToolRunRequest(
            text=text, options={}))["result"]
        total_notes = parts * measures * (notes + (1 if rest else 0))
        assert got == {
            "part_count": parts,
            "measure_count": parts * measures,
            "note_count": total_notes,
            "has_lyrics": bool(lyrics and notes),
            "has_rest": rest,
        }
        assert "SecretVal" not in str(got)

    for bad_text, bad_options in [
        ("", {}),
        ("not xml", {}),
        ("<score-partwise></score-partwise>", {}),
        ("<html><body/></html>", {}),
        (SCORE, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("musicxml-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
