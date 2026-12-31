"""Shipped shell must declare tab / home-screen icons, not only PWA ones.

Both shipped trees carry icons/icon-192.png + icon-512.png and the
webmanifest registers them for install, but index.html declared no
rel="icon" / rel="apple-touch-icon": browser tabs fell back to
/favicon.ico (no such file in the tree) and iOS home-screen used a
page screenshot. Pin: both index twins declare both links, every
declared/manifest icon resolves in its own tree, PNG dimensions match
the declared sizes, and meta theme-color matches the manifest.
"""

import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("ui2-clean", "ui2-workbench")


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path} is not a PNG"
    return struct.unpack(">II", data[16:24])


def _head(tree: str) -> str:
    html = (ROOT / tree / "index.html").read_text(encoding="utf-8")
    return html[: html.index("</head>")]


def test_index_declares_tab_and_touch_icons_that_resolve():
    for tree in TREES:
        head = _head(tree)
        for rel in ("icon", "apple-touch-icon"):
            match = re.search(
                rf'<link rel="{rel}"[^>]*href="([^"]+)"', head)
            assert match, f"{tree}/index.html lacks rel={rel!r} link"
            target = ROOT / tree / match.group(1)
            assert target.is_file(), f"{tree} {rel} href dangling: {match.group(1)}"
        icon = re.search(r'<link rel="icon"[^>]*>', head).group(0)
        sizes = re.search(r'sizes="(\d+)x(\d+)"', icon)
        assert sizes, f"{tree} rel=icon must declare sizes"
        href = re.search(r'href="([^"]+)"', icon).group(1)
        assert _png_size(ROOT / tree / href) == (
            int(sizes.group(1)), int(sizes.group(2)))


def test_manifest_icons_resolve_at_declared_sizes_and_theme_matches():
    for tree in TREES:
        manifest = json.loads(
            (ROOT / tree / "manifest.webmanifest").read_text(encoding="utf-8"))
        assert manifest["icons"], f"{tree} manifest has no icons"
        for entry in manifest["icons"]:
            target = ROOT / tree / entry["src"]
            assert target.is_file(), f"{tree} manifest icon dangling: {entry['src']}"
            width, height = entry["sizes"].split("x")
            assert _png_size(target) == (int(width), int(height)), entry
        theme = re.search(
            r'<meta name="theme-color" content="([^"]+)"', _head(tree))
        assert theme and theme.group(1) == manifest["theme_color"], tree
