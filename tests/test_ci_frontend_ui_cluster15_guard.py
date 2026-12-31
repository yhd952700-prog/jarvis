"""Standalone manifest without capable metas is not standalone on iOS.

Both shipped trees declare display=standalone in the manifest and ship
an apple-touch-icon, but neither index declared
apple-mobile-web-app-capable / mobile-web-app-capable: iOS home-screen
launches fall back to Safari chrome instead of the standalone shell
the manifest promises, and the home-screen label falls back to the
page title instead of the manifest short_name. Pin: a tree whose
manifest asks for an app display mode must declare both capable metas
in its index, with the apple title matching manifest short_name, and
the index twins stay byte-identical.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("ui2-clean", "ui2-workbench")
APP_DISPLAYS = {"standalone", "fullscreen", "minimal-ui"}


def _meta(html: str, name: str):
    match = re.search(
        r'<meta name="%s" content="([^"]*)"' % re.escape(name), html)
    return match.group(1) if match else None


def test_standalone_manifest_declares_capable_metas():
    for tree in TREES:
        manifest = json.loads(
            (ROOT / tree / "manifest.webmanifest").read_text(
                encoding="utf-8"))
        if manifest.get("display") not in APP_DISPLAYS:
            continue
        html = (ROOT / tree / "index.html").read_text(encoding="utf-8")
        for name in ("mobile-web-app-capable",
                     "apple-mobile-web-app-capable"):
            assert _meta(html, name) == "yes", (
                f"{tree}/index.html manifest display="
                f"{manifest['display']} but lacks "
                f'<meta name="{name}" content="yes">')
        assert _meta(html, "apple-mobile-web-app-title") == \
            manifest["short_name"], (
                f"{tree}/index.html apple-mobile-web-app-title must "
                f"match manifest short_name {manifest['short_name']!r}")


def test_index_twins_stay_byte_identical():
    clean = (ROOT / "ui2-clean" / "index.html").read_bytes()
    workbench = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert clean == workbench, "ui2-clean/ui2-workbench index drifted"
