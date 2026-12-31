"""Safe-area padding is dead without viewport-fit=cover.

Both shipped index twins pad phone sheets with
env(safe-area-inset-top/bottom), but the viewport meta declared no
viewport-fit=cover: iOS reports every safe-area inset as 0 unless the
page opts into covering the notch / home-indicator area, so the
padding silently collapsed on the phones it was written for. Pin:
any shipped index using safe-area-inset must declare
viewport-fit=cover in its viewport meta, and the twins stay equal.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("ui2-clean", "ui2-workbench")


def _index(tree: str) -> str:
    return (ROOT / tree / "index.html").read_text(encoding="utf-8")


def test_safe_area_users_declare_viewport_fit_cover():
    for tree in TREES:
        html = _index(tree)
        if "safe-area-inset" not in html:
            continue
        viewport = re.search(
            r'<meta name="viewport" content="([^"]*)"', html)
        assert viewport, f"{tree}/index.html lacks viewport meta"
        directives = {
            part.strip().split("=")[0]: part.strip().split("=", 1)[-1]
            for part in viewport.group(1).split(",")
            if part.strip()
        }
        assert directives.get("viewport-fit") == "cover", (
            f"{tree}/index.html uses safe-area-inset but viewport "
            f"lacks viewport-fit=cover: {viewport.group(1)!r}")


def test_index_twins_stay_byte_identical():
    clean = (ROOT / "ui2-clean" / "index.html").read_bytes()
    workbench = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert clean == workbench, "ui2-clean/ui2-workbench index drifted"
