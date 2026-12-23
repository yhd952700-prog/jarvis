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


def fetch(runtime_dir: Path = RUNTIME_DIR,
          manifest_path: Path = MANIFEST) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    lock = runtime_dir / "package-lock.json"
    digest = hashlib.sha256(lock.read_bytes()).hexdigest()
    if digest != manifest["lock_sha256"]:
        raise SystemExit(
            f"activepieces lock sha256 不符：实得 {digest}，"
            f"清单钉版 {manifest['lock_sha256']}，拒绝暂存。")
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
    pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    if pkg.get("name") != manifest["name"] or \
            pkg.get("version") != manifest["version"]:
        raise SystemExit(
            f"activepieces piece 漂移：{pkg.get('name')}@"
            f"{pkg.get('version')}，拒绝暂存。")
    for part in ("ee", "piece-cloud-oauth2", "telemetry"):
        hits = [p for p in (runtime_dir / "node_modules").rglob(part)]
        if hits:
            raise SystemExit(
                f"activepieces runtime 含禁用件 {hits[0]}，拒绝暂存。")
    print(f"已暂存 {runtime_dir / 'node_modules'}"
          f"（{manifest['name']}@{manifest['version']}，lock 校验通过）")
    return runtime_dir


def main() -> int:
    fetch()
    return 0


if __name__ == "__main__":
    sys.exit(main())
