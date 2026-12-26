"""资产核查守卫（2026-12-26 asset-check）。

出包必备清单此前只钉 index/sw/manifest/icon-192/rig base：
icon-512（manifest 引用）、living-3d.js 与 living3d 世界/建筑/家具
GLB 缺失时 copy_ui2_workbench 不拦包，装完 3D 办公室静默坏。
本守卫钉住：必备清单含上述资产、world.json 家具类型与 GLB
一一对应、manifest 图标尺寸与文件一致、双入口资产逐字一致。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    assert head[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", head[16:24])


def test_packaging_requires_living3d_and_icon512_assets():
    text = (ROOT / "packaging/stage_payload.py").read_text(encoding="utf-8-sig")
    for rel in (
        "icons/icon-512.png",
        "assets/living-3d.js",
        "assets/living3d/world/world.json",
        "assets/living3d/building/building-L1.glb",
        "assets/living3d/building/building-L2.glb",
        "assets/living3d/LICENSE",
    ):
        assert rel in text, f"copy_ui2_workbench 必备清单缺 {rel}"
    # 家具 GLB 按 world.json 类型逐一校验，缺一拦包（不硬编码清单）
    assert "furniture" in text and ".glb" in text.split("def copy_ui2_workbench")[1].split("\ndef ")[0]


def test_world_fixture_types_match_furniture_glb():
    for base in ("ui2-clean", "ui2-workbench"):
        world = json.loads(
            (ROOT / base / "assets/living3d/world/world.json").read_text(encoding="utf-8")
        )
        types = {f["type"] for f in world["fixtures"]}
        furniture = {
            p.stem for p in (ROOT / base / "assets/living3d/furniture").glob("*.glb")
        }
        assert types == furniture, (base, sorted(types ^ furniture))
        for glb in (ROOT / base / "assets/living3d").rglob("*.glb"):
            assert glb.read_bytes()[:4] == b"glTF", glb


def test_manifest_icons_exist_with_declared_sizes():
    for base in ("ui2-clean", "ui2-workbench"):
        manifest = json.loads((ROOT / base / "manifest.webmanifest").read_text(encoding="utf-8"))
        for icon in manifest["icons"]:
            path = ROOT / base / icon["src"]
            assert path.is_file(), path
            declared = tuple(int(n) for n in icon["sizes"].split("x"))
            assert _png_size(path) == declared, (path, declared)


def test_dual_entry_assets_byte_identical():
    def tree(base: Path) -> dict[str, str]:
        return {
            str(p.relative_to(base)): hashlib.md5(p.read_bytes()).hexdigest()
            for p in sorted(base.rglob("*"))
            if p.is_file()
        }

    clean = tree(ROOT / "ui2-clean/assets")
    workbench = tree(ROOT / "ui2-workbench/assets")
    assert clean == workbench
    for name in ("icon-192.png", "icon-512.png"):
        assert (ROOT / "ui2-clean/icons" / name).read_bytes() == (
            ROOT / "ui2-workbench/icons" / name
        ).read_bytes()
