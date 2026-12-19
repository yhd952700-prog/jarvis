"""关于页数据源：版本 / 构建时间 / 数据目录 / 提交号。

前端只负责展示；这里提供**只读**读取入口，可被脚本或后端直接调用：

    python -m src.desktop about          # 人读
    python -m src.desktop about --json    # 机读

字段全部是本机真实值，取不到就返回 ``None`` 并在 ``*_source`` 里注明来源，
不编造构建时间。
"""

from __future__ import annotations

import importlib.metadata as metadata
import os
import platform
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from . import DATA_DIR, LOG_DIR, REPO_ROOT, diagnostics_dir
from ..brand import BRAND_LOCKUP

APP_NAME = BRAND_LOCKUP
_PACKAGE_NAME = "jarvis-ai-os"


def _no_window_flags() -> int:
    """Windows 下运行 git 等子进程时避免闪出控制台窗口。"""
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def _package_version(root: Path) -> str | None:
    try:
        return metadata.version(_PACKAGE_NAME)
    except metadata.PackageNotFoundError:
        pass
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf-8"), re.MULTILINE)
        if match:
            return match.group(1)
    return None


#: git 字段缓存：根目录 -> (采样时间, commit, 提交时间)，默认 60 秒过期。
_GIT_CACHE: dict[str, tuple[float, str | None, str | None]] = {}
_GIT_CACHE_TTL = 60.0
_GIT_CACHE_LOCK = threading.Lock()
_GIT_SEP = "\x1f"


def _git_fields(root: Path) -> tuple[str | None, str | None]:
    """返回 ``(commit, 提交时间)``；不是 git 仓库时直接返回空，且不创建子进程。

    安装树里没有 ``.git``，以前每次请求都会 spawn 两次 ``git log``，在部分
    环境里各卡满 5 秒超时（约 10 秒），而结果恒为 ``None``。这里用
    ``.git`` 存在性（``exists()`` 兼容 worktree/submodule 的 ``.git`` 文件）
    短路；结果按根目录缓存 ``_GIT_CACHE_TTL`` 秒，commit 与构建时间共用同一次
    查询，正常情况下一次请求最多 spawn 一次。
    """
    key = str(root)
    now = time.monotonic()
    with _GIT_CACHE_LOCK:
        cached = _GIT_CACHE.get(key)
        if cached is not None and now - cached[0] < _GIT_CACHE_TTL:
            return cached[1], cached[2]
    commit: str | None = None
    commit_time: str | None = None
    if (root / ".git").exists():
        try:
            completed = subprocess.run(
                ["git", "-C", str(root), "log", "-1", "--format=%H%x1f%cI"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=_no_window_flags(),
            )
        except (OSError, subprocess.SubprocessError):
            pass
        else:
            value = completed.stdout.strip()
            if value:
                parts = value.split(_GIT_SEP)
                commit = parts[0].strip() or None
                if len(parts) > 1:
                    commit_time = parts[1].strip() or None
    with _GIT_CACHE_LOCK:
        _GIT_CACHE[key] = (time.monotonic(), commit, commit_time)
    return commit, commit_time


def _iso_mtime(path: Path) -> str | None:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="seconds")
    except OSError:
        return None


def _build_info(root: Path) -> dict[str, Any]:
    """随包 ``build-info.json``（packaging/stage_payload.py 写入）。

    安装树没有 ``.git``，这是装后唯一能区分同版本号不同构建的来源；
    文件缺失/损坏返回空 dict，走原有回落，绝不编造。
    """
    import json

    try:
        data = json.loads((root / "build-info.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _build_time(root: Path) -> tuple[str | None, str]:
    """构建时间优先取随包 build-info，其次 ui2 工作台、旧 console、git、pyproject。

    ui2 是唯一前端权威（docs/console-retirement-20261219.md）；旧
    console 只作回滚面保留期间的回落，退役删除批同批移除该回落。
    """
    value = _build_info(root).get("build_time_utc")
    if isinstance(value, str) and value:
        return value, "build_info"
    ui2_index = root / "ui2-workbench" / "index.html"
    if ui2_index.is_file():
        value = _iso_mtime(ui2_index)
        if value:
            return value, "ui2_workbench"
    dist_index = root / "console" / "index.html"
    if dist_index.is_file():
        value = _iso_mtime(dist_index)
        if value:
            return value, "console_dist"
    commit_time = _git_fields(root)[1]
    if commit_time:
        return commit_time, "git_commit"
    value = _iso_mtime(root / "pyproject.toml")
    if value:
        return value, "pyproject_mtime"
    return None, "unknown"


def collect_about(root: Path | None = None) -> dict[str, Any]:
    """返回关于页需要的全部真实字段（无秘密，可直接序列化）。

    构建身份优先随包 ``build-info.json``（构建时注入，安装树无 .git
    也能核 commit/build_time）；没有才回退 git 现查与 mtime 推测，
    并在 ``*_source`` 如实标注。
    """
    base = Path(root or REPO_ROOT)
    from ..build_info import build_info as _runtime_build_info

    stamped = _runtime_build_info() if root is None else {}
    if root is not None:
        import json as _json

        try:
            payload = _json.loads(
                (base / "build-info.json").read_text(encoding="utf-8")
            )
            if isinstance(payload, dict) and (
                payload.get("commit") or payload.get("build_time") or payload.get("build_time_utc")
            ):
                stamped = payload
        except (OSError, ValueError):
            stamped = {}
    version = _package_version(base)
    if stamped.get("commit") or stamped.get("build_time") or stamped.get("build_time_utc"):
        build_time = stamped.get("build_time") or stamped.get("build_time_utc")
        build_source = "build_info_file"
        commit = stamped.get("commit")
    else:
        build_time, build_source = _build_time(base)
        commit = _git_fields(base)[0]
    return {
        "app": APP_NAME,
        "version": version,
        "build_time": build_time,
        "build_time_source": build_source,
        "commit": commit,
        "branch": stamped.get("branch"),
        "dirty": stamped.get("dirty"),
        # 关于页六字段（产品/前端/后端/迁移/Runtime/Commit+构建时间）：
        # 前端无独立版本号，以构建时登记的 index/adapter 哈希标识；
        # 取不到明示 None，前端展示「未记录」，不写死假值。
        "backend_version": stamped.get("backend_version") or version,
        "frontend": stamped.get("frontend"),
        "migration_revision": stamped.get("migration_revision"),
        "runtime": stamped.get("runtime"),
        "data_dir": str(DATA_DIR if root is None else base / "data"),
        "log_dir": str(LOG_DIR if root is None else base / "logs"),
        "diagnostics_dir": str(diagnostics_dir()),
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
    }


__all__ = ["APP_NAME", "collect_about"]
