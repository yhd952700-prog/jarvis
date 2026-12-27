"""回滚：重装 known-good 安装包；重装失败则落救援启动器。

形状判定唯一权威 src.common.rollback_value（rollback-check
2026-12-27）：known-good 必须是 dict、installer 是文本路径、
sha256 必须是真 64 位十六进制（空哈希绝不等于跳过校验）、
port 是真整数端口；垃圾一律中性拒绝、不回吐原文、不停实例
不安装。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.common.rollback_value import judged_known_good, judged_port

from . import paths
from .install import install_and_smoke, stop_installed
from .manifest import sha256_file
from .models import SmokeResult


def rollback_to_known_good(
    repo: Path,
    known_good: dict[str, Any],
    install_dir: Path,
    data_dir: Path,
    port: int,
    evidence_root: Path,
) -> SmokeResult:
    judged = judged_known_good(known_good)
    judged_p = judged_port(port)
    if judged is None or judged_p is None:
        return SmokeResult(False, 2, False,
                           "known-good 记录形状不对（安装包/哈希/端口），已拒绝回滚")
    if not isinstance(repo, (str, Path)) \
            or not isinstance(evidence_root, (str, Path)):
        return SmokeResult(False, 2, False,
                           "known-good 记录形状不对（路径），已拒绝回滚")
    install_dir, data_dir = paths.assert_safe_test_target(install_dir, data_dir)
    installer = Path(judged["installer"])
    expected_sha = judged["sha256"]
    if not installer.is_file():
        return SmokeResult(False, 2, False, "known-good 安装包不存在")
    actual_sha = sha256_file(installer)
    if not isinstance(actual_sha, str) \
            or actual_sha.strip().lower() != expected_sha:
        return SmokeResult(
            False,
            1,
            False,
            "known-good 安装包哈希不符，已拒绝回滚",
        )

    # 先停掉失败的实例，避免文件占用导致覆盖安装失败。
    stop_installed(install_dir)
    return install_and_smoke(
        Path(repo),
        installer,
        install_dir,
        data_dir,
        judged_p,
        Path(evidence_root) / "rollback",
    )
