"""电子签名台账（B04）：只记状态，不发送、不签署、不宣称法律效力。
Documenso/OpenSign/LibreSign 均 AGPL-3.0 整包不嵌入（enterprise/ee
禁碰），无宽松许可成熟全栈，只许外部服务隔离 POC（触发：Hughes
明确签署需求+证书/审计链实测）。发送/签署恒审批门：审批引用外部
src/ai/approval 权威，本模块不自批（审批人不得为创建/申请人）；
sent_externally/legally_signed 恒 False，如实标注未接通。

判定唯一权威 TS 核心 sidecar/src/office-esign-judgement.ts
（双引擎 312A，IPC office.esign）：Space/text/sha 门、状态转移表、
不自批、签署人匹配。Python 旧判定已删，本模块只探针适配：
typed facts 进 IPC，标题/签署人/联系方式/引用原文不进 IPC 本地
回填，哈希/sqlite 存储留 Python。核心不可用 fail-closed。
生产调用方 gateway/office_api。

office-check 20261227：入参 exact 形状（容器/evil 子类不
stringify 落库、int document_bytes 不哈希零字节）、verdict
回填 exact 形状+staged facts 对账（篡改 target/垃圾 action
拒绝零写入）、篡改存量行读面不可见不回写不删。形状判定
唯一权威 src/common/office_value.py。
"""
from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from src.common.office_value import (
    ESIGN_TRANSITIONS, LIST_LIMIT, document_digest_or_none,
    esign_row_or_none, esign_store_path_or_none, exact_text,
    row_id_or_none,
    space_id_or_none, verdict_action)

from . import OfficeError

# phase -> {action: exact extra verdict keys}
_ALLOWED = {
    "space": {"proceed": (), "refuse_space": ()},
    "text": {"proceed": ("limit",), "refuse_text_empty": (),
             "refuse_text_long": ("limit",)},
    "sha": {"proceed": (), "refuse_sha": ()},
    "transition": {"proceed": ("expect", "target"),
                   "refuse_missing": (),
                   "refuse_status": ("expect",)},
    "approve": {"proceed": (), "refuse_missing": (),
                "refuse_self_approve": ()},
    "signer": {"proceed": (), "refuse_missing": (),
               "refuse_signer": ()},
}


def _default_path() -> Path:
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "office-esign.db", env_var="JARVIS_OFFICE_ESIGN_DB"))


def _judge(method, envelope, facts, errors):
    from src.dual_engine.office_esign_judgement import judge

    verdict = judge(method, envelope, facts)
    allowed = dict(_ALLOWED[facts["phase"]])
    if errors:
        allowed["raise"] = ("source",)
    action = verdict_action(verdict, allowed)
    if action is None:
        raise TypeError("office esign verdict shape refused")
    if action == "raise":
        source = verdict["source"]
        if type(source) is str and source in errors:
            raise errors[source]
        raise TypeError("office esign probe failed")
    return verdict


def _gate(method, envelope, phase, facts, errors):
    if errors:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return _judge(method, envelope, {"phase": phase, **facts}, errors)


