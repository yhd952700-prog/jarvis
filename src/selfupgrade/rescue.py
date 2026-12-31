"""救援：在失败路径结束后，保证机器上还能启动一个 known-good。

生成的 ``Rescue-Jarvis.cmd`` 只做三件事：停当前实例、静默重装 known-good、拉起应用。
它落在 ``D:\\JarvisSelfUpgrade\\rescue\\``（测试期）或 ``D:\\JarvisData\\upgrade\\rescue\\``
（真机期，需 Boss 授权后由安装流程写）。

形状判定：known-good 委托 ``src.common.rollback_value``（installer
文本 + 真 64 位 sha256，空哈希绝不跳过校验），cmd 路径委托
``src.common.upgrade_value.judged_cmd_path``（引号/%/换行绝不进
命令行）；哈希先验后写，校验不过一个文件都不落。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from src.common.rollback_value import judged_known_good
from src.common.upgrade_value import judged_cmd_path

from . import paths
from .manifest import sha256_file


def write_rescue(
    known_good: dict[str, Any],
    install_dir: Path,
    data_dir: Path,
    *,
    target_dir: Path | None = None,
) -> Path:
    judged = judged_known_good(known_good)
    installer_text = judged_cmd_path(judged["installer"]) if judged else None
    install_text = judged_cmd_path(install_dir)
    data_text = judged_cmd_path(data_dir)
    target_text = judged_cmd_path(
        target_dir if target_dir is not None else paths.rescue_dir())
    if judged is None or installer_text is None or install_text is None \
            or data_text is None or target_text is None:
        raise ValueError("known-good 记录形状不对，已拒绝生成救援启动器")
    installer = Path(installer_text)
    if not installer.is_file() or installer.is_symlink():
        raise FileNotFoundError("known-good 安装包不存在")
    actual = sha256_file(installer)
    if not isinstance(actual, str) \
            or actual.strip().lower() != judged["sha256"]:
        raise ValueError("known-good 安装包哈希不符，已拒绝生成救援启动器")

    target = Path(target_text)
    if target.is_symlink():
        raise ValueError("救援目录不合法，已拒绝")
    target.mkdir(parents=True, exist_ok=True)
    cmd_path = target / "Rescue-Jarvis.cmd"
    record_path = target / "known-good.json"
    if cmd_path.is_symlink() or record_path.is_symlink():
        raise ValueError("救援目录不合法，已拒绝")
    runtime = f"{install_text}\\runtime\\python.exe" \
        if "\\" in install_text else str(
            Path(install_text) / "runtime" / "python.exe")
    desktop = f"{install_text}\\scripts\\jarvis_desktop.py" \
        if "\\" in install_text else str(
            Path(install_text) / "scripts" / "jarvis_desktop.py")
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        "echo [Jarvis rescue] 安装 known-good ...",
        f'if exist "{runtime}" "{runtime}" -m src.desktop stop --root "{install_text}" --timeout 30',
        f'"{installer_text}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR="{install_text}" /DATA="{data_text}"',
        f'if exist "{runtime}" start "" "{runtime}" "{desktop}" app',
        "echo [Jarvis rescue] 完成。",
    ]
    cmd_path.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8-sig")
    record_path.write_text(
        json.dumps({"installer": installer_text,
                    "sha256": judged["sha256"]}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return cmd_path


def launch(cmd_path: Path) -> subprocess.Popen[bytes]:
    text = judged_cmd_path(cmd_path)
    if text is None or Path(text).name != "Rescue-Jarvis.cmd" \
            or not Path(text).is_file() or Path(text).is_symlink():
        raise ValueError("救援启动器不合法，已拒绝")
    return subprocess.Popen(["cmd", "/c", text])
