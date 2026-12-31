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

import hashlib
import json
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from src.common.sqlite_connection import connect_sqlite
from src.common.data_paths import repo_root, resolve_store_path
from src.common.duration_value import bounded_duration, clamped_duration
from src.common.json_codec import loads_or as _loads
from src.common.permission_value import (
    claim_ids_or_empty, clamped_limit, flag_is_true, id_or_none)
from src.common.purge_value import judged_max_rows, judged_now

DB_ENV_VAR = "JARVIS_PERMISSION_CENTER_DB"
DB_FILENAME = "permission_center.db"

#: claim 终态行保留策略（claim-retention）：终态行（completed/
#: released，或 finalized 且执行窗已过）保留 30 天作 at-most-once
#: 证据，终态行总量上限 10000（超限删最旧）；claimed（待批/在途
#: 占位）与 finalized 执行窗内（在途）永不删。env 覆盖见
#: claim_sweeper（JARVIS_CLAIM_RETENTION*）。
# Hughes 裁定（2026-12-17 05:52 PST「1跟2按建议定掉」）：30 天/
# 10000 定版确认，数值不变；env 仍可调，改默认值须再经 Hughes。
DEFAULT_CLAIM_RETENTION_DAYS = 30.0
DEFAULT_CLAIM_RETENTION_MAX_ROWS = 10000

#: 审计表保留策略（n-retention）：audit_events 是权限/审批/claim
#: 变更证据，默认保留 180 天（claim 终态行 30 天的 6 倍——审计
#: 要覆盖「批准当时发生了什么」的追溯窗，且单人使用量级下
#: 180 天仅数千行）。上限 100000 只是异常增长的观测天花板：
#: 超限只报 over_cap，绝不授权删未过期行（证据优先于体积）。
#: env 覆盖见 claim_sweeper（JARVIS_AUDIT_RETENTION*，下限
#: 30 天/1000 行防误设）。注意 kernels/audit 哈希链审计不在
#: 本策略内（防篡改链永不删，见 gateway/audit.py）。
# Hughes 裁定（2026-12-17 05:52 PST「1跟2按建议定掉」）：180 天
# 定版确认（100000 观测上限不变），数值不变；env 仍可调。
DEFAULT_AUDIT_RETENTION_DAYS = 180.0
DEFAULT_AUDIT_RETENTION_MAX_ROWS = 100000


def default_db_path() -> str:
    return resolve_store_path(
        DB_FILENAME,
        repo_root() / f".jarvis_{DB_FILENAME}",
        env_var=DB_ENV_VAR,
    )


# -- 审批参数指纹（P1：批A不可消费B） -------------------------------------
_SECRET_KEY_RE = re.compile(
    r"(secret|password|passwd|pwd|token|api[_-]?key|access[_-]?key|"
    r"private[_-]?key|credential|authorization|auth[_-]?key|cookie|"
    r"bearer|session|vault[_-]?ref|signing|otp|pin_code)", re.I)
# 无辜键名下也可能藏 secret（command 里的 Bearer、URL 里的
# ?token=、sk- 形态 Key）：值命中即整值打码，目标仍可辨认。
_SECRET_VALUE_RE = re.compile(
    r"(bearer\s+\S+|sk-[A-Za-z0-9_-]{8,}|"
    r"(?:token|api[_-]?key|secret|password)=[^\s&]+)", re.I)


def _canonical(value):
    """规范化 args 供指纹哈希：dict 键排序、类型稳定、不可 JSON 化
    的值以类型名+repr 入账（同参重试指纹恒等，异参必异）。"""
    if type(value) is dict:
        items = [(k if type(k) is str else type(k).__name__, v)
                 for k, v in value.items()]
        return {k: _canonical(v) for k, v in sorted(items)}
    if type(value) in (list, tuple):
        return [_canonical(v) for v in value]
    if type(value) in (str, int, float, bool) or value is None:
        return value
    return {"__type__": type(value).__name__}


