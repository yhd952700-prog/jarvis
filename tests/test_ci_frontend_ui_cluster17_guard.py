"""Private workbench shell must not be indexed or leak its URL.

Both shipped trees are Hughes's personal workbench (standalone PWA,
same backend data on desktop and phone), yet neither index declared
robots or referrer policy: if the shell is ever reachable beyond the
local backend (tunnel, reverse proxy, LAN), search engines may index
the private shell and outbound links leak the workbench URL in the
Referer header. Pin: both indexes declare robots noindex,nofollow
and referrer same-origin, and the index twins stay byte-identical.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("ui2-clean", "ui2-workbench")


def _meta(html: str, name: str):
    match = re.search(
        r'<meta name="%s" content="([^"]*)"' % re.escape(name), html)
    return match.group(1) if match else None


def test_private_shell_declares_robots_noindex():
    for tree in TREES:
        html = (ROOT / tree / "index.html").read_text(encoding="utf-8")
        assert _meta(html, "robots") == "noindex,nofollow", (
            f"{tree}/index.html private shell lacks "
            '<meta name="robots" content="noindex,nofollow">')


def test_private_shell_declares_referrer_same_origin():
    for tree in TREES:
        html = (ROOT / tree / "index.html").read_text(encoding="utf-8")
        assert _meta(html, "referrer") == "same-origin", (
            f"{tree}/index.html private shell lacks "
            '<meta name="referrer" content="same-origin">')


def test_index_twins_stay_byte_identical():
    clean = (ROOT / "ui2-clean" / "index.html").read_bytes()
    workbench = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert clean == workbench, "ui2-clean/ui2-workbench index drifted"
