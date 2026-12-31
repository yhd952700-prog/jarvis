"""权威 Agent ID 只读校验（JARVIS 2.0 集成波 W1 后端对齐）。

权威源只有一个：workbench ``bots`` 表（``src/workbench/store.py``，
与 ``identity_mapping.py`` 的口径一致——employees / team members
两套旧身份只读对照，绝不作为新绑定的写入目标）。

合法 agent_id：
- 固定 ``jarvis``（``JARVIS_ID``，贾维斯本人，不是 Bot 行）；
- ``bots.id`` 中真实存在的行。新 Bot 由 ``create_bot`` 生成
  ``bot-<12hex>``；预建贾维斯 Bot（``jarvis-bot-<12hex>``）与
  浏览器迁移带入的旧 id 同样以「行真实存在」为准——格式只作
  参考（:func:`is_canonical_agent_id`），存在性才是权威判据，
  否则存量员工会被格式校验误杀。

本模块只读：以 SQLite ``mode=ro`` 打开 workbench 库查一行，
绝不建库、绝不写旧库。库文件/表尚不存在时按「无此员工」
处理（还没有任何 Bot 被创建过），不抛底层异常给调用方。
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, Callable, Optional

from src.common.agent_value import agent_id_or_none
from src.common.sqlite_connection import connect_sqlite_readonly

from .store import JARVIS_ID, _default_db_path

__all__ = [
    "JARVIS_ID",
    "BOT_ID_RE",
    "AgentNotFoundError",
    "is_canonical_agent_id",
    "WorkbenchAgentRegistry",
    "default_agent_exists",
    "require_agent",
]

#: 新建 Bot 的 id 格式（create_bot 生成）。仅作格式参考，
#: 校验以 bots 表存在性为准（见模块 docstring）。
BOT_ID_RE = re.compile(r"^bot-[0-9a-f]{12}$")


class AgentNotFoundError(ValueError):
    """agent_id 不在权威注册表（bots 表 + 固定 jarvis）中。"""

    code = "agent_not_found"

    def __init__(self, agent_id: Any) -> None:
        # Judged id only; a container repr never rides the error.
        self.agent_id = agent_id_or_none(agent_id) or ""
        super().__init__(
            f"员工不存在: {self.agent_id!r}"
            "（agent_id 须为 workbench bots 表中的 Bot id，"
            "或固定 id 'jarvis'；请先创建员工再绑定）"
        )


def is_canonical_agent_id(agent_id: Any) -> bool:
    """格式参考判定：``jarvis`` 或 ``bot-<12hex>``。

    注意这不是存在性校验：存量迁移 id 格式不合此式但行真实
    存在时仍是合法员工；反之格式合规但无此行仍不存在。
    """
    value = agent_id_or_none(agent_id)
    if value is None:
        return False
    return value == JARVIS_ID or bool(BOT_ID_RE.match(value))


class WorkbenchAgentRegistry:
    """workbench bots 表的只读存在性查询（Adapter）。

    ``db_path=None`` 时每次查询按当前环境解析默认路径
    （``JARVIS_WORKBENCH_DB`` / ``JARVIS_DATA_DIR`` / 仓库
    ``data/workbench.db``，与 WorkbenchStore 同口径），
    保证测试切环境、运行时新建 Bot 都能即时看见。
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = db_path

    @property
    def db_path(self) -> str:
        if isinstance(self._db_path, (str, Path)) and str(self._db_path):
            return str(self._db_path)
        return _default_db_path()

    def exists(self, agent_id: Any) -> bool:
        value = agent_id_or_none(agent_id)
        if value is None:
            return False
        if value == JARVIS_ID:
            return True
        path = Path(self.db_path)
        if not path.is_file():
            return False
        try:
            conn = connect_sqlite_readonly(path, timeout=5.0)
            try:
                row = conn.execute(
                    "SELECT 1 FROM bots WHERE id = ? LIMIT 1", (value,)
                ).fetchone()
            finally:
                conn.close()
        except sqlite3.Error:
            # 库在但 bots 表还没建（首次启动竞态）等：按无此员工，
            # 不把底层 SQLite 错误冒给业务层。
            return False
        return row is not None

    def require(self, agent_id: Any) -> str:
        """存在返回归一化 agent_id，不存在抛 AgentNotFoundError。"""
        value = agent_id_or_none(agent_id)
        if value is None or not self.exists(value):
            raise AgentNotFoundError(value)
        return value


_DEFAULT_REGISTRY = WorkbenchAgentRegistry()


def default_agent_exists(agent_id: Any) -> bool:
    """默认注册表存在性查询（按当前环境解析 workbench 库）。"""
    return _DEFAULT_REGISTRY.exists(agent_id)


def require_agent(
    agent_id: Any,
    checker: Optional[Callable[[str], bool]] = None,
) -> str:
    """校验 agent 存在并返回归一化 id；不存在抛 AgentNotFoundError。

    ``checker`` 供测试注入指向临时 workbench 库的注册表
    （``WorkbenchAgentRegistry(tmp_path).exists``）；生产默认
    走 :func:`default_agent_exists`。
    """
    value = agent_id_or_none(agent_id)
    if value is None:
        raise AgentNotFoundError(agent_id)
    # Only a true True proves existence; a truthy "false"
    # checker verdict never lets a ghost agent through.
    exists = checker(value) if checker is not None else default_agent_exists(value)
    if exists is not True:
        raise AgentNotFoundError(value)
    return value
