#!/usr/bin/env python3
"""安装 headroom 上下文压缩引擎（裁剪式，--no-deps 锁版）。

headroom-ai 声明硬依赖 litellm（全量 69 包），compress 管线实测
不需要 litellm/ast-grep-cli/hf-xet。本脚本只装本体（--no-deps）
+ packaging/headroom-minimal-requirements.txt 的 9 个最小依赖，
绝不拉 litellm 全家桶。装完自检 import 面（禁止子包真代码未加载）
与离线 env。未装时产品诚实降级（available=False、回退原文截断），
本脚本是可选增强的唯一安装入口。

用法：python scripts/install_context_compression.py [--python PATH]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "packaging" / "headroom-minimal-requirements.txt"
PIN = "headroom-ai==0.46.0"


def _run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, timeout=600)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", default=sys.executable,
                        help="目标解释器（默认当前解释器）")
    args = parser.parse_args()
    pip = [args.python, "-m", "pip", "install", "--no-cache-dir"]
    # 本体 --no-deps：剥离 litellm/ast-grep-cli/hf-xet。
    _run([*pip, "--no-deps", PIN])
    # 最小依赖（清单含本体 pin 行，--no-deps 已装，pip 会跳过重装；
    # 这里只装其余 9 项，避免 pip 按本体声明再解析 litellm）。
    deps = [line.strip() for line in MANIFEST.read_text(
        encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
        and not line.strip().startswith("headroom-ai")]
    _run([*pip, *deps])
    check = (
        "import os, sys\n"
        "sys.path.insert(0, %r)\n"
        "from src.ai.context_compression import engine_status, prewarm\n"
        "prewarm()\n"
        "import time; time.sleep(5)\n"
        "status = engine_status()\n"
        "print(status)\n"
        "assert status['available'], 'headroom not available after install'\n"
        "assert not status['forbidden_real_modules'], status\n"
        "assert os.environ.get('HEADROOM_OFFLINE') == '1'\n"
        "print('context compression engine OK')\n" % str(REPO))
    _run([args.python, "-c", check])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
