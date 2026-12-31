"""Boot beauty landing (Hughes approved preview 2026-12-28)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BOOT = (ROOT / "frontend/src/workbench/boot-v5.js").read_text(encoding="utf-8")
ASSET = (ROOT / "ui2-clean/assets/boot-v5.js").read_bytes()
ASSET_RT = (ROOT / "ui2-workbench/assets/boot-v5.js").read_bytes()

def test_fresh_background_follows_system():
    assert "#f4f6f8" in BOOT and "#141a21" in BOOT
    assert "#f7ead2" not in BOOT and "#efe0c8" not in BOOT
    assert "prefers-color-scheme: dark" in BOOT

def test_preview_beauty_landed():
    for needle in ("jb5-glow", "jb5-disc", "jb5-shadow", "jb5-acc",
                   "jb5-ceo-card", "font-weight:300", "letter-spacing:.42em"):
        assert needle in BOOT, needle
    assert ".jb5-caption{display:none}" in BOOT.replace(" ", "")
    assert "480 + COUNT * 85 + 1250" in BOOT
    assert "__JARVIS_MASCOT_FAMILY__" in BOOT
    assert "点任意处跳过" in BOOT

def test_assets_in_sync():
    assert ASSET == ASSET_RT
    assert b"jb5-glow" in ASSET
