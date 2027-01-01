"""Company / Space multi-tenancy store.

One company = one independent Space (DB UNIQUE). Bot binds company_id+space_id.
Server-side isolation: every read/write scoped by space; cross-space access
raises IsolationError (anti ID-tampering). Additive only; does not touch V1
tables or APIs.
"""
from __future__ import annotations
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from src.common.sqlite_connection import (
    connect_sqlite, connect_sqlite_readonly)
from ..common.pagination import clamp_limit
from ..common.record_value import (
    record_id_or_none, record_kind_or_none, record_payload_or_none,
    record_row_out)
from ..common.member_value import (
    member_row_out, member_space_id_or_none, required_roles_or_none)
from ..common.principal_names import (
    principal_or_none, principals_or_empty)
from ..common.space_value import (
    area_or_none, auth_space_row_out, binding_row_out, bot_id_or_none,
    company_name_key, company_owner_or_none, company_row_out,
    department_or_none,
    file_map_row_out, legacy_map_row_out, manifest_or_none,
    office_layout_out, office_row_out, ownership_meta_view,
    rel_path_or_none, shadow_key_or_none, space_id_or_none,
    space_name_or_none)
from .roles import SPACE_ADMIN_ROLES, SPACE_ROLES, parse_space_role


class IsolationError(PermissionError):
    pass


# SPACE_ROLES / SPACE_ADMIN_ROLES 唯一真相在 .roles（B-04），
# 此处 import 再导出，旧调用方 `from .store import SPACE_ROLES` 不变。


@dataclass(frozen=True)
class SpaceContext:
    """服务端校验通过的 Space 上下文：principal 在该 Space 的
    membership 角色。只能由 resolve_space_context 构造后信任；
    客户端自报 space_id/role 不构成上下文。Memory 口径：账号级
    global 条目不属于任何 Space（不因 membership 进 Space），
    Space 内可见性仍按该 Space 员工 bot tag 过滤，防跨 Space 泄漏。"""
    space_id: str
    principal_id: str
    role: str
    company_id: str = ""

    def has_role(self, *roles: str) -> bool:
        # Shadow spellings are the same role on both sides
        # (role-check-b); a garbage self role never reads as
        # "any member", and a garbage required role never
        # matches.
        own = parse_space_role(self.role)
        if own is None:
            return False
        if not roles:
            return True
        return own in {parse_space_role(role) for role in roles}

    def require_role(self, *roles: str) -> "SpaceContext":
        if not self.has_role(*roles):
            raise IsolationError("insufficient space role")
        return self


class DuplicateCompanyName(ValueError):
    """同 owner 规范化同名公司已存在（同名语义见 gateway/idempotency.py）。
    存量重复行不建 DB 唯一索引（迁移会失败），应用层锁内查、最早一行为准。"""

    def __init__(self, existing_company_id: str, name: str):
        super().__init__(f"company name already exists: {name}")
        self.existing_company_id = existing_company_id
        self.name = name


def _norm_company_name(name: str) -> str:
    # space-check-b/company-check-b: NBSP/NFD/fullwidth and
    # homoglyph stored spellings are the same company name --
    # judged key from the space authority, so a shadow row
    # cannot bypass the duplicate gate; garbage reads "".
    return company_name_key(name)


#: 办公室布局模板（只含设计，绝不含员工/任务/业务数据）。
OFFICE_TEMPLATES = {
    "default": {"theme_color": "#4f7cff", "scale": 1.0, "cutaway": True,
                "style": "standard", "zones": {"meeting": True, "rest": True, "gallery": True}},
    "compact": {"theme_color": "#2fbf71", "scale": 0.85, "cutaway": True,
                "style": "compact", "zones": {"meeting": True, "rest": True, "gallery": False}},
    "grand": {"theme_color": "#9b59d0", "scale": 1.2, "cutaway": True,
              "style": "grand", "zones": {"meeting": True, "rest": True, "gallery": True}},
}
_OFFICE_LAYOUT_KEYS = {"theme_color", "scale", "cutaway", "style", "zones", "furniture", "view"}
_OFFICE_FORBIDDEN = {"employee", "employees", "bot", "bots", "task", "tasks",
                     "member", "members", "credential", "credentials", "memory", "chat"}


def _office_layout_judge(method, params):
    from src.dual_engine.office_layout import judge

    return judge(method, "", params)


def _judged_office_verdict(verdict, outcomes):
    # company-check: verdict backfill judged exactly; garbage /
    # extra secret keys / unknown outcome never pass as ok.
    if not isinstance(verdict, dict):
        raise ValueError("office layout must be an object")
    if verdict.get("outcome") not in outcomes:
        raise ValueError("office layout must be an object")
    allowed = {"outcome", "index", "order", "fact", "probe"}
    if set(verdict) - allowed:
        raise ValueError("office layout must be an object")
    return verdict


def _num_fact(value):
    import math

    if math.isnan(value):
        return {"kind": "nan"}
    if math.isinf(value):
        return {"kind": "inf", "sign": 1 if value > 0 else -1}
    return {"kind": "finite", "value": value}


