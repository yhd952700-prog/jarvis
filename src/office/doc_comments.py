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

怪癖保：文本先 strip 再判空/长，空文本不探
长度；bool 页码/偏移即使是 int 子类也拒绝；
双偏移先全取数再逐个校验（start 先于 end），
顺序门在 quote 取数之前；未知 anchor 键忽略；
parent_id falsy 跳过父检查；探针错误只在旧
判定抛出处按旧序抛。
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Optional

from . import OfficeError


def _default_path() -> Path:
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "office-doc-comments.db", env_var="JARVIS_OFFICE_COMMENTS_DB"))


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.office_doc_comments_judgement import judge

    verdict = judge(method, envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"office doc-comments probe {source} failed "
            "without a captured error")
    return verdict


def _space_gate(method: str, space_id: Any) -> tuple[str, Any]:
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.office_doc_comments_judgement import (
        GLOBAL_SPACE,
    )

    errors: dict[str, BaseException] = {}
    space: Any = ""
    kind = "blank"
    try:
        space = str(space_id or "").strip()
        kind = "ok" if space else "blank"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    envelope = (str.__str__(space)
                if kind == "ok" and isinstance(space, str)
                else GLOBAL_SPACE)
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise OfficeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _text_gate(method: str, envelope: str, value: Any,
               field: str) -> Any:
    """Probe the legacy require_text coercion in
    order (strip, empty bool, length only when
    non-empty); the TS core owns the per-field
    limit and decides empty/too-long."""
    errors: dict[str, BaseException] = {}
    text: Any = ""
    empty = True
    length = None
    try:
        text = str(value or "").strip()
        empty = not text
        if not empty:
            length = len(text)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["text_probe"] = exc
    verdict = _judge(
        method, envelope,
        {"phase": "text", "field": field, "empty": empty,
         "length": length,
         "error_source": "text_probe" if errors else None},
        errors)
    action = verdict.get("action")
    if action == "refuse_text_empty":
        raise OfficeError(f"{field} 不能为空")
    if action == "refuse_text_long":
        raise OfficeError(
            f"{field} 过长（上限 {verdict.get('limit')}）")
    return text


def _int_facts(value: Any, below: int, below_key: str,
               errors: dict[str, BaseException]) -> dict[str, Any]:
    """Probe one legacy integer gate in or-chain
    order: isinstance int, isinstance bool, then
    the floor comparison only when both pass."""
    facts: dict[str, Any] = {
        "present": value is not None,
        "is_int": None, "is_bool": None, below_key: None,
    }
    if value is None:
        return facts
    try:
        facts["is_int"] = isinstance(value, int)
        if facts["is_int"]:
            facts["is_bool"] = isinstance(value, bool)
            if not facts["is_bool"]:
                facts[below_key] = bool(value < below)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["anchor_probe"] = exc
    return facts


