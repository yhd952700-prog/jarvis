"""构建信息（Build Version / Commit / Time）运行时只读入口。

安装树里没有 ``.git``，靠 git 现查提交号必然得到 ``None``（关于页与健康
端点此前正是如此：commit 恒空、build_time 靠 console mtime 猜）。构建时
由 ``packaging/build_info.py stamp`` 把真实构建信息写进程序根
``build-info.json`` 随包安装，这里只读它：

* 优先 ``build-info.json``（程序根 = ``src/`` 的父目录；可用
  ``JARVIS_BUILD_INFO_FILE`` 显式指向别处，供测试/诊断）；
* 其次环境变量 ``JARVIS_BUILD_COMMIT`` / ``JARVIS_BUILD_TIME`` /
  ``JARVIS_BUILD_BRANCH``（CI 注入）；
* 都没有时 commit/build_time 为 ``None``、source 为 ``unknown``——
  如实报未知，绝不编造。源码运行时关于页另有 git 回退
  （``src.desktop.about``），健康端点只读本模块（不 spawn git，
  探针路径零子进程）。

结果进程内缓存：构建信息运行期不变，探针每次请求只做内存读。
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from .version import APP_VERSION

BUILD_INFO_NAME = "build-info.json"
ENV_FILE = "JARVIS_BUILD_INFO_FILE"

_CACHE: Optional[Dict[str, Any]] = None
_CACHE_LOCK = threading.Lock()

_FIELDS = (
    "version",
    "backend_version",
    "commit",
    "build_time",
    "build_time_utc",
    "branch",
    "dirty",
    "frontend",
    "migration_revision",
    "runtime",
)


def _app_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _from_file() -> Optional[Dict[str, Any]]:
    override = os.environ.get(ENV_FILE, "").strip()
    path = Path(override) if override else _app_root() / BUILD_INFO_NAME
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    info = {key: payload.get(key) for key in _FIELDS}
    if not info.get("commit") and not info.get("build_time"):
        return None
    info["source"] = "build_info_file"
    return info


def _from_env() -> Optional[Dict[str, Any]]:
    commit = os.environ.get("JARVIS_BUILD_COMMIT", "").strip() or None
    build_time = os.environ.get("JARVIS_BUILD_TIME", "").strip() or None
    if not commit and not build_time:
        return None
    return {
        "version": os.environ.get("JARVIS_BUILD_VERSION", "").strip() or None,
        "commit": commit,
        "build_time": build_time,
        "branch": os.environ.get("JARVIS_BUILD_BRANCH", "").strip() or None,
        "dirty": None,
        "source": "environment",
    }


def build_info(*, refresh: bool = False) -> Dict[str, Any]:
    """返回 ``{version, commit, build_time, branch, dirty, source}``。

    ``version`` 恒以 ``src.version.APP_VERSION`` 为准（唯一真源）；
    构建文件里登记的版本若与它不一致，说明包内文件混版——在
    ``version_mismatch`` 里如实标出，不静默采用旧值。
    """
    global _CACHE
    with _CACHE_LOCK:
        if _CACHE is not None and not refresh:
            return dict(_CACHE)
        info = _from_file() or _from_env() or {
            "version": None,
            "commit": None,
            "build_time": None,
            "branch": None,
            "dirty": None,
            "source": "unknown",
        }
        stamped_version = info.get("version")
        info["version"] = APP_VERSION
        info["version_mismatch"] = (
            stamped_version
            if stamped_version and stamped_version != APP_VERSION
            else None
        )
        _CACHE = info
        return dict(info)


def build_info_line() -> str:
    """启动日志一行：``version=2.0.0 commit=<sha|unknown> build_time=<iso|unknown>``。"""
    info = build_info()
    return (
        f"version={info['version']} "
        f"commit={info.get('commit') or 'unknown'} "
        f"build_time={info.get('build_time') or 'unknown'} "
        f"build_source={info.get('source') or 'unknown'}"
    )


__all__ = ["BUILD_INFO_NAME", "build_info", "build_info_line"]
