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
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from . import OfficeError

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _default_path() -> Path:
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "office-esign.db", env_var="JARVIS_OFFICE_ESIGN_DB"))


def _judge(method, envelope, facts, errors):
    from src.dual_engine.office_esign_judgement import judge

    verdict = judge(method, envelope, facts)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(f"office esign probe {source} failed")
    return verdict


def _gate(method, envelope, phase, facts, errors):
    if errors:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return _judge(method, envelope, {"phase": phase, **facts}, errors)


def _space_gate(method, space_id):
    from src.dual_engine.office_esign_judgement import GLOBAL_SPACE

    errors, space, empty = {}, "", True
    try:
        space = str(space_id or "").strip()
        empty = not space
    except BaseException as exc:
        errors["space_probe"] = exc
    envelope = space if not empty else GLOBAL_SPACE
    verdict = _gate(method, envelope, "space", {"empty": empty}, errors)
    if verdict.get("action") == "refuse_space":
        raise OfficeError("必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _text_gate(method, envelope, value, field, max_len):
    errors, text, empty, too_long = {}, "", True, False
    try:
        text = str(value or "").strip()
        empty = not text
        too_long = len(text) > max_len
    except BaseException as exc:
        errors["text_probe"] = exc
    verdict = _gate(method, envelope, "text",
                    {"empty": empty, "too_long": too_long,
                     "limit": max_len}, errors)
    if verdict.get("action") == "refuse_text_empty":
        raise OfficeError(f"{field} 不能为空")
    if verdict.get("action") == "refuse_text_long":
        raise OfficeError(f"{field} 过长（上限 {max_len}）")
    return text


class ESignStore:
    def __init__(self, path=None) -> None:
        self.path = Path(path) if path else _default_path()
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
    def _out(row) -> dict:
        data = dict(row)
        data["sent_externally"] = False   # 无发送通道，未接通如实标注
        data["legally_signed"] = False    # 只记证据引用，不宣称法律效力
        return data

    def create(self, space_id, title, *, document_bytes=None,
               document_sha256=None, signer_name, signer_contact,
               created_by) -> dict:
        envelope, space = _space_gate("create", space_id)
        errors, digest = {}, ""
        has_bytes = document_bytes is not None
        sha_valid = bool(document_sha256 and _SHA256.match(
            str(document_sha256).lower()))
        try:
            if has_bytes:
                digest = hashlib.sha256(bytes(document_bytes)).hexdigest()
            elif sha_valid:
                digest = str(document_sha256).lower()
        except BaseException as exc:
            errors["sha_probe"] = exc
        verdict = _gate("create", envelope, "sha",
                        {"has_bytes": has_bytes, "sha_valid": sha_valid},
                        errors)
        if verdict.get("action") == "refuse_sha":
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
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM esign_requests WHERE id=? AND space_id=?",
                (request_id, space)).fetchone()
        return self._out(row) if row else None

    def list(self, space_id) -> List[dict]:
        _envelope, space = _space_gate("list", space_id)
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM esign_requests WHERE space_id=? "
                "ORDER BY created_at, id", (space,)).fetchall()
        return [self._out(r) for r in rows]

    def _advance(self, method, space_id, request_id, action, **fields) -> dict:
        envelope, space = _space_gate(method, space_id)
        current = self.get(space, request_id)
        verdict = _gate(method, envelope, "transition",
                        {"transition": action,
                         "exists": current is not None,
                         "status": current["status"] if current else ""},
                        {})
        if verdict.get("action") == "refuse_missing":
            raise OfficeError("签署请求不存在或不在本 Space")
        if verdict.get("action") == "refuse_status":
            raise OfficeError(
                f"状态 {current['status']} 不能执行 {action}"
                f"（须先 {verdict.get('expect')}）")
        sets = ", ".join(f"{k}=?" for k in fields)
        with self._conn() as conn:
            conn.execute(
                "UPDATE esign_requests SET status=?, updated_at=?"
                + (f", {sets}" if sets else "")
                + " WHERE id=? AND space_id=? AND status=?",
                (verdict.get("target"),
                 datetime.now(timezone.utc).isoformat(),
                 *fields.values(), request_id, space,
                 verdict.get("expect")))
        return self.get(space, request_id)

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
        verdict = _gate("record_approval", envelope, "approve",
                        {"exists": current is not None,
                         "is_creator": bool(current) and
                         approver == current["created_by"],
                         "is_requester": bool(current) and
                         approver == current["requested_by"]}, {})
        if verdict.get("action") == "refuse_missing":
            raise OfficeError("签署请求不存在或不在本 Space")
        if verdict.get("action") == "refuse_self_approve":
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
        raw_signer = str(signer_name or "").strip()
        verdict = _gate("record_signature", envelope, "signer",
                        {"exists": current is not None,
                         "matches": bool(current) and
                         raw_signer == current["signer_name"]}, {})
        if verdict.get("action") == "refuse_missing":
            raise OfficeError("签署请求不存在或不在本 Space")
        _text_gate("record_signature", envelope,
                   signer_name, "signer_name", 100)
        if verdict.get("action") == "refuse_signer":
            raise OfficeError("签署人与请求指定签署人不符")
        return self._advance(
            "record_signature", space_id, request_id,
            "record_signature",
            evidence_ref=_text_gate("record_signature", envelope,
                                    evidence_ref, "evidence_ref", 200))
