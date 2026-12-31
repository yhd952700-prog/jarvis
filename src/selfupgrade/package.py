"""出包：在 staging worktree 里调用盖章的 ``package-frozen.ps1``。

本轮不跑真实出包（Boss 会在所有线落完后统一发起）；这里只提供能力，
``dry-run`` 默认开启，真实构建必须显式 ``allow_real=True``。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .gates import resolve_python
from .install import resolve_pwsh
from .staging import prepare_staging
from src.common.packaging_value import judged_package_request


def run_package(
    repo: Path,
    version: str,
    out_root: Path,
    *,
    commit: str = "HEAD",
    staging_root: Path,
    dry_run: bool = True,
    allow_real: bool = False,
    skip_release_page: bool = True,
) -> int:
    judged = judged_package_request(
        repo, version, out_root, commit, staging_root,
        dry_run, allow_real, skip_release_page)
    if judged is None:
        raise RuntimeError("出包参数判定拒绝")
    repo = judged["repo"]
    version = judged["version"]
    out_root = judged["out_root"]
    commit = judged["commit"]
    staging_root = judged["staging_root"]
    dry_run = judged["dry_run"]
    allow_real = judged["allow_real"]
    skip_release_page = judged["skip_release_page"]
    if not dry_run and not allow_real:
        raise RuntimeError("真实出包需要 allow_real=True（本轮 Boss 未放行）")
    if staging_root.is_symlink():
        raise RuntimeError("出包参数判定拒绝")

    staging = prepare_staging(repo, commit, repo / "release-lock", staging_root)
    staging = Path(staging)
    script = staging / "scripts" / "release" / "package-frozen.ps1"
    if script.is_symlink() or not script.is_file():
        raise RuntimeError("出包脚本判定拒绝")
    args = [
        resolve_pwsh(),
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        "-RepoRoot",
        str(staging),
        "-Version",
        version,
        "-OutRoot",
        str(out_root),
        "-PythonExe",
        resolve_python(),
        "-ReleaseGateDir",
        str(staging / "dist" / "release-gate"),
    ]
    if dry_run:
        args.append("-DryRun")
    if skip_release_page:
        args.extend(["-SkipReleasePage", "-SkipReleasePageReason", "自升级测试出包：发布页换版在包产出之后"])
    try:
        proc = subprocess.run(
            args, cwd=str(staging), capture_output=True, timeout=3600)
    except subprocess.TimeoutExpired:
        return 124
    except OSError:
        return 127
    return proc.returncode
