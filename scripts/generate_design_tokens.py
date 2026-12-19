#!/usr/bin/env python3
"""Design Tokens 唯一权威同步（2026-12-19 视觉基线分片 B）。

唯一权威：ui2-clean/index.html 的 :root 块（工作台现行暖纸面变量，
docs/visual-baseline-20261219.md §4 实测 84 个）。本脚本只做一件事：
把 :root 逐字提取生成 design/tokens.json 机器可读镜像，禁手改镜像。

旧 console 世代 tokens（--jarvis-* 白底/浅灰卡/橙）不再是设计权威，
也不再由本脚本生成：console-src/src/styles/tokens.css 与
design/site/index.html 的旧值冻结不变（外观零变化），随旧控制台
退役登记（docs/console-retirement-20261219.md）串行处置。

用法（仓库根）：
    python scripts/generate_design_tokens.py           # 重新生成镜像
    python scripts/generate_design_tokens.py --check   # 只核对，漂移 exit 1
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
UI2_INDEX = REPO_ROOT / "ui2-clean" / "index.html"
TOKENS_JSON = REPO_ROOT / "design" / "tokens.json"

_VAR_RE = re.compile(r"(--[a-zA-Z0-9-]+)\s*:\s*([^;}]+);?")


def extract_ui2_tokens(html: str) -> dict:
    """提取 ui2 :root 变量（保序）；重复定义或缺失 :root 即报错。"""
    match = re.search(r":root\{", html)
    if not match:
        raise ValueError("ui2-clean/index.html 缺 :root 块")
    depth = 1
    i = match.end()
    while depth:
        if html[i] == "{":
            depth += 1
        elif html[i] == "}":
            depth -= 1
        i += 1
    tokens: dict = {}
    for name, value in _VAR_RE.findall(html[match.end():i - 1]):
        if name in tokens:
            raise ValueError(f"ui2 :root 变量重复定义：{name}")
        tokens[name] = value.strip()
    if not tokens:
        raise ValueError("ui2 :root 无变量")
    return tokens


def render_tokens_json(tokens: dict) -> str:
    payload = {
        "$comment": (
            "生成镜像，禁手改。唯一权威是 ui2-clean/index.html 的 :root；"
            "改变量只改 ui2，再跑 python scripts/generate_design_tokens.py "
            "重新生成本文件（--check 守漂移）。"
        ),
        "$source": "ui2-clean/index.html :root",
        "tokens": tokens,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="只核对 design/tokens.json 是否与 ui2 :root 一致")
    args = parser.parse_args(argv)
    tokens = extract_ui2_tokens(UI2_INDEX.read_text(encoding="utf-8"))
    rendered = render_tokens_json(tokens)
    if args.check:
        if not TOKENS_JSON.is_file() or TOKENS_JSON.read_text(encoding="utf-8") != rendered:
            print("token 镜像漂移（跑 generate_design_tokens.py 重新生成）: "
                  "design/tokens.json")
            return 1
        print(f"tokens 一致：design/tokens.json 镜像 ui2 :root 共 {len(tokens)} 个变量")
        return 0
    TOKENS_JSON.write_text(rendered, encoding="utf-8")
    print(f"已生成 design/tokens.json（ui2 :root {len(tokens)} 个变量镜像）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
