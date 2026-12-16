"""Company / Space multi-tenancy store.

One company = one independent Space (DB UNIQUE). Bot binds company_id+space_id.
Server-side isolation: every read/write scoped by space; cross-space access
raises IsolationError (anti ID-tampering). Additive only; does not touch V1
tables or APIs.
"""
from __future__ import annotations
import os, sqlite3, threading, time, uuid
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

    # -- CRUD / ownership validation (realfix-B gateway wiring) --
    def get_company(self, company_id, owners=None):
        r=self._conn.execute("SELECT c.*,s.space_id,s.name AS space_name FROM companies c JOIN company_spaces s ON s.company_id=c.company_id WHERE c.company_id=?",(company_id,)).fetchone()
        if not r: return None
        d=dict(r)
        if owners is not None and d["owner"] not in owners: return None
        return d
    def get_space(self, space_id, owners=None):
        r=self._conn.execute("SELECT s.*,c.owner,c.name AS company_name FROM company_spaces s JOIN companies c ON c.company_id=s.company_id WHERE s.space_id=?",(space_id,)).fetchone()
        if not r: return None
        d=dict(r)
        if owners is not None and d["owner"] not in owners: return None
        return d
    def list_spaces(self, owners):
        if isinstance(owners,str): owners=[owners]
        if not owners: return []
        q=",".join("?"*len(owners))
        return [dict(r) for r in self._conn.execute(f"SELECT s.*,c.owner,c.name AS company_name FROM company_spaces s JOIN companies c ON c.company_id=s.company_id WHERE c.owner IN ({q}) ORDER BY s.created_at",list(owners))]
    def rename_company(self, company_id, name, owners):
        name=(name or "").strip()
        if not name: raise ValueError("company name required")
        if not self.get_company(company_id, owners): return None
        with self._lock:
            self._conn.execute("UPDATE companies SET name=? WHERE company_id=?",(name,company_id))
            self._conn.execute("UPDATE company_spaces SET name=? WHERE company_id=?",(name,company_id))
            sid=self.space_of_company(company_id); self._audit(sid,"system","company.renamed",name); self._conn.commit()
        return self.get_company(company_id, owners)
    def delete_company(self, company_id, owners):
        comp=self.get_company(company_id, owners)
        if not comp: return False
        sid=comp["space_id"]
        n=self._conn.execute("SELECT COUNT(*) FROM bot_bindings WHERE space_id=?",(sid,)).fetchone()[0]
        if n: raise IsolationError("company still has bound bots; unbind/delete bots first")
        with self._lock:
            try:
                self._conn.execute("DELETE FROM space_records WHERE space_id=?",(sid,))
                self._conn.execute("DELETE FROM space_audit WHERE space_id=?",(sid,))
                self._conn.execute("DELETE FROM company_spaces WHERE space_id=?",(sid,))
                self._conn.execute("DELETE FROM companies WHERE company_id=?",(company_id,))
                self._conn.commit()
            except Exception:
                self._conn.rollback(); raise
        return True
    def validate_company_space(self, company_id, space_id, owners):
        """Resolve (company_id,space_id) pair; either may be empty.
        Returns dict or None if neither given. Raises IsolationError on
        mismatch/cross-space tampering, LookupError if not found/owned."""
        company_id=(company_id or "").strip(); space_id=(space_id or "").strip()
        if not company_id and not space_id: return None
        if space_id and not company_id:
            sp=self.get_space(space_id, owners)
            if not sp: raise LookupError("space not found")
            return {"company_id":sp["company_id"],"space_id":space_id}
        comp=self.get_company(company_id, owners)
        if not comp: raise LookupError("company not found")
        if space_id and space_id!=comp["space_id"]:
            raise IsolationError("space_id does not belong to company_id")
        return {"company_id":company_id,"space_id":comp["space_id"]}
    def all_bindings(self):
        return [dict(r) for r in self._conn.execute(
            "SELECT * FROM bot_bindings ORDER BY created_at")]
    def bot_space_map(self):
        """bot_id -> space_id 全量映射（任务/会话存量回填用）。"""
        return {b["bot_id"]: b["space_id"] for b in self.all_bindings()}
    def unbind_bot(self, bot_id):
        b=self.bot_binding(bot_id)
        if not b: return False
        with self._lock:
            self._conn.execute("DELETE FROM bot_bindings WHERE bot_id=?",(bot_id,))
            self._audit(b["space_id"],"system","bot.unbound",bot_id); self._conn.commit()
        return True

_store=None; _store_lock=threading.Lock()
def _default_db_path():
    explicit=os.environ.get("JARVIS_COMPANY_SPACE_DB")
    if explicit: return explicit
    try:
        from src.common.data_paths import resolve_store_path
        return resolve_store_path("company_space.db", Path(__file__).resolve().parents[2]/"data"/"company_space.db", env_var="JARVIS_COMPANY_SPACE_DB")
    except Exception:
        return str(Path(__file__).resolve().parents[2]/"data"/"company_space.db")
def get_company_space_store():
    global _store
    with _store_lock:
        if _store is None:
            p=_default_db_path(); Path(p).parent.mkdir(parents=True,exist_ok=True)
            _store=CompanySpaceStore(p)
        return _store
def _store_if_exists():
    """已有单例或 DB 文件已存在才打开；绝不为一次解析副作用建库
    （任务台账/会话库在无公司数据的部署里不应凭空多一个库文件）。"""
    global _store
    with _store_lock:
        if _store is not None:
            return _store
        p = _default_db_path()
        if not os.path.exists(p):
            return None
        _store = CompanySpaceStore(p)
        return _store

def resolve_bot_space(bot_id):
    """员工 -> space_id；无绑定/无公司库返回 None（无主，不进任何 Space）。"""
    bot_id = str(bot_id or "").strip()
    if not bot_id or bot_id == "jarvis":
        return None
    try:
        store = _store_if_exists()
        if store is None:
            return None
        b = store.bot_binding(bot_id)
        return b["space_id"] if b else None
    except Exception:
        return None

def bot_space_map_if_exists():
    try:
        store = _store_if_exists()
        return store.bot_space_map() if store is not None else {}
    except Exception:
        return {}

def _reset_company_space_store():
    global _store
    with _store_lock:
        if _store is not None:
            try: _store.close()
            except Exception: pass
        _store=None
