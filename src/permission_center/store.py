"""权限中心持久化层（D 线第 3 步，SPEC §3）。

实体：
- PermissionProfile  权限模板/配置（八大类逐项 granted|denied）
- AgentPermission    员工权限绑定（mode + profile 或逐项 grants + 授权元数据）
- ApprovalPolicy     审批策略（独立维度，含 auto_all 全部开放）
- AgentApproval      员工审批绑定
- ApprovalRequest    聊天审批卡（待批/已批/已驳，保留边界标记）
- GlobalDefault      全局默认权限/审批（单行）
- Audit              变更与使用审计（detail 已脱敏）

agent_id 为权威员工 id（workbench bots.id 或固定 jarvis），与
Model Hub 同口径，写入时由 service 经
src/workbench/agent_registry.py 只读校验存在性（W1 对齐）。
DB 路径 env JARVIS_PERMISSION_CENTER_DB 优先，否则 resolve_store_path。
建表幂等，重启保留。
"""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from src.common.data_paths import repo_root, resolve_store_path

DB_ENV_VAR = "JARVIS_PERMISSION_CENTER_DB"
DB_FILENAME = "permission_center.db"


def default_db_path() -> str:
    return resolve_store_path(
        DB_FILENAME,
        repo_root() / f".jarvis_{DB_FILENAME}",
        env_var=DB_ENV_VAR,
    )


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


_SCHEMA = """
CREATE TABLE IF NOT EXISTS permission_profiles (
    profile_id   TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    description  TEXT NOT NULL DEFAULT '',
    grants       TEXT NOT NULL DEFAULT '{}',
    is_template  INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_permissions (
    agent_id      TEXT PRIMARY KEY,
    mode          TEXT NOT NULL DEFAULT 'inherit_global'
                  CHECK (mode IN ('inherit_global','all_open','readonly','custom','template')),
    profile_id    TEXT,
    grants        TEXT NOT NULL DEFAULT '{}',
    paused        INTEGER NOT NULL DEFAULT 0,
    granted_by    TEXT,
    granted_at    TEXT,
    expires_at    TEXT,
    scope_summary TEXT NOT NULL DEFAULT '',
    updated_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS approval_policies (
    policy_id    TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    description  TEXT NOT NULL DEFAULT '',
    mode         TEXT NOT NULL DEFAULT 'ask_risky'
                 CHECK (mode IN ('ask_all','ask_risky','auto_all')),
    rules        TEXT NOT NULL DEFAULT '{}',
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_approvals (
    agent_id    TEXT PRIMARY KEY,
    mode        TEXT NOT NULL DEFAULT 'inherit_global'
                CHECK (mode IN ('inherit_global','policy','custom')),
    policy_id   TEXT,
    policy_mode TEXT CHECK (policy_mode IN ('ask_all','ask_risky','auto_all')),
    rules       TEXT NOT NULL DEFAULT '{}',
    granted_by  TEXT,
    granted_at  TEXT,
    updated_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS approval_requests (
    request_id     TEXT PRIMARY KEY,
    agent_id       TEXT NOT NULL,
    session_id     TEXT,
    category       TEXT,
    action         TEXT,
    operation_type TEXT NOT NULL DEFAULT 'general',
    title          TEXT NOT NULL,
    detail         TEXT NOT NULL DEFAULT '',
    reserved       INTEGER NOT NULL DEFAULT 0,
    status         TEXT NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending','approved','rejected','expired','cancelled')),
    approver       TEXT NOT NULL DEFAULT 'hughes',
    created_at     TEXT NOT NULL,
    expires_at     TEXT,
    decided_at     TEXT,
    decided_by     TEXT,
    decision_note  TEXT NOT NULL DEFAULT '',
    consumed_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_appr_agent ON approval_requests(agent_id, status);
CREATE TABLE IF NOT EXISTS global_defaults (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    permission_grants   TEXT NOT NULL DEFAULT '{}',
    approval_mode       TEXT NOT NULL DEFAULT 'ask_risky',
    approval_rules      TEXT NOT NULL DEFAULT '{}',
    updated_at          TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_events (
    audit_event_id TEXT PRIMARY KEY,
    ts             TEXT NOT NULL,
    actor          TEXT NOT NULL,
    agent_id       TEXT,
    kind           TEXT NOT NULL,
    detail         TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_audit_agent ON audit_events(agent_id, ts);
"""


