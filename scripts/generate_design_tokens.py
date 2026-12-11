#!/usr/bin/env python3
"""从 design/tokens.json 生成 tokens.css 与官网骨架的 token 块（E18）。

单一来源：design/tokens.json。生成物：
- console-src/src/styles/tokens.css（控制台设计 token，main.tsx 已 import）
- design/site/index.html 中 /* TOKENS:START */ … /* TOKENS:END */ 之间

用法（仓库根）：
    python scripts/generate_design_tokens.py           # 写入生成物
    python scripts/generate_design_tokens.py --check   # 只核对，漂移 exit 1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOKENS_JSON = REPO_ROOT / "design" / "tokens.json"
TOKENS_CSS = REPO_ROOT / "console-src" / "src" / "styles" / "tokens.css"
SITE_HTML = REPO_ROOT / "design" / "site" / "index.html"
START = "/* TOKENS:START */"
END = "/* TOKENS:END */"

CSS_HEADER = """/* JARVIS 设计系统 token —— 由 scripts/generate_design_tokens.py 从
   design/tokens.json 生成（E18 单一来源），禁止手改本文件。
   单浅色主题（2026-12-09 Wave 3 定版，唯一配色）：白底、浅灰卡、一个主色
   （橙色强调，标志本身保持珍珠白 + 冰川蓝）、字体、间距 16px、圆角 12px。
   经典/未来双主题覆盖层的 !important 颜色规则已合并为本套浅色；
   两主题现为同一浅色下的两种布局，不再是深/浅切换。 */
"""


def load_tokens(path: Path = TOKENS_JSON) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def render_root_block(tokens: dict) -> str:
    lines = [":root{"]
    for name, value in tokens["color"].items():
        lines.append(f"  --jarvis-{name}:{value};")
    lines.append(f"  --jarvis-space:{tokens['space']};")
    lines.append(f"  --jarvis-radius:{tokens['radius']};")
    lines.append(f"  --jarvis-font:{tokens['font']};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def render_css(tokens: dict) -> str:
    return CSS_HEADER + render_root_block(tokens)


def render_site(html: str, tokens: dict) -> str:
    if START not in html or END not in html:
        raise ValueError(f"{SITE_HTML} 缺 token 标记 {START} / {END}")
    head, rest = html.split(START, 1)
    _, tail = rest.split(END, 1)
    return head + START + "\n" + render_root_block(tokens) + END + tail


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只核对生成物是否与 tokens.json 一致")
    args = parser.parse_args(argv)
    tokens = load_tokens()
    css = render_css(tokens)
    site = render_site(SITE_HTML.read_text(encoding="utf-8"), tokens)
    if args.check:
        drift = []
        if TOKENS_CSS.read_text(encoding="utf-8") != css:
            drift.append(str(TOKENS_CSS.relative_to(REPO_ROOT)))
        if SITE_HTML.read_text(encoding="utf-8") != site:
            drift.append(str(SITE_HTML.relative_to(REPO_ROOT)))
        if drift:
            print("token 生成物漂移（跑 generate_design_tokens.py 重新生成）:", ", ".join(drift))
            return 1
        print("tokens 一致：tokens.css 与官网骨架均由 design/tokens.json 生成")
        return 0
    TOKENS_CSS.write_text(css, encoding="utf-8")
    SITE_HTML.write_text(site, encoding="utf-8")
    print(f"已生成 {TOKENS_CSS.relative_to(REPO_ROOT)} 与 {SITE_HTML.relative_to(REPO_ROOT)} token 块")
    return 0


if __name__ == "__main__":
    sys.exit(main())
