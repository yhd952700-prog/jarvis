"""不可变 Agent ID 解析（身份统一收敛）。

权威口径（JARVIS-2.0-ARCHITECTURE 核心不可变 ID）：名称与显示文字
不得作数据库关联主键；reportsTo = Parent Agent ID。本模块是各写入/
读取路径共用的解析器，把「旧引用」（员工名、旧 reportsTo 值
「贾维斯」）兼容解析成不可变 Agent ID，规则确定性、绝不猜：

1. ``jarvis`` / ``贾维斯`` / ``Jarvis``（大小写不敏感）→ ``jarvis``；
2. 与某个 Bot id 完全相等 → 该 id（id 优先于同名员工）；
3. 规范化同名且**唯一** → 该 Bot id；
4. 同名多个（重名员工）→ 歧义，返回 ``ambiguous=True`` 且 id 为
   None，调用方必须拒绝或 fail-closed，绝不挑一个（防重名串话）；
5. 无匹配 → None。

纯函数：调用方传入 Bot 记录（dict 或对象，含 id/name），本模块不
读库、不写库。存量回填（任务台账 / org / 技能绑定 / employee JSON）
的备份与回滚工具也在本模块，统一「先整文件备份、再改、回滚整文件
恢复」口径。
"""

from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

JARVIS_ID = "jarvis"

#: 旧 reportsTo / 旧引用里指贾维斯本人的别名（规范化后比较）。
_JARVIS_ALIASES = {"jarvis", "贾维斯"}


def normalize_name(value: Any) -> str:
    """名字规范化：去首尾空白、内部空白折叠、casefold。"""
    return " ".join(str(value or "").split()).casefold()


def is_jarvis_ref(value: Any) -> bool:
    return normalize_name(value) in _JARVIS_ALIASES


@dataclass(frozen=True)
class AgentResolution:
    """一次解析结果。``agent_id`` 为 None 时看 ``ambiguous`` 区分
    「重名歧义」与「无此人」；``matched_by`` 记录命中规则。"""

    agent_id: Optional[str]
    matched_by: str = ""  # "jarvis" | "id" | "unique_name" | ""
    ambiguous: bool = False
    candidate_ids: Tuple[str, ...] = field(default_factory=tuple)


def _bot_id(bot: Any) -> str:
    if isinstance(bot, dict):
        return str(bot.get("id") or bot.get("bot_id") or "").strip()
    return str(getattr(bot, "id", "") or getattr(bot, "bot_id", "") or "").strip()


def _bot_name(bot: Any) -> str:
    if isinstance(bot, dict):
        return str(bot.get("name") or "").strip()
    return str(getattr(bot, "name", "") or "").strip()


def resolve_agent_ref(ref: Any, bots: Iterable[Any]) -> AgentResolution:
    """把旧引用（id / 唯一名 / 贾维斯别名）解析为不可变 Agent ID。"""
    text = str(ref or "").strip()
    if not text:
        return AgentResolution(None)
    if is_jarvis_ref(text):
        return AgentResolution(JARVIS_ID, matched_by="jarvis")
    rows = [bot for bot in bots or () if _bot_id(bot)]
    for bot in rows:
        if _bot_id(bot) == text:
            return AgentResolution(text, matched_by="id")
    wanted = normalize_name(text)
    candidates = tuple(
        _bot_id(bot) for bot in rows if normalize_name(_bot_name(bot)) == wanted
    )
    if len(candidates) == 1:
        return AgentResolution(candidates[0], matched_by="unique_name")
    if len(candidates) > 1:
        return AgentResolution(None, ambiguous=True, candidate_ids=candidates)
    return AgentResolution(None)


def resolve_employee_ref(
    ref: Any,
    employees: Iterable[Any],
) -> AgentResolution:
    """旧 employee JSON 体系内解析：employee_id 优先、唯一名兼容。

    ``employees`` 为 dict（含 name/employee_id）或对象。返回的
    agent_id 是 employee_id（稳定 id）；老记录 employee_id 为空时
    唯一名命中也返回 None（没有不可变 id 可给，调用方走回填），
    但 matched_by 标 ``unique_name_no_id`` 以便区分无此人。
    """
    text = str(ref or "").strip()
    if not text:
        return AgentResolution(None)
    if is_jarvis_ref(text):
        return AgentResolution(JARVIS_ID, matched_by="jarvis")
    rows: List[Tuple[str, str]] = []
    for record in employees or ():
        if isinstance(record, dict):
            name = str(record.get("name") or "").strip()
            emp_id = str(record.get("employee_id") or record.get("id") or "").strip()
        else:
            name = str(getattr(record, "name", "") or "").strip()
            emp_id = str(getattr(record, "employee_id", "") or "").strip()
        if name or emp_id:
            rows.append((name, emp_id))
    for _name, emp_id in rows:
        if emp_id and emp_id == text:
            return AgentResolution(emp_id, matched_by="id")
    wanted = normalize_name(text)
    candidates = [(n, i) for n, i in rows if normalize_name(n) == wanted]
    if len(candidates) == 1:
        emp_id = candidates[0][1]
        if emp_id:
            return AgentResolution(emp_id, matched_by="unique_name")
        return AgentResolution(None, matched_by="unique_name_no_id")
    if len(candidates) > 1:
        return AgentResolution(
            None,
            ambiguous=True,
            candidate_ids=tuple(i for _n, i in candidates if i),
        )
    return AgentResolution(None)


def canonical_agent_id(
    ref: Any,
    *,
    bots: Iterable[Any] = (),
    employees: Iterable[Any] = (),
) -> AgentResolution:
    """跨三套身份的统一解析：workbench Bot id 为权威，其次 employee
    稳定 id；任一层重名歧义即整体歧义（不跨层猜）。"""
    bot_result = resolve_agent_ref(ref, bots)
    if bot_result.agent_id or bot_result.ambiguous:
        return bot_result
    return resolve_employee_ref(ref, employees)


# --------------------------------------------------------------------------- #
# 存量回填的备份 / 回滚（整文件口径）
# --------------------------------------------------------------------------- #


def backup_file(path: str, *, tag: str = "identity-backfill") -> Optional[str]:
    """回填前整文件备份；源文件不存在返回 None（无存量可备）。

    备份名 ``<path>.bak-<tag>-<epoch>``，同秒冲突自动加序号，绝不
    覆盖已有备份。SQLite 文件调用方须先 checkpoint/关闭连接再备，
    保证备份是完整一致的整库。
    """
    if not path or not os.path.exists(path):
        return None
    stamp = int(time.time())
    candidate = f"{path}.bak-{tag}-{stamp}"
    seq = 1
    while os.path.exists(candidate):
        seq += 1
        candidate = f"{path}.bak-{tag}-{stamp}-{seq}"
    shutil.copy2(path, candidate)
    return candidate


def rollback_file(path: str, backup_path: str) -> None:
    """把备份整文件恢复回原路径（回填回滚）。备份保留不删。"""
    if not backup_path or not os.path.exists(backup_path):
        raise FileNotFoundError(f"回滚备份不存在：{backup_path}")
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    tmp = f"{path}.rollback-tmp"
    shutil.copy2(backup_path, tmp)
    os.replace(tmp, path)


__all__ = [
    "JARVIS_ID",
    "AgentResolution",
    "normalize_name",
    "is_jarvis_ref",
    "resolve_agent_ref",
    "resolve_employee_ref",
    "canonical_agent_id",
    "backup_file",
    "rollback_file",
]
