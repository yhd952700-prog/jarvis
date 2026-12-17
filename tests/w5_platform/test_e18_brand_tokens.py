"""E18 品牌一致性 + tokens 单一来源测试。"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _generator():
    spec = importlib.util.spec_from_file_location(
        "generate_design_tokens", ROOT / "scripts" / "generate_design_tokens.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_brand_lockup_unchanged_everywhere():
    brand = json.loads((ROOT / "src" / "brand.json").read_text(encoding="utf-8"))
    lockup = f"{brand['name_en']} · {brand['name_zh']}"
    assert lockup == "Jarvis · 贾维斯"
    assert (ROOT / "README.md").read_text(encoding="utf-8").splitlines()[0] == f"# {lockup}"
    # 无账号墙后锁文在工作台侧栏（Workbench.tsx wb-rail），不在 App.tsx。
    assert lockup in (ROOT / "console-src" / "src" / "pages" / "Workbench.tsx").read_text(encoding="utf-8")
    assert lockup in (ROOT / "design" / "VISUAL-SPEC.md").read_text(encoding="utf-8")
    site = (ROOT / "design" / "site" / "index.html").read_text(encoding="utf-8")
    assert f"<title>{lockup}</title>" in site
    assert "未发布" in site  # 骨架只本地预览，不冒充已上线


def test_tokens_css_and_site_match_single_source():
    gen = _generator()
    tokens = gen.load_tokens()
    css = (ROOT / "console-src" / "src" / "styles" / "tokens.css").read_text(encoding="utf-8")
    assert css == gen.render_css(tokens)
    site = (ROOT / "design" / "site" / "index.html").read_text(encoding="utf-8")
    assert site == gen.render_site(site, tokens)
    # 控制台确实 import 了生成物（不是摆设文件）
    main_tsx = (ROOT / "console-src" / "src" / "main.tsx").read_text(encoding="utf-8")
    assert "./styles/tokens.css" in main_tsx


def test_token_values_match_wave3_canon():
    tokens = _generator().load_tokens()
    assert tokens["color"]["accent"] == "#E8821E"
    assert tokens["color"]["glacier"] == "#7FB8D8"
    assert tokens["space"] == "16px"
    assert tokens["radius"] == "12px"
    spec = (ROOT / "design" / "VISUAL-SPEC.md").read_text(encoding="utf-8")
    for value in tokens["color"].values():
        assert value in spec  # 规范文档与 tokens 实测一致
