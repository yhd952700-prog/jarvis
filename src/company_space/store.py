"""Company / Space multi-tenancy store.

One company = one independent Space (DB UNIQUE). Bot binds company_id+space_id.
Server-side isolation: every read/write scoped by space; cross-space access
raises IsolationError (anti ID-tampering). Additive only; does not touch V1
tables or APIs.
"""
from __future__ import annotations
import sqlite3, threading, time, uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

class IsolationError(PermissionError):
    pass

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
"""

class CompanySpaceStore:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys=ON")
        with self._lock:
            self._conn.executescript(_SCHEMA); self._conn.commit()

    def close(self): self._conn.close()

    def _audit(self, space_id, actor, action, detail=""):
        self._conn.execute("INSERT INTO space_audit VALUES(?,?,?,?,?,?)",
            (uuid.uuid4().hex, space_id, actor, action, detail, time.time()))

    def create_company(self, name: str, owner: str) -> Dict[str, Any]:
        """Create company + its sole Space atomically."""
        name = (name or "").strip()
        if not name: raise ValueError("company name required")
        cid, sid, now = "co-"+uuid.uuid4().hex[:16], "sp-"+uuid.uuid4().hex[:16], time.time()
        with self._lock:
            try:
                self._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",(cid,name,owner,now))
                self._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",(sid,cid,name,now))
                self._audit(sid, owner, "company.created", name)
                self._conn.commit()
            except Exception:
                self._conn.rollback(); raise
        return {"company_id":cid,"space_id":sid,"name":name,"owner":owner,"created_at":now}

    def list_companies(self, owner: str) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT c.*,s.space_id FROM companies c JOIN company_spaces s ON s.company_id=c.company_id WHERE c.owner=? ORDER BY c.created_at",(owner,)).fetchall()
        return [dict(r) for r in rows]

    def space_of_company(self, company_id: str) -> Optional[str]:
        r = self._conn.execute("SELECT space_id FROM company_spaces WHERE company_id=?",(company_id,)).fetchone()
        return r["space_id"] if r else None

    def bind_bot(self, bot_id: str, company_id: str, department: str = "") -> Dict[str, Any]:
        sid = self.space_of_company(company_id)
        if not sid: raise IsolationError("company not found")
        with self._lock:
            self._conn.execute("INSERT OR REPLACE INTO bot_bindings VALUES(?,?,?,?,?)",
                (bot_id, company_id, sid, department, time.time()))
            self._audit(sid, "system", "bot.bound", bot_id); self._conn.commit()
        return {"bot_id":bot_id,"company_id":company_id,"space_id":sid,"department":department}

    def bot_binding(self, bot_id: str) -> Optional[Dict[str, Any]]:
        r = self._conn.execute("SELECT * FROM bot_bindings WHERE bot_id=?",(bot_id,)).fetchone()
        return dict(r) if r else None

    def bots_in_space(self, space_id: str) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._conn.execute(
            "SELECT * FROM bot_bindings WHERE space_id=? ORDER BY created_at",(space_id,)).fetchall()]

    def assert_bot_in_space(self, bot_id: str, space_id: str) -> Dict[str, Any]:
        b = self.bot_binding(bot_id)
        if not b or b["space_id"] != space_id:
            raise IsolationError("bot does not belong to this space")
        return b

    def add_record(self, space_id: str, kind: str, payload: str, bot_id: str = "") -> str:
        if bot_id: self.assert_bot_in_space(bot_id, space_id)
        rid = uuid.uuid4().hex
        with self._lock:
            self._conn.execute("INSERT INTO space_records VALUES(?,?,?,?,?,?)",
                (rid, space_id, kind, bot_id, payload, time.time()))
            self._audit(space_id, bot_id or "system", f"record.{kind}", rid); self._conn.commit()
        return rid

    def records(self, space_id: str, kind: Optional[str] = None) -> List[Dict[str, Any]]:
        if kind:
            rows = self._conn.execute("SELECT * FROM space_records WHERE space_id=? AND kind=? ORDER BY created_at",(space_id,kind)).fetchall()
        else:
            rows = self._conn.execute("SELECT * FROM space_records WHERE space_id=? ORDER BY created_at",(space_id,)).fetchall()
        return [dict(r) for r in rows]

    def audit(self, space_id: str) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._conn.execute(
            "SELECT * FROM space_audit WHERE space_id=? ORDER BY created_at",(space_id,)).fetchall()]
