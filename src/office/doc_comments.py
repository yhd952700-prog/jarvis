"""文档评论存储（B03）：Space 隔离的批注数据层（锚点=页/引文/偏移）。
PDF.js Apache-2.0 / Annotorious BSD-3 为前端渲染层候选（界面排队
单一负责人，本轮不引入）；Hypothesis BSD-2 整服务 F 参考，
不建第二账号体系。无对外发送入口。
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from . import OfficeError, require_space, require_text


def _default_path() -> Path:
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "office-doc-comments.db", env_var="JARVIS_OFFICE_COMMENTS_DB"))


def _validate_anchor(anchor) -> dict:
    if anchor is None:
        return {}
    if not isinstance(anchor, dict):
        raise OfficeError("anchor 必须是对象")
    out = {}
    page = anchor.get("page")
    if page is not None:
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            raise OfficeError("anchor.page 必须是 >=1 的整数")
        out["page"] = page
    start, end = anchor.get("start_offset"), anchor.get("end_offset")
    for key, value in (("start_offset", start), ("end_offset", end)):
        if value is not None:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise OfficeError(f"anchor.{key} 必须是非负整数")
            out[key] = value
    if start is not None and end is not None and end < start:
        raise OfficeError("anchor.end_offset 不能小于 start_offset")
    quote = anchor.get("quote")
    if quote is not None:
        out["quote"] = require_text(quote, "anchor.quote", max_len=500)
    return out


class DocCommentStore:
    def __init__(self, path=None) -> None:
        self.path = Path(path) if path else _default_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS doc_comments (
                    id TEXT PRIMARY KEY, space_id TEXT NOT NULL,
                    doc_id TEXT NOT NULL, parent_id TEXT,
                    author TEXT NOT NULL, body TEXT NOT NULL,
                    anchor TEXT NOT NULL DEFAULT '{}',
                    resolved INTEGER NOT NULL DEFAULT 0,
                    resolved_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL)""")

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _out(row) -> dict:
        data = dict(row)
        data["anchor"] = json.loads(data["anchor"] or "{}")
        data["resolved"] = bool(data["resolved"])
        return data

    def add(self, space_id, doc_id, author, body, *, anchor=None,
            parent_id=None) -> dict:
        space = require_space(space_id)
        doc = require_text(doc_id, "doc_id", max_len=200)
        author = require_text(author, "author", max_len=100)
        body = require_text(body, "body")
        anchor = _validate_anchor(anchor)
        comment_id = uuid.uuid4().hex[:16]
        with self._conn() as conn:
            if parent_id:
                row = conn.execute(
                    "SELECT id FROM doc_comments WHERE id=? AND space_id=? "
                    "AND doc_id=?", (parent_id, space, doc)).fetchone()
                if row is None:
                    raise OfficeError("父评论不存在或不在本 Space/文档")
            conn.execute(
                "INSERT INTO doc_comments VALUES (?,?,?,?,?,?,?,?,?,?)",
                (comment_id, space, doc, parent_id or None, author, body,
                 json.dumps(anchor, ensure_ascii=False), 0, "",
                 datetime.now(timezone.utc).isoformat()))
        return self.get(space, comment_id)

    def get(self, space_id, comment_id) -> Optional[dict]:
        space = require_space(space_id)
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM doc_comments WHERE id=? AND space_id=?",
                (comment_id, space)).fetchone()
        return self._out(row) if row else None

    def list(self, space_id, doc_id, *, include_resolved: bool = True) -> List[dict]:
        space = require_space(space_id)
        sql = ("SELECT * FROM doc_comments WHERE space_id=? AND doc_id=?")
        if not include_resolved:
            sql += " AND resolved=0"
        with self._conn() as conn:
            rows = conn.execute(sql + " ORDER BY created_at, id",
                                (space, str(doc_id))).fetchall()
        return [self._out(r) for r in rows]

    def resolve(self, space_id, comment_id, resolved_by) -> bool:
        space = require_space(space_id)
        who = require_text(resolved_by, "resolved_by", max_len=100)
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE doc_comments SET resolved=1, resolved_by=? "
                "WHERE id=? AND space_id=?", (who, comment_id, space))
        return cur.rowcount > 0

    def delete(self, space_id, comment_id) -> bool:
        space = require_space(space_id)
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM doc_comments WHERE id=? AND space_id=?",
                (comment_id, space))
        return cur.rowcount > 0
