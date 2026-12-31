"""per-Space 工作目录（适配 Hermes workspace_paths 本地面）。

物理隔离：<root>/<space_id>/<bot_key>/，目录名经 path_utils 的
collision-safe 映射（上游 sanitize_task_id_for_path 直移植），
跨 Space 默认禁读——会话 cwd 只能落在本 Space 目录内，解析后
越界（符号链接/..）一律拒绝。缺 space_id fail-closed。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from src.computer.terminal.path_utils import sanitize_task_id_for_path


class WorkspaceError(PermissionError):
    pass


def default_workspace_root() -> Path:
    """终端工作根：显式变量 > 数据目录隔离 > 历史默认。

    只设 ``JARVIS_DATA_DIR`` 的隔离实例，终端目录随数据一起隔离，
    不在家目录真根下建目录；未设任何变量时行为不变。
    """
    try:
        from src.common.env_compat import get_env

        raw = (get_env("JARVIS_TERMINAL_WORKSPACE_ROOT") or "").strip()
        data_dir = (get_env("JARVIS_DATA_DIR") or "").strip()
    except Exception:  # noqa: BLE001 - 导入面异常不阻断路径判定
        raw = os.environ.get("JARVIS_TERMINAL_WORKSPACE_ROOT", "").strip()
        data_dir = os.environ.get("JARVIS_DATA_DIR", "").strip()
    if raw:
        return Path(raw).expanduser()
    if data_dir:
        return Path(data_dir).expanduser() / "terminal-workspaces"
    return Path.home() / ".jarvis" / "terminal-workspaces"


def space_workspace(root, space_id: str, bot_key: str,
                    *, create: bool = True) -> Path:
    """本 Space 本 Bot 的工作目录；缺 space/bot 直接拒绝。"""
    from src.common.terminal_value import path_or_none, terminal_id_or_none

    judged_space = terminal_id_or_none(space_id)
    judged_bot = terminal_id_or_none(bot_key)
    if judged_space is None:
        raise WorkspaceError("space_required: terminal action has no space_id")
    if judged_bot is None:
        raise WorkspaceError("bot_key_required: terminal action has no bot")
    # Only None means default: garbage falsy roots (0/False/[]/"")
    # silently read the home default root (terminal-check-f).
    base = default_workspace_root() if root is None \
        else path_or_none(root)
    if base is None:
        raise WorkspaceError("workspace root invalid")
    path = (base / sanitize_task_id_for_path(judged_space)
            / sanitize_task_id_for_path(judged_bot))
    # Escape check BEFORE mkdir: a symlinked component must not
    # create directories outside the root on its way to refusal.
    resolved = path.resolve()
    if base.resolve() not in resolved.parents:
        raise WorkspaceError("workspace_escape: resolved cwd outside root")
    if create is True:
        path.mkdir(parents=True, exist_ok=True)
        resolved = path.resolve()
        if base.resolve() not in resolved.parents:
            raise WorkspaceError("workspace_escape: resolved cwd outside root")
    return resolved


def resolve_inside(workspace: Path, candidate: Optional[str]) -> Path:
    """把候选路径解析进工作目录内；越界拒绝（跨 Space 禁读的下层闸）。"""
    from src.common.terminal_value import path_or_none

    judged_ws = path_or_none(workspace)
    if judged_ws is None:
        raise WorkspaceError("workspace invalid")
    workspace = judged_ws.resolve()
    # Exact empty only: an evil-eq candidate read as "" and
    # returned the workspace (terminal-check-f).
    if candidate is None or (type(candidate) is str and candidate == ""):
        return workspace
    raw = path_or_none(candidate)
    if raw is None:
        raise WorkspaceError("workspace_escape: invalid candidate path")
    resolved = (raw if raw.is_absolute() else workspace / raw).resolve()
    if resolved != workspace and workspace not in resolved.parents:
        raise WorkspaceError(
            "workspace_escape: path outside this Space workspace")
    return resolved
