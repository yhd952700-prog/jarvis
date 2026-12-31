"""Persistent, queryable upgrade ledger.

Every check/download/apply/rollback is written to SQLite, so the answer to
"what happened, from which version to which version, and why did it fail?"
survives a process restart. Details are JSON; no secrets are stored.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.sqlite_connection import connect_sqlite
from ..common.ledger_value import (
    MAX_LEDGER_DETAIL_CHARS, ledger_detail_or_none,
    ledger_id_or_none, ledger_label_or_none, ledger_path_or_none,
    ledger_reason_text, ledger_version_or_none,
    stored_detail_or_empty, stored_text_or_empty,
    stored_text_or_none)
from ..common.limit_value import clamped_limit
from ..common.sqlite_no_mmap import apply_no_mmap
from src.common.sqlite_store import SqliteCloseMixin


def _safe_reason(reason):
    """Redact secret-shaped diagnostic text before judging.

    A self-check failure reason carries the startup log tail
    (password=...); refusing the whole ledger record masked
    the real apply error as "ledger field invalid" and lost
    the audit row (ci31-misc).  Redacted text is judged by
    ledger_value as before; still-secret text reads generic.
    """
    if type(reason) is not str:
        return reason
    try:
        from src.common.redaction import redact_text
        cleaned = redact_text(reason)
    except Exception:
        cleaned = reason
    if ledger_reason_text(cleaned) is None:
        return "诊断详情已脱敏（见自检日志）。"
    return cleaned


def _detail_json(detail) -> str:
    if detail is not None and type(detail) is not dict:
        # Shape garbage (list/str/container) is a caller bug and
        # refuses whole (ledger-check-b); only a dict whose
        # *contents* are secret/unjudgeable is dropped below.
        raise ValueError("升级账本 detail 必须是对象。")
    clean = ledger_detail_or_none(detail)
    if clean is None:
        # Secret/unjudgeable detail (self-check log tail) is
        # dropped, never stored and never masks the real
        # apply error by refusing the whole audit row.
        clean = {}
    try:
        payload = json.dumps(clean, ensure_ascii=False, sort_keys=True)
    except (TypeError, ValueError) as exc:
        raise ValueError("升级账本 detail 不可序列化。") from exc
    if len(payload) > MAX_LEDGER_DETAIL_CHARS:
        raise ValueError("升级账本 detail 过大。")
    return payload


_SCHEMA = """
CREATE TABLE IF NOT EXISTS upgrade_records (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    from_version TEXT,
    to_version TEXT,
    reason TEXT,
    detail_json TEXT,
    backup_id TEXT,
    artifact_path TEXT
);
CREATE INDEX IF NOT EXISTS ix_upgrade_records_created
    ON upgrade_records(created_at DESC);
CREATE INDEX IF NOT EXISTS ix_upgrade_records_kind
    ON upgrade_records(kind, status);
