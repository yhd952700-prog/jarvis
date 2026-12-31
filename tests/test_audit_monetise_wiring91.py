"""Audit-monetise wiring91: svg-check entry.

svg-check is new: svgelements (MIT, already declared, sole SVG
parsing authority in src/documents/svg_job.py, gated first by
lxml via src.common.xml_parse) parses pasted SVG, only
shape/text/image/link counts and viewBox presence return --
titles, text, hrefs never echo. Unparseable input fails
closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    '<title>SecretTitle</title>'
    '<rect width="5" height="5"/><circle r="2"/>'
    '<text>SecretText</text>'
    '<image href="secret.png"/>'
    '<a href="https://secret.example.com">'
    '<rect width="1" height="1"/></a></svg>'
)


def test_entry_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "svg-check" in tools
    assert tools["svg-check"]["library"] == "svgelements"
    assert tools["svg-check"]["api_connected"] is True
    assert tools["svg-check"]["frontend_connected"] is True
    assert tools["svg-check"]["frontend_entry"]["example_text"]
    # Anchor: sibling entries must survive this batch (no rollback).
    assert "musicxml-check" in tools
    assert "osm-check" in tools
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 184


def test_runs_blind_and_fails_closed():
    ok = run_tool("svg-check", TextToolRunRequest(
        text=SVG, options={}))["result"]
    assert ok == {"shape_count": 3, "text_count": 1,
                  "image_count": 1, "link_count": 1,
                  "has_viewbox": True}
    for secret in ("SecretTitle", "SecretText", "secret"):
        assert secret not in str(ok)

    rng = random.Random(91)
    for _ in range(50):
        rects = rng.randrange(0, 5)
        texts = rng.randrange(0, 4)
        images = rng.randrange(0, 3)
        links = rng.randrange(0, 3)
        viewbox = rng.random() < 0.5
        if not (rects or texts or images):
            rects = 1
        body = ['<rect width="1" height="1"/>'] * rects
        body += ['<text>SecretVal</text>'] * texts
        body += ['<image href="s.png"/>'] * images
        body += ['<a href="https://s.example.com"></a>'] * links
        text = ('<svg xmlns="http://www.w3.org/2000/svg"'
                + (' viewBox="0 0 1 1"' if viewbox else '')
                + '>' + "".join(body) + '</svg>')
        got = run_tool("svg-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got == {
            "shape_count": rects,
            "text_count": texts,
            "image_count": images,
            "link_count": links,
            "has_viewbox": viewbox,
        }
        assert "SecretVal" not in str(got)

    for bad_text, bad_options in [
        ("", {}),
        ("not xml", {}),
        ("<svg></svg>", {}),
        ("<html><body/></html>", {}),
        (SVG, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("svg-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
