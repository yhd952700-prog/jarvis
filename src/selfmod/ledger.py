"""Persistent proposal/event store for controlled self-modification."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.sqlite_connection import connect_sqlite
from ..common.ledger_value import (
    MAX_SELFMOD_COMMAND_PARTS, MAX_SELFMOD_DIFF_CHARS,
    MAX_SELFMOD_EDITS, MAX_SELFMOD_RATIONALE_CHARS,
    MAX_SELFMOD_TITLE_CHARS, ledger_detail_or_none,
    ledger_id_or_none, ledger_label_or_none, ledger_path_or_none,
    ledger_reason_text, ledger_version_or_none,
    stored_detail_or_empty, stored_text_or_empty)
from ..common.limit_value import clamped_limit
from ..common.sqlite_no_mmap import apply_no_mmap
from src.common.sqlite_store import SqliteCloseMixin


def _clean_edits(value):
    if (not isinstance(value, list)
            or len(value) > MAX_SELFMOD_EDITS
            or any(not isinstance(item, dict) for item in value)):
        return None
    return value


def _clean_hashes(value):
    if not isinstance(value, dict) or len(value) > MAX_SELFMOD_EDITS:
        return None
    if any(not isinstance(k, str)
           or (v is not None and not isinstance(v, str))
           for k, v in value.items()):
        return None
    return value


def _clean_command(value):
    if value is None:
        return None, True
    if (not isinstance(value, list)
            or len(value) > MAX_SELFMOD_COMMAND_PARTS
            or any(not isinstance(part, str) or len(part) > 1000
                   for part in value)):
        return None, False
    return value, True


def _json_or_raise(value, what):
    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"提案 {what} 不可序列化。") from exc


_COLUMNS = (
    "updated_at",
    "status",
    "reason",
    "approver",
    "approved_at",
    "token_hash",
    "token_stage",
    "test_summary_json",
    "backup_dir",
    "applied_at",
    "rolled_back_at",
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS selfmod_proposals (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    title TEXT NOT NULL,
    rationale TEXT NOT NULL,
    status TEXT NOT NULL,
    base_version TEXT,
    diff_text TEXT NOT NULL,
    edits_json TEXT NOT NULL,
    base_hashes_json TEXT NOT NULL,
    test_command_json TEXT,
    reason TEXT NOT NULL DEFAULT '',
    approver TEXT NOT NULL DEFAULT '',
    approved_at TEXT,
    token_hash TEXT,
    token_stage TEXT,
    test_summary_json TEXT NOT NULL DEFAULT '{}',
    backup_dir TEXT,
    applied_at TEXT,
    rolled_back_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_selfmod_created ON selfmod_proposals(created_at DESC);
CREATE TABLE IF NOT EXISTS selfmod_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proposal_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT,
    detail_json TEXT NOT NULL DEFAULT '{}'
);
"""