def _space_gate(method, space_id):
    from src.dual_engine.office_esign_judgement import GLOBAL_SPACE

    space = space_id_or_none(space_id)
    envelope = space if space is not None else GLOBAL_SPACE
    verdict = _gate(method, envelope, "space",
                    {"empty": space is None}, {})
    if verdict["action"] != ("proceed" if space is not None
                              else "refuse_space"):
        raise TypeError("office esign verdict facts mismatch")
    if space is None:
        raise OfficeError("必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _text_gate(method, envelope, value, field, max_len):
    text = exact_text(value, max_len, multiline=True)
    # Distinguish empty vs too-long for the legacy messages;
    # garbage shapes read empty (fail-closed, zero echo).
    too_long = (type(value) is str and len(value.strip()) > max_len)
    verdict = _gate(method, envelope, "text",
                    {"empty": text is None and not too_long,
                     "too_long": too_long, "limit": max_len}, {})
    if verdict["action"] == "proceed":
        if text is None or verdict["limit"] != max_len:
            raise TypeError("office esign verdict facts mismatch")
        return text
    if verdict["action"] == "refuse_text_long":
        if verdict["limit"] != max_len:
            raise TypeError("office esign verdict facts mismatch")
        raise OfficeError(f"{field} 过长（上限 {max_len}）")
    raise OfficeError(f"{field} 不能为空")


class ESignStore:
    def __init__(self, path=None) -> None:
        judged = esign_store_path_or_none(path)
        if judged == "":
            raise OfficeError("esign store path shape refused")
        self.path = judged if judged is not None else _default_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS esign_requests (
                    id TEXT PRIMARY KEY, space_id TEXT NOT NULL,
                    title TEXT NOT NULL, document_sha256 TEXT NOT NULL,
                    signer_name TEXT NOT NULL, signer_contact TEXT NOT NULL,
                    created_by TEXT NOT NULL, requested_by TEXT NOT NULL DEFAULT '',
                    approver TEXT NOT NULL DEFAULT '',
                    approval_ref TEXT NOT NULL DEFAULT '',
                    evidence_ref TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL, created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL)""")

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _out(row) -> Optional[dict]:
        return esign_row_or_none(dict(row))

    def create(self, space_id, title, *, document_bytes=None,
               document_sha256=None, signer_name, signer_contact,
               created_by) -> dict:
        envelope, space = _space_gate("create", space_id)
        has_bytes, sha_valid, digest = document_digest_or_none(
            document_bytes, document_sha256)
        verdict = _gate("create", envelope, "sha",
                        {"has_bytes": has_bytes,
                         "sha_valid": sha_valid}, {})
        if verdict["action"] != ("proceed" if digest else "refuse_sha"):
            raise TypeError("office esign verdict facts mismatch")
        if not digest:
            raise OfficeError("必须给 document_bytes 或合法 document_sha256")
        request_id = uuid.uuid4().hex[:16]
        now = datetime.now(timezone.utc).isoformat()
        values = (
            request_id, space,
            _text_gate("create", envelope, title, "title", 200),
            digest,
            _text_gate("create", envelope, signer_name,
                       "signer_name", 100),
            _text_gate("create", envelope, signer_contact,
                       "signer_contact", 200),
            _text_gate("create", envelope, created_by,
                       "created_by", 100),
            "draft", now, now)
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO esign_requests (id, space_id, title, "
                "document_sha256, signer_name, signer_contact, created_by, "
                "status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                values)
        return self.get(space, request_id)

    def get(self, space_id, request_id) -> Optional[dict]:
        _envelope, space = _space_gate("get", space_id)
        rid = row_id_or_none(request_id)
        if rid is None:
            return None
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM esign_requests WHERE id=? AND space_id=?",
                (rid, space)).fetchone()
        return self._out(row) if row else None

    def list(self, space_id) -> List[dict]:
        _envelope, space = _space_gate("list", space_id)
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM esign_requests WHERE space_id=? "
                "ORDER BY created_at, id LIMIT ?",
                (space, LIST_LIMIT)).fetchall()
        judged = [self._out(r) for r in rows]
        return [r for r in judged if r is not None]

    def _advance(self, method, space_id, request_id, action, **fields) -> dict:
        envelope, space = _space_gate(method, space_id)
        current = self.get(space, request_id)
        verdict = _gate(method, envelope, "transition",
                        {"transition": action,
                         "exists": current is not None,
                         "status": current["status"] if current else ""},
                        {})
        expect, target = ESIGN_TRANSITIONS[action]
        if current is None:
            if verdict["action"] != "refuse_missing":
                raise TypeError("office esign verdict facts mismatch")
            raise OfficeError("签署请求不存在或不在本 Space")
        if current["status"] != expect:
            if (verdict["action"] != "refuse_status"
                    or verdict["expect"] != expect):
                raise TypeError("office esign verdict facts mismatch")
            raise OfficeError(
                f"状态 {current['status']} 不能执行 {action}"
                f"（须先 {expect}）")
        if (verdict["action"] != "proceed"
                or verdict["expect"] != expect
                or verdict["target"] != target):
            raise TypeError("office esign verdict facts mismatch")
        sets = ", ".join(f"{k}=?" for k in fields)
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE esign_requests SET status=?, updated_at=?"
                + (f", {sets}" if sets else "")
                + " WHERE id=? AND space_id=? AND status=?",
                (target,
                 datetime.now(timezone.utc).isoformat(),
                 *fields.values(), current["id"], space, expect))
            if cur.rowcount != 1:
                raise OfficeError("签署请求不存在或不在本 Space")
        return self.get(space, current["id"])

    def request_approval(self, space_id, request_id, *, requested_by) -> dict:
        from src.dual_engine.office_esign_judgement import (
            envelope_space_id)
        envelope = envelope_space_id(space_id)
        requested = _text_gate("request_approval", envelope,
                               requested_by, "requested_by", 100)
        return self._advance(
            "request_approval", space_id, request_id,
            "request_approval", requested_by=requested)

    def record_approval(self, space_id, request_id, *, approver,
                        approval_ref) -> dict:
        from src.dual_engine.office_esign_judgement import (
            envelope_space_id)
        envelope = envelope_space_id(space_id)
        approver = _text_gate("record_approval", envelope,
                              approver, "approver", 100)
        ref = _text_gate("record_approval", envelope,
                         approval_ref, "approval_ref", 200)
        _env, space = _space_gate("record_approval", space_id)
        current = self.get(space, request_id)
        is_creator = bool(current) and approver == current["created_by"]
        is_requester = bool(current) and approver == current["requested_by"]
        verdict = _gate("record_approval", envelope, "approve",
                        {"exists": current is not None,
                         "is_creator": is_creator,
                         "is_requester": is_requester}, {})
        expected = ("refuse_missing" if current is None else
                    "refuse_self_approve" if is_creator or is_requester
                    else "proceed")
        if verdict["action"] != expected:
            raise TypeError("office esign verdict facts mismatch")
        if current is None:
            raise OfficeError("签署请求不存在或不在本 Space")
        if expected == "refuse_self_approve":
            raise OfficeError("不自批：审批人不得为创建/申请人")
        return self._advance("record_approval", space_id, request_id,
                             "record_approval",
                             approver=approver, approval_ref=ref)

    def record_external_send(self, space_id, request_id, *, actor) -> dict:
        """记录「已在外部渠道发送」这一事实主张；本模块不发送。"""
        from src.dual_engine.office_esign_judgement import (
            envelope_space_id)
        _text_gate("record_external_send", envelope_space_id(space_id),
                   actor, "actor", 100)
        return self._advance("record_external_send", space_id,
                             request_id, "record_external_send")

    def record_signature(self, space_id, request_id, *, signer_name,
                         evidence_ref) -> dict:
        envelope, space = _space_gate("record_signature", space_id)
        current = self.get(space, request_id)
        raw_signer = exact_text(signer_name, 100, multiline=True)
        matches = bool(current) and raw_signer == current["signer_name"]
        verdict = _gate("record_signature", envelope, "signer",
                        {"exists": current is not None,
                         "matches": matches}, {})
        expected = ("refuse_missing" if current is None else
                    "proceed" if matches else "refuse_signer")
        if verdict["action"] != expected:
            raise TypeError("office esign verdict facts mismatch")
        if current is None:
            raise OfficeError("签署请求不存在或不在本 Space")
        _text_gate("record_signature", envelope,
                   signer_name, "signer_name", 100)
        if expected == "refuse_signer":
            raise OfficeError("签署人与请求指定签署人不符")
        return self._advance(
            "record_signature", space_id, request_id,
            "record_signature",
            evidence_ref=_text_gate("record_signature", envelope,
                                    evidence_ref, "evidence_ref", 200))