def args_fingerprint(args) -> str:
    """args 规范化 JSON 的 sha256 指纹。只存哈希不存明文：
    secret 字段值绝不以明文入审批单/审计/日志。"""
    canonical = json.dumps(
        _canonical(args if args is not None else {}),
        sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(
        ("jarvis-approval-args-v1\0" + canonical).encode("utf-8")
    ).hexdigest()


def target_summary(args) -> str:
    """卡面目标摘要：标量参数截断展示，secret 字段一律打码，
    嵌套结构只报键名不展开值。Hughes 批的是哪个目标须看得见，
    但 secret 绝不上卡面。"""
    if type(args) is not dict or not args:
        return ""
    parts = []
    for key in sorted(k for k in args if type(k) is str):
        value = args[key]
        if _SECRET_KEY_RE.search(key):
            parts.append(f"{key}=***")
        elif type(value) in (str, int, float, bool) or value is None:
            text = value if type(value) is str else str(value)
            if _SECRET_VALUE_RE.search(text):
                text = _SECRET_VALUE_RE.sub("***", text)
            if len(text) > 80:
                text = text[:77] + "..."
            parts.append(f"{key}={text}")
        elif type(value) is dict:
            inner = sorted(k for k in value if type(k) is str)
            parts.append(f"{key}={{{','.join(inner)}}}")
        elif type(value) in (list, tuple):
            parts.append(f"{key}=[{len(value)}项]")
        else:
            parts.append(f"{key}=<{type(value).__name__}>")
    return "; ".join(parts)[:500]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _dict_or_empty(value: Any) -> Dict[str, Any]:
    """Stored JSON shape: only a dict is grants/rules/detail."""
    return value if type(value) is dict else {}


def _text_or_empty(value: Any) -> str:
    """Stored text shape: non-string (blob/list) reads empty,
    never str()-ified into a repr on a read face."""
    return value if type(value) is str else ""


def _flag_int(value: Any) -> int:
    """Write-face flag: only canonical True/1 stores 1;
    "false" must not land as a set flag."""
    return 1 if flag_is_true(value) else 0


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
-- vault-chat-atomic：两单（工具批准+保险库批准）可恢复认领载体。
-- claimed=已占位消费但工具未真正执行，可 release 恢复批准；
-- finalized=执行已开始（at-most-once，绝不 release）；
-- completed=执行已返回；released=已补偿恢复。租约过期且仍
-- claimed 视为崩溃遗留，懒对账+后台 sweeper release，批准复用不烧不丢。
CREATE TABLE IF NOT EXISTS approval_claims (
    claim_id     TEXT PRIMARY KEY,
    request_id   TEXT NOT NULL,
    agent_id     TEXT NOT NULL,
    kind         TEXT NOT NULL DEFAULT 'tool',
    state        TEXT NOT NULL DEFAULT 'claimed'
                 CHECK (state IN ('claimed','finalized','completed','released')),
    claimed_at   TEXT NOT NULL,
    expires_at   TEXT NOT NULL,
    consumed_at  TEXT NOT NULL,
    finalized_at TEXT,
    released_at  TEXT,
    completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_claim_request ON approval_claims(request_id, state);
CREATE INDEX IF NOT EXISTS idx_claim_expiry ON approval_claims(state, expires_at);
CREATE TABLE IF NOT EXISTS global_defaults (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    permission_grants   TEXT NOT NULL DEFAULT '{}',
    approval_mode       TEXT NOT NULL DEFAULT 'ask_risky',
    approval_tier       TEXT,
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
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_events(ts);
"""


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
            # P1：审批绑参数指纹+卡面目标摘要，老行两列为空
            # （未绑参的存量单只可被未绑参消费匹配，见 consume）。
            for _col in ("resource", "space_id",
                         "args_fingerprint", "target_summary"):
                if _col not in columns:
                    conn.execute(
                        f"ALTER TABLE approval_requests ADD COLUMN {_col} TEXT")
            # 审批四档：老库 global_defaults 无 approval_tier 列时补上
            # （NULL=从未设档，前端旧本地偏好可迁移；设档后持久化）。
            gd_columns = [r[1] for r in conn.execute(
                "PRAGMA table_info(global_defaults)")]
            if "approval_tier" not in gd_columns:
                conn.execute(
                    "ALTER TABLE global_defaults ADD COLUMN approval_tier TEXT")

    @contextmanager
    def _tx(self, immediate: bool = False) -> Iterator[sqlite3.Connection]:
        """单连接事务。immediate=True 用 BEGIN IMMEDIATE 先取写锁：
        claim 类「查状态→改状态」在跨实例/跨进程下也串行，竞态
        双 finalize/双 claim 不可能同返成功。busy_timeout 让并发
        写者排队而非 SQLITE_BUSY 直接炸（fail-closed 误伤）。"""
        with self._lock:
            conn = connect_sqlite(str(self.db_path), timeout=5.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA busy_timeout=5000")
            try:
                if immediate:
                    conn.isolation_level = None
                    conn.execute("BEGIN IMMEDIATE")
                yield conn
                conn.commit()
            except BaseException:
                try:
                    conn.rollback()
                except sqlite3.Error:
                    pass
                raise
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
                (row["profile_id"], _text_or_empty(row.get("name")), _text_or_empty(row.get("description")),
                 json.dumps(_dict_or_empty(row.get("grants"))), _flag_int(row.get("is_template")),
                 row["created_at"], row["updated_at"]),
            )
        return self.get_profile(row["profile_id"])

    def get_profile(self, profile_id: str) -> Optional[Dict[str, Any]]:
        if id_or_none(profile_id) is None:
            return None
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

    def count_profile_references(self, profile_id: str) -> int:
        if id_or_none(profile_id) is None:
            return 0
        with self._tx() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS n FROM agent_permissions "
                "WHERE profile_id=?", (profile_id,)).fetchone()
            return int(row["n"])

    def delete_profile(self, profile_id: str) -> bool:
        # 原子守卫：仍被 agent 绑定引用时不删（NOT EXISTS 同事务判定，
        # 并发绑定也造不出悬空 profile_id）；rowcount 0 由 service
        # 复查区分不存在/被引用。
        if id_or_none(profile_id) is None:
            return False
        with self._tx() as conn:
            cur = conn.execute(
                "DELETE FROM permission_profiles WHERE profile_id=? "
                "AND NOT EXISTS (SELECT 1 FROM agent_permissions "
                "WHERE profile_id=?)", (profile_id, profile_id))
            return cur.rowcount > 0

    @staticmethod
    def _profile_row(r: sqlite3.Row) -> Dict[str, Any]:
        d = dict(r)
        d["grants"] = _dict_or_empty(_loads(d["grants"], {}))
        d["is_template"] = flag_is_true(d["is_template"])
        d["name"] = _text_or_empty(d.get("name"))
        d["description"] = _text_or_empty(d.get("description"))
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
                 json.dumps(_dict_or_empty(row.get("grants"))), _flag_int(row.get("paused")),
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
            d["grants"] = _dict_or_empty(_loads(d["grants"], {}))
            d["paused"] = flag_is_true(d["paused"])
            d["scope_summary"] = _text_or_empty(d.get("scope_summary"))
            out.append(d)
        return out

    def get_agent_permission(self, agent_id: str) -> Optional[Dict[str, Any]]:
        if id_or_none(agent_id) is None:
            return None
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM agent_permissions WHERE agent_id=?", (agent_id,)
            ).fetchone()
        if not r:
            return None
        d = dict(r)
        d["grants"] = _dict_or_empty(_loads(d["grants"], {}))
        d["paused"] = flag_is_true(d["paused"])
        d["scope_summary"] = _text_or_empty(d.get("scope_summary"))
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
                (row["policy_id"], _text_or_empty(row.get("name")), _text_or_empty(row.get("description")),
                 row["mode"], json.dumps(_dict_or_empty(row.get("rules"))),
                 row["created_at"], row["updated_at"]),
            )
        return self.get_policy(row["policy_id"])

    def _get_rules_row(
        self, table: str, key_column: str, key: str
    ) -> Optional[Dict[str, Any]]:
        """带 rules JSON 的单行读唯一判定（backend-five24）。

        get_policy/get_agent_approval 此前逐字复制；table/key_column
        只许内部字面量。
        """
        if id_or_none(key) is None:
            return None
        with self._tx() as conn:
            r = conn.execute(
                f"SELECT * FROM {table} WHERE {key_column}=?", (key,)
            ).fetchone()
        if not r:
            return None
        d = dict(r)
        d["rules"] = _dict_or_empty(_loads(d["rules"], {}))
        if "name" in d:
            d["name"] = _text_or_empty(d.get("name"))
            d["description"] = _text_or_empty(d.get("description"))
        return d

    def get_policy(self, policy_id: str) -> Optional[Dict[str, Any]]:
        return self._get_rules_row("approval_policies", "policy_id", policy_id)

    def list_policies(self) -> List[Dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute(
                "SELECT * FROM approval_policies ORDER BY created_at").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["rules"] = _dict_or_empty(_loads(d["rules"], {}))
            d["name"] = _text_or_empty(d.get("name"))
            d["description"] = _text_or_empty(d.get("description"))
            out.append(d)
        return out

    def count_policy_references(self, policy_id: str) -> int:
        if id_or_none(policy_id) is None:
            return 0
        with self._tx() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS n FROM agent_approvals "
                "WHERE policy_id=?", (policy_id,)).fetchone()
            return int(row["n"])

    def delete_policy(self, policy_id: str) -> bool:
        # 原子守卫同 delete_profile：被引用不删，不留悬空 policy_id。
        if id_or_none(policy_id) is None:
            return False
        with self._tx() as conn:
            cur = conn.execute(
                "DELETE FROM approval_policies WHERE policy_id=? "
                "AND NOT EXISTS (SELECT 1 FROM agent_approvals "
                "WHERE policy_id=?)", (policy_id, policy_id))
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
                 row.get("policy_mode"), json.dumps(_dict_or_empty(row.get("rules"))),
                 row.get("granted_by"), row.get("granted_at"), row["updated_at"]),
            )
        return self.get_agent_approval(row["agent_id"])

    def get_agent_approval(self, agent_id: str) -> Optional[Dict[str, Any]]:
        return self._get_rules_row("agent_approvals", "agent_id", agent_id)

    # -- approval requests (chat cards) ---------------------------------------
    def insert_request(self, row: Dict[str, Any]) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO approval_requests(request_id,agent_id,session_id,category,"
                "action,operation_type,title,detail,reserved,status,approver,created_at,"
                "expires_at,resource,space_id,args_fingerprint,"
                "target_summary) "
                "VALUES(?,?,?,?,?,?,?,?,?,'pending','hughes',?,?,?,?,?,?)",
                (row["request_id"], row["agent_id"], row.get("session_id"),
                 row.get("category"), row.get("action"),
                 row.get("operation_type", "general"), row["title"],
                 _text_or_empty(row.get("detail")), _flag_int(row.get("reserved")),
                 row["created_at"], row.get("expires_at"),
                 row.get("resource"), row.get("space_id"),
                 row.get("args_fingerprint"), row.get("target_summary")),
            )
        return self.get_request(row["request_id"])

    def get_request(self, request_id: str) -> Optional[Dict[str, Any]]:
        if id_or_none(request_id) is None:
            return None
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM approval_requests WHERE request_id=?", (request_id,)
            ).fetchone()
        if not r:
            return None
        d = dict(r)
        d["reserved"] = flag_is_true(d["reserved"])
        return d

    def list_requests(self, agent_id: Optional[str] = None,
                      status: Optional[str] = None,
                      session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        # A garbage-typed filter matches nothing, never binds
        # crash and never widens to the whole table.
        for value in (agent_id, status, session_id):
            if value is not None and not isinstance(value, str):
                return []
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
            d["reserved"] = flag_is_true(d["reserved"])
            out.append(d)
        return out

    def decide_request(self, request_id: str, status: str, decided_by: str,
                       note: str, decided_at: str) -> Optional[Dict[str, Any]]:
        if id_or_none(request_id) is None or status not in (
                "approved", "rejected", "expired", "cancelled"):
            return None
        if not isinstance(decided_by, str) or not isinstance(note, str):
            return None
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
        fingerprint: Optional[str] = None,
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
        self.reconcile_expired_claims(now)
        if resource:
            binding_sql = "AND resource=? AND COALESCE(space_id,'')=? "
            binding_args: List[Any] = [resource, space_id or ""]
        else:
            binding_sql = "AND resource IS NULL "
            binding_args = []
        # P1 指纹绑定：批的参必须与消费的参全等。绑参单只被同
        # 指纹消费，未绑参单（存量/vault 资源绑单）只被未绑参
        # 消费——批删A的单消费不了删B，通用单也偷不走绑参操作。
        binding_sql += "AND COALESCE(args_fingerprint,'')=? "
        binding_args.append(fingerprint or "")
        with self._tx(immediate=True) as conn:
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

    # -- approval claims (vault-chat-atomic) ------------------------------
    @staticmethod
    def _claim_row(r: sqlite3.Row) -> Dict[str, Any]:
        return dict(r)

    def _release_claim_conn(self, conn: sqlite3.Connection,
                            claim: Dict[str, Any], now: str) -> bool:
        """单连接内 release：恢复批准未消费态，过期时钟暂停。

        只恢复本 claim 占位的那次消费（consumed_at 全等且仍
        approved）；批准 expires_at 按持有时长顺延（上限租约
        时长），claim 期间过期不烧单，崩溃久置也不复活陈旧批准。
        """
        cur = conn.execute(
            "UPDATE approval_claims SET state='released',released_at=? "
            "WHERE claim_id=? AND state='claimed'",
            (now, claim["claim_id"]))
        if cur.rowcount == 0:
            return False
        req = conn.execute(
            "SELECT expires_at,consumed_at,status FROM approval_requests "
            "WHERE request_id=?", (claim["request_id"],)).fetchone()
        if req is None or req[2] != "approved" \
                or req[1] != claim["consumed_at"]:
            return True  # 批准已被别处处置，claim 释放本身即完成
        new_expiry = req[0]
        if req[0]:
            try:
                claimed = datetime.fromisoformat(claim["claimed_at"])
                lease_end = datetime.fromisoformat(claim["expires_at"])
                released = datetime.fromisoformat(now)
                expiry = datetime.fromisoformat(req[0])
                held = min(max((released - claimed).total_seconds(), 0.0),
                           max((lease_end - claimed).total_seconds(), 0.0))
                new_expiry = (expiry + timedelta(seconds=held)).isoformat()
            except ValueError:
                new_expiry = req[0]
        conn.execute(
            "UPDATE approval_requests SET consumed_at=NULL,expires_at=? "
            "WHERE request_id=? AND consumed_at=? AND status='approved'",
            (new_expiry, claim["request_id"], claim["consumed_at"]))
        return True

    def reconcile_expired_claims(
            self, now: Optional[str] = None,
            limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """对账：租约过期仍 claimed 的崩溃遗留 claim 逐个 release。

        懒对账（claim/consume 时）与后台 sweeper 共用同一口径：
        只回收 claimed，finalized/completed/released 绝不动
        （finalized 工具可能已执行，at-most-once，批准绝不恢复）。
        limit 限批（sweeper 用，防一次扫全表长事务）；None 不限。
        返回已释放 claim 行列表（供审计/响应说明复用）。
        """
        now = now or utc_now_iso()
        released: List[Dict[str, Any]] = []
        sql = ("SELECT * FROM approval_claims WHERE state='claimed' "
               "AND expires_at<=? ORDER BY claimed_at")
        args: List[Any] = [now]
        if limit is not None:
            sql += " LIMIT ?"
            args.append(clamped_limit(limit, default=200, high=10000))
        with self._tx(immediate=True) as conn:
            rows = conn.execute(sql, args).fetchall()
            for r in rows:
                claim = self._claim_row(r)
                if self._release_claim_conn(conn, claim, now):
                    claim["state"] = "released"
                    claim["released_at"] = now
                    released.append(claim)
        return released

    def claim_approved_request(
        self, agent_id: str, category: Optional[str],
        action: Optional[str], operation_type: str,
        claim_id: str, kind: str = "tool",
        resource: Optional[str] = None,
        space_id: Optional[str] = None,
        lease_seconds: int = 120,
        now: Optional[str] = None,
        fingerprint: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """认领一条已批准批准（占位消费，可 release 恢复）。

        匹配口径与 consume_approved_request 全等；先对账过期
        claim（崩溃遗留批准先恢复再认领，复用同单）。返回批准
        行 + claim_id/claim_expires_at；无可认领返回 None。
        """
        now = now or utc_now_iso()
        self.reconcile_expired_claims(now)
        if resource:
            binding_sql = "AND resource=? AND COALESCE(space_id,'')=? "
            binding_args: List[Any] = [resource, space_id or ""]
        else:
            binding_sql = "AND resource IS NULL "
            binding_args = []
        binding_sql += "AND COALESCE(args_fingerprint,'')=? "
        binding_args.append(fingerprint or "")
        lease_end = (datetime.fromisoformat(now)
                     + timedelta(seconds=clamped_duration(
                         lease_seconds, default=120.0,
                         low=10.0, high=86400.0))).isoformat()
        with self._tx(immediate=True) as conn:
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
                "WHERE request_id=? AND consumed_at IS NULL "
                "AND status='approved'",
                (now, row[0]),
            )
            if cur.rowcount == 0:
                return None
            conn.execute(
                "INSERT INTO approval_claims(claim_id,request_id,agent_id,"
                "kind,state,claimed_at,expires_at,consumed_at) "
                "VALUES(?,?,?,?, 'claimed',?,?,?)",
                (claim_id, row[0], agent_id, kind, now, lease_end, now))
            request_id = row[0]
        out = self.get_request(request_id)
        if out is None:
            return None
        out["claim_id"] = claim_id
        out["claim_kind"] = kind
        out["claim_expires_at"] = lease_end
        return out

    def release_claims(self, claim_ids: List[str],
                       now: Optional[str] = None) -> List[str]:
        """批量 release（补偿）：只动仍 claimed 的，幂等。"""
        now = now or utc_now_iso()
        done: List[str] = []
        with self._tx(immediate=True) as conn:
            for claim_id in claim_ids_or_empty(claim_ids):
                r = conn.execute(
                    "SELECT * FROM approval_claims WHERE claim_id=?",
                    (claim_id,)).fetchone()
                if r is None:
                    continue
                if self._release_claim_conn(conn, self._claim_row(r), now):
                    done.append(claim_id)
        return done

    def finalize_claims(self, claim_ids: List[str],
                        now: Optional[str] = None,
                        lease_seconds: int = 120) -> bool:
        """批量 finalize（执行开始）：单事务全有全无，True 才可执行。"""
        return bool(self.finalize_claims_detailed(
            claim_ids, now=now, lease_seconds=lease_seconds)["ok"])

    def finalize_claims_detailed(
            self, claim_ids: List[str],
            now: Optional[str] = None,
            lease_seconds: int = 120) -> Dict[str, Any]:
        """finalize 详细结果，at-most-once 语义写死：

        - 只有 claimed 且租约未过期可 finalize；整批全有全无，
          任一不合规整批不改动任何 claim。
        - 重复 finalize（已 finalized/completed）ok=False、
          outcome=already_finalized/already_completed：绝不授权
          第二次执行，批准保持已消费恰好一次——不重复烧单、
          也不恢复成可复用（不丢单语义：执行权只发过一次）。
        - 租约已过期（claimed 但 expires_at<=now）outcome=
          expired：fail-closed 不执行，调用方 release 后批准
          恢复复用（与 sweeper 谁先到都同一结局）。
        - 已 release/不存在 outcome=released/missing；混合不合规
          outcome=mixed，states 给每 claim 实际状态供审计/文案。
        finalize 后租约顺延为执行窗口（在途重复提交识别用），
        过期后只失去在途标记，批准绝不恢复。
        """
        ids = claim_ids_or_empty(claim_ids)
        if not ids:
            return {"ok": True, "outcome": "finalized", "states": {}}
        now = now or utc_now_iso()
        lease_end = (datetime.fromisoformat(now)
                     + timedelta(seconds=clamped_duration(
                         lease_seconds, default=120.0,
                         low=10.0, high=86400.0))).isoformat()
        states: Dict[str, str] = {}
        blockers: List[str] = []
        with self._tx(immediate=True) as conn:
            for claim_id in ids:
                r = conn.execute(
                    "SELECT state,expires_at FROM approval_claims "
                    "WHERE claim_id=?", (claim_id,)).fetchone()
                if r is None:
                    states[claim_id] = "missing"
                    blockers.append("missing")
                elif r[0] == "claimed" and r[1] > now:
                    states[claim_id] = "claimed"
                elif r[0] == "claimed":
                    states[claim_id] = "expired"
                    blockers.append("expired")
                else:
                    states[claim_id] = r[0]
                    blockers.append(
                        "already_finalized" if r[0] == "finalized"
                        else "already_completed" if r[0] == "completed"
                        else r[0])
            if blockers:
                uniq = sorted(set(blockers))
                return {"ok": False,
                        "outcome": uniq[0] if len(uniq) == 1 else "mixed",
                        "states": states}
            for claim_id in ids:
                cur = conn.execute(
                    "UPDATE approval_claims SET state='finalized',"
                    "finalized_at=?,expires_at=? WHERE claim_id=? "
                    "AND state='claimed' AND expires_at>?",
                    (now, lease_end, claim_id, now))
                if cur.rowcount != 1:
                    # BEGIN IMMEDIATE 下不应发生；发生即整批回滚
                    # fail-closed，绝不发半批执行权。
                    raise RuntimeError("finalize_claims rowcount mismatch")
                states[claim_id] = "finalized"
        return {"ok": True, "outcome": "finalized", "states": states}

    def count_expired_finalized(
            self, now: Optional[str] = None) -> int:
        """执行窗已过的 finalized 数（sweeper 观测用，绝不回收）。"""
        now, _moment = judged_now(now, utc_now_iso())
        with self._tx() as conn:
            r = conn.execute(
                "SELECT COUNT(*) FROM approval_claims "
                "WHERE state='finalized' "
                "AND datetime(expires_at) IS NOT NULL "
                "AND expires_at<=?",
                (now,)).fetchone()
        return int(r[0]) if r else 0

    # 终态谓词：completed/released 已终态；finalized 须执行窗已过
    # （窗内是在途标记，绝不删）。claimed 永不入选（待批/在途占位，
    # 过期 claimed 走 reconcile release，不走保留清理）。
    _TERMINAL_CLAIM_SQL = (
        "(state IN ('completed','released') "
        "OR (state='finalized' AND datetime(expires_at) IS NOT NULL "
        "AND expires_at<=?))")
    _TERMINAL_TS_SQL = (
        "COALESCE(completed_at,released_at,finalized_at,claimed_at)")

    def purge_terminal_claims(
            self,
            retention_days: float = DEFAULT_CLAIM_RETENTION_DAYS,
            max_rows: Optional[int] = DEFAULT_CLAIM_RETENTION_MAX_ROWS,
            limit: int = 200,
            now: Optional[str] = None) -> List[Dict[str, Any]]:
        """保留清理：只删已终态且过保留期的 claim 行，限批。

        两条删除理由（reason）：age=终态时刻早于保留期截止；
        cap=终态行总量超上限时删最旧（仍只删终态行）。删行绝不
        复活批准——批准可否复用只看 approval_requests.consumed_at，
        claim 行只是 at-most-once 证据；证据在保留期内完整保留，
        清理后审计事件留 claim_id 可追溯（service 层记）。
        BEGIN IMMEDIATE 串行化：双实例并发清理不双删，返回的
        才是本调用实际删掉的行（DELETE 带终态守卫+rowcount 核）。
        """
        now, moment = judged_now(now, utc_now_iso())
        max_rows = judged_max_rows(max_rows)
        limit = clamped_limit(limit, default=200, high=10000)
        days = bounded_duration(retention_days, low=0.0, high=36500.0)
        if days is None:
            raise ValueError("retention_days must be finite and >= 0")
        cutoff = (moment - timedelta(days=days)).isoformat()
        # 存量垃圾 terminal_at 绝不按字典序当过期删（证据保留）：
        # datetime() 解析不了的行 age/cap 两路都不入选、不计数。
        valid_ts = (" AND datetime(" + self._TERMINAL_TS_SQL
                    + ") IS NOT NULL")
        purged: List[Dict[str, Any]] = []
        with self._tx(immediate=True) as conn:
            candidates = conn.execute(
                "SELECT claim_id,request_id,agent_id,kind,state,"
                + self._TERMINAL_TS_SQL + " AS terminal_at "
                "FROM approval_claims WHERE "
                + self._TERMINAL_CLAIM_SQL + valid_ts
                + " AND " + self._TERMINAL_TS_SQL + "<? "
                "ORDER BY terminal_at,claim_id LIMIT ?",
                (now, cutoff, limit)).fetchall()
            picked = [(r, "age") for r in candidates]
            if len(picked) < limit and max_rows is not None:
                total = conn.execute(
                    "SELECT COUNT(*) FROM approval_claims WHERE "
                    + self._TERMINAL_CLAIM_SQL + valid_ts,
                    (now,)).fetchone()[0]
                excess = int(total) - max_rows - len(picked)
                if excess > 0:
                    picked_ids = [r[0] for r, _ in picked]
                    placeholders = ",".join("?" * len(picked_ids))
                    exclude = (" AND claim_id NOT IN (%s)" % placeholders
                               if picked_ids else "")
                    extra = conn.execute(
                        "SELECT claim_id,request_id,agent_id,kind,state,"
                        + self._TERMINAL_TS_SQL + " AS terminal_at "
                        "FROM approval_claims WHERE "
                        + self._TERMINAL_CLAIM_SQL + valid_ts + exclude
                        + " ORDER BY terminal_at,claim_id LIMIT ?",
                        (now, *picked_ids,
                         min(excess, limit - len(picked)))).fetchall()
                    picked.extend((r, "cap") for r in extra)
            for r, reason in picked:
                cur = conn.execute(
                    "DELETE FROM approval_claims WHERE claim_id=? AND "
                    + self._TERMINAL_CLAIM_SQL, (r[0], now))
                if cur.rowcount == 1:
                    purged.append({
                        "claim_id": r[0], "request_id": r[1],
                        "agent_id": r[2], "kind": r[3], "state": r[4],
                        "terminal_at": r[5], "reason": reason})
        return purged

    def count_terminal_claims(
            self, now: Optional[str] = None) -> int:
        """终态 claim 行数（保留上限观测用）。"""
        now, _moment = judged_now(now, utc_now_iso())
        with self._tx() as conn:
            r = conn.execute(
                "SELECT COUNT(*) FROM approval_claims WHERE "
                + self._TERMINAL_CLAIM_SQL, (now,)).fetchone()
        return int(r[0]) if r else 0

    def complete_claims(self, claim_ids: List[str],
                        now: Optional[str] = None) -> List[str]:
        """执行返回后标记 completed（在途标记解除，幂等）。"""
        now = now or utc_now_iso()
        done: List[str] = []
        with self._tx(immediate=True) as conn:
            for claim_id in claim_ids_or_empty(claim_ids):
                cur = conn.execute(
                    "UPDATE approval_claims SET state='completed',"
                    "completed_at=? WHERE claim_id=? "
                    "AND state='finalized'", (now, claim_id))
                if cur.rowcount:
                    done.append(claim_id)
        return done

    def active_claim_for_request(
            self, request_id: str,
            now: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """批准当前在途 claim（claimed 未过期，或 finalized 执行窗内）。

        重复提交据此复用同单号暂停，不刷新卡。先对账过期
        claimed（崩溃遗留恢复后本批准即不再在途）。
        """
        if id_or_none(request_id) is None:
            return None
        now = now or utc_now_iso()
        self.reconcile_expired_claims(now)
        with self._tx() as conn:
            r = conn.execute(
                "SELECT * FROM approval_claims WHERE request_id=? AND "
                "((state='claimed') OR "
                "(state='finalized' AND expires_at>?)) "
                "ORDER BY claimed_at DESC LIMIT 1",
                (request_id, now)).fetchone()
        return self._claim_row(r) if r else None

    def list_claims(self, request_id: Optional[str] = None,
                    state: Optional[str] = None) -> List[Dict[str, Any]]:
        for value in (request_id, state):
            if value is not None and not isinstance(value, str):
                return []
        sql = "SELECT * FROM approval_claims WHERE 1=1"
        args: List[Any] = []
        if request_id:
            sql += " AND request_id=?"
            args.append(request_id)
        if state:
            sql += " AND state=?"
            args.append(state)
        sql += " ORDER BY claimed_at DESC LIMIT 200"
        with self._tx() as conn:
            rows = conn.execute(sql, args).fetchall()
        return [self._claim_row(r) for r in rows]

    # -- global defaults --------------------------------------------------------
    def get_global_default(self) -> Dict[str, Any]:
        with self._tx() as conn:
            r = conn.execute("SELECT * FROM global_defaults WHERE id=1").fetchone()
        if not r:
            return {"permission_grants": {}, "approval_mode": "ask_risky",
                    "approval_tier": None, "approval_rules": {}}
        d = dict(r)
        d["permission_grants"] = _dict_or_empty(
            _loads(d["permission_grants"], {}))
        d["approval_rules"] = _dict_or_empty(
            _loads(d["approval_rules"], {}))
        d.setdefault("approval_tier", None)
        return d

    def set_global_default(self, grants: Dict[str, Any], approval_mode: str,
                           approval_rules: Dict[str, Any],
                           approval_tier: Optional[str] = None) -> Dict[str, Any]:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO global_defaults(id,permission_grants,approval_mode,"
                "approval_tier,approval_rules,updated_at) VALUES(1,?,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET permission_grants=excluded.permission_grants,"
                "approval_mode=excluded.approval_mode,"
                "approval_tier=excluded.approval_tier,"
                "approval_rules=excluded.approval_rules,updated_at=excluded.updated_at",
                (json.dumps(_dict_or_empty(grants)), approval_mode, approval_tier,
                 json.dumps(_dict_or_empty(approval_rules)), utc_now_iso()),
            )
        return self.get_global_default()

    # -- audit ------------------------------------------------------------------
    def append_audit(self, event_id: str, actor: str, agent_id: Optional[str],
                     kind: str, detail: Dict[str, Any]) -> None:
        if id_or_none(event_id) is None:
            return
        actor = _text_or_empty(actor) or "system"
        kind = _text_or_empty(kind) or "unknown"
        if agent_id is not None and not isinstance(agent_id, str):
            agent_id = None
        detail = _dict_or_empty(detail)
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO audit_events(audit_event_id,ts,actor,agent_id,kind,detail) "
                "VALUES(?,?,?,?,?,?)",
                (event_id, utc_now_iso(), actor, agent_id, kind, json.dumps(detail)),
            )

    def list_audit(self, agent_id: Optional[str] = None,
                   limit: int = 100) -> List[Dict[str, Any]]:
        if agent_id is not None and not isinstance(agent_id, str):
            return []
        sql = "SELECT * FROM audit_events"
        args: List[Any] = []
        if agent_id:
            sql += " WHERE agent_id=?"
            args.append(agent_id)
        sql += " ORDER BY ts DESC LIMIT ?"
        args.append(clamped_limit(limit))
        with self._tx() as conn:
            rows = conn.execute(sql, args).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["detail"] = _dict_or_empty(_loads(d["detail"], {}))
            out.append(d)
        return out

    def purge_audit_events(
            self,
            retention_days: float = DEFAULT_AUDIT_RETENTION_DAYS,
            max_rows: Optional[int] = DEFAULT_AUDIT_RETENTION_MAX_ROWS,
            limit: int = 200,
            now: Optional[str] = None) -> Dict[str, Any]:
        """审计表保留清理：只删 ts 早于保留期截止的行，限批。

        审计是证据：max_rows 上限只做观测（remaining/over_cap
        如实返回），超限也绝不删未过期行——与 claim 终态行
        「超限删最旧」口径刻意不同。BEGIN IMMEDIATE 串行化：
        双实例并发清理不双删，返回的才是本调用实际删掉的行
        （DELETE 带 ts 守卫 + rowcount 核）。清理本身的审计
        事件由 service 层记（audit_retention_purged，脱敏）。
        """
        now, moment = judged_now(now, utc_now_iso())
        max_rows = judged_max_rows(max_rows)
        limit = clamped_limit(limit, default=200, high=10000)
        days = bounded_duration(retention_days, low=0.0, high=36500.0)
        if days is None:
            raise ValueError("retention_days must be finite and >= 0")
        cutoff = (moment - timedelta(days=days)).isoformat()
        purged: List[Dict[str, Any]] = []
        with self._tx(immediate=True) as conn:
            # 垃圾 ts 绝不按字典序当过期删审计证据。
            candidates = conn.execute(
                "SELECT audit_event_id,ts,kind FROM audit_events "
                "WHERE datetime(ts) IS NOT NULL AND ts<? "
                "ORDER BY ts,audit_event_id LIMIT ?",
                (cutoff, limit)).fetchall()
            for r in candidates:
                cur = conn.execute(
                    "DELETE FROM audit_events "
                    "WHERE audit_event_id=? "
                    "AND datetime(ts) IS NOT NULL AND ts<?",
                    (r[0], cutoff))
                if cur.rowcount == 1:
                    purged.append({
                        "audit_event_id": r[0], "ts": r[1],
                        "kind": r[2], "reason": "age"})
            remaining = int(conn.execute(
                "SELECT COUNT(*) FROM audit_events").fetchone()[0])
        over_cap = (max(0, remaining - max_rows)
                    if max_rows is not None else 0)
        return {"purged": purged, "remaining": remaining,
                "over_cap": over_cap, "cutoff": cutoff}

    def count_audit_events(self) -> int:
        with self._tx() as conn:
            r = conn.execute(
                "SELECT COUNT(*) FROM audit_events").fetchone()
        return int(r[0]) if r else 0
