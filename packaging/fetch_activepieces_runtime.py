#!/usr/bin/env python
"""按钉版 lock 暂存 Activepieces piece 运行时 node_modules（B15）。

真相源是同目录 ``activepieces-manifest.json`` + 仓库
``src/integrations/activepieces/runtime/package-lock.json``（lock
sha256 必须与清单一致）：在 runtime 目录跑
``npm ci --ignore-scripts --no-audit --no-fund``（只装 lock 精确集，
不跑上游安装脚本），装完校验 piece 名/版本与禁用件
（ee / piece-cloud-oauth2 / telemetry）缺席。node_modules 不入库
（.gitignore）；stage_payload.copy_activepieces_runtime 组装时再
按 lock 精确集校验一次，缺失/漂移 fail-closed 拒绝出包。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MANIFEST = HERE / "activepieces-manifest.json"
RUNTIME_DIR = ROOT / "src" / "integrations" / "activepieces" / "runtime"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.common import installer_value  # noqa: E402


def fetch(runtime_dir: Path = RUNTIME_DIR,
          manifest_path: Path = MANIFEST) -> Path:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SystemExit("activepieces 清单不可读，拒绝暂存。") from None
    if type(manifest) is not dict:
        raise SystemExit("activepieces 清单判定不合格，拒绝暂存。")
    lock_sha = installer_value.judged_sha256(
        dict.get(manifest, "lock_sha256"))
    name = installer_value.exact_text(dict.get(manifest, "name"), 128)
    version = installer_value.exact_text(
        dict.get(manifest, "version"), 64)
    if lock_sha is None or not name or not version:
        raise SystemExit("activepieces 清单判定不合格，拒绝暂存。")
    lock = runtime_dir / "package-lock.json"
    digest = hashlib.sha256(lock.read_bytes()).hexdigest()
    if digest != lock_sha:
        raise SystemExit(
            f"activepieces lock sha256 不符：实得 {digest}，"
            f"清单钉版 {lock_sha}，拒绝暂存。")
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit(
            "npm 不在 PATH，无法暂存 activepieces runtime"
            "（CI 用 setup-node 钉版 Node 后再跑本脚本）。")
    subprocess.run(
        [npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
        cwd=runtime_dir, check=True)
    pkg_file = (runtime_dir / "node_modules" / "@activepieces"
                / "piece-http" / "package.json")
    try:
        pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SystemExit("activepieces piece 清单不可读，拒绝暂存。") from None
    if type(pkg) is not dict or \
            installer_value.exact_text(dict.get(pkg, "name"), 128) != name or \
            installer_value.exact_text(
                dict.get(pkg, "version"), 64) != version:
        raise SystemExit("activepieces piece 漂移，拒绝暂存。")
    forbidden = {"ee", "piece-cloud-oauth2", "telemetry"}
    scanned = 0
    for hit in (runtime_dir / "node_modules").rglob("*"):
        scanned += 1
        if scanned > 200000:
            raise SystemExit("activepieces runtime 扫描超限，拒绝暂存。")
        if hit.name in forbidden:
            raise SystemExit(
                f"activepieces runtime 含禁用件 {hit.name}，拒绝暂存。")
    print(f"已暂存 {runtime_dir / 'node_modules'}"
          f"（{name}@{version}，lock 校验通过）")
    return runtime_dir


def main() -> int:
    fetch()
    return 0


if __name__ == "__main__":
    sys.exit(main())
