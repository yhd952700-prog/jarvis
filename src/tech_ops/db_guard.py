"""数据库只读查询守卫薄切片（候选入列技术组）。

成熟开源对照：DBeaver Community（Apache-2.0）/ Beekeeper Studio CE
（GPL-3.0）/ pgAdmin（PostgreSQL License）都是完整 GUI 客户端，
内嵌等于第二套界面与连接凭据存储，登记为外部工具候选不内嵌；
既有 duckdb 只读分析（``src.common.analytics_query``）管用量报表，
不管任意库表查询。本切片补的是后端守卫：员工查本 Space 的 SQLite
库时只能读、不能写、不能跨 Space、不能拖垮。

四重守卫（任一不过即拒绝）：
1. 路径：库文件必须位于 ``base_dir/<space_id>/`` 之内（解析后校验，
   ``..`` 与绝对路径逃逸拒绝）——跨 Space 物理隔离。
2. 语句：单语句、只许 SELECT / WITH…SELECT / EXPLAIN SELECT；
   写/DDL/PRAGMA/ATTACH 等关键字出现即拒绝（字符串字面量先剥离）。
3. 连接：``mode=ro`` URI + ``PRAGMA query_only`` + authorizer 拒绝
   一切写动作（纵深防御，语句层漏判也写不进去）。
4. 资源：行数上限（多取一行判 truncated）、进度回调超时中断。
"""
from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Union

MAX_ROWS_CAP = 1000
DEFAULT_MAX_ROWS = 200
DEFAULT_TIMEOUT_S = 5.0

_FORBIDDEN = (
    "insert", "update", "delete", "drop", "create", "alter", "replace",
    "vacuum", "attach", "detach", "pragma", "reindex", "analyze",
    "truncate", "grant", "revoke",
)
_STRING_RE = re.compile(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"")
_WORD_RE = re.compile(r"[a-z_]+")


class DbGuardError(ValueError):
    """查询被守卫拒绝 / 库不可用；消息可直接展示。"""


def _validate_sql(sql: str) -> str:
    text = (sql or "").strip()
    if not text:
        raise DbGuardError("SQL 为空")
    body = text.rstrip(";").strip()
    if ";" in _STRING_RE.sub("''", body):
        raise DbGuardError("只许单条语句")
    scrubbed = _STRING_RE.sub("''", body).lower()
    words = _WORD_RE.findall(scrubbed)
    if not words:
        raise DbGuardError("SQL 为空")
    head = words[0]
    if head == "explain":
        words = words[1:]
        if words and words[0] == "query":
            words = words[1:]
            if words and words[0] == "plan":
                words = words[1:]
        head = words[0] if words else ""
    if head not in ("select", "with"):
        raise DbGuardError(f"只许只读查询（SELECT），拒绝: {head}")
    bad = [w for w in words if w in _FORBIDDEN]
    if bad:
        raise DbGuardError(f"只读守卫拒绝关键字: {bad[0]}")
    if head == "with" and "select" not in words:
        raise DbGuardError("WITH 必须以 SELECT 结尾")
    return body


def _resolve_db(space_id: str, db_name: str,
                base_dir: Union[str, Path]) -> Path:
    if not (space_id or "").strip() or "/" in space_id or "\\" in space_id \
            or space_id in (".", ".."):
        raise DbGuardError("space_id 不合规")
    space_root = (Path(base_dir) / space_id).resolve()
    target = (space_root / db_name).resolve()
    if space_root not in target.parents and target != space_root:
        raise DbGuardError("数据库路径超出本 Space 目录（跨 Space 拒绝）")
    if not target.is_file():
        raise DbGuardError(f"数据库文件不存在: {db_name}")
    return target


def query(space_id: str, db_name: str, sql: str, *,
          base_dir: Union[str, Path],
          max_rows: int = DEFAULT_MAX_ROWS,
          timeout_s: float = DEFAULT_TIMEOUT_S) -> Dict[str, Any]:
    """在本 Space 的 SQLite 库上执行只读查询。"""
    stmt = _validate_sql(sql)
    path = _resolve_db(space_id, db_name, base_dir)
    cap = max(1, min(int(max_rows), MAX_ROWS_CAP))
    deadline = time.monotonic() + max(0.1, float(timeout_s))

    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        con.execute("PRAGMA query_only = ON")

        def _authorizer(action, _p1, _p2, _db, _src):
            write_actions = {
                sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE,
                sqlite3.SQLITE_DELETE, sqlite3.SQLITE_CREATE_TABLE,
                sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_ALTER_TABLE,
                sqlite3.SQLITE_CREATE_INDEX, sqlite3.SQLITE_DROP_INDEX,
                sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH,
                sqlite3.SQLITE_PRAGMA, sqlite3.SQLITE_REINDEX,
                sqlite3.SQLITE_ANALYZE, sqlite3.SQLITE_CREATE_VIEW,
                sqlite3.SQLITE_DROP_VIEW, sqlite3.SQLITE_CREATE_TRIGGER,
                sqlite3.SQLITE_DROP_TRIGGER,
            }
            return (sqlite3.SQLITE_DENY if action in write_actions
                    else sqlite3.SQLITE_OK)

        con.set_authorizer(_authorizer)
        con.set_progress_handler(
            lambda: 1 if time.monotonic() > deadline else 0, 1000)
        try:
            cur = con.execute(stmt)
            columns = [d[0] for d in (cur.description or [])]
            rows = cur.fetchmany(cap + 1)
        except sqlite3.Error as exc:
            raise DbGuardError(f"查询失败: {exc}") from exc
    finally:
        con.close()
    truncated = len(rows) > cap
    return {
        "space_id": space_id, "db": db_name, "columns": columns,
        "rows": [list(r) for r in rows[:cap]],
        "row_count": min(len(rows), cap), "truncated": truncated,
    }
