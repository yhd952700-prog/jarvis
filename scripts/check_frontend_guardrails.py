#!/usr/bin/env python3
"""前端反漂移护栏检查（ui2 唯一前端权威）。

用法（仓库根目录执行）：
    python scripts/check_frontend_guardrails.py [all|ui2] [--strict]

- ui2  唯一前端权威必查：ui2-workbench/index.html 在位且其
       manifest.webmanifest 引用指向的文件在位。
旧 console 五项（canon/reachability/fingerprint/dom/copy）已随旧树
删除（2026-12-24 Hughes 裁定）；旧树复活由
tests/test_old_console_removed.py 守卫拦截。
退出码：0 = 全部通过；1 = 有检查失败（细节打印在 stdout）。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UI2_WORKBENCH = ROOT / "ui2-workbench"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def check_ui2(ui2_dir: Path | None = None) -> list[str]:
    """ui2 必查主面：入口在位 + manifest 引用不悬空。"""
    ui2 = ui2_dir if ui2_dir is not None else UI2_WORKBENCH
    index = ui2 / "index.html"
    if not index.is_file():
        return ["ui2-workbench/index.html 不存在（唯一前端权威缺失）"]
    problems: list[str] = []
    html = _read(index)
    for ref in re.findall(r'href="([^"]+\.webmanifest)"', html):
        if not (ui2 / ref.lstrip("/")).is_file():
            problems.append(f"ui2 manifest 引用悬空：{ref}")
    return problems


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    which = args[0] if args else "all"
    if which not in ("all", "ui2"):
        print(f"[ui2] 未知检查项 {which}（旧 console 项已删除）")
        return 1
    problems = check_ui2()
    for problem in problems:
        print(f"[ui2] {problem}")
    print(f"[ui2] {'FAIL' if problems else 'PASS'}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
