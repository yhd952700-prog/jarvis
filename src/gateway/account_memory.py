"""账号记忆：按 owner 隔离的列表 / 检索 / 导出（``/v1/memory/*``）。

产品口径（``docs/account-hierarchy.md`` §3.4）
----------------------------------------------
* 记忆条目属于**记录者本人**：自己可读可写，别人（含上级）不可见；
* 主账号拥有**整棵子树的只读聚合**，且结果必须带来源标注（``account_id``）；
* 不是自己的条目一律 404（与"不存在"不可区分，防枚举）；
* 主账号**不得静默改写**子账号记忆：写入端点的 owner 恒为令牌主体，请求体
  里没有、也不会使用 "owner" 字段；
* 代管（把记忆交给上级处理）必须由本人**显式开启**，开关本身写审计。
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, field_validator

from ..common.global_legacy import (
    legacy_deadline,
    legacy_sql_visible_clause,
    legacy_visible,
)
from ..common.input_guard import normalize_required_text, reject_unsafe_text
from src.common.iso_time import parse_iso_utc_or_none as _parse_time
from ..common.data_paths import data_store_path
from ..common.sqlite_connection import (
    connect_sqlite, connect_sqlite_backup_target, connect_sqlite_readonly)
from ..common.pagination import clamp_offset
from ..common.filter_value import exact_tag_like_pattern
from ..common.query_text import like_escape
from ..common.limit_value import clamped_limit
from ..common.memory_value import (
    judged_identity, judged_recall_limit, judged_recall_owners,
    judged_recall_query, judged_str_list, recall_fold)
from ..common.search_value import (
    search_identity_or_none, search_query_or_none, search_tags_clean)
from ..common.query_value import capped_query_terms
from ..kernels.identity import _accounts, get_identity_manager
from .account_context import (
    AccountContext,
    deny,
    require_account_principal,
    require_write_account_principal,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/memory", tags=["memory"])

_ENV_DB = "JARVIS_ACCOUNT_MEMORY_DB"

#: P0 Memory Space 列：``space_id=''`` 表示归属未定（global_legacy）——
#: 账号级条目/旧 global 决定，不属于任何 Space，绝不猜、绝不跨 Space
#: 生效；非空即该条目只属于这个 Space（global 只代表当前 Space 共享）。
GLOBAL_LEGACY_SPACE_ID = ""


def space_scope_of(space_id: Any) -> str:
    return "space" if str(space_id or "").strip() else "global_legacy"


#: 迁移时无法从旧数据判定归属的条目统一落到这里（MEM-016）。
#: 它不是账号、不出现在任何人的 self/subtree 列表里，只有根账号能通过
#: ``GET /v1/memory/unassigned`` 查看，避免"猜不出就归给根"的隐私错误。
_UNASSIGNED_OWNER = "__unassigned__"

#: 记忆写入的短窗口幂等：同内容重复提交在这段时间内只落一条。
MEMORY_IDEMPOTENCY_WINDOW_SECONDS = 60
_SCHEMA = """
CREATE TABLE IF NOT EXISTS account_memory_entries (
    id         TEXT PRIMARY KEY,
    owner      TEXT NOT NULL,
    text       TEXT NOT NULL,
    source     TEXT NOT NULL DEFAULT '',
    tags       TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    space_id   TEXT NOT NULL DEFAULT '',
    legacy_registered_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_memory_owner ON account_memory_entries(owner);
CREATE TABLE IF NOT EXISTS account_memory_custody (
    owner      TEXT PRIMARY KEY,
    enabled    INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT '',
    updated_by TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS account_memory_migrations (
    name         TEXT PRIMARY KEY,
    completed_at TEXT NOT NULL,
    details      TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS account_memory_quarantine (
    id           TEXT PRIMARY KEY,
    source       TEXT NOT NULL,
    source_ref   TEXT NOT NULL DEFAULT '',
    reason       TEXT NOT NULL,
    owner_hint   TEXT NOT NULL DEFAULT '',
    payload      TEXT NOT NULL DEFAULT '{}',
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_memory_quarantine_reason
    ON account_memory_quarantine(reason);
CREATE TABLE IF NOT EXISTS account_memory_decisions (
    id         TEXT PRIMARY KEY,
    owner      TEXT NOT NULL,
    bot_id     TEXT NOT NULL DEFAULT '',
    trigger    TEXT NOT NULL,
    action     TEXT NOT NULL,
    hits       INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    space_id   TEXT NOT NULL DEFAULT '',
    legacy_registered_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_decisions_owner ON account_memory_decisions(owner);
CREATE INDEX IF NOT EXISTS idx_decisions_owner_bot ON account_memory_decisions(owner, bot_id);
"""


MAX_MEMORY_TAGS = 50
MAX_MEMORY_TAG_LENGTH = 256


def _validate_memory_tags(value):
    """标签上限（memory-sweep2）：数量/单长/控制字符与正文同闸。

    此前 tags 完全无界，一条记忆可塞任意多任意长标签进库并在
    列表/导出/召回时全量回吐。内部写入（bot:/employee:/origin:
    等系统标签）不走请求模型，不受此限。
    """
    if value is None:
        return value
    cleaned = []
    for tag in value:
        text = str(tag).strip()
        if not text:
            raise ValueError("标签不能为空")
        if len(text) > MAX_MEMORY_TAG_LENGTH:
            raise ValueError(
                f"单个标签最多 {MAX_MEMORY_TAG_LENGTH} 字")
        reject_unsafe_text(text, "标签")
        cleaned.append(text)
    return cleaned


class MemoryWriteRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    source: str = Field("user", max_length=64)
    tags: List[str] = Field(default_factory=list,
                            max_length=MAX_MEMORY_TAGS)
    space_id: str = Field("", max_length=128,
                          description="条目所属 Space；空=账号级(global_legacy)，不进任何 Space")

    @field_validator("text")
    @classmethod
    def _check_text(cls, value: str) -> str:
        return normalize_required_text(value, "记忆内容", max_chars=8000)

    @field_validator("source")
    @classmethod
    def _check_source(cls, value: str) -> str:
        if value:
            reject_unsafe_text(value, "来源")
        return value

    @field_validator("tags")
    @classmethod
    def _check_tags(cls, value):
        return _validate_memory_tags(value)


class MemoryPatchRequest(BaseModel):
    """纠正一条记忆：只允许改正文/来源/标签，身份与归属不可改。"""

    text: Optional[str] = Field(None, min_length=1, max_length=8000)
    source: Optional[str] = Field(None, max_length=64)
    tags: Optional[List[str]] = Field(None, max_length=MAX_MEMORY_TAGS)

    @field_validator("text")
    @classmethod
    def _check_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        return normalize_required_text(value, "记忆内容", max_chars=8000)

    @field_validator("source")
    @classmethod
    def _check_source(cls, value: Optional[str]) -> Optional[str]:
        if value:
            reject_unsafe_text(value, "来源")
        return value

    @field_validator("tags")
    @classmethod
    def _check_tags(cls, value):
        return _validate_memory_tags(value)


class MemoryExportRequest(BaseModel):
    scope: str = Field("self", max_length=32, description="self 或 subtree")
    format: str = Field("json", max_length=16, description="json 或 md")


class CustodyRequest(BaseModel):
    enabled: bool


class MemoryAdoptRequest(BaseModel):
    """根的"取用"：把子树账号的记忆复制到根自己的记忆库。

    ``account_id`` 留空表示整棵子树；无论哪种，都只写入**根自己的 owner**，
    子账号侧数据与可见性完全不变（子账号看不到根的动作）。
    """
    account_id: str = Field("", max_length=128, description="来源账号；空=整棵子树")


class GlobalLegacyClaimRequest(BaseModel):
    """认领一条 global_legacy 到指定 Space（认领后恢复可见）。

    ``kind``: entry（长期记忆）/ decision（决定）/ lt_memory
    （企业长期记忆）/ kernel_entry（运行记忆，仅主账号）。
    """

    kind: str = Field(..., max_length=32)
    id: str = Field(..., min_length=1, max_length=256)
    space_id: str = Field(..., min_length=1, max_length=128)


class UnassignedMemoryEntry(BaseModel):
    """一条归属无法判定的历史记忆（``owner="__unassigned__"``）。"""

    id: str
    account_id: str = Field(description="恒为 __unassigned__：不属于任何账号")
    text: str
    source: str
    tags: List[str] = Field(default_factory=list)
    created_at: str


class QuarantinedMemoryRowResponse(BaseModel):
    """迁移时被跳过、但原文仍保留在隔离区的一条源记录。"""

    id: str
    source: str
    source_ref: str
    reason: str = Field(
        description="non_memory_telemetry / empty_text / missing_entry_id / missing_key"
    )
    owner_hint: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    created_at: str


class UnassignedMemoryResponse(BaseModel):
    """``GET /v1/memory/unassigned``：未归属记忆 + 迁移隔离区（根账号专属）。"""

    entries: List[UnassignedMemoryEntry]
    count: int
    total: int
    limit: int
    offset: int
    has_more: bool
    quarantined: List[QuarantinedMemoryRowResponse]
    quarantined_count: int
    quarantined_total: int
    quarantine_limit: int
    quarantine_offset: int
    note: str


class MemoryDeletionReceipt(BaseModel):
    """根账号处置未归属/隔离记录的删除回执。"""

    id: str
    deleted: bool
    removed: int = Field(description="实际删除行数；0 表示没有可删的行")


class NeutralNotFound(BaseModel):
    """越权与"不存在"同形的 404 实体（不暴露资源是否存在）。"""

    code: str = Field(examples=[_accounts.CODE_MEMORY_FOREIGN_DENIED])
    message: str = Field(examples=[_accounts.NEUTRAL_NOT_FOUND_MESSAGE])
    detail: str = Field(examples=[_accounts.NEUTRAL_NOT_FOUND_MESSAGE])


_NOT_FOUND_RESPONSE: Dict[int, Dict[str, Any]] = {
    404: {
        "model": NeutralNotFound,
        "description": (
            "非根账号一律中性 404：与「这条记录不存在」逐字一致，"
            "不泄露未归属区/隔离区的存在。"
        ),
    }
}


def db_path() -> str:
    """账号记忆库落盘路径：``JARVIS_ACCOUNT_MEMORY_DB`` > ``JARVIS_WORKSPACE_ROOT``
    > ``JARVIS_DATA_DIR`` > ``data/account_memory.sqlite3``。"""
    return data_store_path("account_memory.sqlite3", env_var=_ENV_DB, workspace=True)


_space_backfill_done_paths: set[str] = set()
_space_backfill_lock = threading.Lock()


def _connect() -> sqlite3.Connection:
    """对外连接：首次访问时先做一次 0.1.0 记忆迁移（失败不阻断读写）。"""
    try:
        ensure_legacy_memory_migrated()
    except Exception:  # noqa: BLE001 - 迁移失败要可重试，但不能让记忆页整个 500
        logger.error("legacy memory migration failed; will retry", exc_info=True)
    try:
        _ensure_space_backfill_once()
    except Exception:  # noqa: BLE001 - 回填失败可重试，不阻断读写
        logger.error("memory space backfill failed; will retry", exc_info=True)
    return _raw_connect()


def _ensure_space_backfill_once() -> None:
    """每库每进程跑一次 space_id 回填（幂等；失败不标记、下次重试）。"""
    path = os.path.abspath(db_path())
    with _space_backfill_lock:
        if path in _space_backfill_done_paths:
            return
        backfill_memory_space_ids()
        _space_backfill_done_paths.add(path)


def _raw_connect() -> sqlite3.Connection:
    """不做迁移的连接（迁移自身与后台检查用，避免递归）。"""
    path = db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = connect_sqlite(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.executescript(_SCHEMA)
    _ensure_space_columns(connection)
    connection.commit()
    return connection


def _ensure_space_columns(connection: sqlite3.Connection) -> None:
    """幂等迁移：存量库补 space_id 列 + 索引（新库建表已带列）。

    只加列不改数据：存量行 space_id=''（global_legacy），归属由
    :func:`backfill_memory_space_ids` 按可推导规则回填，推导不了
    的保持 ''，不猜。回滚：整库备份恢复（见回填函数），或旧代码
    直接忽略新列（列有默认值，旧 INSERT 不受影响）。
    """
    for table in ("account_memory_entries", "account_memory_decisions"):
        cols = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        if cols and "space_id" not in cols:
            connection.execute(
                f"ALTER TABLE {table} ADD COLUMN space_id TEXT NOT NULL DEFAULT ''"
            )
        if cols and "legacy_registered_at" not in cols:
            connection.execute(
                f"ALTER TABLE {table} ADD COLUMN legacy_registered_at TEXT"
            )
        if cols:
            # B-11 登记：存量 global_legacy 以本次迁移时刻为清单登记
            # 时刻，30 天认领窗口从登记起算（不按创建时间追溯逾期，
            # 绝不自动删除）。幂等：已登记行不动。
            connection.execute(
                f"UPDATE {table} SET legacy_registered_at = ?"
                " WHERE space_id = ''"
                " AND (legacy_registered_at IS NULL"
                "      OR legacy_registered_at = '')",
                (_now_iso(),),
            )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_memory_owner_space "
        "ON account_memory_entries(owner, space_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_decisions_owner_space "
        "ON account_memory_decisions(owner, space_id)"
    )


def _now_iso() -> str:
    from src._time import utc_now

    return utc_now().isoformat()


def _row_to_entry(row: sqlite3.Row) -> Dict[str, Any]:
    try:
        tags = json.loads(row["tags"] or "[]")
    except Exception:  # noqa: BLE001
        tags = []
    space_id = str(row["space_id"] or "") if "space_id" in row.keys() else ""
    registered = (
        row["legacy_registered_at"]
        if "legacy_registered_at" in row.keys() else None
    )
    deadline = legacy_deadline(registered) if not space_id else None
    return {
        "id": row["id"],
        "account_id": row["owner"],
        "text": row["text"],
        "source": row["source"],
        "tags": tags if isinstance(tags, list) else [],
        "created_at": row["created_at"],
        "space_id": space_id,
        "space_scope": space_scope_of(space_id),
        "legacy_registered_at": registered if not space_id else None,
        "claim_deadline": deadline.isoformat() if deadline else None,
        "overdue": bool(
            not space_id and not legacy_visible("", registered)
        ),
    }


def _visible_owners(context: AccountContext, scope: str) -> Tuple[str, ...]:
    """把 ``scope`` 收敛成 owner 集合；越权/非法一律 404/400，不泄露结构。"""
    wanted = str(scope or "self").strip().lower()
    if wanted == "self":
        return (context.principal,)
    if wanted == "subtree":
        if not context.is_root:
            raise deny(
                404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
            )
        return tuple(context.subtree) or (context.principal,)
    raise deny(400, "ACCOUNT_SCOPE_INVALID", "范围无效")


def _escape_like(value: str) -> str:
    """LIKE 字面量转义唯一权威 src.common.query_text.like_escape。"""
    return like_escape(value)


def _query_entries(
    owners: Iterable[str],
    query: str,
    *,
    limit: Optional[int] = None,
    offset: int = 0,
    space_id: Optional[str] = None,
    include_overdue_legacy: bool = False,
) -> List[Dict[str, Any]]:
    """条目查询。无 Space 上下文的旧口径下，登记满 30 天未认领的
    global_legacy 默认不可见（数据保留，认领清单
    ``include_overdue_legacy=True`` 仍可查、认领后恢复）。"""
    owner_list = [str(item) for item in owners if item]
    if not owner_list:
        return []
    placeholders = ",".join(["?"] * len(owner_list))
    sql = (
        "SELECT id, owner, text, source, tags, created_at, space_id,"
        " legacy_registered_at "
        f"FROM account_memory_entries WHERE owner IN ({placeholders})"
    )
    params: List[Any] = list(owner_list)
    if space_id is not None:
        # 权威列过滤：global_legacy('') 不进任何 Space，跨 Space 不可见。
        sql += " AND space_id = ?"
        params.append(space_id)
    if not str(space_id or "") and not include_overdue_legacy:
        clause, clause_params = legacy_sql_visible_clause(
            "space_id", "legacy_registered_at"
        )
        sql += f" AND {clause}"
        params.extend(clause_params)
    needle = str(query or "").strip()
    if needle:
        sql += (
            " AND (text LIKE ? ESCAPE '\\'"
            " OR source LIKE ? ESCAPE '\\'"
            " OR tags LIKE ? ESCAPE '\\')"
        )
        pattern = f"%{_escape_like(needle)}%"
        params.extend([pattern, pattern, pattern])
    sql += " ORDER BY created_at DESC, id DESC"
    if limit is not None:
        sql += " LIMIT ? OFFSET ?"
        params.extend([max(0, int(limit)), clamp_offset(offset)])
    with _connect() as connection:
        rows = connection.execute(sql, params).fetchall()
    return [_row_to_entry(row) for row in rows]


def _count_entries(owner: str) -> int:
    """某 owner 的条目总数（未归属区只有根账号会查）。"""
    with _connect() as connection:
        row = connection.execute(
            "SELECT COUNT(*) FROM account_memory_entries WHERE owner = ?",
            (str(owner),),
        ).fetchone()
    return int(row[0]) if row else 0


def _query_quarantine(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """迁移隔离区：跳过但**没有丢**的源行原文（只有根账号会读）。"""
    with _connect() as connection:
        rows = connection.execute(
            "SELECT id, source, source_ref, reason, owner_hint, payload, created_at "
            "FROM account_memory_quarantine "
            "ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
            (max(1, int(limit)), clamp_offset(offset)),
        ).fetchall()
    items: List[Dict[str, Any]] = []
    for row in rows:
        try:
            payload = json.loads(row[5] or "{}")
        except Exception:  # noqa: BLE001 - 原文损坏也要能看到这条隔离记录
            payload = {"raw": row[5]}
        items.append(
            {
                "id": row[0],
                "source": row[1],
                "source_ref": row[2],
                "reason": row[3],
                "owner_hint": row[4],
                "payload": payload,
                "created_at": row[6],
            }
        )
    return items


def _count_quarantine() -> int:
    with _connect() as connection:
        row = connection.execute(
            "SELECT COUNT(*) FROM account_memory_quarantine"
        ).fetchone()
    return int(row[0]) if row else 0


# ─── Space 归属解析 / 回填（P0） ────────────────────────────────


def _resolve_agent_space(agent_id: str) -> str:
    """员工 -> space_id：bot_bindings 权威、workbench bots 行兜底。

    解析不到（未绑 Space / 无此员工 / 本体）返回 ''，调用方按
    global_legacy 处理，绝不猜。双边不一致时以 bindings 为准的
    既有口径不在此重复校验（写入校验在 company_space 层）。
    """
    agent_id = str(agent_id or "").strip()
    if not agent_id:
        return ""
    try:
        from ..company_space.store import _workbench_bot_space, resolve_bot_space

        bound = resolve_bot_space(agent_id)
        if bound:
            return str(bound)
        _exists, space_id = _workbench_bot_space(agent_id)
        return str(space_id or "").strip()
    except Exception:  # noqa: BLE001 - 解析失败按未定归属，不阻断写入
        return ""


def _agent_refs_of_tags(tags: Iterable[Any]) -> List[str]:
    refs: List[str] = []
    for tag in tags or []:
        if isinstance(tag, str) and (tag.startswith("bot:") or tag.startswith("employee:")):
            ref = tag.split(":", 1)[1].strip()
            if ref and ref not in refs:
                refs.append(ref)
    return refs


def _derive_space_id(tags: Iterable[Any], bot_id: str = "",
                     space_map: Optional[Dict[str, str]] = None) -> str:
    """由 bot_id / bot: / employee: 标签推导 Space；唯一才填。

    多个引用解析到不同 Space（歧义）或全部解析不到 -> ''（不猜）。
    """
    refs = ([str(bot_id).strip()] if str(bot_id or "").strip() else [])
    refs += [r for r in _agent_refs_of_tags(tags) if r not in refs]
    spaces = set()
    for ref in refs:
        space_id = (space_map or {}).get(ref) if space_map is not None \
            else _resolve_agent_space(ref)
        if space_id:
            spaces.add(str(space_id))
    return spaces.pop() if len(spaces) == 1 else ""


def _default_bot_space_map() -> Dict[str, str]:
    """全量 bot_id -> space_id：bot_bindings + workbench bots 行（只读）。"""
    mapping: Dict[str, str] = {}
    try:
        from ..company_space.store import bot_space_map_if_exists

        mapping.update({str(k): str(v) for k, v in bot_space_map_if_exists().items() if v})
    except Exception:  # noqa: BLE001
        pass
    try:
        from pathlib import Path

        from ..common.data_paths import resolve_store_path

        path = resolve_store_path(
            "workbench.db",
            Path(__file__).resolve().parents[2] / "data" / "workbench.db",
            env_var="JARVIS_WORKBENCH_DB",
        )
        if os.path.isfile(path):
            conn = connect_sqlite_readonly(path, timeout=5.0)
            try:
                cols = {r[1] for r in conn.execute("PRAGMA table_info(bots)")}
                if "space_id" in cols:
                    for bot_id, space_id in conn.execute(
                        "SELECT id, space_id FROM bots WHERE space_id <> ''"
                    ):
                        mapping.setdefault(str(bot_id), str(space_id))
            finally:
                conn.close()
    except Exception:  # noqa: BLE001 - 兜底源不可用只少填，不猜
        pass
    return mapping


def backfill_memory_space_ids(
    *, bot_space_map: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """存量 space_id 回填（幂等）：能推导的填、推导不了的留 ''。

    规则：条目看 bot:/employee: 标签、决定看 bot_id 列，唯一解析
    到 Space 才填；无引用（账号级/global）、引用解析不到、多引用
    跨 Space 歧义一律保持 ''（global_legacy）并计数，不猜。
    有变更才整库备份（SQLite backup API，``.bak-memory-space-<ts>``），
    回滚 :func:`rollback_memory_space_backfill` 整库恢复。
    """
    result: Dict[str, Any] = {
        "backup_path": None,
        "entries_updated": 0,
        "decisions_updated": 0,
        "skipped_unresolved": 0,
        "skipped_ambiguous": 0,
    }
    path = db_path()
    if not os.path.exists(path):
        return result
    space_map = bot_space_map if bot_space_map is not None else _default_bot_space_map()
    connection = _raw_connect()
    try:
        plan: List[Tuple[str, str, str]] = []  # (table, id, space_id)

        def _classify(refs: List[str]) -> Optional[str]:
            spaces = {space_map[r] for r in refs if space_map.get(r)}
            if len(spaces) == 1:
                return spaces.pop()
            if len(spaces) > 1:
                result["skipped_ambiguous"] += 1
            else:
                result["skipped_unresolved"] += 1
            return None

        for row in connection.execute(
            "SELECT id, tags FROM account_memory_entries WHERE space_id = ''"
        ).fetchall():
            try:
                tags = json.loads(row["tags"] or "[]")
            except Exception:  # noqa: BLE001 - 坏标签行不动
                result["skipped_unresolved"] += 1
                continue
            refs = _agent_refs_of_tags(tags if isinstance(tags, list) else [])
            if not refs:
                result["skipped_unresolved"] += 1
                continue
            space_id = _classify(refs)
            if space_id:
                plan.append(("account_memory_entries", str(row["id"]), space_id))
        for row in connection.execute(
            "SELECT id, bot_id FROM account_memory_decisions WHERE space_id = ''"
        ).fetchall():
            bot_id = str(row["bot_id"] or "").strip()
            if not bot_id:
                result["skipped_unresolved"] += 1
                continue
            space_id = _classify([bot_id])
            if space_id:
                plan.append(("account_memory_decisions", str(row["id"]), space_id))
        if not plan:
            return result
        stamp = int(time.time())
        backup_path = f"{path}.bak-memory-space-{stamp}"
        seq = 1
        while os.path.exists(backup_path):
            seq += 1
            backup_path = f"{path}.bak-memory-space-{stamp}-{seq}"
        dest = connect_sqlite_backup_target(backup_path)
        try:
            connection.backup(dest)
        finally:
            dest.close()
        result["backup_path"] = backup_path
        for table, row_id, space_id in plan:
            connection.execute(
                f"UPDATE {table} SET space_id = ? WHERE id = ? AND space_id = ''",
                (space_id, row_id),
            )
            if table == "account_memory_entries":
                result["entries_updated"] += 1
            else:
                result["decisions_updated"] += 1
        connection.commit()
        return result
    finally:
        connection.close()


def rollback_memory_space_backfill(backup_path: str) -> None:
    """回滚 space 回填：整库恢复备份（备份保留不删）。"""
    from src.workbench.agent_identity import rollback_file

    rollback_file(db_path(), backup_path)


# ─── 员工记忆：内部写入 + 按员工读取（归属仍是账号） ──────────────
#
# 员工产生的记忆必须落在**员工所属账号**名下：``owner`` 就是归属账号，
# ``source='employee'`` 表明这条记忆由某个员工执行产生，``tags`` 里带
# ``employee:<stable_id>`` 以便按员工筛选（用稳定 id，改名不断线）。
# 读取时由员工接口先做可见性判断（主账号可见子树，子账号只见自己），
# 因此这里只按 owner + tag 精确取，不再做一次权限判断。

EMPLOYEE_SOURCE = "employee"


def employee_tag(employee_stable_id: str) -> str:
    return f"employee:{employee_stable_id}"


def record_entry_for_owner(
    owner: str,
    text: str,
    *,
    source: str = "user",
    tags: Optional[List[str]] = None,
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """把一条记忆写入指定账号（内部调用：归属由调用方从可信路径解析）。

    ``space_id`` 显式给定时以它为准（调用方已校验 Space 归属）；
    省略时由 bot:/employee: 标签推导，推导不了落 ''（global_legacy，
    不进任何 Space）。显式传 '' 即账号级条目，不再推导。
    """
    entry_id = str(uuid.uuid4())
    created_at = _now_iso()
    tag_list = [str(tag) for tag in (tags or [])]
    resolved_space = (
        str(space_id).strip() if space_id is not None
        else _derive_space_id(tag_list)
    )
    registered_at = created_at if not resolved_space else None
    with _connect() as connection:
        connection.execute(
            "INSERT INTO account_memory_entries "
            "(id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                entry_id,
                str(owner),
                str(text),
                str(source),
                json.dumps(tag_list, ensure_ascii=False),
                created_at,
                resolved_space,
                registered_at,
            ),
        )
        connection.commit()
    deadline = legacy_deadline(registered_at)
    return {
        "id": entry_id,
        "account_id": str(owner),
        "text": str(text),
        "source": str(source),
        "tags": tag_list,
        "created_at": created_at,
        "space_id": resolved_space,
        "space_scope": space_scope_of(resolved_space),
        "legacy_registered_at": registered_at,
        "claim_deadline": deadline.isoformat() if deadline else None,
        "overdue": False,
    }


def list_employee_entries(
    owner: str, stable_id: str, legacy_name: str = ""
) -> List[Dict[str, Any]]:
    """某位员工产生的记忆（owner + 不可变 id 精确取）。

    ``legacy_name`` 是旧标签兼容：employee_id 补发前写入的记忆
    标签是 ``employee:<名字>``，回填追加 id 标签前靠旧名双认；
    stable_id 本身就是名字（旧记录无 id）时行为不变。
    """
    wanted = {employee_tag(stable_id)}
    if legacy_name and str(legacy_name) != str(stable_id):
        wanted.add(employee_tag(str(legacy_name)))
    rows = _query_entries((str(owner),), "")
    return [
        entry
        for entry in rows
        if entry.get("source") == EMPLOYEE_SOURCE
        and wanted.intersection(entry.get("tags") or [])
    ]


def backfill_employee_tags(*, employees=(), bots=()) -> Dict[str, Any]:
    """存量记忆旧名标签回填：追加 ``employee:<不可变 id>`` 标签。

    只追加、不删旧标签（旧读者仍可按名认）；唯一名解析才补，
    重名/无此人跳过计数。有变更才整库备份（SQLite backup API），
    回滚用 :func:`rollback_employee_tag_backfill`。幂等。
    """
    from src.workbench.agent_identity import canonical_agent_id

    result: Dict[str, Any] = {
        "backup_path": None,
        "updated": 0,
        "skipped_ambiguous": 0,
        "skipped_unknown": 0,
    }
    path = db_path()
    if not os.path.exists(path):
        return result
    bots = list(bots or ())
    employees = list(employees or ())
    known_ids = {
        str(item.get("employee_id") or item.get("agent_id") or item.get("id") or "")
        for item in list(employees) + list(bots)
        if isinstance(item, dict)
    }
    connection = _raw_connect()
    try:
        rows = connection.execute(
            "SELECT id, tags FROM account_memory_entries WHERE source = ?",
            (EMPLOYEE_SOURCE,),
        ).fetchall()
        plan = []
        for row in rows:
            try:
                tags = json.loads(row["tags"] or "[]")
            except Exception:  # noqa: BLE001 - 坏标签行不动
                continue
            if not isinstance(tags, list):
                continue
            tag_set = {str(tag) for tag in tags}
            new_tags = list(tags)
            changed = False
            for tag in list(tag_set):
                if not tag.startswith("employee:"):
                    continue
                ref = tag[len("employee:"):]
                if ref in known_ids:
                    continue
                resolution = canonical_agent_id(
                    ref, bots=bots, employees=employees
                )
                if resolution.ambiguous:
                    result["skipped_ambiguous"] += 1
                    continue
                if not resolution.agent_id:
                    result["skipped_unknown"] += 1
                    continue
                wanted = employee_tag(resolution.agent_id)
                if wanted not in tag_set:
                    new_tags.append(wanted)
                    tag_set.add(wanted)
                    changed = True
            if changed:
                plan.append((row["id"], json.dumps(new_tags, ensure_ascii=False)))
        if not plan:
            return result
        stamp = int(time.time())
        backup_path = f"{path}.bak-identity-backfill-{stamp}"
        seq = 1
        while os.path.exists(backup_path):
            seq += 1
            backup_path = f"{path}.bak-identity-backfill-{stamp}-{seq}"
        dest = connect_sqlite_backup_target(backup_path)
        try:
            connection.backup(dest)
        finally:
            dest.close()
        result["backup_path"] = backup_path
        for entry_id, tags_json in plan:
            connection.execute(
                "UPDATE account_memory_entries SET tags = ? WHERE id = ?",
                (tags_json, entry_id),
            )
            result["updated"] += 1
        connection.commit()
        return result
    finally:
        connection.close()


def rollback_employee_tag_backfill(backup_path: str) -> None:
    """回滚记忆标签回填：整库恢复备份（备份保留不删）。"""
    from src.workbench.agent_identity import rollback_file

    rollback_file(db_path(), backup_path)


# ─── Bot 记忆：内部写入 + 按 Bot 读取（归属仍是账号） ──────────────
#
# 操作台阶段（缺口 6 的最小落点）：Bot 没有独立记忆分区，复用账号记忆表。
# 归属仍是 Bot 所属账号（owner 就是 Bot 行的 owner）；``source='bot'`` 表明
# 这条记忆属于某个 Bot，``tags`` 里带 ``bot:<bot_id>`` 以便按 Bot 筛选
# （用 Bot id，改名不断线）。读取时由 workbench 接口先做 Bot 可见性判断
# （看不见的 Bot 当不存在），因此这里只按 owner + tag 精确取，不再做一次
# 权限判断。运行时把 Bot 记忆注入对话上下文是下一步（chat.py 的
# workbench 钩子），不在本批。

BOT_SOURCE = "bot"


def bot_tag(bot_id: str) -> str:
    return f"bot:{bot_id}"


def list_bot_entries(owner: str, bot_id: str,
                     space_id: Optional[str] = None) -> list[dict[str, Any]]:
    """某个 Bot 的记忆（只按 owner + Bot id 精确取）。

    带 ``space_id`` 时再按权威列过滤：员工迁 Space 后旧 Space 的
    条目不进新 Space 视图。省略保持账号级口径（本人/Bot 私有读）。
    """
    wanted = bot_tag(bot_id)
    rows = _query_entries((str(owner),), "", space_id=space_id)
    return [
        entry
        for entry in rows
        if entry.get("source") == BOT_SOURCE and wanted in (entry.get("tags") or [])
    ]


def delete_bot_entry(owner: str, bot_id: str, entry_id: str) -> bool:
    """删某个 Bot 的一条记忆：只删 owner + source='bot' + 带该 Bot 标签的行。

    不是该 Bot 的条目（或不存在）返回 False，不动任何行——调用方按 404
    处理，不区分"没有"和"无权"。
    """
    wanted = bot_tag(bot_id)
    with _connect() as connection:
        row = connection.execute(
            "SELECT tags FROM account_memory_entries WHERE id = ? AND owner = ?"
            " AND source = ?",
            (str(entry_id), str(owner), BOT_SOURCE),
        ).fetchone()
        if row is None:
            return False
        try:
            tags = json.loads(row["tags"] or "[]")
        except Exception:  # noqa: BLE001 - 标签损坏按不属于该 Bot 处理
            return False
        if not isinstance(tags, list) or wanted not in [str(tag) for tag in tags]:
            return False
        cursor = connection.execute(
            "DELETE FROM account_memory_entries WHERE id = ? AND owner = ?",
            (str(entry_id), str(owner)),
        )
        connection.commit()
    return int(cursor.rowcount or 0) > 0


def delete_all_bot_entries(owner: str, bot_id: str) -> int:
    """删某个 Bot 的全部记忆条目（P0-7 删 Bot 级联用）。

    只删 owner + source='bot' + 带该 Bot 标签的行；别的 Bot / 别的
    账号 / 非 bot 来源的行一律不动。返回删除的行数。
    """
    wanted = bot_tag(bot_id)
    with _connect() as connection:
        rows = connection.execute(
            "SELECT id, tags FROM account_memory_entries"
            " WHERE owner = ? AND source = ?",
            (str(owner), BOT_SOURCE),
        ).fetchall()
        doomed = []
        for row in rows:
            try:
                tags = json.loads(row["tags"] or "[]")
            except Exception:  # noqa: BLE001 - 标签损坏按不属于该 Bot 处理
                continue
            if isinstance(tags, list) and wanted in [str(tag) for tag in tags]:
                doomed.append(str(row["id"]))
        removed = 0
        for entry_id in doomed:
            cursor = connection.execute(
                "DELETE FROM account_memory_entries WHERE id = ? AND owner = ?",
                (entry_id, str(owner)),
            )
            removed += int(cursor.rowcount or 0)
        connection.commit()
    return removed


def _space_bot_ids_or_404(space_id: str, context: AccountContext):
    """realfix2-B：校验 Space 归属并返回其员工 bot id 集合。
    不存在/不属于调用者子树 -> 中性 404（与 memory 既有口径一致）。
    get_space 已 membership-aware：Space 成员可进、非成员拒绝。
    Memory global 口径：账号级 global（无 bot tag）不属于任何
    Space，不因 membership 进 Space；Space 内只认该 Space 员工
    bot tag，防 global 条目跨 Space 泄漏。"""
    from ..company_space import get_company_space_store
    from .space_guard import space_principals
    owners = space_principals(context)
    store = get_company_space_store()
    if not store.get_space(space_id, owners):
        raise deny(404, _accounts.CODE_MEMORY_FOREIGN_DENIED,
                   _accounts.NEUTRAL_NOT_FOUND_MESSAGE)
    return {b["bot_id"] for b in store.bots_in_space(space_id)}


def _assert_space_visible(space_id, context) -> None:
    """Space 存在且调用者可见（membership-aware），否则中性 404。"""
    _space_bot_ids_or_404(space_id, context)


def _assert_entry_in_space(entry_space_id, space_id, context) -> None:
    """实体成员门先行（省略 space_id 也不绕门）；带 Space 上下文
    时条目权威 space_id 再须等于该 Space，否则中性 404。
    global_legacy('') 与跨 Space 条目一律不进 Space 视图。"""
    _assert_space_entity(context, entry_space_id)
    if not space_id:
        return
    _assert_space_visible(space_id, context)
    if str(entry_space_id or "") != str(space_id):
        raise deny(404, _accounts.CODE_MEMORY_FOREIGN_DENIED,
                   _accounts.NEUTRAL_NOT_FOUND_MESSAGE)


def _assert_decision_in_space(decision_id, space_id, context) -> None:
    if not space_id:
        return
    _assert_space_visible(space_id, context)
    with _connect() as connection:
        row = connection.execute(
            "SELECT bot_id, space_id FROM account_memory_decisions "
            "WHERE id = ? AND owner = ?",
            (str(decision_id), context.principal)).fetchone()
    if row is None or str(row["space_id"] or "") != str(space_id):
        raise deny(404, _accounts.CODE_MEMORY_FOREIGN_DENIED,
                   _accounts.NEUTRAL_NOT_FOUND_MESSAGE)


def _space_entity_ok(context, space_id) -> bool:
    """实体 Space 成员门（space_guard 单权威）：space-bound 条目/
    决定非 root 调用者须本人是该 Space 成员——owner 命中、子树
    命中、省略 space_id 都不绕门；root 不限域；legacy 不收窄。"""
    from .space_guard import entity_space_member_ok

    return entity_space_member_ok(
        context.principal, space_id, is_root=bool(context.is_root))


def _filter_space_entities(context, items):
    """按实体成员门过滤（同 Space 判定缓存，避免逐行查库）。"""
    cache: dict = {}
    kept = []
    for item in items:
        sid = str(item.get("space_id") or "")
        if sid not in cache:
            cache[sid] = _space_entity_ok(context, sid)
        if cache[sid]:
            kept.append(item)
    return kept


def _assert_space_entity(context, space_id) -> None:
    if not _space_entity_ok(context, space_id):
        raise deny(404, _accounts.CODE_MEMORY_FOREIGN_DENIED,
                   _accounts.NEUTRAL_NOT_FOUND_MESSAGE)


def _assert_decision_entity(decision_id, context) -> None:
    """决定实体门：space-bound 决定 owner 非成员中性 404 零副作用。"""
    with _connect() as connection:
        row = connection.execute(
            "SELECT space_id FROM account_memory_decisions "
            "WHERE id = ? AND owner = ?",
            (str(decision_id), context.principal)).fetchone()
    if row is not None:
        _assert_space_entity(context, row["space_id"])


@router.get("/entries")
def list_entries(
    scope: str = Query("self", max_length=32, description="self 或 subtree"),
    q: str = Query("", max_length=2000, description="关键词；匹配正文/来源/标签（按字面量，不解释通配符）"),
    limit: int = Query(100, ge=1, le=500, description="单页条数上限"),
    offset: int = Query(0, ge=0, le=1000000, description="分页偏移"),
    space_id: Optional[str] = Query(None, max_length=128, description="realfix2-B：只看该 Space 员工(bot:<id> tag)产生的记忆"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """列表与检索共用同一过滤：先按 owner 收敛，再做关键词匹配。

    ``q`` 里的 ``%`` / ``_`` 按字面量匹配（显式 ``ESCAPE '\\'``）；分页保证
    一次请求不可能吐出本人（或子树）的全部记忆。

    ``space_id``：按权威 space_id 列过滤（P0）；global_legacy 与
    跨 Space 条目不进。存量条目由回填按 bot 标签推导填列。
    """
    owners = _visible_owners(context, scope)
    if space_id:
        _assert_space_visible(space_id, context)
        page = _query_entries(owners, q, limit=limit + 1, offset=offset,
                              space_id=space_id)
        has_more = len(page) > limit
        entries = page[:limit]
    elif context.is_root:
        # 多取一条判断是否还有下一页，但绝不把它返回给调用方。
        page = _query_entries(owners, q, limit=limit + 1, offset=offset)
        has_more = len(page) > limit
        entries = page[:limit]
    else:
        # 省略 space_id 实体成员门过滤后再分页/计数（owner 命中
        # 不绕门，被移出成员的 space-bound 条目不进列表与计数）。
        visible = _filter_space_entities(
            context, _query_entries(owners, q))
        entries = visible[offset:offset + limit]
        has_more = len(visible) > offset + limit
    return {
        "entries": entries,
        "space_id": space_id,
        "scope": "subtree" if len(owners) > 1 else "self",
        "count": len(entries),
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
    }


@router.get(
    "/unassigned",
    response_model=UnassignedMemoryResponse,
    responses=_NOT_FOUND_RESPONSE,
    summary="无归属历史记忆与迁移隔离区（仅主账号）",
)
def list_unassigned_entries(
    limit: int = Query(50, ge=1, le=500, description="单页条数上限"),
    offset: int = Query(0, ge=0, le=1000000, description="分页偏移"),
    quarantine_limit: int = Query(50, ge=1, le=500, description="隔离区单页条数上限"),
    quarantine_offset: int = Query(0, ge=0, le=1000000, description="隔离区分页偏移"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """迁移时无法判定归属的历史记忆 + 隔离区（MEM-016：仅根账号可查）。

    ``entries`` 是归属无法判定、但仍以 ``__unassigned__`` 存进新库的记录；
    ``quarantined`` 是迁移时**跳过**的源行原文（运行时遥测、空正文/空 id）。
    两者都不属于任何账号，普通 ``/entries`` 的 self/subtree 都不会返回；
    根账号在这里能看到条数与原文，据此人工确认归属后再决定补录或删除。
    非根账号与"不存在"同形（404），不泄露未归属区与隔离区的存在。
    """
    if not context.is_root:
        raise deny(
            404, _accounts.CODE_MEMORY_FOREIGN_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    page = _query_entries(
        (_UNASSIGNED_OWNER,), "", limit=limit + 1, offset=offset,
        include_overdue_legacy=True,
    )
    has_more = len(page) > limit
    entries = page[:limit]
    quarantined = _query_quarantine(quarantine_limit, quarantine_offset)
    return {
        "entries": entries,
        "count": len(entries),
        "total": _count_entries(_UNASSIGNED_OWNER),
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
        "quarantined": quarantined,
        "quarantined_count": len(quarantined),
        "quarantined_total": _count_quarantine(),
        "quarantine_limit": quarantine_limit,
        "quarantine_offset": quarantine_offset,
        "note": (
            "entries 是迁移时无法从 key/tags 识别归属、但已存进新库的记录；"
            "quarantined 是迁移时跳过、但原始行已落到隔离区的记录"
            "（reason=non_memory_telemetry / empty_text / missing_entry_id / "
            "missing_key）。两者都不会出现在任何账号的记忆列表里，"
            "只有根账号能在这里查看。"
        ),
    }


@router.delete(
    "/unassigned/{entry_id}",
    response_model=MemoryDeletionReceipt,
    responses=_NOT_FOUND_RESPONSE,
    summary="删除一条无归属历史记忆（仅主账号）",
)
def delete_unassigned_entry(
    entry_id: str, context: AccountContext = Depends(require_account_principal)
) -> Dict[str, Any]:
    """删除一条无归属历史记忆（仅根账号；成员与"不存在"同为中性 404）。

    未归属区不属于任何账号，普通 ``DELETE /entries/{id}`` 对它一律 404；
    这个根账号专用入口让"看得见"能真的落到"处置得掉"。
    """
    if not context.is_root:
        raise deny(
            404, _accounts.CODE_MEMORY_FOREIGN_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, owner FROM account_memory_entries WHERE id = ?",
            (str(entry_id),),
        ).fetchone()
        if row is None or str(row["owner"]) != _UNASSIGNED_OWNER:
            raise deny(
                404, _accounts.CODE_MEMORY_FOREIGN_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
            )
        cursor = connection.execute(
            "DELETE FROM account_memory_entries WHERE id = ? AND owner = ?",
            (str(entry_id), _UNASSIGNED_OWNER),
        )
        connection.commit()
    removed = int(cursor.rowcount or 0)
    get_identity_manager().record_event(
        action="memory.unassigned.delete",
        actor=context.principal,
        target=_UNASSIGNED_OWNER,
        outcome="allowed",
        details={"entry_id": str(entry_id), "deleted": removed},
    )
    return {"id": str(entry_id), "deleted": True, "removed": removed}


@router.delete(
    "/quarantine/{quarantine_id}",
    response_model=MemoryDeletionReceipt,
    responses=_NOT_FOUND_RESPONSE,
    summary="删除一条迁移隔离记录（仅主账号）",
)
def delete_quarantined_row(
    quarantine_id: str, context: AccountContext = Depends(require_account_principal)
) -> Dict[str, Any]:
    """删除一条迁移隔离记录（仅根账号；成员与"不存在"同为中性 404）。

    隔离区保留的是迁移时跳过的源行原文；确认不 (再) 需要时由根账号删除。
    删除只影响隔离区本身，不会触碰已导入的记忆条目。
    """
    if not context.is_root:
        raise deny(
            404, _accounts.CODE_MEMORY_FOREIGN_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM account_memory_quarantine WHERE id = ?", (str(quarantine_id),)
        )
        connection.commit()
    removed = int(cursor.rowcount or 0)
    if removed == 0:
        raise deny(
            404, _accounts.CODE_MEMORY_FOREIGN_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    get_identity_manager().record_event(
        action="memory.quarantine.delete",
        actor=context.principal,
        target=str(quarantine_id),
        outcome="allowed",
        details={"quarantine_id": str(quarantine_id), "deleted": removed},
    )
    return {"id": str(quarantine_id), "deleted": True, "removed": removed}


@router.get("/entries/{entry_id}")
def get_entry(
    entry_id: str,
    space_id: Optional[str] = Query(None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """单条读取：不是自己的条目与"不存在"完全相同（404）。"""
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at "
            "FROM account_memory_entries WHERE id = ?",
            (str(entry_id),),
        ).fetchone()
    if row is None or not context.can_read(str(row["owner"])):
        raise deny(
            404, _accounts.CODE_MEMORY_FOREIGN_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    if not space_id and not legacy_visible(
        row["space_id"], row["legacy_registered_at"]
    ):
        # 逾期未认领默认不可见（旧口径同）；认领清单仍可查可认。
        raise deny(
            404, _accounts.CODE_MEMORY_FOREIGN_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    _assert_entry_in_space(row["space_id"], space_id, context)
    return {"entry": _row_to_entry(row)}


def _hermes_memory_advisory(text: str) -> dict[str, Any]:
    """Hermes bounded_memory scan (flag JARVIS_HERMES_MEMORY_ENABLED,
    default ON since core fusion 2026-12-19): by default,
    a memory write/patch response also carries the Hermes
    injection/exfiltration scan of the entry text as
    ``hermes_memory_finding`` (reason string, or None when clean), so
    the writer sees injection-shaped content at write time -- memory
    entries are later injected into model context. Advisory only: the
    finding never blocks, edits, or quarantines the write (existing
    gates decide); rollback = explicit 0/false/no/off (field absent).
    The curated layer itself persists only in the memory kernel
    (B-11 unique authority); this account boundary is never double-
    written. Fail open (field absent) on any port error.
    """
    try:
        from src.integrations.hermes.bounded_memory import (
            memory_enabled,
            scan_memory_content,
        )

        if memory_enabled():
            return {"hermes_memory_finding": scan_memory_content(text)}
    except Exception:  # noqa: BLE001 - advisory port; write stands
        pass
    return {}


@router.post("/entries", status_code=201)
def write_entry(
    payload: MemoryWriteRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """只写**自己**的记忆；主账号也不能借这个端点改写子账号记忆。

    幂等窗口：同一账号在 ``MEMORY_IDEMPOTENCY_WINDOW_SECONDS`` 内重复提交
    完全相同的内容（正文 / 来源 / 标签）时，返回已存在的那条并标记
    ``deduplicated: true`` —— 重试不会凭空多出一条记忆。
    """
    from src._time import utc_now

    entry_space = str(payload.space_id or "").strip()
    if entry_space:
        _assert_space_visible(entry_space, context)
    cutoff = (
        utc_now() - timedelta(seconds=MEMORY_IDEMPOTENCY_WINDOW_SECONDS)
    ).isoformat()
    tags_json = json.dumps(payload.tags, ensure_ascii=False)
    with _connect() as connection:
        existing = connection.execute(
            "SELECT id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at "
            "FROM account_memory_entries "
            "WHERE owner = ? AND text = ? AND source = ? AND tags = ? "
            "AND space_id = ? "
            "AND created_at >= ? ORDER BY created_at DESC LIMIT 1",
            (
                context.principal,
                payload.text,
                payload.source,
                tags_json,
                entry_space,
                cutoff,
            ),
        ).fetchone()
        if existing is not None:
            return {
                "entry": _row_to_entry(existing),
                "deduplicated": True,
                **_hermes_memory_advisory(payload.text),
            }
        entry_id = str(uuid.uuid4())
        created_at = _now_iso()
        connection.execute(
            "INSERT INTO account_memory_entries "
            "(id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                entry_id,
                context.principal,
                payload.text,
                payload.source,
                tags_json,
                created_at,
                entry_space,
                created_at if not entry_space else None,
            ),
        )
        connection.commit()
    return {
        "entry": {
            "id": entry_id,
            "account_id": context.principal,
            "text": payload.text,
            "source": payload.source,
            "tags": payload.tags,
            "created_at": created_at,
            "space_id": entry_space,
            "space_scope": space_scope_of(entry_space),
        },
        **_hermes_memory_advisory(payload.text),
    }


@router.patch("/entries/{entry_id}")
def patch_entry(
    entry_id: str,
    payload: MemoryPatchRequest,
    space_id: Optional[str] = Query(None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """纠正**自己**的一条记忆（改正文/来源/标签），并写审计。

    归属不可改：主账号也不能借 PATCH 把条目改到子账号名下。不是本人一律
    404（与"不存在"不可区分）。
    """
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at "
            "FROM account_memory_entries WHERE id = ?",
            (str(entry_id),),
        ).fetchone()
        if row is None or str(row["owner"]) != str(context.principal):
            raise deny(
                404,
                _accounts.CODE_MEMORY_FOREIGN_DENIED,
                _accounts.NEUTRAL_NOT_FOUND_MESSAGE,
            )
        _assert_entry_in_space(row["space_id"], space_id, context)
        new_text = payload.text if payload.text is not None else row["text"]
        new_source = payload.source if payload.source is not None else row["source"]
        new_tags = (
            json.dumps(payload.tags, ensure_ascii=False)
            if payload.tags is not None
            else row["tags"]
        )
        if (
            payload.text is None
            and payload.source is None
            and payload.tags is None
        ):
            raise deny(400, "MEMORY_PATCH_EMPTY", "没有要修改的字段")
        connection.execute(
            "UPDATE account_memory_entries SET text = ?, source = ?, tags = ? "
            "WHERE id = ? AND owner = ?",
            (new_text, new_source, new_tags, str(entry_id), context.principal),
        )
        connection.commit()
    get_identity_manager().record_event(
        action="memory.update",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"entry_id": str(entry_id), "fields": sorted(payload.model_dump(exclude_none=True))},
    )
    with _connect() as connection:
        updated = connection.execute(
            "SELECT id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at "
            "FROM account_memory_entries WHERE id = ?",
            (str(entry_id),),
        ).fetchone()
    return {
        "entry": _row_to_entry(updated),
        **_hermes_memory_advisory(new_text),
    }


@router.delete("/entries/{entry_id}")
def delete_entry(
    entry_id: str,
    space_id: Optional[str] = Query(None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """删除**自己**的一条记忆，并清理同 owner 的 ``origin:<id>`` 派生副本。

    不是本人 404；删除后列表/检索/单条读取都不可见。删除动作写审计。
    """
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, owner, tags, space_id FROM account_memory_entries WHERE id = ?",
            (str(entry_id),),
        ).fetchone()
        if row is None or str(row["owner"]) != str(context.principal):
            raise deny(
                404,
                _accounts.CODE_MEMORY_FOREIGN_DENIED,
                _accounts.NEUTRAL_NOT_FOUND_MESSAGE,
            )
        _assert_entry_in_space(row["space_id"], space_id, context)
        cursor = connection.execute(
            "DELETE FROM account_memory_entries WHERE id = ? AND owner = ?",
            (str(entry_id), context.principal),
        )
        marker = exact_tag_like_pattern(f"origin:{entry_id}")
        derived = connection.execute(
            "DELETE FROM account_memory_entries WHERE owner = ? "
            "AND tags LIKE ? ESCAPE '\\'",
            (context.principal, marker),
        )
        connection.commit()
    deleted = int(cursor.rowcount or 0) + int(derived.rowcount or 0)
    get_identity_manager().record_event(
        action="memory.delete",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"entry_id": str(entry_id), "deleted": deleted},
    )
    return {"id": str(entry_id), "deleted": True, "removed": deleted}


@router.post("/export")
def export_entries(
    payload: MemoryExportRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """导出可见记忆（成员仅自己，主账号可整棵子树），带来源标注。
    space-bound 条目过实体成员门（被移出成员不导出）。"""
    owners = _visible_owners(context, payload.scope)
    entries = _filter_space_entities(context, _query_entries(owners, ""))
    fmt = str(payload.format or "json").strip().lower()
    if fmt not in ("json", "md"):
        raise deny(400, "ACCOUNT_FORMAT_INVALID", "导出格式无效")
    scope_name = "subtree" if len(owners) > 1 else "self"
    if fmt == "md":
        lines = [
            f"- **{entry['account_id']}** · {entry['created_at']} · "
            f"{entry['text'].replace(chr(10), ' ')}"
            for entry in entries
        ]
        content = "# 记忆导出（%s）\n\n%s\n" % (scope_name, "\n".join(lines))
        filename = f"memory-{scope_name}.md"
    else:
        content = json.dumps(
            {"scope": scope_name, "entries": entries}, ensure_ascii=False, indent=2
        )
        filename = f"memory-{scope_name}.json"
    get_identity_manager().record_event(
        action="memory.export",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"scope": scope_name, "entries": len(entries), "format": fmt},
    )
    return {"content": content, "filename": filename, "entries": len(entries)}


@router.post("/adopt")
def adopt_entries(
    payload: MemoryAdoptRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """主账号把子树记忆**复制**进自己的记忆库（可搜索、可引用）。

    只新增 ``owner = 主账号`` 的条目，并给每条打上来源标签
    （``from:<来源账号>`` / ``origin:<原条目 id>``），返回与审计都能追溯；
    子账号的记忆行本身不会被改写，也不会收到任何通知 —— 子账号侧不可见。
    重复取用同一条目按 ``origin:<id>`` 去重，不产生副本。
    """
    if not context.is_root:
        raise deny(
            404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    wanted = str(payload.account_id or "").strip()
    if wanted:
        if wanted == context.principal or wanted not in context.subtree:
            raise deny(
                404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
            )
        owners = (wanted,)
    else:
        owners = tuple(item for item in context.subtree if item != context.principal)
    entries = _query_entries(owners, "")
    imported = 0
    skipped = 0
    adopted_at = _now_iso()
    with _connect() as connection:
        for entry in entries:
            marker = exact_tag_like_pattern(f"origin:{entry['id']}")
            existing = connection.execute(
                "SELECT 1 FROM account_memory_entries WHERE owner = ? "
                "AND tags LIKE ? ESCAPE '\\' LIMIT 1",
                (context.principal, marker),
            ).fetchone()
            if existing is not None:
                skipped += 1
                continue
            tags = list(entry["tags"]) + [
                f"from:{entry['account_id']}",
                f"origin:{entry['id']}",
            ]
            connection.execute(
                "INSERT INTO account_memory_entries "
                "(id, owner, text, source, tags, created_at, space_id,"
                " legacy_registered_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()),
                    context.principal,
                    entry["text"],
                    f"adopt:{entry['account_id']}",
                    json.dumps(tags, ensure_ascii=False),
                    adopted_at,
                    str(entry.get("space_id") or ""),
                    entry.get("legacy_registered_at")
                    if not str(entry.get("space_id") or "") else None,
                ),
            )
            imported += 1
        connection.commit()
    get_identity_manager().record_event(
        action="memory.adopt",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={
            "accounts": list(owners),
            "imported": imported,
            "skipped": skipped,
        },
    )
    return {
        "imported": imported,
        "skipped": skipped,
        "accounts": list(owners),
    }


@router.get("/custody")
def read_custody(
    context: AccountContext = Depends(require_account_principal)
) -> Dict[str, Any]:
    with _connect() as connection:
        row = connection.execute(
            "SELECT enabled, updated_at FROM account_memory_custody WHERE owner = ?",
            (context.principal,),
        ).fetchone()
    return {
        "enabled": bool(row["enabled"]) if row else False,
        "updated_at": row["updated_at"] if row else "",
    }


@router.post("/custody")
def set_custody(
    payload: CustodyRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """本人显式开启/关闭"由上级代管记忆"；开关写审计，绝不静默变更。"""
    updated_at = _now_iso()
    with _connect() as connection:
        connection.execute(
            "INSERT INTO account_memory_custody (owner, enabled, updated_at, updated_by) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(owner) DO UPDATE SET enabled = excluded.enabled, "
            " updated_at = excluded.updated_at, updated_by = excluded.updated_by",
            (context.principal, 1 if payload.enabled else 0, updated_at, context.principal),
        )
        connection.commit()
    get_identity_manager().record_event(
        action="memory.custody",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"enabled": bool(payload.enabled)},
    )
    return {"enabled": bool(payload.enabled), "updated_at": updated_at}


# --------------------------------------------------------------------------- #
# E14 记忆分层：决定规则（606：教一次，第二次自动执行）+ 跨 Bot 检索（615）
# --------------------------------------------------------------------------- #
#
# 分层（落盘格式见 docs/memory/MEMORY-LAYERS.md）：
# * 会话记忆 —— conversation_store 的轮次（按会话键归属账号）；
# * 长期记忆 —— 本模块 account_memory_entries（按 owner 隔离，Bot 记忆
#   以 source="bot" + tags ["bot:<id>"] 标注）；
# * playbook —— 教出来的例行程序（TeachStore 确认后的 routine，全 Bot
#   可用）与蒸馏示例（distill）；
# * 决定规则 —— 本节 account_memory_decisions：用户教的一条“以后都这样办”，
#   下次同类消息到达时由 chat._bot_prompt 自动注入 system prompt，模型按
#   规则执行；命中即计 hits，可度量“第二次自动执行”。
#
# 匹配不走 embedding（OpenAI embedding 不做，等 Hughes 提供 Key）：确定性
# 词项打分 —— 整句包含 trigger 得高分；共享词项按个数计分；低于阈值不命中。
# 中文按单字 + 词组、英文按单词切分；单字虚词不单独成项（见 _MEMORY_STOP_CHARS）。

_TERM_RE = re.compile(r"[\u4e00-\u9fff]|[A-Za-z0-9_]+")
#: 单字虚词：单独出现不算“命中证据”，避免“的/了/在”把毫不相关的决定也捞进来。
_MEMORY_STOP_CHARS = frozenset("的了在是我你他她它和与或但就都也还把被给对向从由及呢吗吧啊嗯哦")
_DECISION_MATCH_MIN_SCORE = 2
_SEARCH_MATCH_MIN_SCORE = 2


def _memory_terms(text: Any) -> set:
    """切词：中文单字（去虚词）+ 英文单词（小写）。"""
    terms = set()
    for token in _TERM_RE.findall(str(text or "")):
        if len(token) == 1 and token in _MEMORY_STOP_CHARS:
            continue
        terms.add(token.lower() if token.isascii() else token)
    return terms


def _match_score(query: str, candidate: str) -> int:
    """确定性打分：整句包含 +10；共享词项每项 +1。"""
    query_text = str(query or "").strip()
    candidate_text = str(candidate or "").strip()
    if not query_text or not candidate_text:
        return 0
    score = 0
    if query_text in candidate_text or candidate_text in query_text:
        score += 10
    shared = _memory_terms(query_text) & _memory_terms(candidate_text)
    return score + len(shared)


def _decision_row(row: sqlite3.Row) -> Dict[str, Any]:
    space_id = str(row["space_id"] or "") if "space_id" in row.keys() else ""
    registered = (
        row["legacy_registered_at"]
        if "legacy_registered_at" in row.keys() else None
    )
    deadline = legacy_deadline(registered) if not space_id else None
    return {
        "id": row["id"],
        "owner": row["owner"],
        "bot_id": row["bot_id"] or "",
        # scope 兼容旧值：global 带 space_id = 只在该 Space 共享；
        # global 且 space_id='' = global_legacy，不跨 Space 生效。
        "scope": "global" if not (row["bot_id"] or "") else "bot",
        "space_id": space_id,
        "space_scope": space_scope_of(space_id),
        "trigger": row["trigger"],
        "action": row["action"],
        "hits": int(row["hits"] or 0),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "legacy_registered_at": registered if not space_id else None,
        "claim_deadline": deadline.isoformat() if deadline else None,
        "overdue": bool(
            not space_id and not legacy_visible("", registered)
        ),
    }


def record_decision(
    owner: str, trigger: str, action: str, *, bot_id: str = "",
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """教一条决定：以后同类请求按 ``action`` 办。全局（bot_id 为空）或某 Bot 专用。

    ``space_id`` 显式给定时以它为准（全局决定由此只在该 Space
    共享）；省略时由 bot_id 推导；两者皆无落 ''（global_legacy，
    只对无 Space 上下文的账号级会话生效，不跨 Space）。
    """
    trigger = normalize_required_text(trigger, "决定触发条件", max_chars=2000)
    action = normalize_required_text(action, "决定内容", max_chars=8000)
    now = _now_iso()
    decision_id = str(uuid.uuid4())
    resolved_space = (
        str(space_id).strip() if space_id is not None
        else _derive_space_id([], bot_id=str(bot_id or ""))
    )
    with _connect() as connection:
        connection.execute(
            "INSERT INTO account_memory_decisions "
            "(id, owner, bot_id, trigger, action, hits, created_at, updated_at,"
            " space_id, legacy_registered_at) "
            "VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, ?)",
            (decision_id, owner, str(bot_id or ""), trigger, action, now, now,
             resolved_space, now if not resolved_space else None),
        )
        connection.commit()
    get_identity_manager().record_event(
        action="memory.decision.record",
        actor=owner,
        target=owner,
        outcome="allowed",
        details={"decision_id": decision_id, "bot_id": str(bot_id or "")},
    )
    return {
        "id": decision_id,
        "owner": owner,
        "bot_id": str(bot_id or ""),
        "scope": "global" if not bot_id else "bot",
        "space_id": resolved_space,
        "space_scope": space_scope_of(resolved_space),
        "trigger": trigger,
        "action": action,
        "hits": 0,
        "created_at": now,
        "updated_at": now,
        "legacy_registered_at": now if not resolved_space else None,
        "claim_deadline": (
            legacy_deadline(now).isoformat() if not resolved_space else None
        ),
        "overdue": False,
    }


def list_decisions(owner: str, *, bot_id: Optional[str] = None,
                   space_id: Optional[str] = None,
                   include_overdue_legacy: bool = False) -> List[Dict[str, Any]]:
    """列出某账号的决定：不传 bot_id 返回全部；传了则返回全局 + 该 Bot 的。

    带 ``space_id`` 时按权威列过滤（global_legacy 与跨 Space 不进）；
    无 Space 旧口径下登记满 30 天未认领的 legacy 决定默认不可见
    （认领清单传 ``include_overdue_legacy=True`` 仍可查）。
    """
    sql = "SELECT * FROM account_memory_decisions WHERE owner = ?"
    params: List[Any] = [owner]
    if bot_id is not None:
        sql += " AND bot_id IN ('', ?)"
        params.append(str(bot_id))
    if space_id is not None:
        sql += " AND space_id = ?"
        params.append(space_id)
    if not str(space_id or "") and not include_overdue_legacy:
        clause, clause_params = legacy_sql_visible_clause(
            "space_id", "legacy_registered_at"
        )
        sql += f" AND {clause}"
        params.extend(clause_params)
    sql += " ORDER BY created_at DESC, id DESC"
    with _connect() as connection:
        rows = connection.execute(sql, params).fetchall()
    return [_decision_row(row) for row in rows]


def match_decisions(
    owner: str, bot_id: str, text: str, *, limit: int = 3,
    space_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """按本轮消息匹配决定：全局 + 该 Bot 的，按分数降序，低于阈值不返回。

    Space 口径（P0）：global 只代表当前 Space 共享——带 space_id 的
    全局决定只对该 Space 的会话生效；legacy global（space_id=''）
    不对已绑 Space 的 Bot 生效（防跨公司泄漏），只保留无 Space
    上下文的账号级会话兼容。Bot 专用决定在 Bot 已迁出其 Space
    后不再生效。``space_id`` 省略时由 bot_id 解析当前 Space。
    """
    reader_space = (
        str(space_id).strip() if space_id is not None
        else _resolve_agent_space(str(bot_id or ""))
    )
    candidates = []
    for decision in list_decisions(owner, bot_id=bot_id):
        d_space = str(decision.get("space_id") or "")
        if d_space and reader_space and d_space != reader_space:
            continue
        if d_space and not reader_space and not decision.get("bot_id"):
            continue  # Space 共享决定不进无 Space 会话
        if not d_space and not decision.get("bot_id") and reader_space:
            continue  # legacy global 不跨 Space 生效
        candidates.append(decision)
    scored = []
    for decision in candidates:
        score = _match_score(text, decision["trigger"])
        if score >= _DECISION_MATCH_MIN_SCORE:
            scored.append((score, decision))
    scored.sort(key=lambda item: (-item[0], item[1]["created_at"]))
    return [
        {**decision, "score": score}
        for score, decision in scored[: max(1, int(limit))]
    ]


def apply_decision(owner: str, decision_id: str) -> Optional[Dict[str, Any]]:
    """一条决定被执行一次：hits +1。不是本人的决定返回 None（与不存在同响应）。"""
    now = _now_iso()
    with _connect() as connection:
        cursor = connection.execute(
            "UPDATE account_memory_decisions SET hits = hits + 1, updated_at = ? "
            "WHERE id = ? AND owner = ?",
            (now, decision_id, owner),
        )
        connection.commit()
        if cursor.rowcount == 0:
            return None
        row = connection.execute(
            "SELECT * FROM account_memory_decisions WHERE id = ?", (decision_id,)
        ).fetchone()
    return _decision_row(row) if row is not None else None


def delete_decision(owner: str, decision_id: str) -> bool:
    """遗忘一条决定（E14 遗忘出口之一；记忆条目删除见 DELETE /entries/{id}）。"""
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM account_memory_decisions WHERE id = ? AND owner = ?",
            (decision_id, owner),
        )
        connection.commit()
    if cursor.rowcount:
        get_identity_manager().record_event(
            action="memory.decision.delete",
            actor=owner,
            target=owner,
            outcome="allowed",
            details={"decision_id": decision_id},
        )
    return bool(cursor.rowcount)


def _bot_id_of_entry(entry: Dict[str, Any]) -> str:
    if not isinstance(entry, dict):
        return ""
    for tag in search_tags_clean(entry.get("tags")):
        if tag.startswith("bot:"):
            return search_identity_or_none(tag[4:]) or ""
    return ""


def search_memories_cross_bot(
    owner: str, query: str, *, limit: int = 5, reader_bot_id: str = "",
    space_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """跨 Bot 检索：一次问题，在本人全部 Bot 的长期记忆里找最贴切的条目。

    先按词项 LIKE 缩小候选（避免全表扫），再用同一套确定性打分排序；
    每条结果带 bot_id 与 matched_terms，调用方能回答“这是哪个 Bot 记得的”。

    H2：带 reader_bot_id 时按 Memory scope 过滤——reader 只能检索
    自己 + 按部门/Space/公司共享给它的员工记忆，私有/越权条目
    不进结果；不带 reader 是账号本人检索，口径不变。
    """
    owner = search_identity_or_none(owner)
    needle = search_query_or_none(query)
    if owner is None or needle is None:
        return []
    if reader_bot_id:
        reader_bot_id = search_identity_or_none(reader_bot_id)
        if reader_bot_id is None:
            return []
    if space_id is not None:
        space_id = search_identity_or_none(space_id)
        if space_id is None:
            return []
    terms = capped_query_terms(sorted(_memory_terms(needle)))
    if not terms:
        return []
    clauses = " OR ".join(["text LIKE ? ESCAPE '\\'"] * len(terms))
    params: List[Any] = [f"%{_escape_like(term)}%" for term in terms]
    space_clause = ""
    if space_id is not None:
        space_clause = " AND space_id = ?"
        params.append(space_id)
    if not space_id:
        clause, clause_params = legacy_sql_visible_clause(
            "space_id", "legacy_registered_at"
        )
        space_clause += f" AND {clause}"
        params.extend(clause_params)
    with _connect() as connection:
        rows = connection.execute(
            "SELECT id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at "
            "FROM account_memory_entries WHERE owner = ? "
            f"AND ({clauses}){space_clause} ORDER BY created_at DESC LIMIT 200",
            (owner, *params),
        ).fetchall()
    scored = []
    for row in rows:
        entry = _row_to_entry(row)
        if reader_bot_id:
            from .config_consumption import memory_entry_visible_to_reader

            if not memory_entry_visible_to_reader(
                    owner, reader_bot_id, _bot_id_of_entry(entry),
                    entry_space_id=search_identity_or_none(entry.get("space_id")) or ""):
                continue
        score = _match_score(needle, entry["text"])
        if score < _SEARCH_MATCH_MIN_SCORE:
            continue
        shared = sorted(_memory_terms(needle) & _memory_terms(entry["text"]))
        scored.append((score, entry, shared))
    scored.sort(key=lambda item: (-item[0], item[1]["created_at"]))
    return [
        {
            **entry,
            "bot_id": _bot_id_of_entry(entry),
            "score": score,
            "matched_terms": shared,
        }
        for score, entry, shared in scored[
            : clamped_limit(limit, default=5, low=1, high=200)]
    ]


def _memory_graph_layer(space_id: Optional[str]) -> Dict[str, Any]:
    """时序图谱层计数（kernels/memory Graphiti 后端，单通道消费）。

    无 space_id 时只报后端状态（available/opened），计数 -1 未知——
    跨 Space 总数不泄露；带 space_id（端点已过可见性门）才报该
    Space 的实体/事实/生效事实计数。后端未装/未打开如实标
    unavailable/not_opened，不假装零计数（playbook 层同口径）。
    """
    layer: Dict[str, Any] = {
        "name": "时序图谱",
        "count": -1,
        "status": "unavailable",
        "store": "memory_graph.relate",
        "backend": "graphiti-relate",
        "entities": -1,
        "active_facts": -1,
    }
    try:
        from src.kernels.memory import get_memory_kernel

        kernel = get_memory_kernel()
        status = kernel.graph_status()
        layer["available"] = bool(status.get("available"))
        layer["opened"] = bool(status.get("opened"))
        if not status.get("available"):
            return layer
        if space_id is None:
            layer["status"] = "ok" if status.get("opened") else "not_opened"
            return layer
        counts = kernel.graph_counts(space_id=space_id)
        layer["count"] = counts["facts"]
        layer["entities"] = counts["entities"]
        layer["active_facts"] = counts["active_facts"]
        layer["opened"] = True
        layer["status"] = "ok"
        layer["space_id"] = counts["space_id"]
        layer["space_scope"] = counts["space_scope"]
    except Exception:  # noqa: BLE001 - 图谱不可用如实报，不阻断其它层
        layer["status"] = "unavailable"
    return layer


def memory_layers_summary(
    owner: str, space_id: Optional[str] = None
) -> Dict[str, Any]:
    """记忆分层总览：三层 + 决定规则 + 时序图谱的计数（记忆页共用）。"""
    from src.ai.conversation_store import get_conversation_store

    try:
        sessions = get_conversation_store().list_session_ids(
            owner, [owner], allow_legacy=False
        )
        session_count = len(sessions)
    except Exception:  # noqa: BLE001 - 会话库不可用时如实报 unknown，不阻断其它层
        session_count = -1
    long_term = _count_entries(owner)
    decisions = list_decisions(owner)
    playbook_count = -1
    playbook_status = "unavailable"
    try:
        from src.tasks.teach import TeachStore

        store = TeachStore()
        routines = store.list_routines(owners=[owner])
        playbook_count = len(routines)
        playbook_status = "ok"
    except Exception:  # noqa: BLE001 - playbook 库不可用时如实报，不阻断其它层
        playbook_count = -1
        playbook_status = "unavailable"
    return {
        "owner": owner,
        "layers": {
            "session": {
                "name": "会话记忆",
                "count": session_count,
                "store": "conversation_store",
            },
            "long_term": {
                "name": "长期记忆",
                "count": long_term,
                "store": "account_memory_entries",
            },
            "playbook": {
                "name": "playbook（教出来的例行程序）",
                "count": playbook_count,
                "status": playbook_status,
                "store": "teach_routines",
            },
            "decisions": {
                "name": "决定规则（教一次，第二次自动执行）",
                "count": len(decisions),
                "store": "account_memory_decisions",
            },
            "graph": _memory_graph_layer(space_id),
        },
    }


class DecisionWriteRequest(BaseModel):
    trigger: str = Field(..., min_length=1, max_length=2000)
    action: str = Field(..., min_length=1, max_length=8000)
    bot_id: str = Field("", max_length=128, description="空 = 全局决定；否则只用于该 Bot")
    space_id: str = Field("", max_length=128,
                          description="决定所属 Space；全局决定带 space_id 只在该 Space 共享，空=global_legacy 不跨 Space 生效")


@router.post("/decisions", status_code=201)
def create_decision(
    payload: DecisionWriteRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """教一条决定：触发条件 + 以后都这样办（全局或某 Bot 专用）。"""
    entry_space = str(payload.space_id or "").strip()
    if entry_space:
        _assert_space_visible(entry_space, context)
        return record_decision(
            context.principal, payload.trigger, payload.action,
            bot_id=payload.bot_id, space_id=entry_space,
        )
    return record_decision(
        context.principal, payload.trigger, payload.action, bot_id=payload.bot_id
    )


@router.get("/decisions")
def list_decisions_endpoint(
    bot_id: Optional[str] = Query(None, max_length=128, description="只看全局 + 该 Bot 的决定"),
    space_id: Optional[str] = Query(None, max_length=128, description="只看该 Space 的决定(space_id 列过滤,global_legacy不进)"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    if space_id:
        _assert_space_visible(space_id, context)
        decisions = list_decisions(context.principal, bot_id=bot_id,
                                   space_id=space_id)
    else:
        decisions = _filter_space_entities(
            context, list_decisions(context.principal, bot_id=bot_id))
    return {
        "decisions": decisions,
        "scope": "space" if space_id else ("bot" if bot_id else "all"),
        "space_id": space_id,
    }


@router.get("/decisions/match")
def match_decisions_endpoint(
    q: str = Query(..., min_length=1, max_length=2000),
    bot_id: str = Query("", max_length=128, description="该 Bot 的决定 + 全局决定一起匹配"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return {
        "query": q,
        "bot_id": bot_id,
        "decisions": _filter_space_entities(
            context, match_decisions(context.principal, bot_id, q)),
    }


@router.post("/decisions/{decision_id}/apply")
def apply_decision_endpoint(
    decision_id: str,
    space_id: Optional[str] = Query(None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _assert_decision_entity(decision_id, context)
    _assert_decision_in_space(decision_id, space_id, context)
    applied = apply_decision(context.principal, decision_id)
    if applied is None:
        raise deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)
    return {**applied, "ok": True}


@router.delete("/decisions/{decision_id}")
def delete_decision_endpoint(
    decision_id: str,
    space_id: Optional[str] = Query(None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _assert_decision_entity(decision_id, context)
    _assert_decision_in_space(decision_id, space_id, context)
    if not delete_decision(context.principal, decision_id):
        raise deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)
    return {"deleted": decision_id, "ok": True}


@router.get("/search")
def search_memories_endpoint(
    q: str = Query(..., min_length=1, max_length=2000),
    limit: int = Query(5, ge=1, le=20),
    space_id: Optional[str] = Query(None, max_length=128),
    reader_bot_id: str = Query("", max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """跨 Bot 检索本人的长期记忆：一次问题，最贴切的条目排第一，带 Bot 归属。
    带 space_id 时只留该 Space 员工条目（fullaudit-F3）。
    带 reader_bot_id 时按 Memory scope 过滤（H2：私有/越权不返回）。"""
    if space_id:
        _assert_space_visible(space_id, context)
    results = _filter_space_entities(
        context, search_memories_cross_bot(
            context.principal, q, limit=20,
            reader_bot_id=reader_bot_id, space_id=space_id))[:limit]
    return {"query": q, "results": results, "space_id": space_id}


@router.get("/layers")
def memory_layers_endpoint(
    space_id: Optional[str] = Query(
        None, max_length=128,
        description="带 Space 时图谱层报该 Space 计数（过可见性门）；不带只报图谱状态"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """记忆分层总览：会话 / 长期 / playbook / 决定规则 / 时序图谱计数。
    长期/决定计数过实体成员门（被移出成员不泄漏 space-bound 数）；
    图谱计数只在带 space_id 且过可见性门时给出，跨 Space 不泄露。"""
    if space_id:
        _assert_space_visible(space_id, context)
    summary = memory_layers_summary(context.principal, space_id=space_id)
    if not context.is_root:
        with _connect() as connection:
            entry_spaces = [row[0] for row in connection.execute(
                "SELECT space_id FROM account_memory_entries "
                "WHERE owner = ?", (context.principal,))]
            decision_spaces = [row[0] for row in connection.execute(
                "SELECT space_id FROM account_memory_decisions "
                "WHERE owner = ?", (context.principal,))]
        summary["layers"]["long_term"]["count"] = sum(
            1 for sid in entry_spaces if _space_entity_ok(context, sid))
        summary["layers"]["decisions"]["count"] = sum(
            1 for sid in decision_spaces if _space_entity_ok(context, sid))
    return summary


# --------------------------------------------------------------------------- #
# B-11 global_legacy 认领清单与认领（Hughes 2026-12-18 裁定）
#
# 清单给出/登记后 30 天未认领默认不可见（各记忆域旧口径也不再
# 显示，见 _query_entries / list_decisions / lt_memory / kernel）；
# 数据保留、清单仍可查、认领到 Space 后恢复可见、绝不自动删除。
# 覆盖记忆域三处：account_memory 条目+决定（本模块）、企业长期
# 记忆 lt_memory、Memory Kernel 运行记忆（无 owner，仅主账号）。
# --------------------------------------------------------------------------- #


def list_global_legacy_entries(
    owners: Iterable[str], *, limit: int = 200
) -> List[Dict[str, Any]]:
    """认领清单（条目域）：含逾期默认不可见的 global_legacy。"""
    entries = _query_entries(
        owners, "", space_id="", include_overdue_legacy=True
    )
    return [{"kind": "entry", **entry} for entry in entries[:limit]]


def list_global_legacy_decisions(
    owners: Iterable[str], *, limit: int = 200
) -> List[Dict[str, Any]]:
    """认领清单（决定域）：含逾期默认不可见的 global_legacy。"""
    items: List[Dict[str, Any]] = []
    for owner in owners:
        for decision in list_decisions(
            str(owner), space_id="", include_overdue_legacy=True
        ):
            items.append({"kind": "decision", **decision})
    return items[:limit]


def claim_global_legacy_entry(
    owners: Iterable[str], entry_id: str, space_id: str
) -> Optional[Dict[str, Any]]:
    """认领一条 global_legacy 记忆到 Space；只改归属不改内容。"""
    owner_list = [str(item) for item in owners if item]
    if not owner_list or not str(space_id or "").strip():
        return None
    placeholders = ",".join(["?"] * len(owner_list))
    with _connect() as connection:
        cursor = connection.execute(
            "UPDATE account_memory_entries SET space_id = ?"
            f" WHERE id = ? AND space_id = '' AND owner IN ({placeholders})",
            (str(space_id).strip(), str(entry_id), *owner_list),
        )
        if cursor.rowcount == 0:
            connection.rollback()
            return None
        connection.commit()
        row = connection.execute(
            "SELECT id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at FROM account_memory_entries WHERE id = ?",
            (str(entry_id),),
        ).fetchone()
    return {"kind": "entry", **_row_to_entry(row)} if row else None


def claim_global_legacy_decision(
    owners: Iterable[str], decision_id: str, space_id: str
) -> Optional[Dict[str, Any]]:
    """认领一条 global_legacy 决定到 Space（global=该 Space 内共享）。"""
    owner_list = [str(item) for item in owners if item]
    if not owner_list or not str(space_id or "").strip():
        return None
    placeholders = ",".join(["?"] * len(owner_list))
    with _connect() as connection:
        cursor = connection.execute(
            "UPDATE account_memory_decisions SET space_id = ?, updated_at = ?"
            f" WHERE id = ? AND space_id = '' AND owner IN ({placeholders})",
            (str(space_id).strip(), _now_iso(), str(decision_id), *owner_list),
        )
        if cursor.rowcount == 0:
            connection.rollback()
            return None
        connection.commit()
        row = connection.execute(
            "SELECT * FROM account_memory_decisions WHERE id = ?",
            (str(decision_id),),
        ).fetchone()
    return {"kind": "decision", **_decision_row(row)} if row else None


@router.get("/global-legacy")
def list_global_legacy_endpoint(
    scope: str = Query("self", max_length=32, description="self 或 subtree（仅主账号）"),
    limit: int = Query(200, ge=1, le=500),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """global_legacy 认领清单：记忆域全部未认领条目（含逾期）。

    逾期（登记满 30 天）条目在各域旧口径已默认不可见，但在此
    清单仍可查、可认领恢复；绝不自动删除。kernel 运行记忆无
    owner，仅主账号可见。
    """
    owners = _visible_owners(context, scope)
    items: List[Dict[str, Any]] = []
    items.extend(list_global_legacy_entries(owners, limit=limit))
    items.extend(list_global_legacy_decisions(owners, limit=limit))
    try:
        from src.ai.knowledge.memory import list_global_legacy as _lt_list
        from src.ai.knowledge.service import Viewer

        viewer = Viewer(
            principal=context.principal,
            subtree=tuple(owners),
            is_root=context.is_root,
            space_id=None,
        )
        items.extend(_lt_list(viewer, limit=limit))
    except Exception:  # noqa: BLE001 - lt 域不可用不拖垮清单其余部分
        logger.error("lt global_legacy list failed", exc_info=True)
    if context.is_root:
        try:
            from src.kernels.memory import get_memory_kernel

            items.extend(get_memory_kernel().list_global_legacy(limit=limit))
        except Exception:  # noqa: BLE001
            logger.error("kernel global_legacy list failed", exc_info=True)
    return {
        "items": items[:limit],
        "count": len(items[:limit]),
        "total": len(items),
        "claim_window_days": 30,
        "note": "登记满 30 天未认领默认不可见；数据保留，认领后恢复，绝不自动删除。",
    }


@router.post("/global-legacy/claim")
def claim_global_legacy_endpoint(
    payload: GlobalLegacyClaimRequest,
    scope: str = Query("self", max_length=32, description="self 或 subtree（仅主账号）"),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """认领一条 global_legacy 到指定 Space，认领后按该 Space 恢复可见。

    目标 Space 须对调用者可见（membership-aware，中性 404）；
    条目 owner 须在调用者可见范围内；kernel 条目仅主账号可认。
    """
    space_id = str(payload.space_id or "").strip()
    _assert_space_visible(space_id, context)
    owners = _visible_owners(context, scope)
    kind = str(payload.kind or "").strip()
    claimed: Optional[Dict[str, Any]] = None
    if kind == "entry":
        claimed = claim_global_legacy_entry(owners, payload.id, space_id)
    elif kind == "decision":
        claimed = claim_global_legacy_decision(owners, payload.id, space_id)
    elif kind == "lt_memory":
        from src.ai.knowledge.memory import claim_global_legacy as _lt_claim
        from src.ai.knowledge.service import Viewer

        viewer = Viewer(
            principal=context.principal,
            subtree=tuple(owners),
            is_root=context.is_root,
            space_id=None,
        )
        claimed = _lt_claim(viewer, payload.id, space_id)
    elif kind == "kernel_entry":
        if not context.is_root:
            raise deny(
                404, _accounts.CODE_MEMORY_FOREIGN_DENIED,
                _accounts.NEUTRAL_NOT_FOUND_MESSAGE,
            )
        from src.kernels.memory import get_memory_kernel

        entry = get_memory_kernel().claim_global_legacy(payload.id, space_id)
        if entry is not None:
            claimed = {
                "kind": "kernel_entry",
                "id": entry.id,
                "key": entry.key,
                "space_id": entry.space_id,
                "space_scope": "space",
            }
    else:
        raise deny(400, "GLOBAL_LEGACY_KIND_INVALID", "认领类型无效")
    if claimed is None:
        raise deny(
            404, _accounts.CODE_MEMORY_FOREIGN_DENIED,
            _accounts.NEUTRAL_NOT_FOUND_MESSAGE,
        )
    get_identity_manager().record_event(
        action="memory.global_legacy.claim",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"kind": kind, "id": payload.id, "space_id": space_id},
    )
    return {"claimed": claimed, "ok": True}


# --------------------------------------------------------------------------- #
# 0.1.0 老记忆迁移（``memory_store.db`` / ``personal_context.db``）
# --------------------------------------------------------------------------- #
#
# 背景：0.1.0 的 Memory Kernel 把记忆写在 ``memory_store.db.memory_entries``，
# 画像写在 ``personal_context.db``；当前版本的 ``/v1/memory/*`` 只读
# ``account_memory_entries``。两套库之间此前没有任何迁移，导致升级后记忆页、
# 检索、导出都是 200 + 空列表（数据还在，但界面"看不见"）。
#
# 策略（幂等、可重试、不丢原库）：
# 1. 只读源库、只增目标行：``INSERT OR IGNORE``，主键沿用老 ``entry_id``；
# 2. 归属：老数据没有账号列，按 key/tags 里的账号前缀逐个核对；对得上的
#    保留原账号，**确实对不上的**落到 ``__unassigned__``（不是根账号本人），
#    只有根能通过 ``GET /v1/memory/unassigned`` 查看（``source`` 里标
#    ``legacy:memory_store``，``tags`` 里保留 tier/scope/key/原 TTL）；
# 3. TTL：**不静默删除**。已过期条目的 ``expires_at`` 刷新为"迁移时刻 +
#    ``JARVIS_LEGACY_MEMORY_TTL_DAYS``（默认 30 天）"，并在 tags 里同时保留
#    ``legacy-expired-at:<原值>`` 与 ``legacy-ttl-refreshed``，原库不删行；
# 4. 迁移完成写 ``account_memory_migrations`` 标记；失败回滚并保持可重试，
#    源库文件始终原地保留；
# 5. 备份导入后以 ``force=True`` 再跑一次，使导入的内核记忆立即可读。
_MIGRATION_NAME = "legacy_kernel_memory_v1"
_LEGACY_TTL_DAYS_DEFAULT = 30
_migration_lock = threading.RLock()
_migration_done_paths: set[str] = set()
_migration_backoff: Dict[str, float] = {}

#: 迁移报告里 ``merged_into`` 明细的条数上限（避免一次升级把整库原文
#: 塞进报告；总数仍然精确）。
_MERGED_DETAIL_LIMIT = 50


@dataclass
class _CopyResult:
    """一个来源的逐行去向账：每一行都必须落进且只落进一个桶。

    * ``imported_rows``：新写进 ``account_memory_entries``；
    * ``merged_rows``：目标已有同 id 条目（重复迁移/重复源行），内容未变；
    * ``quarantined_rows``：未写进记忆表，但原文已落到隔离区；
    * ``lost_rows``：以上都不是 == 真丢了，迁移必须让它保持 0。
    """

    source_rows: int = 0
    imported_rows: int = 0
    merged_rows: int = 0
    quarantined_rows: int = 0
    merged_into: List[Dict[str, Any]] = field(default_factory=list)
    quarantine_ids: List[str] = field(default_factory=list)
    skip_reasons: Dict[str, int] = field(default_factory=dict)

    def merge(self, other: "_CopyResult") -> None:
        self.source_rows += other.source_rows
        self.imported_rows += other.imported_rows
        self.merged_rows += other.merged_rows
        self.quarantined_rows += other.quarantined_rows
        self.merged_into.extend(other.merged_into)
        self.quarantine_ids.extend(other.quarantine_ids)
        for reason, count in other.skip_reasons.items():
            self.skip_reasons[reason] = self.skip_reasons.get(reason, 0) + count

    def note_skip(self, reason: str, quarantine_id: str) -> None:
        self.quarantined_rows += 1
        self.quarantine_ids.append(quarantine_id)
        self.skip_reasons[reason] = self.skip_reasons.get(reason, 0) + 1

    @property
    def lost_rows(self) -> int:
        return self.source_rows - (
            self.imported_rows + self.merged_rows + self.quarantined_rows
        )


def _legacy_paths() -> Tuple[str, str]:
    """老内核记忆库与画像库的实际路径（与各自模块的 env/默认值一致）。"""
    from ..ai.personal_context import DEFAULT_DB_PATH as profile_default
    from ..kernels.memory.store import DEFAULT_DB_PATH as kernel_default

    kernel = os.environ.get("MEMORY_DB_PATH") or kernel_default
    profile = os.environ.get("PERSONAL_CONTEXT_DB_PATH") or profile_default
    return kernel, profile


def _legacy_sources_configured() -> bool:
    """只有显式配置了数据目录才迁移。

    安装版启动器 / Docker / 验收实例都会设置 ``MEMORY_DB_PATH`` 与
    ``PERSONAL_CONTEXT_DB_PATH``；开发态直接跑仓库根时两者未设，此时仓库根
    的 ``personal_context.db`` 属于开发者现场数据，不能因为跑测试/单测就被
    读进临时库里（否则测试会互相污染，也会把别人的画像当"老数据"迁移）。
    """
    return bool(
        (os.environ.get("MEMORY_DB_PATH") or "").strip()
        or (os.environ.get("PERSONAL_CONTEXT_DB_PATH") or "").strip()
    )


def _legacy_ttl_days() -> int:
    # renewal-check: env text clamps into [1, 3650]; a huge value
    # used to crash the renewal timedelta mid-migration.
    from src.common.renewal_value import env_renewal_days

    return env_renewal_days(
        "JARVIS_LEGACY_MEMORY_TTL_DAYS", _LEGACY_TTL_DAYS_DEFAULT)


def _known_principals() -> List[str]:
    """当前账号树里的全部主体（用于把老行归到正确 owner）。"""
    try:
        manager = get_identity_manager()
        principals = [str(node.principal) for node in manager.list_accounts()]
    except Exception:  # noqa: BLE001 - 身份未就绪时退回人类身份
        principals = []
    try:
        principals.extend(
            str(getattr(identity, "principal", "") or "")
            for identity in get_identity_manager().list_identities()
        )
    except Exception:  # noqa: BLE001
        pass
    return [item for item in principals if item]


def _decode_value(raw: Any) -> str:
    """把老库里的 JSON 值还原成可检索文本（不丢结构）。"""
    if raw is None:
        return ""
    if not isinstance(raw, str):
        return str(raw)
    try:
        value = json.loads(raw)
    except Exception:  # noqa: BLE001 - 不是 JSON 就按原文字处理
        return raw
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("content", "text", "message", "value", "summary"):
            if key in value:
                return _decode_value(value[key])
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except Exception:  # noqa: BLE001
        return str(value)


def _legacy_tags(
    *,
    origin: str,
    tier: str = "",
    scope: str = "",
    key: str = "",
    original_expires: str = "",
    effective_expires: str = "",
    extra: Iterable[str] = (),
) -> str:
    tags = {"legacy", f"origin:{origin}"}
    if tier:
        tags.add(f"tier:{tier}")
    if scope:
        tags.add(f"scope:{scope}")
    if key:
        tags.add(f"key:{key[:200]}")
    if original_expires:
        tags.add(f"legacy-expires-at:{original_expires}")
    if effective_expires:
        tags.add(f"expires-at:{effective_expires}")
    tags.update(str(item) for item in extra if item)
    return json.dumps(sorted(tags), ensure_ascii=False)


def _has_table(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (name,),
    ).fetchone()
    return row is not None


def _refresh_expired(connection: sqlite3.Connection, ttl_days: int) -> int:
    """把已过期的老条目续期而不是删除；原过期时间保留在 tags 里。"""
    from src.common.renewal_value import (
        clean_renewal_tags,
        renewal_days_or_none,
    )

    judged_days = renewal_days_or_none(ttl_days)
    if judged_days is None:
        # Garbage span: refuse, never crash, never fake a renewal
        # into the past while counting it refreshed.
        return 0
    ttl_days = judged_days
    rows = connection.execute(
        "SELECT key_hash, expires_at, tags FROM memory_entries "
        "WHERE expires_at IS NOT NULL AND expires_at != ''"
    ).fetchall()
    now = datetime.now(timezone.utc)
    refreshed = 0
    for row in rows:
        expires_at = _parse_time(row[1])
        if expires_at is None or expires_at > now:
            continue
        original = str(row[1])
        effective = (now + timedelta(days=ttl_days)).isoformat()
        try:
            tags = clean_renewal_tags(json.loads(row[2] or "[]"))
        except Exception:  # noqa: BLE001
            tags = []
        for marker in ("legacy-ttl-refreshed", f"legacy-expired-at:{original}"):
            if marker not in tags:
                tags.append(marker)
        connection.execute(
            "UPDATE memory_entries SET expires_at = ?, tags = ? WHERE key_hash = ?",
            (effective, json.dumps(tags, ensure_ascii=False), row[0]),
        )
        refreshed += 1
    return refreshed


def _owner_for_memory(key: str, old_tags: List[str], known: List[str]) -> str:
    """从内核记忆的 key/tags 里认出它属于哪个账号；认不出就落到未归属区。

    内核库没有 owner 列，但写入方把账号编码进了 ``agent:jarvis-<principal>-<session>``
    标签与 ``turn:jarvis-<principal>-...`` key。过去一律记到根，会让成员会话
    在导入/首次迁移后出现在根账号的记忆页；这里按已知账号逐个对前缀。
    **只有确实对不上任何账号时才返回 ``__unassigned__``**：猜不出归属不是
    根的错，不能把成员私密记忆塞进根的子树聚合（MEM-016）。
    """
    ordered = sorted((item for item in known if item), key=len, reverse=True)
    for tag in old_tags:
        if not tag.startswith("agent:"):
            continue
        agent = tag[len("agent:"):]
        if not agent.startswith("jarvis-"):
            continue
        rest = agent[len("jarvis-"):]
        for principal in ordered:
            if rest == principal or rest.startswith(principal + "-"):
                return principal
    if key.startswith("turn:jarvis-"):
        rest = key[len("turn:jarvis-"):]
        for principal in ordered:
            if rest.startswith(principal + "-"):
                return principal
    return _UNASSIGNED_OWNER


#: 只留在内核检索库、不搬进"记忆页"的机器标签。
#: ``conversation`` 是会话轮次；其余是 agent_runtime / 规划器写入的遥测。
_NON_MEMORY_KERNEL_TAGS = frozenset(
    {"conversation", "agent_run", "episodic", "semantic", "learning",
     "goal", "decomposition", "task"}
)


def _quarantine_id(source: str, rowid: Any, source_ref: str, reason: str) -> str:
    """隔离记录 id：同一源行、同一原因在任何一次重跑里都得到同一个 id。"""
    raw = f"{source}|{rowid}|{source_ref}|{reason}"
    return f"q-{hashlib.sha1(raw.encode('utf-8'), usedforsecurity=False).hexdigest()[:20]}"


def _quarantine_row(
    target: sqlite3.Connection,
    *,
    quarantine_id: str,
    source: str,
    source_ref: str,
    reason: str,
    owner_hint: str,
    payload: Dict[str, Any],
    created_at: str,
) -> None:
    """把一条**没有进入记忆表**的源行原样写进隔离区（同库、可查询、幂等）。

    这是 MEM-016 的关键补口：以前"跳过"只 `continue`，新库查不到、也没有
    任何地方能证明原文还在；现在跳过之前先落盘，迁移报告里的每个"跳过"
    都能在这里找到对应原文与原因。
    """
    target.execute(
        "INSERT OR IGNORE INTO account_memory_quarantine "
        "(id, source, source_ref, reason, owner_hint, payload, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            quarantine_id,
            source,
            source_ref,
            reason,
            owner_hint,
            json.dumps(payload, ensure_ascii=False, default=str),
            created_at,
        ),
    )


def _copy_kernel_entries(
    source: sqlite3.Connection,
    target: sqlite3.Connection,
    known: Optional[List[str]] = None,
) -> _CopyResult:
    """把 ``memory_entries`` 逐行写进 ``account_memory_entries``（主键沿用）。

    每条源行都有明确去向：
    * 正常行 -> 新库（认不出归属的落 ``__unassigned__``）；
    * 运行时遥测 / 空正文 / 空 id -> 隔离区，原文与原因都可查（不再静默丢）；
    * 同 id 已存在 -> 记为 ``merged``，并给出目标条目 id 与最终正文。
    """
    known = known if known is not None else []
    # B-11：源库带 Space 列时原样带走归属，绝不把 Space 条目降成
    # global_legacy；旧源库无列按 ''（global_legacy）处理。
    source_cols = {
        r[1] for r in source.execute("PRAGMA table_info(memory_entries)")
    }
    space_expr = "space_id" if "space_id" in source_cols else "''"
    registered_expr = (
        "legacy_registered_at"
        if "legacy_registered_at" in source_cols else "NULL"
    )
    rows = source.execute(
        "SELECT rowid, entry_id, key, value, tier, scope, created_at,"
        f" expires_at, tags, {space_expr}, {registered_expr} "
        "FROM memory_entries"
    ).fetchall()
    result = _CopyResult(source_rows=len(rows))
    now_iso = _now_iso()
    for row in rows:
        rowid = row[0]
        entry_id = str(row[1] or "")
        key = str(row[2] or "")
        raw_value = row[3]
        text = _decode_value(raw_value)
        old_tags: List[str] = []
        try:
            decoded = json.loads(row[8] or "[]")
            if isinstance(decoded, list):
                old_tags = [str(item) for item in decoded]
        except Exception:  # noqa: BLE001
            old_tags = []
        payload = {
            "entry_id": entry_id,
            "key": key,
            "value": raw_value,
            "tier": str(row[4] or ""),
            "scope": str(row[5] or ""),
            "created_at": str(row[6] or ""),
            "expires_at": str(row[7] or ""),
            "tags": old_tags,
        }
        owner_hint = _owner_for_memory(key, old_tags, known)
        if owner_hint == _UNASSIGNED_OWNER:
            owner_hint = ""
        if not entry_id or not text:
            # 异常格式：没有主键或正文为空。以前直接 continue，换机后这条
            # 记录在新库和任何界面都不存在；现在先落隔离区再跳过。
            reason = "missing_entry_id" if not entry_id else "empty_text"
            qid = _quarantine_id("memory_store", rowid, entry_id or key, reason)
            _quarantine_row(
                target,
                quarantine_id=qid,
                source="memory_store",
                source_ref=entry_id or key,
                reason=reason,
                owner_hint=owner_hint,
                payload=payload,
                created_at=str(row[6] or "") or now_iso,
            )
            result.note_skip(reason, qid)
            continue
        # 内核库里的机器记录不是"用户的记忆"：会话轮次、目标分解、任务执行、
        # 目标运行/学习回执都属于运行时遥测。它们没有账号归属（key 里只有
        # goal/task id），硬搬进来会全部挂到根账号，换机后根的记忆页会突然
        # 多出成员目标的失败回执——既污染计数，也泄露归属。
        # 但"不进记忆页"不等于"可以消失"：原文进隔离区，根账号可查。
        if _NON_MEMORY_KERNEL_TAGS & set(old_tags):
            reason = "non_memory_telemetry"
            qid = _quarantine_id("memory_store", rowid, entry_id, reason)
            _quarantine_row(
                target,
                quarantine_id=qid,
                source="memory_store",
                source_ref=entry_id,
                reason=reason,
                owner_hint=owner_hint,
                payload=payload,
                created_at=str(row[6] or "") or now_iso,
            )
            result.note_skip(reason, qid)
            continue
        entry_owner = _owner_for_memory(key, old_tags, known)
        tags = _legacy_tags(
            origin="memory_store",
            tier=str(row[4] or ""),
            scope=str(row[5] or ""),
            key=key,
            original_expires=str(row[7] or ""),
            effective_expires=str(row[7] or ""),
            extra=old_tags,
        )
        created_at = str(row[6] or "") or now_iso
        cursor = target.execute(
            "INSERT OR IGNORE INTO account_memory_entries "
            "(id, owner, text, source, tags, created_at, space_id,"
            " legacy_registered_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                entry_id, entry_owner, text, "legacy:memory_store", tags,
                created_at, str(row[9] or ""),
                row[10] or (now_iso if not str(row[9] or "") else None),
            ),
        )
        if cursor.rowcount:
            result.imported_rows += 1
            continue
        # 同 id 已存在：重复迁移/重复源行，不是丢失。把目标条目的最终正文
        # 写进报告，证明它是"合并进已有条目"而不是被丢弃。
        existing = target.execute(
            "SELECT text FROM account_memory_entries WHERE id = ?", (entry_id,)
        ).fetchone()
        result.merged_rows += 1
        if len(result.merged_into) < _MERGED_DETAIL_LIMIT:
            result.merged_into.append(
                {
                    "source": "memory_store",
                    "source_ref": entry_id,
                    "entry_id": entry_id,
                    "final_text": str(existing[0]) if existing else text,
                }
            )
    return result


_PERSONAL_CONTEXT_SOURCES: Dict[str, Tuple[str, str]] = {
    "profile_preferences": ("preference", "value_json"),
    "profile_facts": ("fact", "value_json"),
}


def _owner_for_profile(raw: str, known: List[str]) -> str:
    """画像库主体是 ``user-{principal}``；能对上账号树就保留原归属。

    对不上任何账号时落到未归属区：旧画像可能是成员私密偏好，不能默认归根。
    """
    candidates = [raw]
    if raw.startswith("user-"):
        candidates.append(raw[len("user-"):])
    if raw in known:
        return raw
    for candidate in candidates:
        if candidate in known:
            return candidate
    return _UNASSIGNED_OWNER


def _copy_personal_context(
    source: sqlite3.Connection, target: sqlite3.Connection
) -> _CopyResult:
    """画像偏好/事实 -> 记忆条目（id 由来源确定性生成，天然幂等）。

    空 key / 空正文不再静默跳过：原文进隔离区，原因标为 ``missing_key`` /
    ``empty_text``；同 id 已存在记 ``merged`` 并给出目标条目最终正文。
    """
    known = _known_principals()
    result = _CopyResult()
    now_iso = _now_iso()
    for table, (kind, value_column) in _PERSONAL_CONTEXT_SOURCES.items():
        try:
            rows = source.execute(
                f"SELECT rowid, principal_id, key, {value_column}, updated_at "
                f"FROM {table}"
            ).fetchall()
        except sqlite3.Error:
            continue
        result.source_rows += len(rows)
        for row in rows:
            rowid = row[0]
            principal_id = str(row[1] or "")
            key = str(row[2] or "")
            raw_value = row[3]
            text = _decode_value(raw_value)
            payload = {
                "table": table,
                "principal_id": principal_id,
                "key": key,
                "value": raw_value,
                "updated_at": row[4],
                "kind": kind,
            }
            if not key or not text:
                reason = "missing_key" if not key else "empty_text"
                owner_hint = _owner_for_profile(principal_id, known)
                if owner_hint == _UNASSIGNED_OWNER:
                    owner_hint = ""
                qid = _quarantine_id(
                    "personal_context", rowid, f"{table}:{key}", reason
                )
                _quarantine_row(
                    target,
                    quarantine_id=qid,
                    source="personal_context",
                    source_ref=f"{table}:{key or principal_id}",
                    reason=reason,
                    owner_hint=owner_hint,
                    payload=payload,
                    created_at=now_iso,
                )
                result.note_skip(reason, qid)
                continue
            owner = _owner_for_profile(principal_id, known)
            digest = hashlib.sha1(
                f"{principal_id}|{kind}|{key}".encode("utf-8"),
                usedforsecurity=False,
            ).hexdigest()[:20]
            entry_id = f"legacy-pc-{digest}"
            try:
                created_at = datetime.fromtimestamp(
                    float(row[4]), tz=timezone.utc
                ).isoformat()
            except (TypeError, ValueError, OSError):
                created_at = now_iso
            tags = _legacy_tags(
                origin="personal_context",
                key=key,
                extra=[f"kind:{kind}"],
            )
            final_text = f"{key}: {text}"
            cursor = target.execute(
                "INSERT OR IGNORE INTO account_memory_entries "
                "(id, owner, text, source, tags, created_at, space_id,"
                " legacy_registered_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    entry_id,
                    owner,
                    final_text,
                    "legacy:personal_context",
                    tags,
                    created_at,
                    "",
                    now_iso,
                ),
            )
            if cursor.rowcount:
                result.imported_rows += 1
                continue
            existing = target.execute(
                "SELECT text FROM account_memory_entries WHERE id = ?", (entry_id,)
            ).fetchone()
            result.merged_rows += 1
            if len(result.merged_into) < _MERGED_DETAIL_LIMIT:
                result.merged_into.append(
                    {
                        "source": "personal_context",
                        "source_ref": f"{table}:{key}",
                        "entry_id": entry_id,
                        "final_text": str(existing[0]) if existing else final_text,
                    }
                )
    return result


def ensure_legacy_memory_migrated(*, force: bool = False) -> Dict[str, Any]:
    """执行一次 0.1.0 -> 当前版本的记忆迁移（幂等、失败可重试）。

    返回 ``{"ran": bool, ...计数}``。``force=True`` 忽略完成标记，用于备份
    导入后立即把带过来的内核记忆映射进账号记忆表。
    """
    with _migration_lock:
        path = db_path()
        if not force:
            # 不再用"进程内已迁移过"提前返回：内核库可能在首次访问之后才
            # 写入（会话收尾、目标跑完），提前返回会让这些记忆永久不可见。
            if time.monotonic() < _migration_backoff.get(path, 0.0):
                return {"ran": False, "backoff": True}

        kernel_path, profile_path = _legacy_paths()
        if not _legacy_sources_configured():
            # 不缓存"现在还没有旧库"：会话/目标写入会晚于首次访问才建库，
            # 一旦缓存就永远看不到这些记忆（换机拷贝目录后尤其明显）。
            return {"ran": False, "reason": "legacy_store_not_configured"}
        has_kernel = os.path.exists(kernel_path)
        has_profile = os.path.exists(profile_path)
        if not has_kernel and not has_profile:
            return {"ran": False, "reason": "no_legacy_store"}

        marker = _raw_connect()
        try:
            row = marker.execute(
                "SELECT completed_at, details FROM account_memory_migrations "
                "WHERE name = ?",
                (_MIGRATION_NAME,),
            ).fetchone()
        finally:
            marker.close()
        if row is not None and not force:
            try:
                details = json.loads(row[1] or "{}")
            except Exception:  # noqa: BLE001
                details = {}
            # 一次性标记会让"迁移之后才写进内核库"的记忆永远看不见
            # （会话收尾、目标跑完都晚于首次访问）。按内核行数判断是否真有新料。
            kernel_rows = None
            if has_kernel:
                try:
                    probe = connect_sqlite_readonly(kernel_path, timeout=10)
                    try:
                        if _has_table(probe, "memory_entries"):
                            kernel_rows = int(
                                probe.execute(
                                    "SELECT COUNT(*) FROM memory_entries"
                                ).fetchone()[0]
                            )
                    finally:
                        probe.close()
                except sqlite3.Error:
                    kernel_rows = None
            if kernel_rows is not None and kernel_rows <= int(
                details.get("kernel_entries", -1)
            ):
                _migration_done_paths.add(path)
                return {"ran": False, "already": True, "details": details}

        report: Dict[str, Any] = {
            "ran": True,
            "ttl_refreshed": 0,
            "sources": {
                "memory_store": kernel_path if has_kernel else "",
                "personal_context": profile_path if has_profile else "",
            },
        }
        result = _CopyResult()
        target = _raw_connect()
        try:
            if has_kernel:
                source = connect_sqlite(kernel_path, timeout=10)
                try:
                    if _has_table(source, "memory_entries"):
                        report["ttl_refreshed"] = _refresh_expired(
                            source, _legacy_ttl_days()
                        )
                        source.commit()
                        kernel_result = _copy_kernel_entries(
                            source, target, _known_principals()
                        )
                        result.merge(kernel_result)
                        report["entries"] = kernel_result.imported_rows
                        report["kernel_entries"] = int(
                            source.execute(
                                "SELECT COUNT(*) FROM memory_entries"
                            ).fetchone()[0]
                        )
                finally:
                    source.close()
            if has_profile:
                profile = connect_sqlite_readonly(profile_path, timeout=10)
                try:
                    profile_result = _copy_personal_context(profile, target)
                    result.merge(profile_result)
                    report["profile_entries"] = profile_result.imported_rows
                finally:
                    profile.close()
            # 逐行去向账：源行数 = 导入 + 合并进已有条目 + 隔离区 + 真丢失。
            # ``count_conserved`` 只看"导入 + 跳过 == 源"，账平了但跳过可能是
            # 丢弃；这里改成 ``rows_accounted`` + ``lost_rows``，并单列
            # ``merged_rows`` / ``quarantined_rows`` / ``skip_reasons``。
            report["source_rows"] = result.source_rows
            report["imported_rows"] = result.imported_rows
            report["merged_rows"] = result.merged_rows
            report["quarantined_rows"] = result.quarantined_rows
            report["lost_rows"] = result.lost_rows
            report["rows_accounted"] = result.source_rows == (
                result.imported_rows
                + result.merged_rows
                + result.quarantined_rows
            )
            report["skip_reasons"] = dict(result.skip_reasons)
            report["merged_into"] = list(result.merged_into)
            report["merged_into_truncated"] = (
                result.merged_rows > len(result.merged_into)
            )
            # 目标侧真实计数：记忆表里的迁移行 + 隔离区里的源行。
            report["target_legacy_rows"] = int(
                target.execute(
                    "SELECT COUNT(*) FROM account_memory_entries "
                    "WHERE source LIKE 'legacy:%'"
                ).fetchone()[0]
            )
            report["quarantine_rows"] = int(
                target.execute(
                    "SELECT COUNT(*) FROM account_memory_quarantine"
                ).fetchone()[0]
            )
            report["preserved_rows"] = (
                report["target_legacy_rows"] + report["quarantine_rows"]
            )
            # 无法判定归属、落到 __unassigned__ 的行数（根账号可查详情）。
            report["unassigned_rows"] = int(
                target.execute(
                    "SELECT COUNT(*) FROM account_memory_entries "
                    "WHERE owner = ? AND source LIKE 'legacy:%'",
                    (_UNASSIGNED_OWNER,),
                ).fetchone()[0]
            )
            target.execute(
                "INSERT OR REPLACE INTO account_memory_migrations "
                "(name, completed_at, details) VALUES (?, ?, ?)",
                (
                    _MIGRATION_NAME,
                    _now_iso(),
                    json.dumps(report, ensure_ascii=False),
                ),
            )
            target.commit()
        except Exception:
            target.rollback()
            _migration_backoff[path] = time.monotonic() + 30
            raise
        finally:
            target.close()

        _migration_done_paths.add(path)
        logger.info(
            "legacy memory migrated: source_rows=%s imported=%s merged=%s "
            "quarantined=%s lost=%s ttl_refreshed=%s profile_imported=%s "
            "unassigned=%s",
            report.get("source_rows"),
            report.get("imported_rows"),
            report.get("merged_rows"),
            report.get("quarantined_rows"),
            report.get("lost_rows"),
            report["ttl_refreshed"],
            report.get("profile_entries"),
            report.get("unassigned_rows"),
        )
        return report


# ─── 对话召回：与 entries API 同源（验收 D2） ─────────────────────
# 聊天记忆工具与每轮上下文注入都必须读这张表：API 存得进、对话里
# 用不上等于没记住。召回口径与 a3s.recall_with_corrections 一致：
# 纠正条目优先、被纠正划掉的旧说法不出现；相关性用确定性词项打分
# （整句包含 +10，共享词项计数），不走 embedding。


def _entry_is_superseded(entry: Dict[str, Any]) -> bool:
    # Shadow spellings of the marker are the marker
    # (recall-check: fullwidth superseded-by rode recall).
    return any(
        recall_fold(tag).startswith("superseded-by:")
        for tag in judged_str_list(entry.get("tags"))
    )


def _entry_is_correction(entry: Dict[str, Any]) -> bool:
    return recall_fold(entry.get("source")) == "correction" or \
        "correction" in {
            recall_fold(tag)
            for tag in judged_str_list(entry.get("tags"))}


def recall_entries_for_owners(
    owners: Iterable[str],
    query: str,
    *,
    limit: int = 5,
    min_score: int = 3,
    space_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """按相关性召回指定 owner 的记忆条目（对话工具/注入共用）。

    ``owners`` 必须由调用方按账号可见性收敛（self 或主账号 subtree），
    本函数不做越权放宽。查询整句命中正文/标签直接入选；否则共享
    词项数须达到 ``min_score``，避免虚词把无关条目捞进上下文。
    """
    # recall-check 20261228: garbage owners/query/limit/min_score/
    # space never crash, never str()-ify into an identity, and a
    # bare-string owners is ONE owner (never per-character).
    owner_list = judged_recall_owners(owners)
    needle = judged_recall_query(query)
    limit = judged_recall_limit(limit, default=5, cap=1000)
    if type(min_score) is not int:
        min_score = 3
    min_score = min(1000, max(0, min_score))
    if space_id is not None:
        space_id = judged_identity(space_id)
        if space_id is None:
            return []
    if not owner_list or not needle or limit == 0:
        return []
    entries = _query_entries(owner_list, "", space_id=space_id)
    folded_needle = recall_fold(needle)
    scored: List[Tuple[int, int, str, Dict[str, Any]]] = []
    seen_ids = set()
    for entry in entries[:10000]:
        if type(entry) is not dict or entry.get("id") in seen_ids:
            continue
        seen_ids.add(entry.get("id"))
        if _entry_is_superseded(entry):
            continue
        hay = " ".join(
            [entry.get("text") if type(entry.get("text")) is str else ""]
            + judged_str_list(entry.get("tags"))
        )
        score = _match_score(needle, hay)
        if folded_needle and folded_needle in recall_fold(hay):
            score += 10
        if score < min_score:
            continue
        scored.append(
            (
                1 if _entry_is_correction(entry) else 0,
                score,
                entry.get("created_at")
                if type(entry.get("created_at")) is str else "",
                entry,
            )
        )
    scored.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    return [item[3] for item in scored[:limit]]
