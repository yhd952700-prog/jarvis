"""文档评论存储（B03）：Space 隔离的批注数据层（锚点=页/引文/偏移）。
PDF.js Apache-2.0 / Annotorious BSD-3 为前端渲染层候选（界面排队
单一负责人，本轮不引入）；Hypothesis BSD-2 整服务 F 参考，
不建第二账号体系。无对外发送入口。

判定唯一权威是 TS 核心
``sidecar/src/office-doc-comments-judgement.ts``
（双引擎 214A 真移植，判定形态 Paperclip MIT
validators，IPC ``office.doc_comments``）：space
门、doc/author/body/quote/resolved_by 文本门
（空/超长与各字段上限）、anchor 对象/页码/
起止偏移/顺序/引文门、父评论检查选取与缺失
拒绝、include_resolved 选取、行存在/rowcount
结果门。此前 Python 判定已删，本模块只做
分阶段探针适配保旧序短路：space、doc、author、
body、anchor 类型、page、双偏移取数、start
偏移、end 偏移、偏移顺序、quote 取数与文本、
parent 真值、parent 行。typed facts 进 IPC
（探针结果、文本长度、整数门事实），space/
doc/author/body/quote 原文不进 IPC，值与错误
文案本地回填，SQLite 执行留 Python 数据面。
信封为调用方真 Space；无效 Space 主张走
global_legacy 信封由 TS 核心裁定旧错误。核心
不可用上抛 fail-closed，绝不本地编造判定。
冷路径（gateway/office_api 文档评论端点）。

office-check 20261227：入参 exact 形状（容器/evil
子类不 stringify 落库、anchor 页/偏移有界、
include_resolved 只认真 True、parent/id exact）、
verdict 回填 exact 形状+staged facts 对账（篡改
changed 假成功拒绝并回滚写入）、篡改存量行读面
不可见不回写不删、一行坏不拖垮整表。形状判定
唯一权威 src/common/office_value.py。
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Optional

from src.common.sqlite_connection import connect_sqlite
from src.common.office_value import (
    LIST_LIMIT, MAX_OFFSET, MAX_PAGE, anchor_or_none,
    doc_comment_row_or_none, exact_text, row_id_or_none,
    space_id_or_none, verdict_action)

from . import OfficeError

_ALLOWED = {
    "space": {"proceed": (), "refuse_space": ()},
    "text": {"proceed": (), "refuse_text_empty": (),
             "refuse_text_long": ("limit",)},
    "anchor_kind": {"anchor_empty": (), "proceed": (),
                    "refuse_anchor_object": ()},
    "anchor_page": {"proceed": (), "refuse_page": ()},
    "anchor_offsets_fetch": {"proceed": ()},
    "anchor_offset": {"proceed": (), "refuse_offset": ()},
    "anchor_order": {"proceed": (), "refuse_offset_order": ()},
    "anchor_quote_fetch": {"quote_present": (), "quote_absent": ()},
    "parent": {"check_parent": (), "skip_parent": ()},
    "parent_row": {"proceed": (), "refuse_parent_missing": ()},
    "include_resolved": {"include_all": (), "only_open": ()},
    "list_doc": {"proceed": ()},
    "row_present": {"found": (), "missing": ()},
    "rowcount": {"changed": (), "unchanged": ()},
}
_TEXT_LIMITS = {"doc_id": 200, "author": 100, "body": 4000,
                "anchor.quote": 500, "resolved_by": 100}


def _default_path() -> Path:
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "office-doc-comments.db", env_var="JARVIS_OFFICE_COMMENTS_DB"))


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.office_doc_comments_judgement import judge

    verdict = judge(method, envelope, params)
    allowed = dict(_ALLOWED[params["phase"]])
    if errors:
        allowed["raise"] = ("source",)
    action = verdict_action(verdict, allowed)
    if action is None:
        raise TypeError("office doc-comments verdict shape refused")
    if action == "raise":
        source = verdict["source"]
        if type(source) is str and source in errors:
            raise errors[source]
        raise TypeError("office doc-comments probe failed")
    return verdict


def _expect(verdict, action):
    if verdict["action"] != action:
        raise TypeError("office doc-comments verdict facts mismatch")
    return verdict


def _space_gate(method: str, space_id: Any) -> tuple[str, str]:
    from src.dual_engine.office_doc_comments_judgement import (
        GLOBAL_SPACE)

    space = space_id_or_none(space_id)
    envelope = space if space is not None else GLOBAL_SPACE
    verdict = _judge(
        method, envelope,
        {"phase": "space",
         "space_kind": "ok" if space is not None else "blank",
         "error_source": None}, {})
    _expect(verdict, "proceed" if space is not None else "refuse_space")
    if space is None:
        raise OfficeError("必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _text_gate(method: str, envelope: str, value: Any,
               field: str) -> str:
    limit = _TEXT_LIMITS[field]
    text = exact_text(value, limit, multiline=True)
    length = len(text) if text is not None else (
        len(value.strip()) if type(value) is str and value.strip()
        else None)
    verdict = _judge(
        method, envelope,
        {"phase": "text", "field": field,
         "empty": text is None and length is None,
         "length": length, "error_source": None}, {})
    if text is not None:
        _expect(verdict, "proceed")
        return text
    if length is not None and length > limit:
        _expect(verdict, "refuse_text_long")
        if verdict["limit"] != limit:
            raise TypeError("office doc-comments verdict facts mismatch")
        raise OfficeError(f"{field} 过长（上限 {limit}）")
    _expect(verdict, "refuse_text_empty")
    raise OfficeError(f"{field} 不能为空")


def _int_facts(value: Any, below: int, below_key: str) -> dict[str, Any]:
    facts: dict[str, Any] = {
        "present": value is not None,
        "is_int": None, "is_bool": None, below_key: None}
    if value is None:
        return facts
    facts["is_int"] = type(value) is int
    if facts["is_int"]:
        facts["is_bool"] = False
        facts[below_key] = value < below
    else:
        facts["is_bool"] = type(value) is bool
    return facts


def _anchor_gate(method: str, envelope: str, anchor: Any) -> dict:
    is_none = anchor is None
    is_dict = type(anchor) is dict
    verdict = _judge(
        method, envelope,
        {"phase": "anchor_kind", "is_none": is_none,
         "is_dict": is_dict, "error_source": None}, {})
    _expect(verdict, "anchor_empty" if is_none else
            "proceed" if is_dict else "refuse_anchor_object")
    if is_none:
        return {}
    if not is_dict:
        raise OfficeError("anchor 必须是对象")
    out: dict[str, Any] = {}
    page = anchor.get("page")
    facts = {"phase": "anchor_page", "error_source": None}
    facts.update(_int_facts(page, 1, "below_min"))
    verdict = _judge(method, envelope, facts, {})
    ts_ok = page is None or (type(page) is int and page >= 1)
    _expect(verdict, "proceed" if ts_ok else "refuse_page")
    page_ok = ts_ok and (page is None or page <= MAX_PAGE)
    if not page_ok:
        raise OfficeError("anchor.page 必须是 >=1 的整数")
    if page is not None:
        out["page"] = page
    start = anchor.get("start_offset")
    end = anchor.get("end_offset")
    _expect(_judge(method, envelope,
                   {"phase": "anchor_offsets_fetch",
                    "error_source": None}, {}), "proceed")
    for key, value in (("start_offset", start), ("end_offset", end)):
        facts = {"phase": "anchor_offset", "key": key,
                 "error_source": None}
        facts.update(_int_facts(value, 0, "below_zero"))
        verdict = _judge(method, envelope, facts, {})
        ts_ok = value is None or (type(value) is int and value >= 0)
        _expect(verdict, "proceed" if ts_ok else "refuse_offset")
        ok = ts_ok and (value is None or value <= MAX_OFFSET)
        if not ok:
            raise OfficeError(f"anchor.{key} 必须是非负整数")
        if value is not None:
            out[key] = value
    both = start is not None and end is not None
    lt = bool(end < start) if both else None
    verdict = _judge(
        method, envelope,
        {"phase": "anchor_order", "both_present": both,
         "lt": lt, "error_source": None}, {})
    _expect(verdict, "refuse_offset_order" if lt else "proceed")
    if lt:
        raise OfficeError("anchor.end_offset 不能小于 start_offset")
    quote = anchor.get("quote")
    verdict = _judge(
        method, envelope,
        {"phase": "anchor_quote_fetch", "present": quote is not None,
         "error_source": None}, {})
    _expect(verdict, "quote_present" if quote is not None
            else "quote_absent")
    if quote is not None:
        out["quote"] = _text_gate(method, envelope, quote, "anchor.quote")
    judged = anchor_or_none(out)
    if judged is None:
        raise OfficeError("anchor 形状不合法")
    return judged


class DocCommentStore:
    def __init__(self, path=None) -> None:
        if path is not None and not (type(path) is str or isinstance(path, Path)):
            raise OfficeError("doc-comment store path shape refused")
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
        conn = connect_sqlite(str(self.path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _out(row) -> Optional[dict]:
        return doc_comment_row_or_none(dict(row))

    def add(self, space_id, doc_id, author, body, *, anchor=None,
            parent_id=None) -> dict:
        envelope, space = _space_gate("add", space_id)
        doc = _text_gate("add", envelope, doc_id, "doc_id")
        author = _text_gate("add", envelope, author, "author")
        body = _text_gate("add", envelope, body, "body")
        anchor = _anchor_gate("add", envelope, anchor)
        parent = None
        if parent_id is not None and parent_id != "":
            parent = row_id_or_none(parent_id)
            if parent is None:
                raise OfficeError("父评论不存在或不在本 Space/文档")
        comment_id = uuid.uuid4().hex[:16]
        with self._conn() as conn:
            verdict = _judge(
                "add", envelope,
                {"phase": "parent", "truthy": parent is not None,
                 "error_source": None}, {})
            _expect(verdict, "check_parent" if parent is not None
                    else "skip_parent")
            if parent is not None:
                row = conn.execute(
                    "SELECT id FROM doc_comments WHERE id=? AND space_id=? "
                    "AND doc_id=?", (parent, space, doc)).fetchone()
                verdict = _judge(
                    "add", envelope,
                    {"phase": "parent_row", "found": row is not None,
                     "error_source": None}, {})
                _expect(verdict, "proceed" if row is not None
                        else "refuse_parent_missing")
                if row is None:
                    raise OfficeError("父评论不存在或不在本 Space/文档")
            conn.execute(
                "INSERT INTO doc_comments VALUES (?,?,?,?,?,?,?,?,?,?)",
                (comment_id, space, doc, parent, author, body,
                 json.dumps(anchor, ensure_ascii=False), 0, "",
                 datetime.now(timezone.utc).isoformat()))
        return self.get(space, comment_id)

    def get(self, space_id, comment_id) -> Optional[dict]:
        envelope, space = _space_gate("get", space_id)
        cid = row_id_or_none(comment_id)
        if cid is None:
            return None
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM doc_comments WHERE id=? AND space_id=?",
                (cid, space)).fetchone()
        judged = self._out(row) if row else None
        verdict = _judge(
            "get", envelope,
            {"phase": "row_present", "present": judged is not None,
             "error_source": None}, {})
        _expect(verdict, "found" if judged is not None else "missing")
        return judged

    def list(self, space_id, doc_id, *, include_resolved: bool = True) -> List[dict]:
        envelope, space = _space_gate("list", space_id)
        include = include_resolved is True
        verdict = _judge(
            "list", envelope,
            {"phase": "include_resolved", "truthy": include,
             "error_source": None}, {})
        _expect(verdict, "include_all" if include else "only_open")
        doc = exact_text(doc_id, _TEXT_LIMITS["doc_id"], multiline=True)
        _expect(_judge("list", envelope,
                       {"phase": "list_doc", "error_source": None}, {}),
                "proceed")
        if doc is None:
            return []
        sql = "SELECT * FROM doc_comments WHERE space_id=? AND doc_id=?"
        if not include:
            sql += " AND resolved=0"
        with self._conn() as conn:
            rows = conn.execute(sql + " ORDER BY created_at, id LIMIT ?",
                                (space, doc, LIST_LIMIT)).fetchall()
        judged = [self._out(r) for r in rows]
        return [c for c in judged if c is not None]

    def resolve(self, space_id, comment_id, resolved_by) -> bool:
        envelope, space = _space_gate("resolve", space_id)
        who = _text_gate("resolve", envelope, resolved_by, "resolved_by")
        cid = row_id_or_none(comment_id)
        if cid is None:
            return False
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE doc_comments SET resolved=1, resolved_by=? "
                "WHERE id=? AND space_id=?", (who, cid, space))
            verdict = _judge(
                "resolve", envelope,
                {"phase": "rowcount", "count": cur.rowcount,
                 "error_source": None}, {})
            # Mismatch raises inside the transaction: write rolls back.
            _expect(verdict, "changed" if cur.rowcount else "unchanged")
            return cur.rowcount > 0

    def delete(self, space_id, comment_id) -> bool:
        envelope, space = _space_gate("delete", space_id)
        cid = row_id_or_none(comment_id)
        if cid is None:
            return False
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM doc_comments WHERE id=? AND space_id=?",
                (cid, space))
            verdict = _judge(
                "delete", envelope,
                {"phase": "rowcount", "count": cur.rowcount,
                 "error_source": None}, {})
            _expect(verdict, "changed" if cur.rowcount else "unchanged")
            return cur.rowcount > 0
