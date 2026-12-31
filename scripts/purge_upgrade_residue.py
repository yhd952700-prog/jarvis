#!/usr/bin/env python
"""覆盖升级残留清理合并入口（安装器 [Run] 只调用一次）。

依次执行 purge_installed_config（旧配置清理）与 purge_pruned_payload
（已剪枝旧文件清理），省一次 Python 进程启动与目录遍历。
任一失败不阻断另一项；退出码取两者较大者（安装器忽略退出码，
离线验收可据此判断）。两原脚本保留不变，测试与清单口径不变。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import purge_installed_config
import purge_pruned_payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="覆盖升级残留清理（合并入口）")
    parser.add_argument("--root", required=True, help="安装目录（{app}）")
    args = parser.parse_args(argv)
    codes = [
        purge_installed_config.main(["--root", args.root]),
        purge_pruned_payload.main(["--root", args.root]),
    ]
    return max(codes)


if __name__ == "__main__":
    raise SystemExit(main())