def _loads(value: Optional[str], default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return default


class PermissionCenterStore:
    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or default_db_path()
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        with self._tx() as conn:
            conn.executescript(_SCHEMA)
            # W1：老库 approval_requests 无 consumed_at 列时补上
            # （审批批准后 Runtime 重试的一次性消费凭据）。
            columns = [r[1] for r in conn.execute(
                "PRAGMA table_info(approval_requests)")]
            if "consumed_at" not in columns:
                conn.execute(
                    "ALTER TABLE approval_requests ADD COLUMN consumed_at TEXT")
            # vault-runtime：审批绑具体资源（如 vault/entry/<id>）与
            # 申请时 Space，消费须全匹配；老行两列为空（通用审批）。
            for _col in ("resource", "space_id"):
                if _col not in columns:
                    conn.execute(
                        f"ALTER TABLE approval_requests ADD COLUMN {_col} TEXT")

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    # -- profiles ---------------------------------------------------------
    def upsert_profile(self, row: Dict[str, Any]) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO permission_profiles(profile_id,name,description,grants,"
                "is_template,created_at,updated_at) VALUES(?,?,?,?,?,?,?) "
                "ON CONFLICT(profile_id) DO UPDATE SET name=excluded.name,"
                "description=excluded.description,grants=excluded.grants,"
                "is_template=excluded.is_template,updated_at=excluded.updated_at",
                (row["profile_id"], row["name"], row.get("description", ""),
                 json.dumps(row.get("grants", {})), 1 if row.get("is_template") else 0,
                 row["created_at"], row["updated_at"]),
            )
        return self.get_profile(row["profile_id"])

    def get_profile(self, profile_id: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM permission_profiles WHERE profile_id=?", (profile_id,)
            ).fetchone()
        return self._profile_row(r) if r else None

    def list_profiles(self) -> List[Dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute(
                "SELECT * FROM permission_profiles ORDER BY created_at").fetchall()
        return [self._profile_row(r) for r in rows]

    def delete_profile(self, profile_id: str) -> bool:
        with self._tx() as conn:
            cur = conn.execute(
                "DELETE FROM permission_profiles WHERE profile_id=?", (profile_id,))
            return cur.rowcount > 0

    @staticmethod
    def _profile_row(r: sqlite3.Row) -> Dict[str, Any]:
        d = dict(r)
        d["grants"] = _loads(d["grants"], {})
        d["is_template"] = bool(d["is_template"])
        return d

    # -- agent permissions --------------------------------------------------
    def upsert_agent_permission(self, row: Dict[str, Any]) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO agent_permissions(agent_id,mode,profile_id,grants,paused,"
                "granted_by,granted_at,expires_at,scope_summary,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(agent_id) DO UPDATE SET "
                "mode=excluded.mode,profile_id=excluded.profile_id,grants=excluded.grants,"
                "paused=excluded.paused,granted_by=excluded.granted_by,"
                "granted_at=excluded.granted_at,expires_at=excluded.expires_at,"
                "scope_summary=excluded.scope_summary,updated_at=excluded.updated_at",
                (row["agent_id"], row["mode"], row.get("profile_id"),
                 json.dumps(row.get("grants", {})), 1 if row.get("paused") else 0,
                 row.get("granted_by"), row.get("granted_at"), row.get("expires_at"),
                 row.get("scope_summary", ""), row["updated_at"]),
            )
        return self.get_agent_permission(row["agent_id"])

    def list_agent_permissions(self) -> List[Dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_permissions ORDER BY agent_id").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["grants"] = _loads(d["grants"], {})
            d["paused"] = bool(d["paused"])
            out.append(d)
        return out

    def get_agent_permission(self, agent_id: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM agent_permissions WHERE agent_id=?", (agent_id,)
            ).fetchone()
        if not r:
            return None
        d = dict(r)
        d["grants"] = _loads(d["grants"], {})
        d["paused"] = bool(d["paused"])
        return d

    # -- approval policies ----------------------------------------------------
    def upsert_policy(self, row: Dict[str, Any]) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO approval_policies(policy_id,name,description,mode,rules,"
                "created_at,updated_at) VALUES(?,?,?,?,?,?,?) "
                "ON CONFLICT(policy_id) DO UPDATE SET name=excluded.name,"
                "description=excluded.description,mode=excluded.mode,"
                "rules=excluded.rules,updated_at=excluded.updated_at",
                (row["policy_id"], row["name"], row.get("description", ""),
                 row["mode"], json.dumps(row.get("rules", {})),
                 row["created_at"], row["updated_at"]),
            )
        return self.get_policy(row["policy_id"])

    def get_policy(self, policy_id: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM approval_policies WHERE policy_id=?", (policy_id,)
            ).fetchone()
        if not r:
            return None
        d = dict(r)
        d["rules"] = _loads(d["rules"], {})
        return d

    def list_policies(self) -> List[Dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute(
                "SELECT * FROM approval_policies ORDER BY created_at").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["rules"] = _loads(d["rules"], {})
            out.append(d)
        return out

    def delete_policy(self, policy_id: str) -> bool:
        with self._tx() as conn:
            cur = conn.execute(
                "DELETE FROM approval_policies WHERE policy_id=?", (policy_id,))
            return cur.rowcount > 0

    def upsert_agent_approval(self, row: Dict[str, Any]) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO agent_approvals(agent_id,mode,policy_id,policy_mode,rules,"
                "granted_by,granted_at,updated_at) VALUES(?,?,?,?,?,?,?,?) "
                "ON CONFLICT(agent_id) DO UPDATE SET mode=excluded.mode,"
                "policy_id=excluded.policy_id,policy_mode=excluded.policy_mode,"
                "rules=excluded.rules,granted_by=excluded.granted_by,"
                "granted_at=excluded.granted_at,updated_at=excluded.updated_at",
                (row["agent_id"], row["mode"], row.get("policy_id"),
                 row.get("policy_mode"), json.dumps(row.get("rules", {})),
                 row.get("granted_by"), row.get("granted_at"), row["updated_at"]),
            )
        return self.get_agent_approval(row["agent_id"])

    def get_agent_approval(self, agent_id: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM agent_approvals WHERE agent_id=?", (agent_id,)
            ).fetchone()
        if not r:
            return None
        d = dict(r)
        d["rules"] = _loads(d["rules"], {})
        return d

    # -- approval requests (chat cards) ---------------------------------------
    def insert_request(self, row: Dict[str, Any]) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO approval_requests(request_id,agent_id,session_id,category,"
                "action,operation_type,title,detail,reserved,status,approver,created_at,"
                "expires_at,resource,space_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,'pending','hughes',?,?,?,?)",
                (row["request_id"], row["agent_id"], row.get("session_id"),
                 row.get("category"), row.get("action"),
                 row.get("operation_type", "general"), row["title"],
                 row.get("detail", ""), 1 if row.get("reserved") else 0,
                 row["created_at"], row.get("expires_at"),
                 row.get("resource"), row.get("space_id")),
            )
        return self.get_request(row["request_id"])

    def get_request(self, request_id: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM approval_requests WHERE request_id=?", (request_id,)
            ).fetchone()
        if not r:
            return None
        d = dict(r)
        d["reserved"] = bool(d["reserved"])
        return d

    def list_requests(self, agent_id: Optional[str] = None,
                      status: Optional[str] = None,
                      session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM approval_requests WHERE 1=1"
        args: List[Any] = []
        if agent_id:
            sql += " AND agent_id=?"
            args.append(agent_id)
        if status:
            sql += " AND status=?"
            args.append(status)
        if session_id:
            sql += " AND session_id=?"
            args.append(session_id)
        sql += " ORDER BY created_at DESC LIMIT 200"
        with self._tx() as conn:
            rows = conn.execute(sql, args).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["reserved"] = bool(d["reserved"])
            out.append(d)
        return out

    def decide_request(self, request_id: str, status: str, decided_by: str,
                       note: str, decided_at: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            cur = conn.execute(
                "UPDATE approval_requests SET status=?,decided_at=?,decided_by=?,"
                "decision_note=? WHERE request_id=? AND status='pending'",
                (status, decided_at, decided_by, note, request_id),
            )
            if cur.rowcount == 0:
                return None
        return self.get_request(request_id)

    def consume_approved_request(
        self, agent_id: str, category: Optional[str],
        action: Optional[str], operation_type: str,
        resource: Optional[str] = None,
        space_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """原子消费一条已批准、未过期、未消费的同类审批请求。

        匹配键 agent+category+action+operation_type；消费即写
        consumed_at，同一批准只能放行一次重试。
        resource 绑定（vault-runtime）：resource 非空时须与申请时
        resource 全等，且 space_id 全等（None 归一为空串，跨 Space
        拒绝）；resource 为空（通用消费，如 runtime_gate）只消费
        resource 为空的审批，绑资源的批准（如保险库条目）偷不走。
        """
        now = utc_now_iso()
        if resource:
            binding_sql = "AND resource=? AND COALESCE(space_id,'')=? "
            binding_args: List[Any] = [resource, space_id or ""]
        else:
            binding_sql = "AND resource IS NULL "
            binding_args = []
        with self._tx() as conn:
            row = conn.execute(
                "SELECT request_id FROM approval_requests WHERE agent_id=? "
                "AND category IS ? AND action IS ? AND operation_type=? "
                + binding_sql
                + "AND status='approved' AND consumed_at IS NULL "
                "AND (expires_at IS NULL OR expires_at > ?) "
                "ORDER BY decided_at DESC LIMIT 1",
                (agent_id, category, action, operation_type,
                 *binding_args, now),
            ).fetchone()
            if row is None:
                return None
            cur = conn.execute(
                "UPDATE approval_requests SET consumed_at=? "
                "WHERE request_id=? AND consumed_at IS NULL",
                (now, row[0]),
            )
            if cur.rowcount == 0:
                return None
            request_id = row[0]
        return self.get_request(request_id)

    # -- global defaults --------------------------------------------------------
    def get_global_default(self) -> Dict[str, Any]:
        with self._tx() as conn:
            r = conn.execute("SELECT * FROM global_defaults WHERE id=1").fetchone()
        if not r:
            return {"permission_grants": {}, "approval_mode": "ask_risky",
                    "approval_rules": {}}
        d = dict(r)
        d["permission_grants"] = _loads(d["permission_grants"], {})
        d["approval_rules"] = _loads(d["approval_rules"], {})
        return d

    def set_global_default(self, grants: Dict[str, Any], approval_mode: str,
                           approval_rules: Dict[str, Any]) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO global_defaults(id,permission_grants,approval_mode,"
                "approval_rules,updated_at) VALUES(1,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET permission_grants=excluded.permission_grants,"
                "approval_mode=excluded.approval_mode,"
                "approval_rules=excluded.approval_rules,updated_at=excluded.updated_at",
                (json.dumps(grants), approval_mode, json.dumps(approval_rules),
                 utc_now_iso()),
            )
        return self.get_global_default()

    # -- audit ------------------------------------------------------------------
    def append_audit(self, event_id: str, actor: str, agent_id: Optional[str],
                     kind: str, detail: Dict[str, Any]) -> None:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO audit_events(audit_event_id,ts,actor,agent_id,kind,detail) "
                "VALUES(?,?,?,?,?,?)",
                (event_id, utc_now_iso(), actor, agent_id, kind, json.dumps(detail)),
            )

    def list_audit(self, agent_id: Optional[str] = None,
                   limit: int = 100) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM audit_events"
        args: List[Any] = []
        if agent_id:
            sql += " WHERE agent_id=?"
            args.append(agent_id)
        sql += " ORDER BY ts DESC LIMIT ?"
        args.append(max(1, min(limit, 500)))
        with self._tx() as conn:
            rows = conn.execute(sql, args).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["detail"] = _loads(d["detail"], {})
            out.append(d)
        return out
