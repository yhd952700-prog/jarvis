"""路径守卫唯一权威（CodeQL path 试点，2026-12-26）。

为什么单独成模块：各 gateway 模块此前各自包一层本地守卫
（``files._resolve`` 等），判定散落且 CodeQL barrier 模型对同模块
内部调用匹配弱（files.py 53 条 path-injection，barrier 复扫仅
159→155）。收敛到 ``src.common`` 唯一权威、跨模块 import 调用，
既合唯一权威规矩，也让 barrier 行
（``Member[common].Member[path_guard].Member[resolve_guarded]``）
有机会命中。降幅以公开复扫为证，不预先报功劳。

判定本身不重写：委托 ``src.ai.workspace.resolve_in_workspace``
（UNC/设备名/尾随点空格/realpath 包含性，fail-closed），再做一层
``Path.is_relative_to`` 内联复核（扫描器原生认的包含性判定）。
越界抛 ``WorkspaceViolation``，调用方按自身口径映射状态码。
"""

from __future__ import annotations

import os
from pathlib import Path

__all__ = ["resolve_guarded"]


def resolve_guarded(path: str, root: str) -> str:
    """把 ``path`` 解析到 ``root`` 之内的真实绝对路径；越界即抛。

    Raises:
        WorkspaceViolation: 入参非法或解析后落在根外。
    """
    from src.ai.workspace import WorkspaceViolation, resolve_in_workspace
    from src.common.guard_value import guard_path_or_none

    judged_path = guard_path_or_none(path)
    judged_root = guard_path_or_none(root)
    if judged_path is None or judged_root is None:
        raise WorkspaceViolation("路径非法，拒绝处理。")
    resolved = resolve_in_workspace(judged_path, judged_root)
    root_real = os.path.realpath(judged_root)
    if not Path(resolved).is_relative_to(Path(root_real)):
        raise WorkspaceViolation("路径越界，不在允许的根内。")
    return resolved
