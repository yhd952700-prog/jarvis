"""Manifest description and CSS color schemes need head companions.

Both shipped trees declare a description in the manifest and declare
color-scheme: light / dark in CSS, but neither index carried the head
companions: no meta description (search/share previews and the
Lighthouse meta-description audit see a blank page summary) and no
meta color-scheme (browser chrome, scrollbars and forced-dark
decisions run before the stylesheet parses, so a dark shell can flash
light chrome). Pin: index meta description matches the manifest
description, a tree whose CSS declares both schemes declares
meta color-scheme "light dark", and the index twins stay
byte-identical.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("ui2-clean", "ui2-workbench")


def _meta(html: str, name: str):
    match = re.search(
        r'<meta name="%s" content="([^"]*)"' % re.escape(name), html)
    return match.group(1) if match else None


def test_index_meta_description_matches_manifest():
    for tree in TREES:
        manifest = json.loads(
            (ROOT / tree / "manifest.webmanifest").read_text(
                encoding="utf-8"))
        html = (ROOT / tree / "index.html").read_text(encoding="utf-8")
        assert _meta(html, "description") == manifest["description"], (
            f"{tree}/index.html meta description must match manifest "
            f"description {manifest['description']!r}")


def test_dual_color_scheme_css_declares_meta():
    for tree in TREES:
        html = (ROOT / tree / "index.html").read_text(encoding="utf-8")
        if "color-scheme:light" in html and "color-scheme:dark" in html:
            assert _meta(html, "color-scheme") == "light dark", (
                f"{tree}/index.html CSS declares light+dark schemes "
                'but lacks <meta name="color-scheme" '
                'content="light dark">')


def test_index_twins_stay_byte_identical():
    clean = (ROOT / "ui2-clean" / "index.html").read_bytes()
    workbench = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert clean == workbench, "ui2-clean/ui2-workbench index drifted"
