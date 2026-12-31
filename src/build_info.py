"""构建信息（Build Version / Commit / Time）运行时只读入口。

安装树里没有 ``.git``，靠 git 现查提交号必然得到 ``None``（关于页与健康
端点此前正是如此：commit 恒空、build_time 靠 console mtime 猜）。构建时
由 ``packaging/build_info.py stamp`` 把真实构建信息写进程序根
``build-info.json`` 随包安装，这里只读它：

* 优先 ``build-info.json``（程序根 = ``src/`` 的父目录；可用
  ``JARVIS_BUILD_INFO_FILE`` 显式指向别处，供测试/诊断）；
* 其次环境变量 ``JARVIS_BUILD_COMMIT`` / ``JARVIS_BUILD_TIME`` /
  ``JARVIS_BUILD_BRANCH``（CI 注入）；
* 再次 git checkout 回退（2026-12-21 审计 P1-9）：源码运行时程序根
  有 ``.git``，commit/build_time（提交时间）/branch 以 HEAD 为准、
  source 如实标 ``git_checkout``——此前源码运行 health 的
  commit/build_time 恒为 null，线上无法核对跑的是哪个提交；
* 都没有时 commit/build_time 为 ``None``、source 为 ``unknown``——
  如实报未知，绝不编造（安装树无 ``.git`` 且无注入时正是此态）。

结果进程内缓存：构建信息运行期不变，探针每次请求只做内存读；
git 回退只在首次采样时 spawn 一次（2 秒超时），之后走缓存。
``JARVIS_BUILD_INFO_NO_GIT=1`` 可显式关掉 git 回退。

Dual-engine 247A moved the judgement bundle to the TS sole authority
``sidecar/src/build-info-judgement.ts`` (IPC ``build.info``,
global_legacy envelope, Paperclip MIT validator judgement form,
upstream not copied, enterprise/ee untouched): file > environment >
git > unknown source priority, build-info.json field extraction with
the commit/build_time presence gate, environment strip-or-None with
its presence gate, git HEAD branch parsing, git log output two-part /
40-hex validation, cache/refresh gate, version_mismatch verdict and
build_info_line unknown fallbacks, in old short-circuit order. The
former Python judgement was deleted; this module is a thin adapter
probing staged in the old order and extracting typed facts only
(truthiness / equality / exception-class booleans, probe error
sources). Paths, version/commit/branch text, exception text/reprs
and display strings never cross IPC and are refilled locally;
file/environment/git subprocess execution stays Python probe work.
Core unavailable fails closed -- no build-info verdict is fabricated
locally.
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file, read_bounded_text

import os
import subprocess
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


def _no_git_requested() -> bool:
    """Explicit NO_GIT=1; shadow spelling reads as itself.

    flag-check-c: "1"+ZWSP/fullwidth ignored the explicit
    git-fallback opt-out.  Exact "1" table unchanged (true
    does not opt out); canonical word sole authority.
    """
    from src.common.env_parse import truthy_in
    return truthy_in(os.environ.get("JARVIS_BUILD_INFO_NO_GIT", ""),
                     ("1",))


def _judge(params, errors):
    from src.dual_engine.build_info_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("build_info", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"build_info probe {source} failed "
            "without a captured error")
    return verdict


def _unexpected(phase, verdict):
    return TypeError(
        f"build_info {phase} verdict unexpected: "
        f"{verdict.get('action')!r}")


def _app_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _from_file() -> Optional[Dict[str, Any]]:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "file_override",
        "override_truthy": False,
        "error_source": None,
    }
    override: Any = None
    try:
        override = os.environ.get(ENV_FILE, "").strip()
        params["override_truthy"] = bool(override)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["override_probe"] = exc
        params["error_source"] = "override_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "use_override":
        path = Path(override)
    elif action == "use_default":
        path = _app_root() / BUILD_INFO_NAME
    else:
        raise _unexpected("file_override", verdict)

    errors = {}
    params = {
        "phase": "file_payload",
        "is_swallowed_error": False,
        "payload_is_dict": False,
        "error_source": None,
    }
    payload: Any = None
    stage = "payload"
    try:
        payload = load_json_file(path)
        stage = "is_dict"
        params["payload_is_dict"] = isinstance(payload, dict)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["payload_probe"] = exc
        params["is_swallowed_error"] = stage == "payload" and isinstance(
            exc, (OSError, ValueError))
        params["error_source"] = "payload_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "fields":
        raise _unexpected("file_payload", verdict)

    errors = {}
    params = {
        "phase": "file_fields_commit",
        "commit_truthy": False,
        "error_source": None,
    }
    info: Any = None
    try:
        info = {key: payload.get(key) for key in _FIELDS}
        params["commit_truthy"] = bool(info.get("commit"))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["fields_probe"] = exc
        params["error_source"] = "fields_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "check_build_time":
        errors = {}
        params = {
            "phase": "file_fields_build_time",
            "build_time_truthy": False,
            "error_source": None,
        }
        try:
            params["build_time_truthy"] = bool(info.get("build_time"))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["fields_probe"] = exc
            params["error_source"] = "fields_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
    if action == "none":
        return None
    if action != "accept":
        raise _unexpected("file_fields", verdict)
    info["source"] = "build_info_file"
    return info


def _from_env() -> Optional[Dict[str, Any]]:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "env_main_commit",
        "commit_truthy": False,
        "error_source": None,
    }
    commit_stripped: Any = None
    build_time_stripped: Any = None
    commit_truthy = False
    build_time_truthy = False
    try:
        commit_stripped = os.environ.get(
            "JARVIS_BUILD_COMMIT", "").strip()
        commit_truthy = bool(commit_stripped)
        build_time_stripped = os.environ.get(
            "JARVIS_BUILD_TIME", "").strip()
        build_time_truthy = bool(build_time_stripped)
        # Legacy presence re-tests the or-None values:
        # not commit and not build_time.
        params["commit_truthy"] = bool(
            commit_stripped if commit_truthy else None)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["env_probe"] = exc
        params["error_source"] = "env_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "check_build_time":
        errors = {}
        params = {
            "phase": "env_main_build_time",
            "build_time_truthy": False,
            "error_source": None,
        }
        try:
            params["build_time_truthy"] = bool(
                build_time_stripped if build_time_truthy else None)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["env_probe"] = exc
            params["error_source"] = "env_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
    if action == "none":
        return None
    if action != "accept":
        raise _unexpected("env_main", verdict)

    errors = {}
    params = {"phase": "env_extra", "error_source": None}
    version_stripped: Any = None
    branch_stripped: Any = None
    version_truthy = False
    branch_truthy = False
    try:
        version_stripped = os.environ.get(
            "JARVIS_BUILD_VERSION", "").strip()
        version_truthy = bool(version_stripped)
        branch_stripped = os.environ.get(
            "JARVIS_BUILD_BRANCH", "").strip()
        branch_truthy = bool(branch_stripped)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["env_extra_probe"] = exc
        params["error_source"] = "env_extra_probe"
    verdict = _judge(params, errors)
    if verdict.get("action") != "continue":
        raise _unexpected("env_extra", verdict)
    return {
        "version": version_stripped if version_truthy else None,
        "commit": commit_stripped if commit_truthy else None,
        "build_time": (
            build_time_stripped if build_time_truthy else None),
        "branch": branch_stripped if branch_truthy else None,
        "dirty": None,
        "source": "environment",
    }


def _git_branch(root: Path) -> Optional[str]:
    """从 ``.git/HEAD`` 读分支名（兼容 worktree/submodule 的 .git 文件）；
    detached HEAD 返回 None，不 spawn 子进程。"""
    git_path = root / ".git"
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "git_branch_file",
        "is_swallowed_error": False,
        "is_file": False,
        "error_source": None,
    }
    try:
        params["is_file"] = bool(git_path.is_file())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["git_branch_probe"] = exc
        params["is_swallowed_error"] = isinstance(exc, OSError)
        params["error_source"] = "git_branch_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action == "git_file":
        errors = {}
        params = {
            "phase": "gitdir_text",
            "is_swallowed_error": False,
            "startswith_gitdir": False,
            "error_source": None,
        }
        text: Any = None
        try:
            text = read_bounded_text(git_path, 1024 * 1024).strip()
            params["startswith_gitdir"] = bool(
                text.startswith("gitdir:"))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["gitdir_probe"] = exc
            params["is_swallowed_error"] = isinstance(exc, OSError)
            params["error_source"] = "gitdir_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
        if action == "none":
            return None
        if action != "resolve_path":
            raise _unexpected("gitdir_text", verdict)

        errors = {}
        params = {
            "phase": "gitdir_path",
            "is_swallowed_error": False,
            "is_absolute": False,
            "error_source": None,
        }
        git_dir: Any = None
        stage = "path"
        try:
            git_dir = Path(text[len("gitdir:"):].strip())
            stage = "is_absolute"
            params["is_absolute"] = bool(git_dir.is_absolute())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["gitdir_path_probe"] = exc
            params["is_swallowed_error"] = (
                stage == "is_absolute" and isinstance(exc, OSError))
            params["error_source"] = "gitdir_path_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
        if action == "none":
            return None
        if action == "resolve":
            errors = {}
            params = {
                "phase": "gitdir_resolve",
                "is_swallowed_error": False,
                "error_source": None,
            }
            try:
                git_dir = (root / git_dir).resolve()
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["gitdir_resolve_probe"] = exc
                params["is_swallowed_error"] = isinstance(exc, OSError)
                params["error_source"] = "gitdir_resolve_probe"
            verdict = _judge(params, errors)
            action = verdict.get("action")
            if action == "none":
                return None
            if action != "continue":
                raise _unexpected("gitdir_resolve", verdict)
        elif action != "use_as_is":
            raise _unexpected("gitdir_path", verdict)
    elif action == "git_dir":
        git_dir = git_path
    else:
        raise _unexpected("git_branch_file", verdict)

    errors = {}
    params = {
        "phase": "git_head",
        "is_swallowed_error": False,
        "startswith_ref": False,
        "error_source": None,
    }
    head: Any = None
    prefix = "ref: refs/heads/"
    try:
        head = read_bounded_text(
            git_dir / "HEAD", 1024 * 1024).strip()
        params["startswith_ref"] = bool(head.startswith(prefix))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["git_head_probe"] = exc
        params["is_swallowed_error"] = isinstance(exc, OSError)
        params["error_source"] = "git_head_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "branch":
        return head[len(prefix):]
    if action == "none":
        return None
    raise _unexpected("git_head", verdict)


def _from_git() -> Optional[Dict[str, Any]]:
    """源码 checkout 回退：程序根有 ``.git`` 才查 HEAD 提交。

    build_time 取 HEAD 提交时间（源码运行没有「构建时刻」，提交时间是
    能核对版本的最接近真值，source=git_checkout 明示不是随包注入）。
    dirty 不查（git status 在大仓太慢）如实为 None。
    """
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "git_no_git",
        "no_git_equals": False,
        "error_source": None,
    }
    try:
        params["no_git_equals"] = _no_git_requested()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["no_git_probe"] = exc
        params["error_source"] = "no_git_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "check_exists":
        raise _unexpected("git_no_git", verdict)

    errors = {}
    params = {
        "phase": "git_exists",
        "git_exists_truthy": False,
        "error_source": None,
    }
    root: Any = None
    try:
        root = _app_root()
        params["git_exists_truthy"] = bool((root / ".git").exists())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["git_exists_probe"] = exc
        params["error_source"] = "git_exists_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "run":
        raise _unexpected("git_exists", verdict)

    errors = {}
    params = {
        "phase": "git_run",
        "is_swallowed_error": False,
        "error_source": None,
    }
    proc: Any = None
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "log", "-1", "--format=%H%x1f%cI"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2,
        )
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["git_run_probe"] = exc
        params["is_swallowed_error"] = isinstance(
            exc, (OSError, subprocess.TimeoutExpired))
        params["error_source"] = "git_run_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "check_returncode":
        raise _unexpected("git_run", verdict)

    errors = {}
    params = {
        "phase": "git_returncode",
        "returncode_nonzero": False,
        "error_source": None,
    }
    try:
        params["returncode_nonzero"] = bool(proc.returncode != 0)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["returncode_probe"] = exc
        params["error_source"] = "returncode_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "parse":
        raise _unexpected("git_returncode", verdict)

    errors = {}
    params = {
        "phase": "git_parts",
        "parts_len_is_two": False,
        "error_source": None,
    }
    parts: Any = None
    try:
        parts = proc.stdout.strip().split("\x1f")
        params["parts_len_is_two"] = len(parts) == 2
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["parts_probe"] = exc
        params["error_source"] = "parts_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "commit_len":
        raise _unexpected("git_parts", verdict)

    errors = {}
    params = {
        "phase": "git_commit_len",
        "commit_len_is_40": False,
        "error_source": None,
    }
    try:
        params["commit_len_is_40"] = len(parts[0]) == 40
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["commit_len_probe"] = exc
        params["error_source"] = "commit_len_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "hex":
        raise _unexpected("git_commit_len", verdict)

    commit, commit_time = parts
    errors = {}
    params = {
        "phase": "git_hex",
        "is_swallowed_error": False,
        "error_source": None,
    }
    try:
        int(commit, 16)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["hex_probe"] = exc
        params["is_swallowed_error"] = isinstance(exc, ValueError)
        params["error_source"] = "hex_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action != "accept":
        raise _unexpected("git_hex", verdict)

    errors = {}
    params = {"phase": "git_final", "error_source": None}
    branch: Any = None
    commit_time_truthy = False
    try:
        commit_time_truthy = bool(commit_time)
        branch = _git_branch(root)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["git_final_probe"] = exc
        params["error_source"] = "git_final_probe"
    verdict = _judge(params, errors)
    if verdict.get("action") != "continue":
        raise _unexpected("git_final", verdict)
    return {
        "version": None,
        "commit": commit,
        "build_time": commit_time if commit_time_truthy else None,
        "branch": branch,
        "dirty": None,
        "source": "git_checkout",
    }


def build_info(*, refresh: bool = False) -> Dict[str, Any]:
    """返回 ``{version, commit, build_time, branch, dirty, source}``。

    ``version`` 恒以 ``src.version.APP_VERSION`` 为准（唯一真源）；
    构建文件里登记的版本若与它不一致，说明包内文件混版——在
    ``version_mismatch`` 里如实标出，不静默采用旧值。
    """
    global _CACHE
    with _CACHE_LOCK:
        errors: dict[str, BaseException] = {}
        params: dict[str, Any] = {
            "phase": "cache",
            "cache_present": _CACHE is not None,
            "refresh_truthy": False,
            "error_source": None,
        }
        try:
            if params["cache_present"]:
                params["refresh_truthy"] = bool(refresh)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["cache_probe"] = exc
            params["error_source"] = "cache_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
        if action == "cached":
            return dict(_CACHE)  # type: ignore[arg-type]
        if action != "compute":
            raise _unexpected("cache", verdict)

        info: Any = None
        for phase, probe in (
            ("select_file", _from_file),
            ("select_env", _from_env),
            ("select_git", _from_git),
        ):
            errors = {}
            params = {
                "phase": phase,
                "result_truthy": False,
                "error_source": None,
            }
            result: Any = None
            try:
                result = probe()
                params["result_truthy"] = bool(result)
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["select_probe"] = exc
                params["error_source"] = "select_probe"
            verdict = _judge(params, errors)
            action = verdict.get("action")
            if action == "use":
                info = result
                break
            if action != "next":
                raise _unexpected(phase, verdict)
        if info is None:
            info = {
                "version": None,
                "commit": None,
                "build_time": None,
                "branch": None,
                "dirty": None,
                "source": "unknown",
            }
        stamped_version = info.get("version")
        info["version"] = APP_VERSION
        errors = {}
        params = {
            "phase": "mismatch_truthy",
            "stamped_truthy": False,
            "error_source": None,
        }
        try:
            params["stamped_truthy"] = bool(stamped_version)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["mismatch_probe"] = exc
            params["error_source"] = "mismatch_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
        if action == "compare":
            errors = {}
            params = {
                "phase": "mismatch_compare",
                "stamped_ne_app": False,
                "error_source": None,
            }
            try:
                params["stamped_ne_app"] = bool(
                    stamped_version != APP_VERSION)
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["mismatch_compare_probe"] = exc
                params["error_source"] = "mismatch_compare_probe"
            verdict = _judge(params, errors)
            action = verdict.get("action")
        if action == "mismatch":
            mismatch = stamped_version
        elif action == "none":
            mismatch = None
        else:
            raise _unexpected("mismatch", verdict)
        info["version_mismatch"] = mismatch
        _CACHE = info
        return dict(info)


def build_info_line() -> str:
    """启动日志一行：``version=2.0.0 commit=<sha|unknown> build_time=<iso|unknown>``。"""
    info = build_info()
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "line_version",
        "error_source": None,
    }
    version: Any = None
    try:
        version = info["version"]
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["line_version_probe"] = exc
        params["error_source"] = "line_version_probe"
    verdict = _judge(params, errors)
    if verdict.get("action") != "continue":
        raise _unexpected("line_version", verdict)
    line = f"version={version} "
    for key, label in (
        ("commit", "commit"),
        ("build_time", "build_time"),
        ("source", "build_source"),
    ):
        errors = {}
        params = {
            "phase": "line_field",
            "value_truthy": False,
            "error_source": None,
        }
        value: Any = None
        try:
            value = info.get(key)
            params["value_truthy"] = bool(value)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["line_field_probe"] = exc
            params["error_source"] = "line_field_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
        if action == "use_value":
            chosen = value
        elif action == "use_unknown":
            chosen = "unknown"
        else:
            raise _unexpected("line_field", verdict)
        line += f"{label}={chosen} " if key != "source" \
            else f"{label}={chosen}"
    return line


__all__ = ["BUILD_INFO_NAME", "build_info", "build_info_line"]
