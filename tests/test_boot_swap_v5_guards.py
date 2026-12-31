"""Boot swap: fifth version is the sole formal boot animation.

Hughes 2026-12-26 tentatively picked preview v5 (warm choreography +
particle reassembly) and approved swapping it in. The old mascot-family
override code is deleted, not layered: one source authority
(frontend/src/workbench/boot-v5.js), built asset in both entries,
loader + standalone builder point at it, no old name anywhere.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend" / "src" / "workbench" / "boot-v5.js"
OLD_SRC = (ROOT / "frontend" / "src" / "workbench"
           / "jarvis-mascot-family-boot-override.js")
ASSET = ROOT / "ui2-clean" / "assets" / "boot-v5.js"
OLD_ASSET = (ROOT / "ui2-clean" / "assets"
             / "jarvis-mascot-family-boot-override.js")
OLD_ASSET_RT = (ROOT / "ui2-workbench" / "assets"
                / "jarvis-mascot-family-boot-override.js")


def test_v5_source_is_sole_authority():
    text = SRC.read_text(encoding="utf-8")
    for needle in ("mountJarvisBootV5", "window.__JARVIS_BOOT_MOUNT__",
                   "晨会角", "工位区", "茶水间旁", "指挥全局",
                   "prefers-reduced-motion", "/v1/health",
                   "min-height:44px", ".jb5-skip:focus-visible"):
        assert needle in text, needle
    for banned in ("jm-orbit", "jm-family", "THE MASCOT FAMILY",
                   "mountJarvisMascotFamilyBoot"):
        assert banned not in text, banned


def test_old_boot_code_deleted_everywhere():
    assert not OLD_SRC.exists()
    assert not OLD_ASSET.exists()
    assert not OLD_ASSET_RT.exists()
    for rel in ("frontend/vite.boot.config.ts",
                "frontend/src/workbench/boot-chunk.ts",
                "ui2-clean/index.html", "ui2-workbench/index.html",
                "ui2-clean/build-standalone.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "jarvis-mascot-family-boot-override" not in text, rel
        assert "boot-v5" in text, rel


def test_built_asset_matches_v5():
    text = ASSET.read_text(encoding="utf-8")
    assert "mountJarvisBootV5" in text
    rt = (ROOT / "ui2-workbench" / "assets" / "boot-v5.js").read_bytes()
    assert rt == ASSET.read_bytes()
