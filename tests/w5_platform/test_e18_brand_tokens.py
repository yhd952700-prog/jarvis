"""E18 品牌一致性 + Design Tokens 唯一权威测试（2026-12-19 收敛）。

唯一权威 = ui2-clean/index.html :root（127 变量，beauty4批1+5/批2滚动条+3/批3删死令牌-1、ci7 tokens 再生 126 后实测）；
design/tokens.json 是其生成镜像；旧 console --jarvis-* 值冻结不变。
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

LEGACY = {
    "--jarvis-accent": "#E8821E",
    "--jarvis-accent-ink": "#A8540D",
    "--jarvis-bg": "#FFFFFF",
    "--jarvis-card": "#F5F5F5",
    "--jarvis-glacier": "#7FB8D8",
    "--jarvis-ink": "#1A1A1A",
    "--jarvis-ink-2": "#5C5C5C",
    "--jarvis-line": "#E5E5E5",
    "--jarvis-rail": "#F5F5F5",
    "--jarvis-space": "16px",
    "--jarvis-radius": "12px",
    "--jarvis-font": '-apple-system,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif',
}


def _generator():
    spec = importlib.util.spec_from_file_location(
        "generate_design_tokens", ROOT / "scripts" / "generate_design_tokens.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _root_vars(css: str) -> dict:
    block = css[css.index(":root{"):]
    block = block[:block.index("}")]
    return {n: v.strip() for n, v in re.findall(r"(--[a-zA-Z0-9-]+)\s*:\s*([^;}]+);?", block)}


def test_brand_lockup_unchanged_everywhere():
    brand = json.loads((ROOT / "src" / "brand.json").read_text(encoding="utf-8"))
    lockup = f"{brand['name_en']} · {brand['name_zh']}"
    assert lockup == "Jarvis · 贾维斯"
    assert (ROOT / "README.md").read_text(encoding="utf-8").splitlines()[0] == f"# {lockup}"
    # console 退役步6：旧面 present-only——整面缺席跳过旧 lockup
    # 核对（ui2 主面品牌由 brand.json/README/design 面钉住），
    # 旧面在位残缺照报。
    workbench = ROOT / "console-src" / "src" / "pages" / "Workbench.tsx"
    if (ROOT / "console-src").is_dir():
        assert lockup in workbench.read_text(encoding="utf-8")
    assert lockup in (ROOT / "design" / "VISUAL-SPEC.md").read_text(encoding="utf-8")
    site = (ROOT / "design" / "site" / "index.html").read_text(encoding="utf-8")
    assert f"<title>{lockup}</title>" in site
    assert "未发布" in site  # 骨架只本地预览，不冒充已上线


def test_tokens_json_is_generated_mirror_of_ui2_root():
    gen = _generator()
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    tokens = gen.extract_ui2_tokens(html)
    assert len(tokens) == 127  # backlog: --sp-hair 入/--comp-bg 并入 panel 后镜像实测 127 且一致 (--check rc0), 守卫计数配套
    assert tokens["--paper"] == "#f4f6f8"  # ci22 current 定版, mirror --check rc0
    assert tokens["--ink"] == "#1d232b"  # ci22 current 定版
    assert tokens["--ease-out"] == "cubic-bezier(.22,1,.36,1)"
    mirror = (ROOT / "design" / "tokens.json").read_text(encoding="utf-8")
    assert mirror == gen.render_tokens_json(tokens)
    assert json.loads(mirror)["tokens"] == tokens
    assert gen.main(["--check"]) == 0


def test_legacy_console_tokens_frozen_unchanged():
    # ci-latent: console 整删后旧面 present-only，但 design site/spec
    # 冻结核对不得随 skip 一起消失——旧面缺席只跳旧面两项。
    if (ROOT / "console-src").is_dir():
        css = (ROOT / "console-src" / "src" / "styles" / "tokens.css").read_text(encoding="utf-8")
        assert _root_vars(css) == LEGACY
        main_tsx = (ROOT / "console-src" / "src" / "main.tsx").read_text(encoding="utf-8")
        assert "./styles/tokens.css" in main_tsx
    site = (ROOT / "design" / "site" / "index.html").read_text(encoding="utf-8")
    assert _root_vars(site) == LEGACY
    assert "TOKENS:START" not in site
    assert "TOKENS:END" not in site
    spec = (ROOT / "design" / "VISUAL-SPEC.md").read_text(encoding="utf-8")
    assert "ui2-clean/index.html" in spec
    assert "唯一权威" in spec
    for value in LEGACY.values():
        if value.startswith("#"):
            assert value in spec  # 冻结值登记与实盘一致
