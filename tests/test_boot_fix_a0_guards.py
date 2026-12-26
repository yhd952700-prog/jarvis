"""Batch A0: boot v5 mascot images embedded, no host dependency.

Hughes 2026-12-26 screenshot of the fixed-name single file showed
the boot bands with broken-image icons and role-name alt text:
mascotRecords was empty in his opening state because boot-v5 read
the host page's AVATARS global, which was not available there
(headless file:// opening had it, so screenshots passed). The boot
animation must be self-contained: its 14 mascot images are embedded
as data URIs in the boot-v5 sole authority itself, so the single
file shows them however it is opened. Shape unchanged.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend" / "src" / "workbench" / "boot-v5.js"
ASSET = ROOT / "ui2-clean" / "assets" / "boot-v5.js"
ASSET_RT = ROOT / "ui2-workbench" / "assets" / "boot-v5.js"
DATA_URI = re.compile(r"data:image/webp;base64,[A-Za-z0-9+/=]{1000,}")


def test_boot_v5_embeds_14_mascot_images():
    text = SRC.read_text(encoding="utf-8")
    assert len(DATA_URI.findall(text)) == 14


def test_boot_v5_has_no_host_avatars_dependency():
    text = SRC.read_text(encoding="utf-8")
    assert "AVATARS" not in text
    assert "suppliedMascots" not in text


def test_built_assets_embed_images_and_match():
    for asset in (ASSET, ASSET_RT):
        text = asset.read_text(encoding="utf-8")
        assert len(DATA_URI.findall(text)) == 14, asset
    assert ASSET.read_bytes() == ASSET_RT.read_bytes()
