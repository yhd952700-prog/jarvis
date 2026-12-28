"""自升级预检：锁、安装包、磁盘、目标目录。

upgrade-check-f：垃圾输入只读问题清单，绝不崩、绝不回吐
容器/secret 原文；问题条数与单条长度有界。
"""

from __future__ import annotations

import shutil
from pathlib import Path

from src.common.session_value import secret_shaped_text
from src.common.upgrade_value import judged_bounded_text, judged_path_text

from . import paths
from .manifest import verify_manifest

_PROBLEM_CAP = 50


def _clean_problems(problems: list) -> list[str]:
    out: list[str] = []
    for problem in problems[:_PROBLEM_CAP]:
        text = judged_bounded_text(problem, 1024)
        if not text or secret_shaped_text(text):
            text = "预检发现问题（详情已隐藏）"
        out.append(text)
    return out


def preflight(repo: Path, installer: Path, install_dir: Path, data_dir: Path) -> list[str]:
    problems: list[str] = []
    repo_text = judged_path_text(repo)
    installer_text = judged_path_text(installer)
    install_text = judged_path_text(install_dir)
    data_text = judged_path_text(data_dir)
    if repo_text is None or installer_text is None \
            or install_text is None or data_text is None:
        return ["预检参数不合法，已拒绝"]
    try:
        paths.assert_safe_test_target(install_text, data_text)
    except paths.UnsafeTargetError as exc:
        problems.append(str(exc))

    if not Path(installer_text).is_file():
        problems.append("安装包不存在")

    try:
        verify = verify_manifest(Path(repo_text), paths.LOCK_DIR)
    except Exception:
        problems.append("release-lock 校验失败")
    else:
        if not verify.ok:
            problems.extend(
                f"release-lock 校验失败：{p}" for p in verify.problems)

    try:
        anchor = Path(install_text).anchor or str(Path(install_text).parent)
        free = shutil.disk_usage(anchor).free
        if free < 2 * 1024**3:
            problems.append(f"安装盘剩余空间不足 2GB：{free / 1024**3:.1f}GB")
    except OSError:
        pass
    return _clean_problems(problems)