"""


class UpgradeLedger(SqliteCloseMixin):
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = connect_sqlite(str(self.path), check_same_thread=False, timeout=5.0)
        self._conn.row_factory = sqlite3.Row
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def record(
        self,
        *,
        kind: str,
        status: str,
        from_version: Optional[str] = None,
        to_version: Optional[str] = None,
        reason: str = "",
        detail: Optional[Dict[str, Any]] = None,
        backup_id: Optional[str] = None,
        artifact_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        # Ledger check B: shape judgement in ledger_value.
        # Int kind/status were str()-ified by TEXT affinity,
        # list kind crashed binding, list detail read back
        # as a list, and reason was unbounded.
        clean_kind = ledger_label_or_none(kind)
        clean_status = ledger_label_or_none(status)
        clean_from = ledger_version_or_none(from_version)
        clean_to = ledger_version_or_none(to_version)
        clean_reason = ledger_reason_text(_safe_reason(reason))
        clean_backup = ledger_path_or_none(backup_id)
        clean_artifact = ledger_path_or_none(artifact_path)
        if (clean_kind is None or clean_status is None
                or clean_reason is None
                or (from_version is not None and clean_from is None)
                or (to_version is not None and clean_to is None)
                or (backup_id is not None and clean_backup is None)
                or (artifact_path is not None
                    and clean_artifact is None)):
            raise ValueError("升级账本字段无效。")
        kind, status = clean_kind, clean_status
        from_version, to_version = clean_from, clean_to
        reason, backup_id = clean_reason, clean_backup
        artifact_path = clean_artifact
        record_id = uuid.uuid4().hex
        created_at = datetime.now(timezone.utc).isoformat()
        payload = _detail_json(detail)
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO upgrade_records
                    (id, created_at, kind, status, from_version, to_version,
                     reason, detail_json, backup_id, artifact_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    created_at,
                    kind,
                    status,
                    from_version,
                    to_version,
                    reason,
                    payload,
                    backup_id,
                    artifact_path,
                ),
            )
            self._conn.commit()
        return self.get(record_id) or {}

    def get(self, record_id: str) -> Optional[Dict[str, Any]]:
        if ledger_id_or_none(record_id) is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM upgrade_records WHERE id = ?", (record_id,)
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def update(
        self,
        record_id: str,
        *,
        status: str,
        reason: Optional[str] = None,
        detail: Optional[Dict[str, Any]] = None,
        backup_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Finalize a row that was inserted as ``in_progress``.

        This lets a killed process leave a durable "apply started" marker that
        the next start can either complete or mark as interrupted, instead of
        silently disappearing.
        """
        clean_status = ledger_label_or_none(status)
        if clean_status is None or ledger_id_or_none(record_id) is None:
            raise ValueError("升级账本字段无效。")
        fields: List[str] = ["status = ?"]
        params: List[Any] = [clean_status]
        if reason is not None:
            clean_reason = ledger_reason_text(_safe_reason(reason))
            if clean_reason is None:
                raise ValueError("升级账本字段无效。")
            fields.append("reason = ?")
            params.append(clean_reason)
        if detail is not None:
            fields.append("detail_json = ?")
            params.append(_detail_json(detail))
        if backup_id is not None:
            clean_backup = ledger_path_or_none(backup_id)
            if clean_backup is None:
                raise ValueError("升级账本字段无效。")
            fields.append("backup_id = ?")
            params.append(clean_backup)
        params.append(record_id)
        with self._lock:
            self._conn.execute(
                f"UPDATE upgrade_records SET {', '.join(fields)} WHERE id = ?",
                params,
            )
            self._conn.commit()
        return self.get(record_id)

    def list_records(
        self,
        *,
        kind: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        # Garbage filters match nothing (fail-closed), they do
        # not crash binding or silently widen to unfiltered.
        if kind:
            clauses.append("kind = ?")
            params.append(ledger_label_or_none(kind) or "\x00")
        if status:
            clauses.append("status = ?")
            params.append(ledger_label_or_none(status) or "\x00")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = (
            f"SELECT * FROM upgrade_records {where} "
            "ORDER BY created_at DESC LIMIT ?"
        )
        params.append(clamped_limit(limit, default=50, high=1000))
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def latest_successful_apply(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                """
                SELECT * FROM upgrade_records
                WHERE kind = 'apply' AND status = 'completed'
                ORDER BY created_at DESC LIMIT 1
                """
            ).fetchone()
        return self._row_to_dict(row) if row else None

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        result = dict(row)
        try:
            detail = json.loads(result.pop("detail_json") or "{}")
        except (json.JSONDecodeError, TypeError):
            detail = {}
        # Stored non-dict detail ('123', '["x"]') reads as {}
        # where consumers expect a dict.
        result["detail"] = stored_detail_or_empty(detail)
        for key in ("id", "created_at", "kind", "status", "reason"):
            result[key] = stored_text_or_empty(result.get(key))
        for key in ("from_version", "to_version", "backup_id",
                    "artifact_path"):
            result[key] = stored_text_or_none(result.get(key))
        return result
