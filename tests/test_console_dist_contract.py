"""发布前端 dist 契约测试（护栏 6：守发布物而非源码）。

断言对象是仓库根 ``console/`` 的发布 dist 本体——index.html 的主题挂载、
PWA 链接、wb 世代标记、主题叠加层四文件、资产可达性与签章指纹。
与 scripts/check_frontend_guardrails.py 同口径（脚本是发布清单入口，
本测试把同一组断言钉进 pytest 子集，防回归）。

注：os 世代的 vitest（已随 consoleos 线删除）是源码测试，非发布物覆盖，与本文件无关。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONSOLE = ROOT / "console"
sys.path.insert(0, str(ROOT / "scripts"))

from check_frontend_guardrails import (  # noqa: E402
    _reachability,
    check_canon,
    check_dom,
    check_fingerprint,
)


def test_dist_canon_wb_generation_and_theme_files():
    assert check_canon() == []


def test_dist_index_links_manifest_and_theme():
    html = (CONSOLE / "index.html").read_text(encoding="utf-8", errors="ignore")
    assert "manifest.webmanifest" in html
    assert "theme/jarvis-theme.css" in html
    assert "theme/jarvis-future-theme.css" in html


def test_dist_no_orphan_assets():
    assets, seen = _reachability()
    assert assets - seen == set()


def test_dist_fingerprint_matches_stamp():
    assert check_fingerprint() == []


def test_dist_dom_contract_hooks_present():
    assert check_dom() == []


def _png_size(path: Path) -> tuple[int, int]:
    """PNG IHDR 宽高（不依赖 PIL，测试环境不保证装了 Pillow）。"""
    import struct

    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path} 不是 PNG"
    return struct.unpack(">II", data[16:24])


def test_dist_pwa_icons_manifest_sw_real_and_sized():
    """B2：PWA 图标/manifest/sw 真实存在且尺寸与声明一致。

    历史缺陷：icon-512-maskable.png 与 icon-512.png 是同一文件
    （maskable 无安全边距，圆形裁切切主体）、favicon 用非方形图、
    源码侧 console-src/public/ 缺 manifest/sw/splash/pwa-shot
    （dist 不是源码纯产物）。本测试把三者都钉死。
    """
    manifest = json.loads(
        (CONSOLE / "manifest.webmanifest").read_text(encoding="utf-8")
    )
    by_purpose = {}
    for icon in manifest["icons"]:
        target = CONSOLE / icon["src"].lstrip("/")
        assert target.is_file(), f"manifest 图标不存在: {icon['src']}"
        declared = tuple(int(n) for n in icon["sizes"].split("x"))
        assert _png_size(target) == declared, (
            f"{icon['src']} 实际尺寸 {_png_size(target)} != 声明 {declared}"
        )
        by_purpose.setdefault(icon.get("purpose", "any"), []).append(target)
    for shot in manifest.get("screenshots", []):
        target = CONSOLE / shot["src"].lstrip("/")
        assert target.is_file(), f"manifest 截图不存在: {shot['src']}"
        declared = tuple(int(n) for n in shot["sizes"].split("x"))
        assert _png_size(target) == declared

    maskable = by_purpose["maskable"][0]
    any_512 = [p for p in by_purpose["any"] if _png_size(p) == (512, 512)][0]
    assert maskable.read_bytes() != any_512.read_bytes(), (
        "maskable 图标与 any 512 同文件——无安全边距，系统裁切会切主体"
    )

    html = (CONSOLE / "index.html").read_text(encoding="utf-8", errors="ignore")
    favicon = re.search(r'rel="icon"[^>]*href="([^"]+)"', html)
    assert favicon, "index.html 缺 rel=icon"
    favicon_path = CONSOLE / favicon.group(1).lstrip("/")
    assert favicon_path.is_file()
    width, height = _png_size(favicon_path)
    assert width == height, f"favicon 非方形: {width}x{height}"

    sw = (CONSOLE / "sw.js").read_text(encoding="utf-8")
    precache = re.search(r"PRECACHE_ASSETS = \[(.*?)\];", sw, re.S)
    assert precache, "sw.js 缺 PRECACHE_ASSETS"
    for asset in re.findall(r'"(/assets/[^"]+)"', precache.group(1)):
        assert (CONSOLE / asset.lstrip("/")).is_file(), (
            f"sw 预缓存资产不存在: {asset}"
        )

    # 源码侧必须能重建 PWA 面：public/ 与 dist 逐字节一致。
    public = ROOT / "console-src" / "public"
    for name in (
        "manifest.webmanifest",
        "sw.js",
        "icon-192.png",
        "icon-512.png",
        "icon-512-maskable.png",
        "apple-touch-icon.png",
        "pwa-shot-narrow.png",
        "pwa-shot-wide.png",
    ):
        assert (public / name).is_file(), f"console-src/public 缺 {name}"
        assert (public / name).read_bytes() == (CONSOLE / name).read_bytes(), (
            f"console-src/public/{name} 与 dist 不一致"
        )
    for splash in CONSOLE.glob("splash-*.png"):
        assert (public / splash.name).is_file(), (
            f"console-src/public 缺 {splash.name}"
        )
        declared = tuple(
            int(n) for n in splash.stem.removeprefix("splash-").split("x")
        )
        assert _png_size(splash) == declared
