"""关于页数据源：版本 / 构建时间 / 数据目录 / 提交号。

前端只负责展示；这里提供**只读**读取入口，可被脚本或后端直接调用：

    python -m src.desktop about          # 人读
    python -m src.desktop about --json    # 机读

字段全部是本机真实值，取不到就返回 ``None`` 并在 ``*_source`` 里注明来源，
不编造构建时间。

判定唯一权威是 TS 核心 ``desktop.about``
（sidecar/src/desktop-about-judgement.ts，双引擎 286 批 A）：
package 版本来源选取、git 缓存门与 stdout 解析选取、build-info
接受、build_time 五级回落链、stamped 身份接受/门与最终
build_time/commit/backend_version/目录选取全归 TS；本模块只按
旧序探针并提取 typed facts（真值/类型/阶段布尔），路径、版本、
commit、构建戳与异常原文不进 IPC、本地回填。探针执行
（importlib.metadata/pathlib/subprocess/json/stat/platform）
留 Python。核心不可用抛错 fail-closed，绝不编造判定。
"""

from __future__ import annotations

import importlib.metadata as metadata
import platform
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from ..common.atomic_value import strict_json_loads
from ..common.atomic_write import read_prefix_bytes
from ..common.desktop_value import (
    about_verdict_or_none, judged_desktop_root,
    judged_desktop_text)
from ._platform import no_window_flags as _no_window_flags
from . import DATA_DIR, LOG_DIR, REPO_ROOT, diagnostics_dir
from ..brand import BRAND_LOCKUP

APP_NAME = BRAND_LOCKUP
_PACKAGE_NAME = "jarvis-ai-os"


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.desktop_about_judgement import judge

    verdict = judge(method, "global_legacy", params)
    checked = about_verdict_or_none(verdict, method, params)
    if checked is None:
        raise RuntimeError("关于页判定结果无效，已拒绝采用")
    return checked


def _read_build_info(root: Path) -> Any:
    """Bounded strict build-info JSON; garbage reads {} sentinel
    via (False, None) handled by callers' facts."""
    try:
        raw = read_prefix_bytes(root / "build-info.json", 262_144)
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False, None
    if len(raw) >= 262_144:
        return False, None
    return strict_json_loads(text)


_STAMPED_TEXT = ("commit", "build_time", "build_time_utc",
                 "branch", "backend_version", "frontend",
                 "migration_revision", "runtime")


def _clean_stamped(payload: Any) -> dict[str, Any]:
    """Exact bounded stamped fields; containers/secret shapes
    and false-string dirty never ride to the about page."""
    if type(payload) is not dict:
        return {}
    clean: dict[str, Any] = {}
    for key in _STAMPED_TEXT:
        value = judged_desktop_text(payload.get(key))
        if value is not None:
            clean[key] = value
    if type(payload.get("dirty")) is bool:
        clean["dirty"] = payload["dirty"]
    return clean


