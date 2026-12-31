"""共享知识库导出授权（E11 §5 第 4 条，Wave 5 D 线）。

规则：共享知识库只有在**原所有者明确授予导出权限**后，被授权方才能
在自己的个人导出里带走；导出文档保留原始所有者、来源与授权记录；
授权在**导出时由服务端检查**（过期/已撤销的授权不生效），不靠界面隐藏。

本模块只存授权记录，不存文档内容：
``knowledge_export_grants(id, owner, grantee, scope_type, document_id,
created_at, expires_at, revoked_at, note)``。
``scope_type`` 为 ``knowledge_all``（该所有者全部知识库文档）或
``knowledge_document``（单篇，document_id 为所有者侧原始 id）。
授权只能由所有者本人创建/撤销；被授权方只能查看自己收到的授权。
"""
from __future__ import annotations

import logging
import os
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from ..common.capability_value import (
    audit_text_or_none, days_or_none, single_line_or_none,
    token_or_none)
from ..common.data_paths import data_store_path
from src.common.sqlite_connection import connect_sqlite
from src.common.iso_time import parse_iso_datetime
from ..kernels.identity import get_identity_manager

logger = logging.getLogger(__name__)

_ENV_DB = "JARVIS_EXPORT_AUTH_DB"

SCOPE_KNOWLEDGE_ALL = "knowledge_all"
SCOPE_KNOWLEDGE_DOCUMENT = "knowledge_document"
GRANT_SCOPES = (SCOPE_KNOWLEDGE_ALL, SCOPE_KNOWLEDGE_DOCUMENT)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS knowledge_export_grants (
    id          TEXT PRIMARY KEY,
    owner       TEXT NOT NULL,
    grantee     TEXT NOT NULL,
    scope_type  TEXT NOT NULL,
    document_id TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL DEFAULT '',
    revoked_at  TEXT NOT NULL DEFAULT '',
    note        TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_grants_grantee
    ON knowledge_export_grants(grantee, revoked_at);
CREATE INDEX IF NOT EXISTS idx_grants_owner
    ON knowledge_export_grants(owner, revoked_at);
"""


def db_path() -> str:
    return data_store_path("export_authorization.sqlite3", env_var=_ENV_DB, workspace=True)


def _connect() -> sqlite3.Connection:
    path = db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = connect_sqlite(str(path), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.executescript(_SCHEMA)
    connection.commit()
    return connection


def _now() -> datetime:
    from src._time import utc_now

    return utc_now()


def _clean_grant(raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Stored-row judgement: garbage rows read as no grant.

    A garbage ``scope_type`` must never fall through to the
    export consumer's else-branch as ``knowledge_all``.
    """
    if type(raw) is not dict:
        return None
    grant_id = token_or_none(raw.get("grant_id"), 256)
    owner = token_or_none(raw.get("owner"), 256)
    grantee = token_or_none(raw.get("grantee"), 256)
    scope_type = raw.get("scope_type")
    if grant_id is None or owner is None or grantee is None \
            or owner == grantee or type(scope_type) is not str \
            or scope_type not in GRANT_SCOPES:
        return None
    document_id = raw.get("document_id")
    if document_id is None:
        document_id = ""
    if type(document_id) is not str:
        return None
    if scope_type == SCOPE_KNOWLEDGE_DOCUMENT:
        document_id = single_line_or_none(document_id, 500)
        if document_id is None:
            return None
    elif document_id:
        return None
    created_at = single_line_or_none(raw.get("created_at"), 128)
    if created_at is None:
        return None
    try:
        created = parse_iso_datetime(created_at)
    except ValueError:
        return None
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    # A grant dated in the future has not been granted yet
    # (grant-check-d); small clock skew is tolerated.
    _current = _now()
    if _current.tzinfo is None:
        _current = _current.replace(tzinfo=timezone.utc)
    if created > _current + timedelta(days=1):
        return None
    expires_at = raw.get("expires_at")
    revoked_at = raw.get("revoked_at")
    if expires_at is None:
        expires_at = ""
    if revoked_at is None:
        revoked_at = ""
    if type(expires_at) is not str or type(revoked_at) is not str:
        return None
    for is_expiry, stamp in ((True, expires_at),
                             (False, revoked_at)):
        if stamp:
            if single_line_or_none(stamp, 128) is None:
                return None
            try:
                parsed = parse_iso_datetime(stamp)
            except ValueError:
                return None
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            if parsed < created:
                return None
            # expiry-check-g: create caps expires_in_days at
            # 3650, but a stored far-future expires_at read as a
            # live, effectively permanent export grant. Empty
            # stays the permanent contract; a dated grant beyond
            # the create window (+1d skew) is malformed.
            if is_expiry \
                    and parsed > created + timedelta(days=3651):
                return None
    note_raw = raw.get("note")
    note = audit_text_or_none("" if note_raw is None else note_raw, 500)
    if note is None:
        return None
    return {
        "grant_id": grant_id, "owner": owner, "grantee": grantee,
        "scope_type": scope_type, "document_id": document_id,
        "created_at": created_at, "expires_at": expires_at,
        "revoked_at": revoked_at, "note": note,
    }


def _row_to_grant(row: sqlite3.Row) -> Optional[Dict[str, Any]]:
    return _clean_grant({
        "grant_id": row["id"], "owner": row["owner"],
        "grantee": row["grantee"], "scope_type": row["scope_type"],
        "document_id": row["document_id"],
        "created_at": row["created_at"], "expires_at": row["expires_at"],
        "revoked_at": row["revoked_at"], "note": row["note"],
    })


def _is_active(grant: Dict[str, Any], now: Optional[datetime] = None) -> bool:
    if type(grant) is not dict:
        return False
    if now is not None and type(now) is not datetime:
        return False
    # Full stored rows are cleaned by _row_to_grant before here;
    # a present-but-garbage scope still never reads as active.
    if "scope_type" in grant and (type(grant.get("scope_type")) is not str
                                  or grant.get("scope_type")
                                  not in GRANT_SCOPES):
        return False
    if grant.get("scope_type") == SCOPE_KNOWLEDGE_DOCUMENT and \
            single_line_or_none(grant.get("document_id"), 500) is None:
        return False
    revoked = grant.get("revoked_at") or ""
    if type(revoked) is not str:
        return False
    if revoked:
        return False
    current = now or _now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    created_raw = grant.get("created_at") or ""
    created = None
    if created_raw:
        if single_line_or_none(created_raw, 128) is None:
            return False
        try:
            created = parse_iso_datetime(created_raw)
        except ValueError:
            return False
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if created > current + timedelta(days=1):
            return False
    expires_raw = grant.get("expires_at") or ""
    if type(expires_raw) is not str:
        return False
    expires = expires_raw.strip()
    if expires:
        try:
            expiry = parse_iso_datetime(expires)
        except ValueError:
            return False
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry <= current:
            return False
        # expiry-check-g: a full row whose dated expiry lies
        # beyond the 3650d create window from its creation is
        # malformed, never permanent (empty expiry above stays
        # the permanent contract; the partial expiry-only face
        # without created_at keeps its documented semantics).
        if created is not None \
                and expiry > created + timedelta(days=3651):
            return False
    return True


def create_grant(
    *,
    owner: str,
    grantee: str,
    scope_type: str,
    document_id: str = "",
    expires_in_days: Optional[int] = None,
    note: str = "",
) -> Dict[str, Any]:
    """所有者授予导出权限。调用方须先核实 owner 确为文档所有者。"""
    owner = token_or_none(owner, 256)
    grantee = token_or_none(grantee, 256)
    if owner is None or grantee is None:
        raise ValueError("owner and grantee are required")
    if owner == grantee:
        raise ValueError("cannot grant export permission to yourself")
    if type(scope_type) is not str or scope_type not in GRANT_SCOPES:
        raise ValueError("unknown grant scope")
    if scope_type == SCOPE_KNOWLEDGE_DOCUMENT:
        document_id = single_line_or_none(document_id, 500)
        if document_id is None:
            raise ValueError("document_id is required for document scope")
    else:
        if document_id:
            raise ValueError("document_id only applies to document scope")
        document_id = ""
    judged_note = audit_text_or_none(note, 500)
    if judged_note is None:
        raise ValueError("note must be bounded text")
    now = _now()
    expires_at = ""
    if expires_in_days is not None:
        days = days_or_none(expires_in_days)
        if days is None:
            raise ValueError("expires_in_days must be between 1 and 3650")
        expires_at = (now + timedelta(days=days)).isoformat()
    grant = {
        "grant_id": str(uuid.uuid4()),
        "owner": owner,
        "grantee": grantee,
        "scope_type": scope_type,
        "document_id": document_id,
        "created_at": now.isoformat(),
        "expires_at": expires_at,
        "revoked_at": "",
        "note": judged_note,
    }
    with _connect() as connection:
        connection.execute(
            "INSERT INTO knowledge_export_grants "
            "(id, owner, grantee, scope_type, document_id, created_at, "
            "expires_at, revoked_at, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                grant["grant_id"], owner, grantee, scope_type, document_id,
                grant["created_at"], expires_at, "", grant["note"],
            ),
        )
        connection.commit()
    get_identity_manager().record_event(
        action="knowledge.export_grant.create",
        actor=owner,
        target=grantee,
        outcome="allowed",
        details={
            "grant_id": grant["grant_id"],
            "scope_type": scope_type,
            "document_id": document_id,
            "expires_at": expires_at,
        },
    )
    return grant


