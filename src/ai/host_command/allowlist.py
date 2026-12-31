"""防诱导 §1.3 — 主机命令白名单落盘（Owner 专属）。

文件位置：数据目录下的 ``host_command_allowlist.json``（与
``authority_mode.json``、``host_command_confirm.json`` 同一目录、同一种
落盘方式：``resolve_store_path`` + 原子写 + 文件锁）。**不进代码仓库、
不进前端、不随安装包分发默认值之外的条目；出厂内容是空的**——A/B 档
的种子清单只在文档里列，不预置进文件；Hughes 在设置页逐项开，
开一项、审计记一项。

条目格式（与 :class:`HostCommandCapability` 的结构化字段一一对应，
没有整串 ``command_glob``——注册时带它直接报错）：

    {
      "capability_id": "git-status",
      "description": "查看 git 状态",
      "program": "git",
      "subcommands": ["status"],
      "arg_patterns": [],
      "forbidden_args": ["-f", "--force"],
      "allow_shell": false,
      "allowed_cwds": ["C:\\Jarvis\\workspace"],
      "max_seconds": 30,
      "adapter": null,
      "require_shell": null,
      "requires_approval": false
    }

规则：

* 白名单只管“能跑什么”，不管“要不要问”——进了白名单还不等于能直接
  跑，四件大事永远走审批（§3.1），白名单也救不了。
* 改动下一次命令才生效，不追溯已发出、还没执行的命令；已批过的批准
  不受白名单变更影响（批准是一次性的、指纹全量的）。
* 版本与回滚：每次保存先把旧文件留一份带时间戳的副本在数据目录
  （只留最近 5 份）；改错了 Owner 能一键回到上一份。
* 文件损坏 / 条目不合法时按空名单处理（fail-closed：默认 DENY），
  并记一条 warning——绝不因为读不懂文件就放行。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file, read_bounded_text

import json
import logging
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ...common.atomic_write import atomic_write_text, exclusive_file_lock
from .capability import HostCommandCapability
from src.common.prune_value import is_own_version_name, is_regular_file_no_follow
from src.common.shell_value import (
    actor_or_none, cwd_roots_or_none, description_or_none, id_or_none,
    is_shell_host_program, max_seconds_or_none, program_or_none,
    string_list_or_none, token_or_none)

logger = logging.getLogger(__name__)

ALLOWLIST_FILENAME = "host_command_allowlist.json"
ALLOWLIST_FILE_ENV = "JARVIS_HOST_COMMAND_ALLOWLIST_FILE"
ALLOWLIST_MAX_ENTRIES = 50
ALLOWLIST_MAX_VERSIONS = 5
ALLOWLIST_VERSIONS_DIRNAME = "host_command_allowlist.versions"
#: 读面封顶（host-check-c）：条目至多 50 且逐字段有界，正常文件
#: 远小于 1MiB；超限文件按损坏 fail-closed，不整读进内存。
ALLOWLIST_MAX_FILE_BYTES = 1_048_576
#: 版本清单展示封顶：prune 只留 5 份，目录里被塞再多也不无界列。
ALLOWLIST_MAX_LISTED_VERSIONS = 50

#: 万能壳/解释器名单归 shell_value 唯一权威（is_shell_host_program）：
#: 默认不在白名单里；真要用，必须单独列条目并锁死参数模板。

#: 条目允许的字段（未知字段直接报错——拼错字段名时静默接受是最危险的）。
#: ``command_glob`` 是已退役字段：出现（非空）由上面的显式检查报错，
#: 这里把它列为已知字段，避免它被“未知字段”先拦掉、报错信息走偏。
_ENTRY_FIELDS = frozenset({
    "capability_id", "description", "program", "subcommands", "arg_patterns",
    "forbidden_args", "allow_shell", "allowed_cwds", "max_seconds",
    "adapter", "require_shell", "requires_approval", "command_glob",
})

#: 程序名里不许出现的字符（单 token，不含 shell 元字符与空白）。
_PROGRAM_BAD = re.compile(r"[\s;|&`$<>(){}!\"']")

_lock = threading.Lock()


def allowlist_path() -> str:
    """白名单文件路径（数据目录；环境变量只覆盖路径）。"""
    from ...common.data_paths import repo_root, resolve_store_path

    return resolve_store_path(
        ALLOWLIST_FILENAME,
        repo_root() / "data" / ALLOWLIST_FILENAME,
        env_var=ALLOWLIST_FILE_ENV,
    )


def _versions_dir() -> Path:
    return Path(allowlist_path()).parent / ALLOWLIST_VERSIONS_DIRNAME


def validate_allowlist_entry(
    entry: object,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """校验一条白名单条目；合法返回 ``(规范化条目, None)``。

    规范化后的条目只含白名单字段；``command_glob`` 出现即报错（整串
    fnmatch 已退役，见 capability.py）。
    """
    if type(entry) is not dict:
        return None, "条目必须是对象"
    if entry.get("command_glob") is not None:
        return None, "command_glob 已退役：请改写成 program + subcommands + arg_patterns"
    # Unknown keys are never echoed: a direct caller can put a
    # secret-shaped or container key in, and the error rides to the
    # gateway/audit (allowlist-check 2026-12-27).
    unknown = [k for k in entry
               if type(k) is not str or k not in _ENTRY_FIELDS]
    if unknown:
        return None, "条目含未知字段"

    capability_id = id_or_none(entry.get("capability_id"))
    if capability_id is None:
        return None, "capability_id 必填（有界 token）"
    program = program_or_none(entry.get("program"))
    if program is None:
        return None, "program 必填（单个程序名，如 git / notepad；不许路径）"

    # Persisted shape: lists must be lists (a bare string in the
    # file is a corrupt entry), bounded, single-line
    # (shell-check 2026-12-26: NaN/inf max_seconds, newline ids,
    # path programs and root-only allowed_cwds all validated).
    subcommands = entry.get("subcommands")
    if subcommands is not None:
        subcommands = string_list_or_none(
            subcommands, max_items=64, allow_bare=False)
        if subcommands is None:
            return None, "subcommands 须是有界字符串列表"
    arg_patterns = entry.get("arg_patterns")
    if arg_patterns is not None:
        arg_patterns = string_list_or_none(
            arg_patterns, max_items=64, allow_bare=False, dedupe=False)
        if arg_patterns is None:
            return None, "arg_patterns 须是有界字符串列表"
        for pattern in arg_patterns:
            if "**" in pattern:
                return None, "arg_patterns 里不许用 **（它会匹配多个 token）"
    forbidden_args = entry.get("forbidden_args")
    if forbidden_args is not None:
        forbidden_args = string_list_or_none(
            forbidden_args, max_items=128, allow_bare=False)
        if forbidden_args is None:
            return None, "forbidden_args 须是有界字符串列表"
    allowed_cwds = entry.get("allowed_cwds")
    if allowed_cwds is not None:
        allowed_cwds = cwd_roots_or_none(allowed_cwds, allow_bare=False)
        if allowed_cwds is None:
            return None, "allowed_cwds 须是有界非根目录列表"
    max_seconds = entry.get("max_seconds")
    if max_seconds is not None:
        max_seconds = max_seconds_or_none(max_seconds)
        if max_seconds is None:
            return None, "max_seconds 须是有限正数（<=3600）"
    adapter = entry.get("adapter")
    if adapter is not None:
        adapter = token_or_none(adapter, 64)
        if adapter is None:
            return None, "adapter 须是有界 token"
    require_shell = entry.get("require_shell")
    if require_shell is not None and type(require_shell) is not bool:
        return None, "require_shell 须是 true/false"
    allow_shell = entry.get("allow_shell", False)
    if type(allow_shell) is not bool:
        return None, "allow_shell 须是 true/false"
    requires_approval = entry.get("requires_approval", False)
    if type(requires_approval) is not bool:
        return None, "requires_approval 须是 true/false"
    description = description_or_none(entry.get("description", ""))
    if description is None:
        return None, "description 须是有界字符串"

    # 万能壳必须锁死参数模板（§2.2 第 3 条）。
    if is_shell_host_program(program):
        if not subcommands or not arg_patterns:
            return None, (
                f"{program} 是万能壳：必须单独列条目并锁死参数模板"
                "（subcommands 与 arg_patterns 都不能为空）"
            )

    return {
        "capability_id": capability_id,
        "description": description,
        "program": program,
        "subcommands": subcommands,
        "arg_patterns": arg_patterns,
        "forbidden_args": forbidden_args,
        "allow_shell": allow_shell,
        "allowed_cwds": allowed_cwds,
        "max_seconds": max_seconds,
        "adapter": adapter,
        "require_shell": require_shell,
        "requires_approval": requires_approval,
    }, None


def entries_to_capabilities(
    entries: List[Dict[str, Any]],
) -> List[HostCommandCapability]:
    """规范化条目 → 能力对象。

    Defensive (shell-check 2026-12-26): any invalid or duplicate
    entry makes the whole conversion empty (fail-closed, same as
    a damaged allowlist file) -- garbage never mints a grant and
    a later duplicate never overwrites an earlier grant.
    """
    if not isinstance(entries, list) or len(entries) > ALLOWLIST_MAX_ENTRIES:
        return []
    caps: List[HostCommandCapability] = []
    seen = set()
    for item in entries:
        normalized, error = validate_allowlist_entry(item)
        if error is not None or normalized is None \
                or normalized["capability_id"] in seen:
            return []
        seen.add(normalized["capability_id"])
        caps.append(
            HostCommandCapability(
                capability_id=normalized["capability_id"],
                description=normalized["description"],
                program=normalized["program"],
                subcommands=normalized["subcommands"],
                arg_patterns=normalized["arg_patterns"],
                forbidden_args=normalized["forbidden_args"],
                allow_shell=normalized["allow_shell"],
                allowed_cwds=normalized["allowed_cwds"],
                max_seconds=normalized["max_seconds"],
                adapter=normalized["adapter"],
                require_shell=normalized["require_shell"],
                requires_approval=normalized["requires_approval"],
            )
        )
    return caps


def load_allowlist() -> Tuple[List[Dict[str, Any]], bool]:
    """读白名单文件；返回 ``(条目列表, 是否损坏)``。

    文件不存在 → 空名单（出厂状态），不算损坏。文件损坏或条目不合法 →
    空名单 + damaged=True（fail-closed：默认 DENY），并记 warning。
    """
    path = Path(allowlist_path())
    try:
        if path.stat().st_size > ALLOWLIST_MAX_FILE_BYTES:
            logger.warning("host-command allowlist over size limit (%s)", path)
            return [], True
        raw = read_bounded_text(path, ALLOWLIST_MAX_FILE_BYTES)
    except FileNotFoundError:
        return [], False
    except (OSError, UnicodeDecodeError) as exc:
        # Bad encoding is corruption, not a crash (allowlist-check).
        logger.warning("host-command allowlist unreadable (%s): %s",
                       path, type(exc).__name__)
        return [], True
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        logger.warning("host-command allowlist corrupt (%s): %s", path, exc)
        return [], True
    if not isinstance(payload, dict) \
            or not isinstance(payload.get("entries"), list) \
            or type(payload.get("version", 1)) is not int \
            or payload.get("version", 1) != 1:
        logger.warning("host-command allowlist has bad shape (%s)", path)
        return [], True
    if len(payload["entries"]) > ALLOWLIST_MAX_ENTRIES:
        logger.warning("host-command allowlist over limit (%s)", path)
        return [], True
    entries: List[Dict[str, Any]] = []
    seen = set()
    for item in payload["entries"]:
        normalized, error = validate_allowlist_entry(item)
        if error is not None or normalized is None \
                or normalized["capability_id"] in seen:
            logger.warning(
                "host-command allowlist entry invalid (%s): %s", path, error
            )
            return [], True
        seen.add(normalized["capability_id"])
        entries.append(normalized)
    return entries, False


def load_capabilities() -> List[HostCommandCapability]:
    """落盘白名单 → 能力对象；损坏时返回空列表（默认 DENY）。"""
    entries, _damaged = load_allowlist()
    return entries_to_capabilities(entries)


def _prune_versions() -> None:
    """只留最近 ALLOWLIST_MAX_VERSIONS 份旧版本。"""
    directory = _versions_dir()
    # prune-check: symlinked versions dir deleted JSON in its
    # target; foreign/future JSON is never ours to prune.
    if directory.is_symlink() or not directory.is_dir():
        return
    files = sorted(
        (p for p in directory.glob("*.json")
         if is_own_version_name(p.name)
         and is_regular_file_no_follow(p)),
        key=lambda p: p.name, reverse=True)
    for stale in files[ALLOWLIST_MAX_VERSIONS:]:
        try:
            stale.unlink()
        except OSError:
            pass


def _bounded_meta(value: Any) -> Optional[str]:
    """版本文件元数据读面判定：有界单行文本才展示，垃圾读 None。

    篡改的版本文件可塞十万字 updated_at/updated_by（含换行与
    secret 形）原样骑行到设置页/审计（host-check-c）。
    """
    if not isinstance(value, str) or not value or len(value) > 128:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def list_versions() -> List[Dict[str, Any]]:
    """旧版本清单（按时间倒序）：文件名、时间、条目数。"""
    directory = _versions_dir()
    if directory.is_symlink() or not directory.is_dir():
        return []
    versions: List[Dict[str, Any]] = []
    paths = sorted(directory.glob("*.json"),
                   key=lambda p: p.name, reverse=True)
    for path in paths[:ALLOWLIST_MAX_LISTED_VERSIONS]:
        # Garbage filenames (huge/secret-shaped/control chars) are
        # not versions this code wrote; never echo them to settings.
        if _bounded_meta(path.name) is None:
            continue
        payload: Dict[str, Any] = {}
        count = -1
        try:
            if path.stat().st_size <= ALLOWLIST_MAX_FILE_BYTES:
                loaded = load_json_file(path)
                if isinstance(loaded, dict):
                    payload = loaded
                    raw_entries = payload.get("entries")
                    # 超条目上限的版本文件是损坏形，count 读 -1，
                    # 不把天文计数骑行到设置页（host-check-c）。
                    count = len(raw_entries) if isinstance(
                        raw_entries, list) and len(
                            raw_entries) <= ALLOWLIST_MAX_ENTRIES else -1
        except (OSError, ValueError):
            pass
        versions.append(
            {
                "version": path.name,
                "updated_at": _bounded_meta(payload.get("updated_at")),
                "updated_by": _bounded_meta(payload.get("updated_by")),
                "count": count,
            }
        )
    return versions


def save_allowlist(entries: List[Dict[str, Any]], *, principal: str) -> Dict[str, Any]:
    """原子落盘整张白名单（调用前须已逐条校验过）。

    保存前把当前文件留一份带时间戳的旧版本（只留最近 5 份）。返回
    ``{"count", "updated_at", "backup_version"}``（backup_version 是
    本次留档的旧版本文件名；首次保存、没有旧文件时为 None）。
    """
    # Direct callers get the same judgement as the gateway: an
    # invalid/duplicate/over-limit table is refused before any
    # write (shell-check 2026-12-26).
    principal = actor_or_none(principal)
    if principal is None:
        raise ValueError("principal must be a bounded token")
    if not isinstance(entries, list) \
            or len(entries) > ALLOWLIST_MAX_ENTRIES:
        raise ValueError("allowlist entries over limit")
    normalized_entries: List[Dict[str, Any]] = []
    seen_ids = set()
    for item in entries:
        normalized, error = validate_allowlist_entry(item)
        if error is not None or normalized is None \
                or normalized["capability_id"] in seen_ids:
            raise ValueError(f"allowlist entry invalid: {error}")
        seen_ids.add(normalized["capability_id"])
        normalized_entries.append(normalized)
    entries = normalized_entries
    path = Path(allowlist_path())
    now = datetime.now().astimezone()
    stamp = now.strftime("%Y%m%dT%H%M%S%f")
    payload = {
        "version": 1,
        "updated_at": now.isoformat(),
        "updated_by": principal,
        "entries": entries,
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
    backup_name: Optional[str] = None
    with _lock:
        with exclusive_file_lock(f"{path}.lock", description="主机命令白名单"):
            if path.exists():
                # Backup only a bounded file: an over-limit/corrupt
                # existing file must not be read and copied whole
                # (allowlist-check: 3MB garbage was backed up whole).
                try:
                    oversized = path.stat().st_size > ALLOWLIST_MAX_FILE_BYTES
                except OSError:
                    oversized = True
                if oversized:
                    logger.warning(
                        "host-command allowlist backup skipped: over limit")
                else:
                    directory = _versions_dir()
                    directory.mkdir(parents=True, exist_ok=True)
                    backup = directory / f"{stamp}.json"
                    try:
                        atomic_write_text(
                            backup,
                            read_bounded_text(path, ALLOWLIST_MAX_FILE_BYTES),
                            encoding="utf-8")
                        backup_name = backup.name
                    except (OSError, UnicodeDecodeError) as exc:
                        logger.warning(
                            "host-command allowlist backup failed: %s",
                            type(exc).__name__)
                    _prune_versions()
            atomic_write_text(path, text)
    return {
        "count": len(entries),
        "updated_at": payload["updated_at"],
        "backup_version": backup_name,
    }


def rollback_allowlist(version: str, *, principal: str) -> List[Dict[str, Any]]:
    """回到某一旧版本（当前版本先留档，再恢复旧文件）。

    ``version`` 是 list_versions() 里的文件名。恢复后返回新生效的条目。
    """
    directory = _versions_dir()
    # version 只能是 list_versions() 给出的文件名：拒绝路径分隔/绝对路径，
    # 解析后还须落在版本目录内（符号链接指向目录外同样拒绝），
    # 防止 ../ 读任意 JSON 并覆盖白名单。
    # 报错不回吐 version 原文：超长/secret 形文件名此前原样进
    # 异常与审计，超长名还让 resolve/stat 裸崩 OSError（host-check-c）。
    if not isinstance(version, str) or not version or len(version) > 128 \
            or Path(version).name != version or Path(version).suffix != ".json":
        raise FileNotFoundError("旧版本不存在")
    backup = (directory / version).resolve()
    if not backup.is_relative_to(directory.resolve()) or not backup.is_file():
        raise FileNotFoundError("旧版本不存在")
    try:
        if backup.stat().st_size > ALLOWLIST_MAX_FILE_BYTES:
            raise ValueError("旧版本文件损坏")
        payload = load_json_file(backup)
        if not isinstance(payload, dict) \
                or not isinstance(payload.get("entries"), list) \
                or len(payload["entries"]) > ALLOWLIST_MAX_ENTRIES:
            raise ValueError("旧版本文件损坏")
        entries = payload["entries"]
    except UnicodeDecodeError as exc:
        raise ValueError("旧版本文件损坏") from exc
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError("旧版本文件损坏") from exc
    normalized: List[Dict[str, Any]] = []
    seen_rollback = set()
    for item in entries:
        entry, error = validate_allowlist_entry(item)
        if error is not None or entry is None \
                or entry["capability_id"] in seen_rollback:
            raise ValueError(f"旧版本里有不合法条目：{error}")
        seen_rollback.add(entry["capability_id"])
        normalized.append(entry)
    save_allowlist(normalized, principal=principal)
    return normalized
