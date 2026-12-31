"""数据库只读查询守卫薄切片（候选入列技术组）。

判定唯一权威是 TS 核心
``sidecar/src/tech-db-guard-judgement.ts``
（双引擎 317A 真移植，判定形态 Paperclip MIT
validators，IPC ``tech.db_guard``）：SQL 只读门序
（空/多语句/explain 解包/首词/禁关键字/WITH..SELECT）、
space 门、路径包含门、文件存在门、行数/超时钳制、
truncated 判定。此前 Python 判定已删，本模块只做
探针适配：字符串字面量剥离/词提取、路径解析、
SQLite 执行留 Python 数据面；typed facts 进 IPC
（词类别码、布尔、数值），SQL 原文、标识符、路径
与 db 名不进 IPC，拒绝词/db 名本地按索引回填。
信封为调用方真 Space；无效 Space 主张走
global_legacy 信封由 TS 核心裁定旧错误。核心
不可用上抛 fail-closed，绝不本地编造判定。
冷路径（gateway/tech_ops_api 数据库查询端点）。

四重守卫（任一不过即拒绝）：
1. 路径：库文件必须位于 ``base_dir/<space_id>/`` 之内。
2. 语句：单语句、只许 SELECT / WITH…SELECT / EXPLAIN SELECT。
3. 连接：``mode=ro`` URI + ``PRAGMA query_only`` + authorizer。
4. 资源：行数上限（多取一行判 truncated）、进度超时中断。
"""
from __future__ import annotations

import math
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Union
from urllib.parse import quote

from src.common.database_value import db_path_or_none
from src.common.ops_value import (
    judged_count, judged_finite, judged_index)
from src.common.policy_value import DOT_SEGMENTS

MAX_ROWS_CAP = 1000
DEFAULT_MAX_ROWS = 200
DEFAULT_TIMEOUT_S = 5.0

# 探针词表：只有这些类别码进 IPC，其余词一律
# 编码为 other（标识符原文不进 IPC）。
_KNOWN_WORDS = frozenset({
    "explain", "query", "plan", "select", "with",
    "insert", "update", "delete", "drop", "create",
    "alter", "replace", "vacuum", "attach", "detach",
    "pragma", "reindex", "analyze", "truncate",
    "grant", "revoke",
})
_STRING_RE = re.compile(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"")
_WORD_RE = re.compile(r"[a-z_]+")


class DbGuardError(ValueError):
    """查询被守卫拒绝 / 库不可用；消息可直接展示。"""


def _envelope(space_id: Any) -> str:
    space = space_id if isinstance(space_id, str) else ""
    if space.strip() and "/" not in space and "\\" not in space \
            and space not in DOT_SEGMENTS:
        return space
    return "global_legacy"


def query(space_id: str, db_name: str, sql: str, *,
          base_dir: Union[str, Path],
          max_rows: int = DEFAULT_MAX_ROWS,
          timeout_s: float = DEFAULT_TIMEOUT_S) -> Dict[str, Any]:
    """在本 Space 的 SQLite 库上执行只读查询。"""
    from src.dual_engine.tech_db_guard_judgement import (
        DbGuardRefusalError,
        judge,
    )

    # database-check: 垃圾形状中性拒绝，不裸崩、不回吐垃圾。
    if not isinstance(sql, str) or db_path_or_none(db_name) is None \
            or db_path_or_none(base_dir) is None:
        raise DbGuardError("查询参数无效")
    # --- 探针（非判定）：SQL 词/形状事实 ---
    text = sql.strip()
    body = text.rstrip(";").strip()
    scrubbed = _STRING_RE.sub("''", body)
    words = _WORD_RE.findall(scrubbed.lower())
    # --- 探针：路径解析事实（只读） ---
    space = space_id if isinstance(space_id, str) else ""
    space_root = (Path(base_dir) / space).resolve()
    target = (space_root / db_name).resolve()
    # 转换探针：错误延后到判定之后重抛，保旧序
    # （SQL/路径门先于 cap 转换）。
    conv_error = None
    # database-check: str/bool/float cap 与 NaN/inf 超时不再强转
    # 进判定事实；形状错误延后到判定之后重抛，保旧序。
    if isinstance(max_rows, bool) or not isinstance(max_rows, int) \
            or isinstance(timeout_s, bool) \
            or not isinstance(timeout_s, (int, float)) \
            or not math.isfinite(float(timeout_s)):
        conv_error = ValueError("查询上限参数无效")
        rows_value, timeout_value = 0, 0.0
    else:
        rows_value = max_rows
        timeout_value = float(timeout_s)
    facts = {
        "sql_blank": not text,
        "multi_statement": ";" in scrubbed,
        "words": [w if w in _KNOWN_WORDS else "other"
                  for w in words],
        "space_blank": not space.strip(),
        "space_slash": "/" in space,
        "space_backslash": "\\" in space,
        "space_dot": space in DOT_SEGMENTS,
        "path_contained": space_root in target.parents
        or target == space_root,
        "is_file": target.is_file(),
        "max_rows": rows_value,
        "timeout_s": timeout_value,
    }
    try:
        verdict = judge("query_gate", _envelope(space_id), facts)
    except DbGuardRefusalError as exc:
        raise DbGuardError(
            _refusal_text(exc, words, db_name)) from exc
    if conv_error is not None:
        raise conv_error
    stmt = body
    path = target
    # ops-check: verdict 回填全判定（垃圾 cap/超时曾照信）。
    cap = judged_count(
        verdict.get("cap") if isinstance(verdict, dict) else None,
        MAX_ROWS_CAP)
    timeout = judged_finite(
        verdict.get("timeout_s")
        if isinstance(verdict, dict) else None, 0.0, 60.0)
    if cap is None or timeout is None or timeout <= 0:
        raise DbGuardError("判定结果无效")
    deadline = time.monotonic() + timeout

    # database-check: 路径 URI 转义，文件名含 ?/# 不再被解析
    # 成 URI 参数（如 ?mode=rw 冒充读写）。
    con = sqlite3.connect(
        f"file:{quote(str(path))}?mode=ro", uri=True)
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
    result = judge("result_gate", _envelope(space_id),
                   {"fetched": len(rows), "cap": cap})
    row_count = judged_count(
        result.get("row_count")
        if isinstance(result, dict) else None, cap)
    if row_count is None or not isinstance(result, dict) \
            or type(result.get("truncated")) is not bool:
        raise DbGuardError("判定结果无效")
    return {
        "space_id": space_id, "db": db_name, "columns": columns,
        "rows": [list(r) for r in rows[:cap]],
        "row_count": row_count,
        "truncated": result["truncated"],
    }


def _refusal_text(exc: Any, words: list, db_name: str) -> str:
    """拒绝文案本地回填（旧文案逐字）。"""
    reason = exc.reason
    params = exc.params or {}
    if reason == "read_only":
        idx = judged_index(params.get("index"), len(words))
        head = words[idx] if idx is not None else ""
        return f"只许只读查询（SELECT），拒绝: {head}"
    if reason == "forbidden_keyword":
        idx = judged_index(params.get("index"), len(words))
        bad = words[idx] if idx is not None else ""
        return f"只读守卫拒绝关键字: {bad}"
    if reason == "db_missing":
        return f"数据库文件不存在: {db_name}"
    text = str(exc)
    return text[:300] if text else "查询被拒绝"