def revoke_grant(*, owner: str, grant_id: str) -> bool:
    """只有原所有者能撤销自己的授权；撤销后导出时检查立即不生效。

    注：不对外承诺"撤销立即生效"于已导出的包——已下载的导出文件
    无法召回；本函数只保证撤销后的新导出不再包含该授权内容。
    """
    owner = token_or_none(owner, 256)
    grant_id = token_or_none(grant_id, 256)
    if owner is None or grant_id is None:
        return False
    with _connect() as connection:
        cursor = connection.execute(
            "UPDATE knowledge_export_grants SET revoked_at = ? "
            "WHERE id = ? AND owner = ? AND revoked_at = ''",
            (_now().isoformat(), grant_id, owner),
        )
        connection.commit()
        changed = cursor.rowcount
    if changed:
        get_identity_manager().record_event(
            action="knowledge.export_grant.revoke",
            actor=owner,
            target=grant_id,
            outcome="allowed",
            details={},
        )
    return bool(changed)


def list_grants(principal: str) -> Dict[str, List[Dict[str, Any]]]:
    """我授出的 + 我收到的授权（含已撤销/过期，如实标注 active）。"""
    principal = token_or_none(principal, 256)
    if principal is None:
        return {"granted": [], "received": []}
    now = _now()
    with _connect() as connection:
        granted_rows = connection.execute(
            "SELECT * FROM knowledge_export_grants WHERE owner = ? "
            "ORDER BY created_at DESC LIMIT 1000",
            (principal,),
        ).fetchall()
        received_rows = connection.execute(
            "SELECT * FROM knowledge_export_grants WHERE grantee = ? "
            "ORDER BY created_at DESC LIMIT 1000",
            (principal,),
        ).fetchall()
    granted = [{**g, "active": _is_active(g, now)}
               for g in (_row_to_grant(r) for r in granted_rows) if g]
    received = [{**g, "active": _is_active(g, now)}
                for g in (_row_to_grant(r) for r in received_rows) if g]
    return {"granted": granted, "received": received}


def active_grants_for(grantee: str) -> List[Dict[str, Any]]:
    """导出时服务端检查的唯一入口：只返回当前有效的授权。"""
    grantee = token_or_none(grantee, 256)
    if grantee is None:
        return []
    now = _now()
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM knowledge_export_grants "
            "WHERE grantee = ? AND revoked_at = '' "
            "ORDER BY created_at LIMIT 1000",
            (grantee,),
        ).fetchall()
    return [g for g in (_row_to_grant(r) for r in rows)
            if g is not None and _is_active(g, now)]


__all__ = [
    "GRANT_SCOPES",
    "SCOPE_KNOWLEDGE_ALL",
    "SCOPE_KNOWLEDGE_DOCUMENT",
    "active_grants_for",
    "create_grant",
    "db_path",
    "list_grants",
    "revoke_grant",
]