def validate_office_layout(layout):
    """布局只许设计字段；员工/任务/凭证等业务数据混入即拒绝。

    判定唯一权威是 TS 核心
    ``sidecar/src/office-layout-judgement.ts``（IPC
    ``office.layout``，dual-engine 137A）；本函数只提取
    typed facts（嵌套键禁止探针与遍历序、顶键已知探针与
    未知键排序序、theme 正则探针、scale 数值、序列化
    长度、转换错误 outcome）并按 verdict 在本地回填键名
    与布局值——布局键名/值原文不进 IPC。核心不可用
    fail-closed 抛错，绝不编造放行、绝不保存。规则顺序
    （嵌套 walk 先于顶键、theme 先于 scale、scale 先于
    大小）与转换错误重放全在 TS 核心，Python 旧判定已删。
    """
    if layout is None:
        verdict = _office_layout_judge("layout", {
            "is_none": True, "is_dict": False, "walk_nodes": [],
            "unknown_error": False, "top_keys": [],
            "unknown_order": [], "unknown_sort_error": False,
            "copy_error": False, "theme_present": False,
            "theme_match": False, "theme_error": False,
            "scale_present": False, "scale_error": False,
            "scale_value": None, "size_error": False,
            "size_length": 0,
        })
        _judged_office_verdict(verdict, {"none"})
        return {}
    if not isinstance(layout, dict):
        _judged_office_verdict(_office_layout_judge("layout", {
            "is_none": False, "is_dict": False, "walk_nodes": [],
            "unknown_error": False, "top_keys": [],
            "unknown_order": [], "unknown_sort_error": False,
            "copy_error": False, "theme_present": False,
            "theme_match": False, "theme_error": False,
            "scale_present": False, "scale_error": False,
            "scale_value": None, "size_error": False,
            "size_length": 0,
        }), {"not_object", "error", "none", "ok", "forbidden",
             "unknown_keys", "bad_theme", "bad_scale_range",
             "too_large"})
        raise ValueError("office layout must be an object")

    errors = {}
    walk_nodes = []
    walk_keys = []

    def walk(v, depth=0):
        # company-check-b: bounded depth/nodes (deep nesting
        # recursed to RecursionError, shared DAG expanded
        # unbounded); shadow spellings of forbidden keys
        # (ZWSP/fullwidth/homoglyph/spaced) are that key, and
        # evil key hooks never run.
        if depth > 64 or len(walk_keys) > 10000:
            errors.setdefault(
                "walk", ValueError("office layout too large"))
            walk_nodes.append({
                "forbidden": False, "error": True,
                "index": len(walk_keys)})
            return False
        if isinstance(v, dict):
            for k, x in dict.items(v):
                index = len(walk_keys)
                walk_keys.append(k)
                if type(k) is str:
                    forbidden = shadow_key_or_none(k) \
                        in _OFFICE_FORBIDDEN
                elif type(k) in (int, float, bool) or k is None:
                    forbidden = False
                else:
                    errors.setdefault("walk", ValueError(
                        "office layout must be an object"))
                    walk_nodes.append({
                        "forbidden": False, "error": True,
                        "index": index})
                    return False
                walk_nodes.append({
                    "forbidden": forbidden, "error": False,
                    "index": index})
                if not walk(x, depth + 1):
                    return False
        elif isinstance(v, list):
            for x in list.__iter__(v):
                if not walk(x, depth + 1):
                    return False
        return True

    try:
        walk(layout)
    except Exception as exc:  # noqa: BLE001 - 遍历错误按旧序重放
        errors.setdefault("walk", exc)
        walk_nodes.append({
            "forbidden": False, "error": True,
            "index": len(walk_keys)})

    top_keys = []
    layout_keys = []
    unknown_order = []
    unknown_sort_error = False
    try:
        layout_keys = list(dict.keys(layout))
        unknown = set(layout) - _OFFICE_LAYOUT_KEYS
        top_keys = [{
            "known": key not in unknown, "index": index}
            for index, key in enumerate(layout_keys)]
        if unknown:
            try:
                ordered = sorted(unknown)
            except Exception as exc:  # noqa: BLE001 - 按旧序重放
                errors.setdefault("unknown_sort", exc)
                unknown_sort_error = True
            else:
                by_id = {id(key): index for index, key
                         in enumerate(layout_keys)}
                unknown_order = [by_id[id(key)] for key in ordered]
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        errors.setdefault("unknown", exc)

    out = None
    try:
        out = dict(dict.items(layout))
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        errors.setdefault("copy", exc)
    source = out if out is not None else layout

    theme_present = False
    theme_match = False
    try:
        tc = source.get("theme_color")
        if tc is not None:
            theme_present = True
            theme_match = type(tc) is str and bool(
                re.fullmatch(r"#[0-9a-fA-F]{6}", tc))
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        theme_present = True
        errors.setdefault("theme", exc)

    scale_present = False
    scale_value = None
    converted_scale = None
    try:
        scale_present = "scale" in source
        if scale_present:
            raw_scale = source["scale"]
            if type(raw_scale) not in (int, float, str, bool) \
                    and raw_scale is not None:
                raise ValueError("office scale out of range 0.7-1.4")
            converted_scale = float(raw_scale)
            scale_value = _num_fact(converted_scale)
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        scale_present = True
        errors.setdefault("scale", exc)

    size_length = 0
    if out is not None and "scale" not in errors \
            and "walk" not in errors:
        sized = dict(out)
        if scale_present:
            sized["scale"] = converted_scale
        try:
            size_length = len(json.dumps(sized))
        except Exception as exc:  # noqa: BLE001 - 按旧序重放
            errors.setdefault("size", exc)

    verdict = _office_layout_judge("layout", {
        "is_none": False, "is_dict": True,
        "walk_nodes": walk_nodes,
        "unknown_error": "unknown" in errors,
        "top_keys": top_keys,
        "unknown_order": unknown_order,
        "unknown_sort_error": unknown_sort_error,
        "copy_error": "copy" in errors,
        "theme_present": theme_present,
        "theme_match": theme_match,
        "theme_error": "theme" in errors,
        "scale_present": scale_present,
        "scale_error": "scale" in errors,
        "scale_value": scale_value,
        "size_error": "size" in errors,
        "size_length": size_length,
    })
    _judged_office_verdict(
        verdict, {"ok", "error", "forbidden", "unknown_keys",
                  "bad_theme", "bad_scale_range", "too_large"})
    outcome = verdict.get("outcome")
    if outcome == "ok":
        result = dict(out)
        if scale_present:
            result["scale"] = converted_scale
        # company-check-b: write face judged like the read face
        # -- secret/split-secret/invisible/deep/evil-subclass
        # layout text landed raw then read back as {} (whole
        # layout lost); refuse before anything is stored and
        # return the cleaned deep copy, never caller aliases.
        cleaned = office_layout_out(result)
        if set(cleaned) != set(result) or any(
                cleaned[key] != result[key] for key in result):
            raise ValueError(
                "office layout must not contain secret or "
                "invisible text")
        return cleaned
    if outcome == "error":
        fact = verdict.get("fact")
        if fact not in errors:
            raise ValueError("office layout must be an object")
        raise errors[fact]
    if outcome == "forbidden":
        index = verdict.get("index")
        if type(index) is not int or not 0 <= index < len(walk_keys) \
                or shadow_key_or_none(walk_keys[index]) \
                not in _OFFICE_FORBIDDEN:
            raise ValueError("office layout must be an object")
        raise ValueError(
            "office layout must not contain "
            f"{walk_keys[index]}")
    if outcome == "unknown_keys":
        order = verdict.get("order")
        if not isinstance(order, list) or not order or any(
                type(i) is not int or not 0 <= i < len(layout_keys)
                or layout_keys[i] in _OFFICE_LAYOUT_KEYS
                for i in order):
            raise ValueError("office layout must be an object")
        ordered = [layout_keys[index] for index in order]
        raise ValueError(f"unknown office layout keys: {ordered}")
    if outcome == "bad_theme":
        raise ValueError("theme_color must be #rrggbb")
    if outcome == "bad_scale_range":
        raise ValueError("office scale out of range 0.7-1.4")
    if outcome == "too_large":
        raise ValueError("office layout too large")
    raise ValueError("office layout must be an object")


def _office_template_probe(template):
    # company-check-b: container templates crashed raw
    # (unhashable) and evil subclass hooks ran; exact str only,
    # anything else is simply an unknown template.
    if type(template) is not str:
        return -1, None
    names = list(OFFICE_TEMPLATES)
    return (names.index(template)
            if template in OFFICE_TEMPLATES else -1), None


def _validate_office_template(template):
    """模板名校验判定同归 TS 核心（dual-engine 137A）。"""
    probe, error = _office_template_probe(template)
    verdict = _office_layout_judge("template_update", {
        "is_none": template is None, "probe": probe,
        "error": error is not None,
    })
    _judged_office_verdict(
        verdict, {"ok", "error", "unknown_template", "none"})
    outcome = verdict.get("outcome")
    if outcome == "error":
        if error is None:
            raise ValueError("unknown office template")
        raise error
    if outcome == "unknown_template":
        raise ValueError("unknown office template")
    if template is not None and (probe < 0 or outcome == "none"):
        raise ValueError("unknown office template")