def _anchor_gate(method: str, envelope: str, anchor: Any) -> dict:
    """Probe the legacy _validate_anchor sequence;
    the TS core decides every refusal."""
    errors: dict[str, BaseException] = {}
    is_none = anchor is None
    is_dict = False
    if not is_none:
        try:
            is_dict = isinstance(anchor, dict)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["anchor_probe"] = exc
    verdict = _judge(
        method, envelope,
        {"phase": "anchor_kind", "is_none": is_none,
         "is_dict": is_dict,
         "error_source": "anchor_probe" if errors else None},
        errors)
    if verdict.get("action") == "anchor_empty":
        return {}
    if verdict.get("action") == "refuse_anchor_object":
        raise OfficeError("anchor 必须是对象")
    out: dict[str, Any] = {}
    errors = {}
    page = None
    try:
        page = anchor.get("page")
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["anchor_probe"] = exc
    facts = {"phase": "anchor_page",
             "error_source": "anchor_probe" if errors else None}
    if not errors:
        facts.update(_int_facts(page, 1, "below_min", errors))
        if errors:
            facts["error_source"] = "anchor_probe"
    else:
        facts.update({"present": False, "is_int": None,
                      "is_bool": None, "below_min": None})
    verdict = _judge(method, envelope, facts, errors)
    if verdict.get("action") == "refuse_page":
        raise OfficeError("anchor.page 必须是 >=1 的整数")
    if page is not None:
        out["page"] = page
    errors = {}
    start = end = None
    try:
        start = anchor.get("start_offset")
        end = anchor.get("end_offset")
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["anchor_probe"] = exc
    _judge(
        method, envelope,
        {"phase": "anchor_offsets_fetch",
         "error_source": "anchor_probe" if errors else None},
        errors)
    for key, value in (("start_offset", start),
                       ("end_offset", end)):
        errors = {}
        facts = {"phase": "anchor_offset", "key": key,
                 "error_source": None}
        facts.update(_int_facts(value, 0, "below_zero", errors))
        if errors:
            facts["error_source"] = "anchor_probe"
        verdict = _judge(method, envelope, facts, errors)
        if verdict.get("action") == "refuse_offset":
            raise OfficeError(f"anchor.{key} 必须是非负整数")
        if value is not None:
            out[key] = value
    errors = {}
    both = start is not None and end is not None
    lt = None
    if both:
        try:
            lt = bool(end < start)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["anchor_probe"] = exc
    verdict = _judge(
        method, envelope,
        {"phase": "anchor_order", "both_present": both,
         "lt": lt,
         "error_source": "anchor_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_offset_order":
        raise OfficeError(
            "anchor.end_offset 不能小于 start_offset")
    errors = {}
    quote = None
    try:
        quote = anchor.get("quote")
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["anchor_probe"] = exc
    verdict = _judge(
        method, envelope,
        {"phase": "anchor_quote_fetch",
         "present": quote is not None,
         "error_source": "anchor_probe" if errors else None},
        errors)
    if verdict.get("action") == "quote_present":
        out["quote"] = _text_gate(
            method, envelope, quote, "anchor.quote")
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
        envelope, space = _space_gate("add", space_id)
        doc = _text_gate("add", envelope, doc_id, "doc_id")
        author = _text_gate("add", envelope, author, "author")
        body = _text_gate("add", envelope, body, "body")
        anchor = _anchor_gate("add", envelope, anchor)
        comment_id = uuid.uuid4().hex[:16]
        with self._conn() as conn:
            errors: dict[str, BaseException] = {}
            truthy = False
            try:
                truthy = bool(parent_id)
            except BaseException as exc:  # noqa: BLE001
                errors["parent_probe"] = exc
            verdict = _judge(
                "add", envelope,
                {"phase": "parent", "truthy": truthy,
                 "error_source": "parent_probe" if errors else None},
                errors)
            if verdict.get("action") == "check_parent":
                row = conn.execute(
                    "SELECT id FROM doc_comments WHERE id=? AND space_id=? "
                    "AND doc_id=?", (parent_id, space, doc)).fetchone()
                verdict = _judge(
                    "add", envelope,
                    {"phase": "parent_row",
                     "found": row is not None,
                     "error_source": None},
                    {})
                if verdict.get("action") == "refuse_parent_missing":
                    raise OfficeError(
                        "父评论不存在或不在本 Space/文档")
            conn.execute(
                "INSERT INTO doc_comments VALUES (?,?,?,?,?,?,?,?,?,?)",
                (comment_id, space, doc, parent_id or None, author, body,
                 json.dumps(anchor, ensure_ascii=False), 0, "",
                 datetime.now(timezone.utc).isoformat()))
        return self.get(space, comment_id)

    def get(self, space_id, comment_id) -> Optional[dict]:
        envelope, space = _space_gate("get", space_id)
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM doc_comments WHERE id=? AND space_id=?",
                (comment_id, space)).fetchone()
            verdict = _judge(
                "get", envelope,
                {"phase": "row_present", "present": row is not None,
                 "error_source": None},
                {})
            return (self._out(row)
                    if verdict.get("action") == "found" else None)

    def list(self, space_id, doc_id, *, include_resolved: bool = True) -> List[dict]:
        envelope, space = _space_gate("list", space_id)
        sql = ("SELECT * FROM doc_comments WHERE space_id=? AND doc_id=?")
        errors: dict[str, BaseException] = {}
        truthy = True
        try:
            truthy = bool(include_resolved)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["list_probe"] = exc
        verdict = _judge(
            "list", envelope,
            {"phase": "include_resolved", "truthy": truthy,
             "error_source": "list_probe" if errors else None},
            errors)
        if verdict.get("action") == "only_open":
            sql += " AND resolved=0"
        errors = {}
        doc = ""
        try:
            doc = str(doc_id)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["list_probe"] = exc
        _judge(
            "list", envelope,
            {"phase": "list_doc",
             "error_source": "list_probe" if errors else None},
            errors)
        with self._conn() as conn:
            rows = conn.execute(sql + " ORDER BY created_at, id",
                                (space, doc)).fetchall()
        return [self._out(r) for r in rows]

    def resolve(self, space_id, comment_id, resolved_by) -> bool:
        envelope, space = _space_gate("resolve", space_id)
        who = _text_gate(
            "resolve", envelope, resolved_by, "resolved_by")
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE doc_comments SET resolved=1, resolved_by=? "
                "WHERE id=? AND space_id=?", (who, comment_id, space))
            verdict = _judge(
                "resolve", envelope,
                {"phase": "rowcount", "count": cur.rowcount,
                 "error_source": None},
                {})
            return verdict.get("action") == "changed"

    def delete(self, space_id, comment_id) -> bool:
        envelope, space = _space_gate("delete", space_id)
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM doc_comments WHERE id=? AND space_id=?",
                (comment_id, space))
            verdict = _judge(
                "delete", envelope,
                {"phase": "rowcount", "count": cur.rowcount,
                 "error_source": None},
                {})
            return verdict.get("action") == "changed"