def _package_version(root: Path) -> str | None:
    metadata_value: Any = None
    metadata_found = True
    try:
        metadata_value = judged_desktop_text(
            metadata.version(_PACKAGE_NAME))
    except metadata.PackageNotFoundError:
        metadata_found = False
    is_file: bool | None = None
    match_found: bool | None = None
    pyproject_value: Any = None
    if not metadata_found:
        pyproject = root / "pyproject.toml"
        is_file = bool(pyproject.is_file())
        if is_file:
            match = re.search(
                r'^version\s*=\s*"([^"]+)"',
                read_prefix_bytes(pyproject, 262_144).decode(
                    "utf-8", "replace"), re.MULTILINE)
            match_found = bool(match)
            if match:
                pyproject_value = judged_desktop_text(match.group(1))
    verdict = _judge("package_version", {
        "metadata_found": metadata_found,
        "pyproject_is_file": is_file,
        "match_found": match_found,
    })
    if verdict["source"] == "metadata":
        return metadata_value
    if verdict["source"] == "pyproject":
        return pyproject_value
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
    查询，正常情况下一次请求最多 spawn 一次。缓存门与解析选取归 TS 核心。
    """
    key = str(root)
    now = time.monotonic()
    with _GIT_CACHE_LOCK:
        cached = _GIT_CACHE.get(key)
    if cached is not None and not (
            type(cached) is tuple and len(cached) == 3
            and type(cached[0]) in (int, float)
            and (cached[1] is None
                 or judged_desktop_text(cached[1]) is not None)
            and (cached[2] is None
                 or judged_desktop_text(cached[2]) is not None)):
        cached = None
    age_lt_ttl: bool | None = None
    if cached is not None:
        age_lt_ttl = bool(now - cached[0] < _GIT_CACHE_TTL)
    verdict = _judge("git_cache", {
        "cached": cached is not None,
        "age_lt_ttl": age_lt_ttl,
    })
    if verdict["action"] == "hit":
        return cached[1], cached[2]
    git_exists = bool((root / ".git").exists())
    outcome = "not_run"
    value_truthy: bool | None = None
    part0_truthy: bool | None = None
    part1_present: bool | None = None
    part1_truthy: bool | None = None
    part0: Any = None
    part1: Any = None
    if git_exists:
        try:
            completed = subprocess.run(
                ["git", "-C", str(root), "log", "-1", "--format=%H%x1f%cI"],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=5,
                creationflags=_no_window_flags(),
            )
        except (OSError, subprocess.SubprocessError):
            outcome = "error"
        else:
            outcome = "ok"
            value = (completed.stdout or "")[:4096].strip()
            value_truthy = bool(value)
            if value:
                parts = value.split(_GIT_SEP)
                part0 = judged_desktop_text(parts[0].strip())
                part0_truthy = bool(part0)
                part1_present = len(parts) > 1
                if part1_present:
                    part1 = judged_desktop_text(parts[1].strip())
                    part1_truthy = bool(part1)
    verdict = _judge("git_parse", {
        "git_exists": git_exists,
        "run_outcome": outcome,
        "value_truthy": value_truthy,
        "part0_truthy": part0_truthy,
        "part1_present": part1_present,
        "part1_truthy": part1_truthy,
    })
    commit = part0 if verdict["commit_pick"] == "part0" else None
    commit_time = (
        part1 if verdict["commit_time_pick"] == "part1" else None)
    with _GIT_CACHE_LOCK:
        _GIT_CACHE[key] = (time.monotonic(), commit, commit_time)
    return commit, commit_time


def _iso_mtime(path: Path) -> str | None:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="seconds")
    except OSError:
        return None


def _build_time(root: Path) -> tuple[str | None, str]:
    """构建时间优先取随包 build-info，其次 ui2 工作台、旧 console、git、pyproject。

    ui2 是唯一前端权威（docs/console-retirement-20261219.md）；旧
    console 只作回滚面保留期间的回落，退役删除批同批移除该回落。
    回落链选取归 TS 核心；本函数只按旧序探针、短路处停探。
    """
    facts: dict[str, Any] = {
        "build_info_is_dict": None,
        "build_info_value_is_str": None,
        "build_info_value_truthy": None,
        "ui2_is_file": None,
        "ui2_mtime_truthy": None,
        "console_is_file": None,
        "console_mtime_truthy": None,
        "git_commit_time_truthy": None,
        "pyproject_mtime_truthy": None,
    }
    values: dict[str, Any] = {}
    ok, data = _read_build_info(root)
    if not ok:
        data = {}
    facts["build_info_is_dict"] = isinstance(data, dict)
    if facts["build_info_is_dict"]:
        value = judged_desktop_text(data.get("build_time_utc"))
        facts["build_info_value_is_str"] = value is not None
        if facts["build_info_value_is_str"]:
            facts["build_info_value_truthy"] = bool(value)
            values["build_info"] = value
    else:
        facts["build_info_value_is_str"] = False
    if not facts["build_info_value_truthy"]:
        ui2_index = root / "ui2-workbench" / "index.html"
        facts["ui2_is_file"] = bool(ui2_index.is_file())
        if facts["ui2_is_file"]:
            value = _iso_mtime(ui2_index)
            facts["ui2_mtime_truthy"] = bool(value)
            values["ui2_workbench"] = value
        if not facts["ui2_mtime_truthy"]:
            dist_index = root / "console" / "index.html"
            facts["console_is_file"] = bool(dist_index.is_file())
            if facts["console_is_file"]:
                value = _iso_mtime(dist_index)
                facts["console_mtime_truthy"] = bool(value)
                values["console_dist"] = value
            if not facts["console_mtime_truthy"]:
                commit_time = _git_fields(root)[1]
                facts["git_commit_time_truthy"] = bool(commit_time)
                values["git_commit"] = commit_time
                if not facts["git_commit_time_truthy"]:
                    value = _iso_mtime(root / "pyproject.toml")
                    facts["pyproject_mtime_truthy"] = bool(value)
                    values["pyproject_mtime"] = value
    verdict = _judge("build_time", facts)
    source = verdict["source"]
    if source == "unknown":
        return None, "unknown"
    return values[source], source


def collect_about(root: Path | None = None) -> dict[str, Any]:
    """返回关于页需要的全部真实字段（无秘密，可直接序列化）。

    构建身份优先随包 ``build-info.json``（构建时注入，安装树无 .git
    也能核 commit/build_time）；没有才回退 git 现查与 mtime 推测，
    并在 ``*_source`` 如实标注。选取判定归 TS 核心。
    """
    if root is None:
        base = Path(REPO_ROOT)
    else:
        judged = judged_desktop_root(root)
        if judged is None:
            raise RuntimeError("关于页根目录无效，已拒绝读取")
        base = judged
    from ..build_info import build_info as _runtime_build_info

    root_is_none = root is None
    runtime_stamped: Any = None
    payload: Any = None
    payload_outcome = "not_read"
    payload_is_dict: bool | None = None
    stamped_facts: dict[str, Any] = {
        "commit_truthy": None,
        "build_time_truthy": None,
        "build_time_utc_truthy": None,
    }
    if root_is_none:
        runtime_stamped = _clean_stamped(_runtime_build_info())
    else:
        ok, payload = _read_build_info(base)
        if not ok:
            payload_outcome = "error"
            payload = None
        else:
            payload_outcome = "value"
            payload_is_dict = isinstance(payload, dict)
            if payload_is_dict:
                payload = _clean_stamped(payload)
                for fact, key in (
                        ("commit_truthy", "commit"),
                        ("build_time_truthy", "build_time"),
                        ("build_time_utc_truthy", "build_time_utc")):
                    stamped_facts[fact] = bool(payload.get(key))
                    if stamped_facts[fact]:
                        break
    verdict = _judge("collect_stamped", {
        "root_is_none": root_is_none,
        "payload_outcome": payload_outcome,
        "payload_is_dict": payload_is_dict,
        **stamped_facts,
    })
    if verdict["stamped_source"] == "runtime":
        stamped = runtime_stamped
    elif verdict["stamped_source"] == "payload":
        stamped = payload
    else:
        stamped = {}
    version = _package_version(base)
    identity_facts: dict[str, Any] = {
        "commit_truthy": None,
        "build_time_truthy": None,
        "build_time_utc_truthy": None,
    }
    for fact, key in (
            ("commit_truthy", "commit"),
            ("build_time_truthy", "build_time"),
            ("build_time_utc_truthy", "build_time_utc")):
        identity_facts[fact] = bool(stamped.get(key))
        if identity_facts[fact]:
            break
    identity = _judge("collect_identity", identity_facts)["identity"]
    stamped_build_time: Any = None
    stamped_build_time_utc: Any = None
    stamped_build_time_truthy: bool | None = None
    stamped_commit: Any = None
    chain_time: Any = None
    chain_source: Any = None
    git_commit: Any = None
    if identity:
        stamped_build_time = stamped.get("build_time")
        stamped_build_time_truthy = bool(stamped_build_time)
        if not stamped_build_time_truthy:
            stamped_build_time_utc = stamped.get("build_time_utc")
        stamped_commit = stamped.get("commit")
    else:
        chain_time, chain_source = _build_time(base)
        git_commit = _git_fields(base)[0]
    branch = stamped.get("branch")
    dirty = stamped.get("dirty")
    backend_value = stamped.get("backend_version")
    verdict = _judge("collect_final", {
        "identity": identity,
        "stamped_build_time_truthy": stamped_build_time_truthy,
        "backend_version_truthy": bool(backend_value),
        "root_is_none": root_is_none,
    })
    build_time = {
        "stamped_build_time": stamped_build_time,
        "stamped_build_time_utc": stamped_build_time_utc,
        "chain": chain_time,
    }[verdict["build_time_pick"]]
    build_source = (
        "build_info_file"
        if verdict["build_source_pick"] == "build_info_file"
        else chain_source)
    commit = (
        stamped_commit
        if verdict["commit_pick"] == "stamped" else git_commit)
    backend_version = (
        backend_value
        if verdict["backend_pick"] == "stamped" else version)
    frontend = stamped.get("frontend")
    migration_revision = stamped.get("migration_revision")
    runtime = stamped.get("runtime")
    if verdict["dirs_pick"] == "global":
        data_dir = str(DATA_DIR)
        log_dir = str(LOG_DIR)
    else:
        data_dir = str(base / "data")
        log_dir = str(base / "logs")
    return {
        "app": APP_NAME,
        "version": version,
        "build_time": build_time,
        "build_time_source": build_source,
        "commit": commit,
        "branch": branch,
        "dirty": dirty,
        # 关于页六字段（产品/前端/后端/迁移/Runtime/Commit+构建时间）：
        # 前端无独立版本号，以构建时登记的 index/adapter 哈希标识；
        # 取不到明示 None，前端展示「未记录」，不写死假值。
        "backend_version": backend_version,
        "frontend": frontend,
        "migration_revision": migration_revision,
        "runtime": runtime,
        "data_dir": data_dir,
        "log_dir": log_dir,
        "diagnostics_dir": str(diagnostics_dir()),
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
    }


__all__ = ["APP_NAME", "collect_about"]
