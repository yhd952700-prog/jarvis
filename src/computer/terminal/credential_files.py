"""凭证文件登记（适配 Hermes credential_files 本地面）。

本地面不做容器挂载：只登记「某 Space 工作目录内的相对凭证文件路径」，
供调用方在执行前核对存在性；本模块从不读取文件内容、不复制、不落盘
明文。绝对路径、.. 穿越、符号链接逃逸一律拒绝（上游 contained-path
口径）。凭证值本身只经 vault 短时注入（env_policy.child_env）。
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Dict, List

_lock = threading.Lock()
_registered: Dict[str, List[str]] = {}


def register_credential_file(space_id: str, workspace, relative_path: str) -> bool:
    """登记本 Space 工作目录内的相对凭证文件；越界/绝对路径返回 False。"""
    space_id = str(space_id or "").strip()
    rel = str(relative_path or "").strip()
    if not space_id or not rel:
        return False
    candidate = Path(rel)
    if candidate.is_absolute() or ".." in candidate.parts:
        return False
    base = Path(workspace).resolve()
    resolved = (base / candidate).resolve()
    if resolved != base and base not in resolved.parents:
        return False
    with _lock:
        entries = _registered.setdefault(space_id, [])
        if rel not in entries:
            entries.append(rel)
    return True


def credential_files_for(space_id: str) -> List[str]:
    with _lock:
        return list(_registered.get(str(space_id or ""), ()))


def clear_credential_files(space_id: str = "") -> None:
    with _lock:
        if space_id:
            _registered.pop(str(space_id), None)
        else:
            _registered.clear()