class SelfModLedger(SqliteCloseMixin):
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = connect_sqlite(str(self.path), check_same_thread=False, timeout=5.0)
        self._conn.row_factory = sqlite3.Row
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def create(
        self,
        *,
        proposal_id: str,
        title: str,
        rationale: str,
        status: str,
        base_version: Optional[str],
        diff_text: str,
        edits: List[Dict[str, Any]],
        base_hashes: Dict[str, Optional[str]],
        test_command: Optional[List[str]],
    ) -> Dict[str, Any]:
        # Ledger check B: shape judgement in ledger_value.
        # Dict edits / list hashes / string test_command
        # landed whole and read back in the wrong shape;
        # list title crashed binding, int status str()-ified.
        clean_id = ledger_id_or_none(proposal_id)
        clean_status = ledger_label_or_none(status)
        clean_version = ledger_version_or_none(base_version)
        clean_edits = _clean_edits(edits)
        clean_hashes = _clean_hashes(base_hashes)
        clean_command, command_ok = _clean_command(test_command)
        if (clean_id is None or clean_status is None
                or clean_edits is None or clean_hashes is None
                or not command_ok
                or (base_version is not None and clean_version is None)
                or not isinstance(title, str)
                or not title.strip()
                or len(title) > MAX_SELFMOD_TITLE_CHARS
                or not isinstance(rationale, str)
                or len(rationale) > MAX_SELFMOD_RATIONALE_CHARS
                or not isinstance(diff_text, str)
                or len(diff_text) > MAX_SELFMOD_DIFF_CHARS):
            raise ValueError("提案字段无效。")
        proposal_id, status = clean_id, clean_status
        base_version = clean_version
        edits, base_hashes = clean_edits, clean_hashes
        test_command = clean_command
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO selfmod_proposals
                    (id, created_at, updated_at, title, rationale, status,
                     base_version, diff_text, edits_json, base_hashes_json,
                     test_command_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    proposal_id,
                    now,
                    now,
                    title,
                    rationale,
                    status,
                    base_version,
                    diff_text,
                    _json_or_raise(edits, "edits"),
                    _json_or_raise(
                        dict(sorted(base_hashes.items())), "base_hashes"),
                    _json_or_raise(test_command, "test_command")
                    if test_command is not None
                    else None,
                ),
            )
            self._conn.commit()
        return self.get(proposal_id) or {}

    def update(self, proposal_id: str, **fields: Any) -> Dict[str, Any]:
        unknown = set(fields) - set(_COLUMNS)
        if unknown:
            raise ValueError(f"未知的提案字段：{sorted(unknown)}")
        if ledger_id_or_none(proposal_id) is None:
            raise ValueError("提案字段无效。")
        # Every writable column is text (or a JSON dict for
        # test_summary): a list reason crashed binding and an
        # int status was str()-ified by TEXT affinity.
        for key, value in list(fields.items()):
            if key == "test_summary_json":
                if isinstance(value, str):
                    try:
                        parsed = json.loads(value)
                    except json.JSONDecodeError:
                        parsed = None
                    if not isinstance(parsed, dict):
                        raise ValueError("提案字段无效。")
                elif ledger_detail_or_none(value) is None:
                    raise ValueError("提案字段无效。")
                continue
            if value is None:
                continue
            if key == "status":
                clean = ledger_label_or_none(value)
            elif key in ("reason",):
                clean = ledger_reason_text(value)
            elif key in ("backup_dir",):
                clean = ledger_path_or_none(value)
            else:
                clean = value if isinstance(value, str) else None
                if clean is not None and len(clean) > 4096:
                    clean = None
            if clean is None:
                raise ValueError("提案字段无效。")
            fields[key] = clean
        fields["updated_at"] = datetime.now(timezone.utc).isoformat()
        values: List[Any] = []
        assignments: List[str] = []
        for key, value in fields.items():
            assignments.append(f"{key} = ?")
            if key == "test_summary_json" and not isinstance(value, str):
                values.append(_json_or_raise(value, "test_summary"))
            else:
                values.append(value)
        sql = (
            f"UPDATE selfmod_proposals SET {', '.join(assignments)} WHERE id = ?"
        )
        with self._lock:
            self._conn.execute(sql, values + [proposal_id])
            self._conn.commit()
        return self.get(proposal_id) or {}

    def get(self, proposal_id: str) -> Optional[Dict[str, Any]]:
        if ledger_id_or_none(proposal_id) is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM selfmod_proposals WHERE id = ?", (proposal_id,)
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def list(self, *, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM selfmod_proposals ORDER BY created_at DESC LIMIT ?",
                (clamped_limit(limit, default=50, high=1000),),
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def add_event(
        self,
        proposal_id: str,
        kind: str,
        status: str = "",
        detail: Optional[Dict[str, Any]] = None,
    ) -> None:
        clean_kind = ledger_label_or_none(kind)
        clean_status = ledger_label_or_none(status) if status else ""
        clean_detail = ledger_detail_or_none(detail)
        if (ledger_id_or_none(proposal_id) is None
                or clean_kind is None or clean_status is None
                or clean_detail is None):
            raise ValueError("提案事件字段无效。")
        kind, status, detail = clean_kind, clean_status, clean_detail
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO selfmod_events
                    (proposal_id, created_at, kind, status, detail_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    proposal_id,
                    datetime.now(timezone.utc).isoformat(),
                    kind,
                    status,
                    _json_or_raise(detail, "detail"),
                ),
            )
            self._conn.commit()

    def events(self, proposal_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        if ledger_id_or_none(proposal_id) is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM selfmod_events WHERE proposal_id = ?
                ORDER BY id DESC LIMIT ?
                """,
                (proposal_id,
                 clamped_limit(limit, default=50, high=1000)),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            try:
                detail = json.loads(item.pop("detail_json") or "{}")
            except (json.JSONDecodeError, TypeError):
                detail = {}
            item["detail"] = stored_detail_or_empty(detail)
            for key in ("proposal_id", "created_at", "kind", "status"):
                item[key] = stored_text_or_empty(item.get(key))
            result.append(item)
        return result

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        result = dict(row)
        result["diff"] = stored_text_or_empty(result.pop("diff_text", ""))
        parsed = {}
        for key in ("edits_json", "base_hashes_json",
                    "test_command_json", "test_summary_json"):
            raw = result.pop(key, None)
            try:
                parsed[key] = json.loads(raw) if raw else None
            except (json.JSONDecodeError, TypeError):
                parsed[key] = None
        # Stored wrong shapes ('123' edits, '[1]' hashes,
        # '"rm"' command, '[2]' summary) read cleaned to the
        # shape consumers expect, never as-is.
        edits = _clean_edits(parsed["edits_json"])
        result["edits"] = edits if edits is not None else []
        hashes = _clean_hashes(parsed["base_hashes_json"])
        result["base_hashes"] = hashes if hashes is not None else {}
        command, command_ok = _clean_command(
            parsed["test_command_json"])
        result["test_command"] = command if command_ok else None
        result["test_summary"] = stored_detail_or_empty(
            parsed["test_summary_json"])
        for key in ("id", "created_at", "updated_at", "title",
                    "rationale", "status", "reason", "approver"):
            result[key] = stored_text_or_empty(result.get(key))
        return result
