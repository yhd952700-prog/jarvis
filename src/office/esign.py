"""电子签名台账（B04）：只记状态，不发送、不签署、不宣称法律效力。
Documenso/OpenSign/LibreSign 均 AGPL-3.0 整包不嵌入（enterprise/ee
禁碰），无宽松许可成熟全栈，只许外部服务隔离 POC（触发：Hughes
明确签署需求+证书/审计链实测）。发送/签署恒审批门：审批引用外部
src/ai/approval 权威，本模块不自批（审批人不得为创建/申请人）；
sent_externally/legally_signed 恒 False，如实标注未接通。
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from . import OfficeError, require_space, require_text

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_TRANSITIONS = {
    "request_approval": ("draft", "pending_approval"),
    "record_approval": ("pending_approval", "approved"),
    "record_external_send": ("approved", "send_recorded"),
    "record_signature": ("send_recorded", "signature_recorded"),
}


def _default_path() -> Path:
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "office-esign.db", env_var="JARVIS_OFFICE_ESIGN_DB"))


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
        space = require_space(space_id)
        if document_bytes is not None:
            digest = hashlib.sha256(bytes(document_bytes)).hexdigest()
        elif document_sha256 and _SHA256.match(str(document_sha256).lower()):
            digest = str(document_sha256).lower()
        else:
            raise OfficeError("必须给 document_bytes 或合法 document_sha256")
        request_id = uuid.uuid4().hex[:16]
        now = datetime.now(timezone.utc).isoformat()
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO esign_requests (id, space_id, title, "
                "document_sha256, signer_name, signer_contact, created_by, "
                "status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (request_id, space, require_text(title, "title", max_len=200),
                 digest, require_text(signer_name, "signer_name", max_len=100),
                 require_text(signer_contact, "signer_contact", max_len=200),
                 require_text(created_by, "created_by", max_len=100),
                 "draft", now, now))
        return self.get(space, request_id)

    def get(self, space_id, request_id) -> Optional[dict]:
        space = require_space(space_id)
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM esign_requests WHERE id=? AND space_id=?",
                (request_id, space)).fetchone()
        return self._out(row) if row else None

    def list(self, space_id) -> List[dict]:
        space = require_space(space_id)
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM esign_requests WHERE space_id=? "
                "ORDER BY created_at, id", (space,)).fetchall()
        return [self._out(r) for r in rows]

    def _advance(self, space_id, request_id, action, **fields) -> dict:
        space = require_space(space_id)
        current = self.get(space, request_id)
        if current is None:
            raise OfficeError("签署请求不存在或不在本 Space")
        expect, target = _TRANSITIONS[action]
        if current["status"] != expect:
            raise OfficeError(
                f"状态 {current['status']} 不能执行 {action}（须先 {expect}）")
        sets = ", ".join(f"{k}=?" for k in fields)
        with self._conn() as conn:
            conn.execute(
                "UPDATE esign_requests SET status=?, updated_at=?"
                + (f", {sets}" if sets else "")
                + " WHERE id=? AND space_id=? AND status=?",
                (target, datetime.now(timezone.utc).isoformat(),
                 *fields.values(), request_id, space, expect))
        return self.get(space, request_id)

    def request_approval(self, space_id, request_id, *, requested_by) -> dict:
        return self._advance(
            space_id, request_id, "request_approval",
            requested_by=require_text(requested_by, "requested_by", max_len=100))

    def record_approval(self, space_id, request_id, *, approver,
                        approval_ref) -> dict:
        approver = require_text(approver, "approver", max_len=100)
        ref = require_text(approval_ref, "approval_ref", max_len=200)
        current = self.get(require_space(space_id), request_id)
        if current is None:
            raise OfficeError("签署请求不存在或不在本 Space")
        if approver in (current["created_by"], current["requested_by"]):
            raise OfficeError("不自批：审批人不得为创建/申请人")
        return self._advance(space_id, request_id, "record_approval",
                             approver=approver, approval_ref=ref)

    def record_external_send(self, space_id, request_id, *, actor) -> dict:
        """记录「已在外部渠道发送」这一事实主张；本模块不发送。"""
        require_text(actor, "actor", max_len=100)
        return self._advance(space_id, request_id, "record_external_send")

    def record_signature(self, space_id, request_id, *, signer_name,
                         evidence_ref) -> dict:
        current = self.get(require_space(space_id), request_id)
        if current is None:
            raise OfficeError("签署请求不存在或不在本 Space")
        if require_text(signer_name, "signer_name", max_len=100) != current["signer_name"]:
            raise OfficeError("签署人与请求指定签署人不符")
        return self._advance(
            space_id, request_id, "record_signature",
            evidence_ref=require_text(evidence_ref, "evidence_ref", max_len=200))
