#!/usr/bin/env python
"""打包侧预编译 __pycache__（R2 冷启优化 #3）。

背景（COLDSTART-PROFILE 实测）：全新克隆/全新安装的真·首启要为全树
现场编译 ``__pycache__``，实测比热 pycache 首启多付约 14.5s。本脚本对
出货树全量预编译，使首启直接命中 .pyc。

用法（收口打包时执行）::

    python packaging/precompile_pycache.py --root dist/payload/app
    python packaging/precompile_pycache.py --root <安装树> --check

口径与诚实说明（重要）:
* 默认用 ``PycInvalidationMode.CHECKED_HASH`` 生成 .pyc：有效性只看
  源码内容哈希，不看 mtime/大小，因此安装器复制/解压改动时间戳后
  仍然命中，不会白编。
* 本脚本 **没有** 默认接入 ``stage_payload.py``：现行打包纪律里
  ``stage_payload`` 主动剔除 ``__pycache__``，且
  ``packaging/verify_payload_clean.py`` 把 ``__pycache__`` / ``*.pyc``
  列为交付树硬失败项（防构建机运行残留混入安装包）。因此收口打包的
  正确顺序是：stage_payload → verify_payload_clean（干净门禁）→
  本脚本对最终 payload 预编译 → 组装安装器。若要把预编译变成默认
  流水线，须先由协调员裁定修订 verify_payload_clean 的判定口径
  （区分「预编译产物」与「运行残留」），本脚本不擅自改门禁。
* 安装版启动器设 ``PYTHONDONTWRITEBYTECODE=1`` 只禁止 *写* pyc，
  不妨碍解释器 *读* 已存在的合规 .pyc，故预编译对安装版首启有效。
* ``--check`` 只统计现有 .pyc 覆盖率，不写任何文件，退出码 0。
"""

from __future__ import annotations

import argparse
import compileall
import sys
from py_compile import PycInvalidationMode
from pathlib import Path


def _count(root: Path) -> tuple[int, int]:
    py_files = 0
    pyc_files = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix == ".py":
            py_files += 1
        elif path.suffix == ".pyc":
            pyc_files += 1
    return py_files, pyc_files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="对出货树全量预编译 __pycache__")
    parser.add_argument("--root", required=True, help="出货树根（payload/app 或安装树）")
    parser.add_argument("--workers", type=int, default=0, help="compileall 并行数（0=自动）")
    parser.add_argument("--check", action="store_true", help="只统计 .pyc 覆盖率，不写入")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[FAIL] 目标树不存在：{root}", file=sys.stderr)
        return 1

    before_py, before_pyc = _count(root)
    print(f"[precompile] root={root} .py={before_py} .pyc(before)={before_pyc}")
    if args.check:
        return 0

    ok = compileall.compile_dir(
        str(root),
        maxlevels=64,
        quiet=1,
        workers=args.workers if args.workers > 0 else 0,
        invalidation_mode=PycInvalidationMode.CHECKED_HASH,
    )
    after_py, after_pyc = _count(root)
    print(f"[precompile] done ok={ok} .pyc(after)={after_pyc}")
    if not ok:
        print("[FAIL] compileall 有文件编译失败，见上方输出", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