#: Jarvis 本体固定 id（与 workbench JARVIS_ID 同值）：总负责人，
JARVIS_AGENT_ID = "jarvis"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS companies(
 company_id TEXT PRIMARY KEY, name TEXT NOT NULL, owner TEXT NOT NULL,
 created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS company_spaces(
 space_id TEXT PRIMARY KEY,
 company_id TEXT NOT NULL UNIQUE REFERENCES companies(company_id),
 name TEXT NOT NULL, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS bot_bindings(
 bot_id TEXT PRIMARY KEY,
 company_id TEXT NOT NULL REFERENCES companies(company_id),
 space_id TEXT NOT NULL REFERENCES company_spaces(space_id),
 department TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS idx_bot_space ON bot_bindings(space_id);
CREATE TABLE IF NOT EXISTS space_records(
 record_id TEXT PRIMARY KEY, space_id TEXT NOT NULL, kind TEXT NOT NULL,
 bot_id TEXT NOT NULL DEFAULT '', payload TEXT NOT NULL DEFAULT '',
 created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS idx_rec_space ON space_records(space_id,kind,created_at);
CREATE TABLE IF NOT EXISTS space_audit(
 audit_id TEXT PRIMARY KEY, space_id TEXT NOT NULL, actor TEXT NOT NULL,
 action TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS space_memberships(
 space_id TEXT NOT NULL REFERENCES company_spaces(space_id),
 principal_id TEXT NOT NULL,
 role TEXT NOT NULL DEFAULT 'member'
   CHECK(role IN ('owner','admin','member','viewer')),
 created_at REAL NOT NULL,
 PRIMARY KEY(space_id, principal_id));
CREATE INDEX IF NOT EXISTS idx_membership_principal
 ON space_memberships(principal_id);
CREATE TABLE IF NOT EXISTS company_offices(
 office_id TEXT PRIMARY KEY,
 company_id TEXT NOT NULL UNIQUE REFERENCES companies(company_id),
 space_id TEXT NOT NULL UNIQUE REFERENCES company_spaces(space_id),
 scene_id TEXT NOT NULL, template TEXT NOT NULL DEFAULT 'default',
 layout TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'ready'
   CHECK(status IN ('initializing','ready','failed')),
 version INTEGER NOT NULL DEFAULT 1,
 init_attempts INTEGER NOT NULL DEFAULT 1,
 created_at REAL NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS legacy_space_map(
 legacy_space_id TEXT PRIMARY KEY,
 space_id TEXT NOT NULL REFERENCES company_spaces(space_id),
 company_id TEXT NOT NULL REFERENCES companies(company_id),
 migrated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS file_space_map(
 owner TEXT NOT NULL,
 space_id TEXT NOT NULL,
 area TEXT NOT NULL DEFAULT 'private'
   CHECK(area IN ('private','shared')),
 legacy_rel TEXT NOT NULL,
 new_rel TEXT NOT NULL,
 manifest TEXT NOT NULL DEFAULT '[]',
 migrated_at REAL NOT NULL,
 PRIMARY KEY(owner, space_id, area));
"""


class CompanySpaceStore:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._conn = connect_sqlite(str(self.db_path), check_same_thread=False, timeout=5.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys=ON")
        with self._lock:
            self._conn.executescript(_SCHEMA)
            # 迁移回填（幂等）：存量公司创建者补 owner membership；
            # 已有行 INSERT OR IGNORE 不覆盖既有角色。
            self._conn.execute(
                "INSERT OR IGNORE INTO space_memberships"
                "(space_id,principal_id,role,created_at) "
                "SELECT s.space_id,c.owner,'owner',c.created_at "
                "FROM companies c JOIN company_spaces s "
                "ON s.company_id=c.company_id WHERE c.owner<>''")
            # 存量公司办公室回填（幂等）：每公司一间独立 Office。
            for r in self._conn.execute(
                    "SELECT c.company_id,s.space_id,c.created_at FROM companies c "
                    "JOIN company_spaces s ON s.company_id=c.company_id").fetchall():
                self._insert_office(r["company_id"], r["space_id"], r["created_at"])
            self._conn.commit()

    def close(self):
        # close-check: garbage/None conn crashed; clear ref first.
        from ..common.close_value import close_quietly
        conn, self._conn = getattr(self, "_conn", None), None
        close_quietly(conn)

    def _audit(self, space_id, actor, action, detail=""):
        self._conn.execute("INSERT INTO space_audit VALUES(?,?,?,?,?,?)",
                           (uuid.uuid4().hex, space_id, actor, action, detail, time.time()))

    def _duplicate_company(self, owner, name, exclude_id=""):
        norm = _norm_company_name(name)
        if not norm:
            return None
        for r in self._conn.execute(
                "SELECT company_id,name FROM companies WHERE owner=? "
                "ORDER BY created_at", (owner,)):
            if r["company_id"] != exclude_id and _norm_company_name(r["name"]) == norm:
                return r["company_id"]
        return None

    def _insert_office(self, cid, sid, now, template="default"):
        oid = "of-" + uuid.uuid4().hex[:16]
        layout = dict(OFFICE_TEMPLATES.get(template, OFFICE_TEMPLATES["default"]))
        cur = self._conn.execute(
            "INSERT OR IGNORE INTO company_offices(office_id,company_id,space_id,scene_id,template,layout,status,version,init_attempts,created_at,updated_at) VALUES(?,?,?,?,?,?,?,1,1,?,?)",
            (oid, cid, sid, "scene-" + sid, template,
             json.dumps(layout), "ready", now, now))
        return oid if cur.rowcount else None

    def _office_row(self, company_id):
        company_id = space_id_or_none(company_id)
        if not company_id:
            return None
        r = self._conn.execute(
            "SELECT * FROM company_offices WHERE company_id=?",
            (company_id,)).fetchone()
        if not r:
            return None
        # company-check: strict layout JSON, garbage version /
        # status / secret layout keys never ride raw.
        return office_row_out(dict(r))

    def ensure_office(self, company_id, actor=""):
        """幂等初始化/恢复：已有 Office 原样返回（attempts+1 审计），
        缺失则补建；失败重试走同一入口，绝不重复建第二间。"""
        company_id = space_id_or_none(company_id)
        if not company_id:
            return None
        # company-check-b: garbage/reserved/secret actors audited
        # as "system" (impersonation in the audit trail); refuse
        # like update_office_layout, empty still reads system.
        if actor:
            actor = principal_or_none(actor)
            if actor is None:
                raise ValueError("invalid actor")
        else:
            actor = "system"
        with self._lock:
            r = self._conn.execute(
                "SELECT s.space_id FROM companies c JOIN company_spaces s "
                "ON s.company_id=c.company_id WHERE c.company_id=?",
                (company_id,)).fetchone()
            if not r:
                return None
            sid, now = r["space_id"], time.time()
            existing = self._office_row(company_id)
            try:
                if existing:
                    self._conn.execute(
                        "UPDATE company_offices SET init_attempts=init_attempts+1,"
                        "status='ready',updated_at=? WHERE company_id=?",
                        (now, company_id))
                    self._audit(sid, actor, "office.ensure_replayed",
                                existing["office_id"])
                else:
                    self._insert_office(company_id, sid, now)
                    self._audit(sid, actor, "office.initialized", company_id)
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
            return self._office_row(company_id)

    def get_office(self, company_id):
        return self._office_row(company_id)

    def update_office_layout(self, company_id, layout, expected_version,
                             actor="", template=None):
        """布局保存 CAS：版本不符 raise IsolationError('office_version_conflict')。"""
        # company-check: exact int version only; True/2.9/"3"
        # coercion updated the office, container crashed raw.
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("invalid office version")
        if actor:
            actor = principal_or_none(actor)
            if actor is None:
                raise ValueError("invalid actor")
        else:
            actor = "system"
        layout = validate_office_layout(layout)
        _validate_office_template(template)
        with self._lock:
            cur_office = self._office_row(company_id)
            if not cur_office:
                return None
            merged = {**cur_office["layout"], **layout}
            now = time.time()
            cur = self._conn.execute(
                "UPDATE company_offices SET layout=?,template=COALESCE(?,template),"
                "version=version+1,updated_at=? WHERE company_id=? AND version=?",
                (json.dumps(merged), template, now, company_id,
                 expected_version))
            if not cur.rowcount:
                self._conn.rollback()
                raise IsolationError("office_version_conflict")
            self._audit(cur_office["space_id"], actor, "office.layout_updated",
                        cur_office["office_id"])
            self._conn.commit()
            return self._office_row(company_id)

    def copy_office_template(self, src_company_id, dst_company_id, actor=""):
        """只复制设计模板/布局到目标公司；员工任务数据绝不随行。"""
        src = self._office_row(src_company_id)
        dst = self.ensure_office(dst_company_id, actor)
        if not src or not dst:
            return None
        return self.update_office_layout(
            dst_company_id, validate_office_layout(dict(src["layout"])),
            dst["version"], actor, template=src["template"])

    def create_company(self, name: str, owner: str) -> Dict[str, Any]:
        """Create company + its sole Space atomically.

        同名语义：同 owner 规范化同名唯一，重复 raise
        DuplicateCompanyName（网关 409）；不同 owner 同名合法。
        Idempotency-Key 重放由网关层在进入本函数前短路，不受此限。
        """
        # space-check: bounded single-line name (100k/newline/
        # evil-subclass names refused, hooks never run).
        raw_name = name
        name = space_name_or_none(name) or ""
        # 创建者即 owner membership：空/保留 role:/非字符串 owner
        # 此前建出无主公司或 role:owner 命名空间碰撞成员
        # （add_member 明拒、建公司面漏判，owner-check 2026-12-26）。
        owner = company_owner_or_none(owner)
        if not name:
            # Homoglyph shadow of an existing same-owner company
            # is a duplicate (409), not a missing name: the stored
            # spelling is refused, but the duplicate gate must
            # still see through the fold.
            if owner is not None:
                with self._lock:
                    dup = self._duplicate_company(owner, raw_name)
                if dup:
                    raise DuplicateCompanyName(
                        dup, company_name_key(raw_name))
            raise ValueError("company name required")
        if owner is None:
            raise ValueError("company owner required")
        cid, sid, now = "co-" + uuid.uuid4().hex[:16], "sp-" + uuid.uuid4().hex[:16], time.time()
        with self._lock:
            dup = self._duplicate_company(owner, name)
            if dup:
                raise DuplicateCompanyName(dup, name)
            try:
                self._conn.execute("INSERT INTO companies VALUES(?,?,?,?)", (cid, name, owner, now))
                self._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)", (sid, cid, name, now))
                # 创建者自动 owner membership，与公司/Space 同事务。
                self._conn.execute(
                    "INSERT INTO space_memberships VALUES(?,?,?,?)",
                    (sid, owner, "owner", now))
                oid = self._insert_office(cid, sid, now)
                self._audit(sid, owner, "company.created", name)
                self._audit(sid, owner, "office.initialized", oid or "")
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
        office = self._office_row(cid)
        return {"company_id": cid, "space_id": sid, "name": name, "owner": owner,
                "created_at": now, "office_id": office["office_id"] if office else None,
                "office_status": office["status"] if office else "failed"}

    def list_companies(self, owner: str) -> List[Dict[str, Any]]:
        # membership 为唯一可见性权威（正式包门2）：companies.owner
        # 仅创建者记录，创建者 owner membership 建公司同事务/启动
        # 回填保证存在；membership 被移除后 owner 列不再单独放行。
        rows = self._conn.execute(
            "SELECT c.*,s.space_id FROM companies c JOIN company_spaces s "
            "ON s.company_id=c.company_id WHERE EXISTS("
            "SELECT 1 FROM space_memberships m WHERE m.space_id=s.space_id "
            "AND m.principal_id=?) ORDER BY c.created_at",
            (principal_or_none(owner) or "",)).fetchall()
        # space-check: garbage stored rows skipped fail-closed.
        return [row for row in (company_row_out(dict(r)) for r in rows)
                if row is not None]

    # -- space_memberships: 成员增删查 + SpaceContext 校验 --
    def get_membership(self, space_id: str,
                       principal_id: str) -> Optional[Dict[str, Any]]:
        # member-check-b: judged ids (a list space_id crashed
        # sqlite binding); legacy shadow/reserved/garbage rows
        # read missing fail-closed, never promoted.
        space_id = member_space_id_or_none(space_id)
        principal_id = principal_or_none(principal_id)
        if not space_id or not principal_id:
            return None
        r = self._conn.execute(
            "SELECT * FROM space_memberships WHERE space_id=? "
            "AND principal_id=?",
            (space_id, principal_id)).fetchone()
        return member_row_out(dict(r)) if r else None

    def list_members(self, space_id: str) -> List[Dict[str, Any]]:
        space_id = member_space_id_or_none(space_id)
        if not space_id:
            return []
        out, seen = [], set()
        for r in self._conn.execute(
                "SELECT * FROM space_memberships WHERE space_id=? "
                "ORDER BY created_at, principal_id", (space_id,)):
            row = member_row_out(dict(r))
            if row and row["principal_id"] not in seen:
                seen.add(row["principal_id"])
                out.append(row)
        return out

    def list_memberships(self, principal_id: str) -> List[Dict[str, Any]]:
        principal_id = principal_or_none(principal_id)
        if not principal_id:
            return []
        out = []
        for r in self._conn.execute(
                "SELECT m.*,s.company_id FROM space_memberships m "
                "JOIN company_spaces s ON s.space_id=m.space_id "
                "WHERE m.principal_id=? ORDER BY m.created_at",
                (principal_id,)):
            row = member_row_out(dict(r))
            if row:
                out.append(row)
        return out

    def _require_space_admin(self, space_id: str, actor: str) -> None:
        m = self.get_membership(space_id, actor)
        if not m or m["role"] not in SPACE_ADMIN_ROLES:
            raise IsolationError("space admin role required")

    def _is_space_owner(self, space_id: str, actor: str) -> bool:
        m = self.get_membership(space_id, actor)
        return bool(m and m["role"] == "owner")

    def add_member(self, space_id: str, principal_id: str,
                   role: str = "member",
                   actor: Optional[str] = None) -> Dict[str, Any]:
        """加成员。actor 给定时须为该 Space owner/admin（服务端验）；
        重复 (space_id,principal_id) 由唯一约束拒绝。"""
        # principal 严格判定（principal-check）：非字符串/换行/超长/
        # role: 保留名（Casbin 角色主体命名空间碰撞 P1）一律拒绝落库。
        # member-check-b: space_id/actor 同判定（list space_id 曾绑参
        # 崩、role: actor 曾靠存量保留行过门）；actor 校验与写入同锁，
        # actor 并发被移除后不能再加人。
        space_id = member_space_id_or_none(space_id)
        principal_id = principal_or_none(principal_id) or ""
        role = parse_space_role(role) or ""
        if actor is not None:
            actor = principal_or_none(actor)
            if actor is None:
                raise IsolationError("space admin role required")
        if not principal_id:
            raise ValueError("principal_id required")
        if role not in SPACE_ROLES:
            raise ValueError(f"invalid space role: {role!r}")
        if not space_id:
            raise LookupError("company_or_space_not_found")
        now = time.time()
        with self._lock:
            if not self.get_space(space_id):
                raise LookupError("company_or_space_not_found")
            if actor is not None:
                self._require_space_admin(space_id, actor)
                if role == "owner" and not self._is_space_owner(
                        space_id, actor):
                    raise IsolationError(
                        "only space owner can grant owner role")
            try:
                self._conn.execute(
                    "INSERT INTO space_memberships VALUES(?,?,?,?)",
                    (space_id, principal_id, role, now))
                self._audit(space_id, actor or "system",
                            "member.added", f"{principal_id}:{role}")
                self._conn.commit()
            except sqlite3.IntegrityError:
                self._conn.rollback()
                raise ValueError("membership already exists") from None
        return {"space_id": space_id, "principal_id": principal_id,
                "role": role, "created_at": now}

    def _owner_count(self, space_id: str) -> int:
        # Only canonical owner rows count (legacy 'OWNER' rows are
        # not memberships and must not keep a Space "owned").
        return sum(1 for m in self.list_members(space_id)
                   if m["role"] == "owner")

    def remove_member(self, space_id: str, principal_id: str,
                      actor: Optional[str] = None) -> bool:
        """删成员。actor 给定时须 owner/admin；最后一位 owner
        不可删（防 Space 无主）。不存在返回 False。"""
        space_id = member_space_id_or_none(space_id)
        principal_id = principal_or_none(principal_id)
        if actor is not None:
            actor = principal_or_none(actor)
            if actor is None:
                raise IsolationError("space admin role required")
        if not space_id or not principal_id:
            return False
        # Check-then-delete under one lock: two owners removing
        # each other concurrently must not orphan the Space.
        with self._lock:
            if actor is not None:
                self._require_space_admin(space_id, actor)
            target = self.get_membership(space_id, principal_id)
            if not target:
                return False
            if (target["role"] == "owner" and actor is not None
                    and not self._is_space_owner(space_id, actor)):
                raise IsolationError(
                    "only space owner can remove owner member")
            if target["role"] == "owner" and \
                    self._owner_count(space_id) <= 1:
                raise IsolationError("cannot remove last space owner")
            self._conn.execute(
                "DELETE FROM space_memberships WHERE space_id=? "
                "AND principal_id=?", (space_id, principal_id))
            self._audit(space_id, actor or "system",
                        "member.removed", principal_id)
            self._conn.commit()
        return True

    def set_member_role(self, space_id: str, principal_id: str,
                        role: str,
                        actor: Optional[str] = None) -> Dict[str, Any]:
        space_id = member_space_id_or_none(space_id)
        principal_id = principal_or_none(principal_id)
        role = parse_space_role(role) or ""
        if actor is not None:
            actor = principal_or_none(actor)
            if actor is None:
                raise IsolationError("space admin role required")
        if role not in SPACE_ROLES:
            raise ValueError(f"invalid space role: {role!r}")
        if not space_id or not principal_id:
            raise LookupError("membership not found")
        # Same lock discipline as remove_member (last-owner race).
        with self._lock:
            if actor is not None:
                self._require_space_admin(space_id, actor)
                if (role == "owner" and not self._is_space_owner(
                        space_id, actor)):
                    raise IsolationError(
                        "only space owner can grant owner role")
            target = self.get_membership(space_id, principal_id)
            if not target:
                raise LookupError("membership not found")
            if (target["role"] == "owner" and actor is not None
                    and not self._is_space_owner(space_id, actor)):
                raise IsolationError(
                    "only space owner can change owner member role")
            if target["role"] == "owner" and role != "owner" and \
                    self._owner_count(space_id) <= 1:
                raise IsolationError("cannot demote last space owner")
            self._conn.execute(
                "UPDATE space_memberships SET role=? WHERE space_id=? "
                "AND principal_id=?", (role, space_id, principal_id))
            self._audit(space_id, actor or "system",
                        "member.role", f"{principal_id}:{role}")
            self._conn.commit()
            return self.get_membership(space_id, principal_id)

    def resolve_space_context(
            self, space_id: str, principal_id: str,
            required_roles: Optional[Iterable[str]] = None) -> SpaceContext:
        """服务端验 membership 构造 SpaceContext：Space 不存在、
        非成员（跨 Space）、角色不足一律 IsolationError 拒绝。

        放行/拒绝由 PyCasbin RBAC-with-domains（domain=space_id，
        policy 由 space_memberships 派生、单一权威不双写）与
        membership 直判双判取交集定版（B-03 影子/env 回滚已删）。
        判定缺包/异常 fail-closed 拒绝，绝不
        fail-open。SpaceContext 的 role/company 仍取 membership
        行；Casbin 放行但无 membership 行（派生关系下不应发生）
        同样 fail-closed 拒绝。root 等效 owner 例外在网关
        space_guard.require_space_context、jarvis 本体例外在
        bind_bot/assert_bot_in_space，均不在本函数、语义不变。"""
        # member-check-b: judged ids; a bare-string required_roles
        # is ONE role (was iterated per character and refused the
        # owner); specified-but-all-invalid denies, never widens.
        space_id = member_space_id_or_none(space_id) or ""
        principal_id = principal_or_none(principal_id) or ""
        required_roles = required_roles_or_none(required_roles)
        sp = self.get_space(space_id) if space_id else None
        m = (self.get_membership(space_id, principal_id)
             if sp and principal_id else None)
        membership_allow = bool(sp and m) and (
            required_roles is None or m["role"] in required_roles)
        from .casbin_decision import CasbinDecisionError, decide_space_access
        try:
            allow = decide_space_access(
                self, space_id, principal_id, required_roles,
                SPACE_ROLES, membership_allow)
        except CasbinDecisionError:
            raise IsolationError(
                "space authorization unavailable") from None
        if allow and sp and m:
            return SpaceContext(space_id=space_id,
                                principal_id=principal_id,
                                role=m["role"],
                                company_id=sp["company_id"])
        if sp and m:
            raise IsolationError("insufficient space role")
        raise IsolationError("not a member of this space")

    def space_of_company(self, company_id: str) -> Optional[str]:
        company_id = space_id_or_none(company_id)
        if not company_id:
            return None
        r = self._conn.execute("SELECT space_id FROM company_spaces WHERE company_id=?", (company_id,)).fetchone()
        return space_id_or_none(r["space_id"]) if r else None

    def bind_bot(self, bot_id: str, company_id: str, department: str = "") -> Dict[str, Any]:
        # company-check: judged bot/department; container crashed
        # binding, evil hooks threw secret, 100k department landed.
        bot_id = bot_id_or_none(bot_id)
        department = department_or_none(department)
        if bot_id is None or department is None:
            raise ValueError("invalid bot binding")
        if bot_id == JARVIS_AGENT_ID:
            # 本体归属=全部空间，绝不钉进单一 Space（钉单边会让
            # bots_in_space/space 员工集把本体误作单 Space 成员）。
            raise IsolationError(
                "jarvis belongs to all spaces and cannot be bound to one")
        company_id = space_id_or_none(company_id)
        sid = self.space_of_company(company_id) if company_id else None
        if not sid:
            raise IsolationError("company not found")
        with self._lock:
            self._conn.execute("INSERT OR REPLACE INTO bot_bindings VALUES(?,?,?,?,?)",
                               (bot_id, company_id, sid, department, time.time()))
            self._audit(sid, "system", "bot.bound", bot_id)
            self._conn.commit()
        return {"bot_id": bot_id, "company_id": company_id, "space_id": sid, "department": department}

    def bot_binding(self, bot_id: str) -> Optional[Dict[str, Any]]:
        bot_id = bot_id_or_none(bot_id)
        if not bot_id:
            return None
        r = self._conn.execute("SELECT * FROM bot_bindings WHERE bot_id=?", (bot_id,)).fetchone()
        return binding_row_out(dict(r)) if r else None

    def bots_in_space(self, space_id: str) -> List[Dict[str, Any]]:
        space_id = space_id_or_none(space_id)
        if not space_id:
            return []
        return [row for row in (binding_row_out(dict(r))
                for r in self._conn.execute(
                    "SELECT * FROM bot_bindings WHERE space_id=? "
                    "ORDER BY created_at", (space_id,)).fetchall())
                if row is not None]

    def assert_bot_in_space(self, bot_id: str, space_id: str) -> Dict[str, Any]:
        bot_id = bot_id_or_none(bot_id)
        space_id = space_id_or_none(space_id)
        if not bot_id or not space_id:
            raise IsolationError("bot does not belong to this space")
        if bot_id == JARVIS_AGENT_ID:
            # 本体=全部空间：Space 真实存在即可归属；不存在仍拒绝，
            # 不借本体名义往假 Space 写。调用方的 owners/可见性
            # 校验不变，本体不绕隔离。
            if not self.get_space(space_id):
                raise IsolationError("bot does not belong to this space")
            return {"bot_id": JARVIS_AGENT_ID, "company_id": "",
                    "space_id": space_id, "department": ""}
        b = self.bot_binding(bot_id)
        if not b or b["space_id"] != space_id:
            raise IsolationError("bot does not belong to this space")
        return b

    def add_record(self, space_id: str, kind: str, payload: str, bot_id: str = "") -> str:
        # record-check: kind/payload/bot_id judged by the single
        # record authority before anything lands; a newline kind
        # must never reach the audit action interpolation.
        space_id = record_id_or_none(space_id)
        kind = record_kind_or_none(kind)
        payload = record_payload_or_none(payload)
        bot_id = record_id_or_none(bot_id)
        if not space_id or kind is None or payload is None or bot_id is None:
            raise ValueError("invalid record")
        if not self.get_space(space_id):
            raise LookupError("company_or_space_not_found")
        if bot_id:
            self.assert_bot_in_space(bot_id, space_id)
        rid = uuid.uuid4().hex
        with self._lock:
            self._conn.execute("INSERT INTO space_records VALUES(?,?,?,?,?,?)",
                               (rid, space_id, kind, bot_id, payload, time.time()))
            self._audit(space_id, bot_id or "system", f"record.{kind}", rid)
            self._conn.commit()
        return rid

    def records(self, space_id: str, kind: Optional[str] = None,
                limit: Optional[int] = None) -> List[Dict[str, Any]]:
        space_id = record_id_or_none(space_id)
        if not space_id:
            return []
        if kind is not None and kind != "":
            kind = record_kind_or_none(kind)
            if kind is None:
                return []
        else:
            kind = None
        bound = clamp_limit(limit, default=1000, max_limit=10000)
        if kind:
            rows = self._conn.execute(
                "SELECT * FROM space_records WHERE space_id=? AND kind=? "
                "ORDER BY created_at LIMIT ?", (space_id, kind, bound)).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM space_records WHERE space_id=? "
                "ORDER BY created_at LIMIT ?", (space_id, bound)).fetchall()
        return [record_row_out(dict(r)) for r in rows]

    def update_record_payload(self, record_id, space_id, payload) -> bool:
        """改一条 space_record 的 payload（任务墙状态流转用）；
        record 不在该 Space 返回 False（跨 Space 不可改）。"""
        record_id = record_id_or_none(record_id)
        space_id = record_id_or_none(space_id)
        payload = record_payload_or_none(payload)
        if payload is None:
            raise ValueError("invalid record payload")
        if not record_id or not space_id:
            return False
        with self._lock:
            cur = self._conn.execute(
                "UPDATE space_records SET payload=? "
                "WHERE record_id=? AND space_id=?",
                (payload, record_id, space_id))
            if cur.rowcount:
                self._audit(space_id, "system", "record.updated", record_id)
            self._conn.commit()
            return cur.rowcount > 0

    def delete_record(self, record_id, space_id) -> bool:
        record_id = record_id_or_none(record_id)
        space_id = record_id_or_none(space_id)
        if not record_id or not space_id:
            return False
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM space_records "
                "WHERE record_id=? AND space_id=?",
                (record_id, space_id))
            if cur.rowcount:
                self._audit(space_id, "system", "record.deleted", record_id)
            self._conn.commit()
            return cur.rowcount > 0

    # -- legacy 协作空间 -> 权威 Space 映射（收敛回填，幂等） --
    def get_legacy_map(self, legacy_space_id):
        legacy_space_id = space_id_or_none(legacy_space_id)
        if not legacy_space_id:
            return None
        r = self._conn.execute(
            "SELECT * FROM legacy_space_map WHERE legacy_space_id=?",
            (legacy_space_id,)).fetchone()
        return legacy_map_row_out(dict(r)) if r else None

    def list_legacy_maps(self):
        return [row for row in (legacy_map_row_out(dict(r))
                for r in self._conn.execute(
                    "SELECT * FROM legacy_space_map ORDER BY migrated_at"))
                if row is not None]

    def put_legacy_map(self, legacy_space_id, space_id, company_id):
        """写入映射；已存在返回既有行不覆盖（幂等、首映射为准）。"""
        legacy_space_id = space_id_or_none(legacy_space_id)
        space_id = space_id_or_none(space_id)
        company_id = space_id_or_none(company_id)
        if not legacy_space_id or not space_id or not company_id:
            raise ValueError("invalid legacy space map")
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO legacy_space_map VALUES(?,?,?,?)",
                (legacy_space_id, space_id, company_id, time.time()))
            self._conn.commit()
        return self.get_legacy_map(legacy_space_id)

    def audit(self, space_id: str,
              limit: Optional[int] = None) -> List[Dict[str, Any]]:
        space_id = record_id_or_none(space_id)
        if not space_id:
            return []
        bound = clamp_limit(limit, default=1000, max_limit=10000)
        return [record_row_out(dict(r)) for r in self._conn.execute(
            "SELECT * FROM space_audit WHERE space_id=? "
            "ORDER BY created_at LIMIT ?", (space_id, bound)).fetchall()]

    # -- CRUD / ownership validation (realfix-B gateway wiring) --
    def _owners_membership_role(self, space_id, owners):
        """owners 集合在该 Space 的最高 membership 角色（无=None）。
        owners 沿用既有口径（调用者+子树）；membership 命中任一
        即该 Space 对调用者可见，角色取最高。"""
        # member-check-b: a bare string is ONE principal (owners=
        # 'alice' matched member 'a' character by character).
        owners = sorted(principals_or_empty(owners))
        if not owners:
            return None
        space_id = member_space_id_or_none(space_id)
        if not space_id:
            return None
        q = ",".join("?" * len(owners))
        roles = [r[0] for r in self._conn.execute(
            f"SELECT role FROM space_memberships WHERE space_id=? "
            f"AND principal_id IN ({q})", [space_id, *owners])
            if r[0] in SPACE_ROLES]
        for role in SPACE_ROLES:
            if role in roles:
                return role
        return None

    def _visible_to_owners(self, owner, space_id, owners):
        # membership 唯一权威：owner 列不单独放行（创建者靠其
        # owner membership 可见，root 子树视图靠子树内 owner 的
        # membership 命中）。owners=None 为内部无上下文调用。
        if owners is None:
            return True
        return self._owners_membership_role(space_id, owners) is not None

    def _admin_to_owners(self, owner, space_id, owners):
        # 改名等管理写：owners 内有 owner/admin membership 才可；
        # 创建者被移出 membership 后同样不可，member/viewer 不可。
        # 删公司更严：仅 owner（见 delete_company，P1 两面收敛）。
        return self._owners_membership_role(
            space_id, owners) in SPACE_ADMIN_ROLES

    def _owner_to_owners(self, space_id, owners):
        return self._owners_membership_role(space_id, owners) == "owner"

    def get_company(self, company_id, owners=None):
        company_id = space_id_or_none(company_id)
        if not company_id:
            return None
        r = self._conn.execute("SELECT c.*,s.space_id,s.name AS space_name FROM companies c JOIN company_spaces s ON s.company_id=c.company_id WHERE c.company_id=?", (company_id,)).fetchone()
        if not r:
            return None
        d = company_row_out(dict(r))
        if d is None:
            return None
        if not self._visible_to_owners(d["owner"], d["space_id"], owners):
            return None
        return d

    def get_space(self, space_id, owners=None):
        space_id = space_id_or_none(space_id)
        if not space_id:
            return None
        r = self._conn.execute("SELECT s.*,c.owner,c.name AS company_name FROM company_spaces s JOIN companies c ON c.company_id=s.company_id WHERE s.space_id=?", (space_id,)).fetchone()
        if not r:
            return None
        d = auth_space_row_out(dict(r))
        if d is None:
            return None
        if not self._visible_to_owners(d["owner"], space_id, owners):
            return None
        return d

    def list_spaces(self, owners):
        owners = sorted(principals_or_empty(owners))
        if not owners:
            return []
        q = ",".join("?" * len(owners))
        return [row for row in (auth_space_row_out(dict(r))
                for r in self._conn.execute(
                    f"SELECT s.*,c.owner,c.name AS company_name FROM company_spaces s "
                    f"JOIN companies c ON c.company_id=s.company_id "
                    f"WHERE EXISTS(SELECT 1 FROM "
                    f"space_memberships m WHERE m.space_id=s.space_id "
                    f"AND m.principal_id IN ({q})) ORDER BY s.created_at",
                    list(owners))) if row is not None]

    def rename_company(self, company_id, name, owners):
        name = space_name_or_none(name) or ""
        if not name:
            raise ValueError("company name required")
        comp = self.get_company(company_id, owners)
        if not comp:
            return None
        if not self._admin_to_owners(comp["owner"], comp["space_id"], owners):
            return None
        with self._lock:
            dup = self._duplicate_company(
                comp["owner"], name, exclude_id=comp["company_id"])
            if dup:
                raise DuplicateCompanyName(dup, name)
            self._conn.execute("UPDATE companies SET name=? WHERE company_id=?", (name, comp["company_id"]))
            self._conn.execute("UPDATE company_spaces SET name=? WHERE company_id=?", (name, comp["company_id"]))
            sid = comp["space_id"]
            self._audit(sid, "system", "company.renamed", name)
            self._conn.commit()
        return self.get_company(comp["company_id"], owners)

    def delete_company(self, company_id, owners):
        # 删公司仅 owner（P1 两面收敛：admin 可改名/管普通成员，
        # 不可删公司；root 子树 owners 含真 owner 时仍可删）。
        comp = self.get_company(company_id, owners)
        if not comp:
            return False
        if not self._owner_to_owners(comp["space_id"], owners):
            return False
        sid = comp["space_id"]
        # company-check-b: garbage binding rows list as no bots
        # yet blocked deletion forever; only canonical bindings
        # block, garbage rows cascade with the company below.
        if self.bots_in_space(sid):
            raise IsolationError("company still has bound bots; unbind/delete bots first")
        with self._lock:
            try:
                self._conn.execute("DELETE FROM bot_bindings WHERE space_id=?", (sid,))
                self._conn.execute("DELETE FROM company_offices WHERE space_id=?", (sid,))
                self._conn.execute("DELETE FROM space_records WHERE space_id=?", (sid,))
                self._conn.execute("DELETE FROM legacy_space_map WHERE space_id=?", (sid,))
                # 文件映射随 Space 删行; 磁盘 spaces/<sid>/ 文件区不删
                # (非破坏: 数据保留待人工处置, 不因删公司丢文件)。
                self._conn.execute("DELETE FROM file_space_map WHERE space_id=?", (sid,))
                self._conn.execute("DELETE FROM space_memberships WHERE space_id=?", (sid,))
                # 审计墓碑保留（正式包门2）：删公司不删 space_audit，
                # 追加 company.deleted 后历史审计仍可查（指令审计
                # 不可删底线）；space_id 成为墓碑键，不再解析为活 Space。
                self._audit(sid, comp["owner"], "company.deleted",
                            comp.get("name") or "")
                self._conn.execute("DELETE FROM company_spaces WHERE space_id=?", (sid,))
                self._conn.execute("DELETE FROM companies WHERE company_id=?", (comp["company_id"],))
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
        return True

    def validate_company_space(self, company_id, space_id, owners):
        """Resolve (company_id,space_id) pair; either may be empty.
        Returns dict or None if neither given. Raises IsolationError on
        mismatch/cross-space tampering, LookupError if not found/owned."""
        # space-check: present-but-garbage ids are not found,
        # never a container crash or an evil-hook throw.
        def _judged(value):
            if value is None:
                return ""
            if isinstance(value, str) and not str.__str__(value).strip():
                return ""
            return space_id_or_none(value)
        company_id = _judged(company_id)
        space_id = _judged(space_id)
        if company_id is None or space_id is None:
            raise LookupError("company_or_space_not_found")
        if not company_id and not space_id:
            return None
        if space_id and not company_id:
            sp = self.get_space(space_id, owners)
            if not sp:
                raise LookupError("space not found")
            return {"company_id": sp["company_id"],
                    "space_id": sp["space_id"]}
        comp = self.get_company(company_id, owners)
        if not comp:
            raise LookupError("company not found")
        if space_id and space_id != comp["space_id"]:
            raise IsolationError("space_id does not belong to company_id")
        return {"company_id": comp["company_id"],
                "space_id": comp["space_id"]}

    def all_bindings(self):
        return [row for row in (binding_row_out(dict(r))
                for r in self._conn.execute(
                    "SELECT * FROM bot_bindings ORDER BY created_at"))
                if row is not None]

    def bot_space_map(self):
        """bot_id -> space_id 全量映射（任务/会话存量回填用）。"""
        return {b["bot_id"]: b["space_id"] for b in self.all_bindings()}
    # -- file_space_map: 旧 accounts/<owner> -> spaces/<sid>/... 映射 --
    # 迁移只复制不移动, 映射表是「已迁移」权威标记: 有映射时文件面
    # 私有根切到 spaces/<sid>/accounts/<owner>, 无映射时旧路径兼容读。
    # manifest 记录历次复制的相对路径, 回滚据此回拷/核对, 不删旧数据。

    def get_file_space_map(self, owner, space_id, area="private"):
        owner = "" if type(owner) is str and owner == "" else principal_or_none(owner)
        space_id = space_id_or_none(space_id)
        area = area_or_none(area)
        if owner is None or not space_id or area is None:
            return None
        r = self._conn.execute(
            "SELECT * FROM file_space_map WHERE owner=? AND space_id=? "
            "AND area=?", (owner, space_id, area)).fetchone()
        return file_map_row_out(dict(r)) if r else None

    def put_file_space_map(self, owner, space_id, area, legacy_rel,
                           new_rel, manifest):
        # company-check: judged owner/area/relative paths/manifest;
        # bare-string manifest split per character, traversal
        # paths landed as the migration authority.
        import json as _json
        owner = "" if type(owner) is str and owner == "" else principal_or_none(owner)
        space_id = space_id_or_none(space_id)
        legacy_rel = rel_path_or_none(legacy_rel, allow_empty=True)
        new_rel = rel_path_or_none(new_rel, allow_empty=True)
        manifest = manifest_or_none(manifest)
        area = area_or_none(area)
        if owner is None or not space_id or area is None \
                or legacy_rel is None or new_rel is None \
                or manifest is None:
            raise ValueError("invalid file space map")
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO file_space_map VALUES(?,?,?,?,?,?,?) "
                "ON CONFLICT(owner,space_id,area) DO UPDATE SET "
                "legacy_rel=excluded.legacy_rel, new_rel=excluded.new_rel, "
                "manifest=excluded.manifest, "
                "migrated_at=excluded.migrated_at",
                (owner, space_id, area, legacy_rel, new_rel,
                 _json.dumps(manifest, ensure_ascii=False),
                 now))
            self._audit(space_id, "system", "files.migrated",
                        f"{owner or '(public)'}:{area}")
            self._conn.commit()
        return self.get_file_space_map(owner, space_id, area)

    def list_file_space_maps(self, space_id=None):
        if space_id is not None:
            space_id = space_id_or_none(space_id)
            if not space_id:
                return []
            rows = self._conn.execute(
                "SELECT * FROM file_space_map WHERE space_id=? "
                "ORDER BY owner, area", (space_id,))
        else:
            rows = self._conn.execute(
                "SELECT * FROM file_space_map ORDER BY space_id, owner, area")
        return [row for row in (file_map_row_out(dict(r)) for r in rows)
                if row is not None]

    def delete_file_space_map(self, owner, space_id, area="private"):
        owner = "" if type(owner) is str and owner == "" else principal_or_none(owner)
        space_id = space_id_or_none(space_id)
        area = area_or_none(area)
        if owner is None or not space_id or area is None:
            return False
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM file_space_map WHERE owner=? AND space_id=? "
                "AND area=?", (owner, space_id, area))
            self._conn.commit()
        return cur.rowcount > 0

    def list_all_spaces(self):
        """全部 Space（迁移脚本管理员口径; 网关请求路径不得用它
        做可见性判定, 那必须走 membership/子树）。"""
        return [row for row in (auth_space_row_out(dict(r))
                for r in self._conn.execute(
                    "SELECT s.*,c.owner,c.name AS company_name FROM company_spaces s "
                    "JOIN companies c ON c.company_id=s.company_id "
                    "ORDER BY s.created_at")) if row is not None]

    def unbind_bot(self, bot_id):
        bot_id = bot_id_or_none(bot_id)
        if not bot_id:
            return False
        b = self.bot_binding(bot_id)
        if not b:
            return False
        with self._lock:
            self._conn.execute("DELETE FROM bot_bindings WHERE bot_id=?", (bot_id,))
            self._audit(b["space_id"], "system", "bot.unbound", bot_id)
            self._conn.commit()
        return True


_store = None
_store_lock = threading.Lock()


def _default_db_path():
    explicit = os.environ.get("JARVIS_COMPANY_SPACE_DB")
    if explicit:
        return explicit
    try:
        from src.common.data_paths import resolve_store_path
        return resolve_store_path("company_space.db", Path(__file__).resolve().parents[2] / "data" / "company_space.db", env_var="JARVIS_COMPANY_SPACE_DB")
    except Exception:
        return str(Path(__file__).resolve().parents[2] / "data" / "company_space.db")


def _singleton_for(p: str, *, create: bool):
    """按当前解析路径取单例（调用方持 ``_store_lock``）。

    单例必须与 ``_default_db_path()`` 同步：数据目录/环境变量切换
    （备份导入切实例、测试隔离）后，旧路径单例是另一个实例的库，
    继续返回会把归属校验打到错库（真实 Space 判不存在）。路径
    变了或连接已关就关旧开新；``create=False`` 且新路径无库文件
    时返回 None 且不保留旧单例（绝不为解析副作用建库）。
    """
    global _store
    if _store is not None:
        same = os.path.abspath(str(getattr(_store, "db_path", ""))) \
            == os.path.abspath(p)
        if same and getattr(_store, "_conn", None) is not None:
            return _store
        try:
            _store.close()
        except Exception:
            pass
        _store = None
    if not create and not os.path.exists(p):
        return None
    if create:
        Path(p).parent.mkdir(parents=True, exist_ok=True)
    _store = CompanySpaceStore(p)
    return _store


def get_company_space_store():
    with _store_lock:
        return _singleton_for(_default_db_path(), create=True)


def _store_if_exists():
    """已有单例或 DB 文件已存在才打开；绝不为一次解析副作用建库
    （任务台账/会话库在无公司数据的部署里不应凭空多一个库文件）。"""
    with _store_lock:
        return _singleton_for(_default_db_path(), create=False)


def company_space_store_if_exists():
    """公开版 _store_if_exists: 无公司库返回 None, 绝不为一次
    文件面解析副作用建库（无 Space 部署保持旧账号树口径）。"""
    return _store_if_exists()


def resolve_bot_space(bot_id):
    """员工 -> space_id；无绑定/无公司库返回 None（无主，不进任何 Space）。
    jarvis 本体=全部空间、无单一 space_id，同样返回 None：任务/会话
    不因本体归属被钉进某一个 Space。"""
    bot_id = bot_id_or_none(bot_id)
    if not bot_id or bot_id == JARVIS_AGENT_ID:
        return None
    try:
        store = _store_if_exists()
        if store is None:
            return None
        b = store.bot_binding(bot_id)
        return b["space_id"] if b else None
    except Exception:
        return None


def resolve_space_context(space_id, principal_id, required_roles=None):
    """模块级 SpaceContext 校验：无公司库/非成员/跨 Space/角色
    不足一律 IsolationError（fail-closed，不为校验副作用建库）。"""
    store = _store_if_exists()
    if store is None:
        raise IsolationError("not a member of this space")
    return store.resolve_space_context(space_id, principal_id,
                                       required_roles)


def is_space_member(space_id, principal_id) -> bool:
    """同 Space 成员判定（唯一实现，任务市场独立审查门用）。

    成员 = space_memberships 行（人类 principal）或员工归属该
    Space（bot_bindings 与 workbench bots.space_id 双边一致口径，
    与 assert_ownership_space_exists 同源）；jarvis 本体属全部
    Space，但 Space 必须真实存在。无公司库/空 id/任何异常一律
    False（fail-closed，不为校验副作用建库）。
    """
    space_id = space_id_or_none(space_id) or ""
    principal_id = principal_or_none(principal_id) or ''

    if not space_id or not principal_id:
        return False
    try:
        store = _store_if_exists()
        if store is None or not store.get_space(space_id):
            return False
        if principal_id == JARVIS_AGENT_ID:
            return True
        if store.get_membership(space_id, principal_id):
            return True
        binding = store.bot_binding(principal_id)
        bind_space = (binding or {}).get('space_id') or ''

        exists, bot_space = _workbench_bot_space(principal_id)
        if exists and bot_space and bind_space and bot_space != bind_space:
            return False
        return space_id in {s for s in (bind_space, bot_space) if s}
    except Exception:
        return False


def bot_space_map_if_exists():
    try:
        store = _store_if_exists()
        return store.bot_space_map() if store is not None else {}
    except Exception:
        return {}


def _workbench_bot_space(agent_id):
    """员工行只读查询：返回 (exists, space_id)。权威源 workbench
    bots 表（agent_registry 同口径）；以 mode=ro 打开，绝不建库。
    库/表不存在或读失败按无此员工（fail-closed，不冒底层异常）。
    老库无 space_id 列时 space 为空串，由 bot_bindings 兜底。"""
    try:
        from src.common.data_paths import resolve_store_path
        path = resolve_store_path(
            "workbench.db",
            Path(__file__).resolve().parents[2] / "data" / "workbench.db",
            env_var="JARVIS_WORKBENCH_DB")
    except Exception:
        return False, ""
    if not os.path.isfile(path):
        return False, ""
    try:
        conn = connect_sqlite_readonly(path, timeout=5.0)
        try:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(bots)")}
            if not cols:
                return False, ""
            if "space_id" in cols:
                row = conn.execute(
                    "SELECT space_id FROM bots WHERE id=?",
                    (agent_id,)).fetchone()
                return (row is not None,
                        str(row[0] or "").strip() if row else "")
            row = conn.execute(
                "SELECT 1 FROM bots WHERE id=?", (agent_id,)).fetchone()
            return row is not None, ""
        finally:
            conn.close()
    except sqlite3.Error:
        return False, ""


def assert_ownership_space_exists(meta, owners=None):
    """归属写入校验（space-write-validate + agent-existence）：meta
    为 normalize 后的 dict/None。None（global_legacy 解绑/省略）
    放行；space_id 必须在 company_spaces 真实存在，owners 给定时
    还须属于 owners 之一，否则 LookupError（网关映射中性 404，
    不泄漏存在性）；company_id 给定且与该 Space 所属 company 不
    一致 -> IsolationError（403 space_isolation，与 workbench 配
    对口径一致）。无 company_space DB 文件时不建库、直接判不存
    在——无 Space 的部署不能绑假 Space。

    agent_id 给定时还须员工真实存在且实际所属 Space 与归属
    space_id 一致：不存在/未绑 Space/跨 Space 统一
    LookupError("agent_not_found") 中性 404（与
    space_guard 员工不在该 Space 同形，不泄漏存在性）。例外：
    jarvis 本体归属=全部空间（总负责人，非 Bot 行）——Space
    真实存在、owners 归属与 company 配对校验（上方）通过后，
    本体可配任意 Space 归属，不查 bots 行/单 Space 绑定；但
    条目仍只属写入的那个 Space，读面过滤不变，本体不绕隔离。
    员工
    Space 以 bots.space_id 为准、bot_bindings 兜底 legacy 单边
    行；双边都有且不一致 fail-closed。agent_id 省略不绑员工，
    放行。调用方须在任何 mutation 前调用，拒绝即零落库；保留/
    轮换/解绑路径不走此校验，legacy 行（含旧假 agent_id）不误伤。"""
    if meta is None or (type(meta) is dict and not meta):
        return None
    # company-check-b: evil dict hooks never run and shadow
    # space_id/company_id/agent_id keys refuse instead of
    # reading as no-Space global ownership.
    meta = ownership_meta_view(meta)
    if meta is None:
        raise LookupError("company_or_space_not_found")
    raw_space = meta.get("space_id")
    if raw_space is None or raw_space == "":
        return None
    space_id = space_id_or_none(raw_space)
    if not space_id:
        raise LookupError("company_or_space_not_found")
    store = _store_if_exists()
    space = store.get_space(space_id, owners) if store is not None else None
    if not space:
        raise LookupError("company_or_space_not_found")
    raw_company = meta.get("company_id")
    company_id = space_id_or_none(raw_company) \
        if raw_company not in (None, "") else ""
    if raw_company not in (None, "") and not company_id:
        raise IsolationError("space_id does not belong to company_id")
    if company_id and company_id != space.get("company_id"):
        raise IsolationError("space_id does not belong to company_id")
    raw_agent = meta.get("agent_id")
    agent_id = bot_id_or_none(raw_agent) \
        if raw_agent not in (None, "") else ""
    if raw_agent not in (None, "") and not agent_id:
        raise LookupError("agent_not_found")
    if agent_id and agent_id != JARVIS_AGENT_ID:
        exists, bot_space = _workbench_bot_space(agent_id)
        if not exists:
            raise LookupError("agent_not_found")
        binding = store.bot_binding(agent_id) if store is not None else None
        bind_space = (binding or {}).get('space_id') or ''

        if bot_space and bind_space and bot_space != bind_space:
            raise LookupError("agent_not_found")
        if (bot_space or bind_space) != space_id:
            raise LookupError("agent_not_found")
    return space


def _reset_company_space_store():
    global _store
    with _store_lock:
        if _store is not None:
            try:
                _store.close()
            except Exception:
                pass
        _store = None
