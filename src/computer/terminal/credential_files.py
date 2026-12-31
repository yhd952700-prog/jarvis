"""凭证文件登记（适配 Hermes credential_files 本地面）。

本地面不做容器挂载：只登记「某 Space 工作目录内的相对凭证文件路径」，
供调用方在执行前核对存在性；本模块从不读取文件内容、不复制、不落盘
明文。绝对路径、.. 穿越、符号链接逃逸一律拒绝（上游 contained-path
口径）。凭证值本身只经 vault 短时注入（env_policy.child_env）。
"""
from __future__ import annotations

import threading
from pathlib import Path, PurePosixPath
from typing import Dict, List

_lock = threading.Lock()
_registered: Dict[str, List[str]] = {}


def register_credential_file(space_id: str, workspace, relative_path: str) -> bool:
    """登记本 Space 工作目录内的相对凭证文件；越界/绝对路径返回 False。"""
    from src.common.policy_value import EMPTY_OR_DOT_SEGMENTS
    from src.common.terminal_value import (
        path_or_none, relative_path_or_none, terminal_id_or_none)

    judged_space = terminal_id_or_none(space_id)
    rel = relative_path_or_none(relative_path)
    judged_ws = path_or_none(workspace)
    if judged_space is None or rel is None or judged_ws is None:
        return False
    base = judged_ws.resolve()
    if base.exists() and not base.is_dir():
        return False
    resolved = (base / rel).resolve()
    if base not in resolved.parents:
        return False
    if resolved.exists() and resolved.is_dir():
        return False
    # One spelling per file: ./a.key, a//./a.key and a.key are one entry.
    rel = PurePosixPath(Path(rel).as_posix()).as_posix()
    if rel in EMPTY_OR_DOT_SEGMENTS:
        return False
    with _lock:
        if judged_space not in _registered and len(_registered) >= 1000:
            return False
        entries = _registered.setdefault(judged_space, [])
        if rel not in entries:
            if len(entries) >= 100:
                return False
            entries.append(rel)
    return True


def credential_files_for(space_id: str) -> List[str]:
    from src.common.terminal_value import (
        relative_path_or_none, terminal_id_or_none)

    judged = terminal_id_or_none(space_id)
    if judged is None:
        return []
    with _lock:
        entries = _registered.get(judged, ())
        raw = list(entries)[:100] if type(entries) in (list, tuple) \
            else []
    # Tampered registry entries rode verbatim, traversal included
    # (terminal-check-f): read face re-judges every entry.
    out = []
    for entry in raw:
        rel = relative_path_or_none(entry)
        if rel is not None and rel not in out:
            out.append(rel)
    return out


def clear_credential_files(space_id: str = "") -> None:
    """Clear one Space, or all only for the exact empty-string default.

    Garbage (0/False/None/containers) is a no-op: it must never read
    as "clear every Space" (credential-check-c).
    """
    from src.common.terminal_value import terminal_id_or_none

    if type(space_id) is str and space_id == "":
        with _lock:
            _registered.clear()
        return
    judged = terminal_id_or_none(space_id)
    if judged is None:
        return
    with _lock:
        _registered.pop(judged, None)
