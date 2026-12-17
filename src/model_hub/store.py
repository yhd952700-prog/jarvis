"""Model Hub 持久化层（D 线，SPEC §2）。

只负责 SQLite 实体存取，不做业务校验、不接触凭证原文：
凭证只以 ``credential_ref``（secret_store 中的键名）形式出现，
原文永远只进 ``src/security/secret_store.py`` 的 SecretStore。

实体：
- Provider        供应商/Endpoint，一条记录一个接入点，可多账号多 Endpoint
- ProviderAccount 供应商下的账号（多账号），持有 credential_ref
- Model           模型，UNIQUE(provider_id, upstream_model_id)
- AgentModelBinding 员工模型绑定（agent_id 为权威员工 id：workbench
  bots.id 或固定 jarvis，写入时由 service 经
  src/workbench/agent_registry.py 只读校验存在性，W1 对齐）
- GlobalDefault   全局默认模型（单行）
- Audit           审计事件，detail 必须已脱敏（由 service 层保证）

绑定表与全局默认表对 model_pk **不设外键**：模型/供应商被删除后绑定行
保留悬空引用，resolve 时返回明确错误，绝不静默改绑（SPEC §2.2/§2.5）。

DB 路径：env ``JARVIS_MODEL_HUB_DB`` 优先，否则经
``src.common.data_paths.resolve_store_path`` 解析（与其它 store 同口径）。
建表幂等（CREATE TABLE IF NOT EXISTS），重启后数据保留。
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from src.common.data_paths import repo_root, resolve_store_path

DB_ENV_VAR = "JARVIS_MODEL_HUB_DB"
DB_FILENAME = "model_hub.db"


def default_db_path() -> str:
    """解析 Model Hub DB 路径：JARVIS_MODEL_HUB_DB > JARVIS_DATA_DIR > 仓库根。"""
    return resolve_store_path(
        DB_FILENAME,
        repo_root() / f".jarvis_{DB_FILENAME}",
        env_var=DB_ENV_VAR,
    )


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


_SCHEMA = """
CREATE TABLE IF NOT EXISTS providers (
    provider_id   TEXT PRIMARY KEY,
    display_name  TEXT NOT NULL,
    adapter_type  TEXT NOT NULL,
    protocol      TEXT NOT NULL,
    base_url      TEXT,
    auth_kind     TEXT NOT NULL CHECK (auth_kind IN ('api_key', 'subscription_oauth', 'none')),
    is_mock       INTEGER NOT NULL DEFAULT 0,
    status        TEXT NOT NULL DEFAULT 'not_connected'
                  CHECK (status IN ('not_connected', 'testing', 'connected', 'failed', 'disabled')),
    oauth_config  TEXT,
    last_error    TEXT,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS provider_accounts (
    account_id         TEXT PRIMARY KEY,
    provider_id        TEXT NOT NULL REFERENCES providers(provider_id) ON DELETE CASCADE,
    label              TEXT NOT NULL,
    credential_ref     TEXT NOT NULL,
    credential_present INTEGER NOT NULL DEFAULT 0,
    space_id           TEXT,
    company_id         TEXT,
    agent_id           TEXT,
    created_at         TEXT NOT NULL,
    updated_at         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_accounts_provider ON provider_accounts(provider_id);
CREATE TABLE IF NOT EXISTS models (
    model_pk           TEXT PRIMARY KEY,
    provider_id        TEXT NOT NULL REFERENCES providers(provider_id) ON DELETE CASCADE,
    account_id         TEXT REFERENCES provider_accounts(account_id) ON DELETE SET NULL,
    upstream_model_id  TEXT NOT NULL,
    display_name       TEXT NOT NULL,
    capabilities       TEXT NOT NULL DEFAULT '{}',
    capability_source  TEXT NOT NULL DEFAULT 'unknown'
                       CHECK (capability_source IN ('provider', 'manual', 'unknown')),
    context_length     INTEGER,
    pricing            TEXT,
    enabled            INTEGER NOT NULL DEFAULT 1,
    source             TEXT NOT NULL DEFAULT 'manual'
                       CHECK (source IN ('discovered', 'manual', 'subscription')),
    created_at         TEXT NOT NULL,
    updated_at         TEXT NOT NULL,
    UNIQUE (provider_id, upstream_model_id)
);
CREATE INDEX IF NOT EXISTS idx_models_provider ON models(provider_id);
CREATE TABLE IF NOT EXISTS agent_model_bindings (
    agent_id          TEXT PRIMARY KEY,
    mode              TEXT NOT NULL DEFAULT 'inherit_global'
                      CHECK (mode IN ('inherit_global', 'independent')),
    default_model_pk  TEXT,
    fallback_model_pk TEXT,
    fallback_policy   TEXT NOT NULL DEFAULT 'on_error'
                      CHECK (fallback_policy IN ('on_error', 'on_rate_limit', 'never')),
    task_rules        TEXT NOT NULL DEFAULT '[]',
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS global_default (
    id                INTEGER PRIMARY KEY CHECK (id = 1),
    model_pk          TEXT,
    fallback_model_pk TEXT,
    updated_at        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_events (
    audit_event_id TEXT PRIMARY KEY,
    ts             TEXT NOT NULL,
    actor          TEXT NOT NULL,
    agent_id       TEXT,
    kind           TEXT NOT NULL,
    detail         TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_audit_agent ON audit_events(agent_id);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_events(ts);
"""

_PROVIDER_COLS = (
    "provider_id", "display_name", "adapter_type", "protocol", "base_url",
    "auth_kind", "is_mock", "status", "oauth_config", "last_error",
    "created_at", "updated_at",
)
_ACCOUNT_COLS = (
    "account_id", "provider_id", "label", "credential_ref",
    "credential_present", "space_id", "company_id", "agent_id",
    "created_at", "updated_at",
)
_MODEL_COLS = (
    "model_pk", "provider_id", "account_id", "upstream_model_id",
    "display_name", "capabilities", "capability_source", "context_length",
    "pricing", "enabled", "source", "created_at", "updated_at",
)
_BINDING_COLS = (
    "agent_id", "mode", "default_model_pk", "fallback_model_pk",
    "fallback_policy", "task_rules", "created_at", "updated_at",
)


def _loads(value: Optional[str], default: Any) -> Any:
    if value is None:
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def _provider_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["is_mock"] = bool(d["is_mock"])
    d["oauth_config"] = _loads(d["oauth_config"], None)
    d["last_error"] = _loads(d["last_error"], None)
    return d


def _account_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["credential_present"] = bool(d["credential_present"])
    return d


def _model_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["capabilities"] = _loads(d["capabilities"], {})
    d["pricing"] = _loads(d["pricing"], None)
    d["enabled"] = bool(d["enabled"])
    return d


def _binding_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["task_rules"] = _loads(d["task_rules"], [])
    return d


class ModelHubStore:
    """SQLite 实体存取。线程安全（单连接 + 锁串行化）。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or default_db_path()
        if self.db_path != ":memory:":
            Path(self.db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA foreign_keys = ON")
            if self.db_path != ":memory:":
                self._conn.execute("PRAGMA journal_mode = WAL")
            self._conn.executescript(_SCHEMA)
            # Secret 空间归属迁移（加法式、幂等、不删旧数据）：旧库
            # provider_accounts 增 space/company/agent 列，旧行保持
            # NULL = global_legacy。改列前先备份 DB 文件（已有备份
            # 不覆盖）；回滚 = 停服后备份覆盖原 DB，或仅忽略新列
            # （旧代码 SELECT * 多列无害）。
            acct_cols = {r[1] for r in self._conn.execute(
                "PRAGMA table_info(provider_accounts)")}
            missing = [c for c in ("space_id", "company_id", "agent_id")
                       if c not in acct_cols]
            if missing:
                if self.db_path != ":memory:":
                    import shutil
                    backup = f"{self.db_path}.pre-secret-space.bak"
                    if not os.path.exists(backup):
                        self._conn.commit()
                        shutil.copyfile(self.db_path, backup)
                for col in missing:
                    self._conn.execute(
                        f"ALTER TABLE provider_accounts ADD COLUMN {col} TEXT")
            # 旧库迁移：global_default 增全局备用列（幂等，不删数据）。
            cols = {r[1] for r in self._conn.execute(
                "PRAGMA table_info(global_default)")}
            if "fallback_model_pk" not in cols:
                self._conn.execute(
                    "ALTER TABLE global_default "
                    "ADD COLUMN fallback_model_pk TEXT")
            self._conn.commit()

    # ------------------------------------------------------------------ #
    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def __enter__(self) -> "ModelHubStore":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """多行写入的原子段；异常回滚。"""
        with self._lock:
            try:
                yield
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise

    def _execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur

    # ------------------------------------------------------------------ #
    # Provider
    # ------------------------------------------------------------------ #
    def insert_provider(self, row: Dict[str, Any]) -> Dict[str, Any]:
        values = (
            row["provider_id"], row["display_name"], row["adapter_type"],
            row["protocol"], row.get("base_url"), row["auth_kind"],
            1 if row.get("is_mock") else 0, row.get("status", "not_connected"),
            json.dumps(row["oauth_config"]) if row.get("oauth_config") is not None else None,
            json.dumps(row["last_error"]) if row.get("last_error") is not None else None,
            row["created_at"], row["updated_at"],
        )
        self._execute(
            f"INSERT INTO providers ({', '.join(_PROVIDER_COLS)}) "
            f"VALUES ({', '.join('?' * len(_PROVIDER_COLS))})",
            values,
        )
        return self.get_provider(row["provider_id"])  # type: ignore[return-value]

    def get_provider(self, provider_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM providers WHERE provider_id = ?", (provider_id,)
            ).fetchone()
        return _provider_row(row) if row else None

    def list_providers(self) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM providers ORDER BY created_at, provider_id"
            ).fetchall()
        return [_provider_row(r) for r in rows]

    def update_provider(self, provider_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {c for c in _PROVIDER_COLS if c not in ("provider_id", "created_at")}
        sets, params = [], []
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key in ("oauth_config", "last_error"):
                value = json.dumps(value) if value is not None else None
            elif key == "is_mock":
                value = 1 if value else 0
            sets.append(f"{key} = ?")
            params.append(value)
        if not sets:
            return self.get_provider(provider_id)
        params.append(provider_id)
        self._execute(
            f"UPDATE providers SET {', '.join(sets)} WHERE provider_id = ?",
            tuple(params),
        )
        return self.get_provider(provider_id)

    def delete_provider(self, provider_id: str) -> bool:
        cur = self._execute(
            "DELETE FROM providers WHERE provider_id = ?", (provider_id,)
        )
        return cur.rowcount > 0

    # ------------------------------------------------------------------ #
    # ProviderAccount
    # ------------------------------------------------------------------ #
    def insert_account(self, row: Dict[str, Any]) -> Dict[str, Any]:
        values = (
            row["account_id"], row["provider_id"], row["label"],
            row["credential_ref"], 1 if row.get("credential_present") else 0,
            row.get("space_id"), row.get("company_id"), row.get("agent_id"),
            row["created_at"], row["updated_at"],
        )
        self._execute(
            f"INSERT INTO provider_accounts ({', '.join(_ACCOUNT_COLS)}) "
            f"VALUES ({', '.join('?' * len(_ACCOUNT_COLS))})",
            values,
        )
        return self.get_account(row["account_id"])  # type: ignore[return-value]

    def get_account(self, account_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM provider_accounts WHERE account_id = ?", (account_id,)
            ).fetchone()
        return _account_row(row) if row else None

    def list_accounts(self, provider_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if provider_id is None:
                rows = self._conn.execute(
                    "SELECT * FROM provider_accounts ORDER BY created_at, account_id"
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM provider_accounts WHERE provider_id = ? "
                    "ORDER BY created_at, account_id",
                    (provider_id,),
                ).fetchall()
        return [_account_row(r) for r in rows]

    def update_account(self, account_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {c for c in _ACCOUNT_COLS if c not in ("account_id", "provider_id", "created_at")}
        sets, params = [], []
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key == "credential_present":
                value = 1 if value else 0
            sets.append(f"{key} = ?")
            params.append(value)
        if not sets:
            return self.get_account(account_id)
        params.append(account_id)
        self._execute(
            f"UPDATE provider_accounts SET {', '.join(sets)} WHERE account_id = ?",
            tuple(params),
        )
        return self.get_account(account_id)

    def delete_account(self, account_id: str) -> bool:
        cur = self._execute(
            "DELETE FROM provider_accounts WHERE account_id = ?", (account_id,)
        )
        return cur.rowcount > 0

    # ------------------------------------------------------------------ #
    # Model
    # ------------------------------------------------------------------ #
    def insert_model(self, row: Dict[str, Any]) -> Dict[str, Any]:
        values = (
            row["model_pk"], row["provider_id"], row.get("account_id"),
            row["upstream_model_id"], row["display_name"],
            json.dumps(row.get("capabilities") or {}),
            row.get("capability_source", "unknown"), row.get("context_length"),
            json.dumps(row["pricing"]) if row.get("pricing") is not None else None,
            1 if row.get("enabled", True) else 0, row.get("source", "manual"),
            row["created_at"], row["updated_at"],
        )
        self._execute(
            f"INSERT INTO models ({', '.join(_MODEL_COLS)}) "
            f"VALUES ({', '.join('?' * len(_MODEL_COLS))})",
            values,
        )
        return self.get_model(row["model_pk"])  # type: ignore[return-value]

    def get_model(self, model_pk: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM models WHERE model_pk = ?", (model_pk,)
            ).fetchone()
        return _model_row(row) if row else None

    def get_model_by_ref(self, provider_id: str, upstream_model_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM models WHERE provider_id = ? AND upstream_model_id = ?",
                (provider_id, upstream_model_id),
            ).fetchone()
        return _model_row(row) if row else None

    def list_models(self, provider_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if provider_id is None:
                rows = self._conn.execute(
                    "SELECT * FROM models ORDER BY created_at, model_pk"
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM models WHERE provider_id = ? "
                    "ORDER BY created_at, model_pk",
                    (provider_id,),
                ).fetchall()
        return [_model_row(r) for r in rows]

    def update_model(self, model_pk: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {c for c in _MODEL_COLS if c not in ("model_pk", "provider_id", "created_at")}
        sets, params = [], []
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key in ("capabilities", "pricing"):
                value = json.dumps(value) if value is not None else None
            elif key == "enabled":
                value = 1 if value else 0
            sets.append(f"{key} = ?")
            params.append(value)
        if not sets:
            return self.get_model(model_pk)
        params.append(model_pk)
        self._execute(
            f"UPDATE models SET {', '.join(sets)} WHERE model_pk = ?",
            tuple(params),
        )
        return self.get_model(model_pk)

    def delete_model(self, model_pk: str) -> bool:
        cur = self._execute("DELETE FROM models WHERE model_pk = ?", (model_pk,))
        return cur.rowcount > 0

    # ------------------------------------------------------------------ #
    # AgentModelBinding / GlobalDefault（不设 FK，删除后悬空待 resolve 报错）
    # ------------------------------------------------------------------ #
    def upsert_binding(self, row: Dict[str, Any]) -> Dict[str, Any]:
        self._execute(
            f"INSERT INTO agent_model_bindings ({', '.join(_BINDING_COLS)}) "
            f"VALUES ({', '.join('?' * len(_BINDING_COLS))}) "
            "ON CONFLICT(agent_id) DO UPDATE SET "
            "mode = excluded.mode, default_model_pk = excluded.default_model_pk, "
            "fallback_model_pk = excluded.fallback_model_pk, "
            "fallback_policy = excluded.fallback_policy, "
            "task_rules = excluded.task_rules, updated_at = excluded.updated_at",
            (
                row["agent_id"], row.get("mode", "inherit_global"),
                row.get("default_model_pk"), row.get("fallback_model_pk"),
                row.get("fallback_policy", "on_error"),
                json.dumps(row.get("task_rules") or []),
                row["created_at"], row["updated_at"],
            ),
        )
        return self.get_binding(row["agent_id"])  # type: ignore[return-value]

    def get_binding(self, agent_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM agent_model_bindings WHERE agent_id = ?", (agent_id,)
            ).fetchone()
        return _binding_row(row) if row else None

    def list_bindings(self) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM agent_model_bindings ORDER BY agent_id"
            ).fetchall()
        return [_binding_row(r) for r in rows]

    def delete_binding(self, agent_id: str) -> bool:
        cur = self._execute(
            "DELETE FROM agent_model_bindings WHERE agent_id = ?", (agent_id,)
        )
        return cur.rowcount > 0

    def get_global_default_pk(self) -> Optional[str]:
        with self._lock:
            row = self._conn.execute(
                "SELECT model_pk FROM global_default WHERE id = 1"
            ).fetchone()
        return row["model_pk"] if row else None

    def get_global_fallback_pk(self) -> Optional[str]:
        with self._lock:
            row = self._conn.execute(
                "SELECT fallback_model_pk FROM global_default WHERE id = 1"
            ).fetchone()
        return row["fallback_model_pk"] if row else None

    def set_global_default_pk(self, model_pk: Optional[str],
                              fallback_model_pk: Any = ...) -> None:
        """fallback_model_pk 省略（...）= 保持原备用；显式 None = 清除。"""
        if fallback_model_pk is ...:
            self._execute(
                "INSERT INTO global_default (id, model_pk, updated_at) "
                "VALUES (1, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET model_pk = excluded.model_pk, "
                "updated_at = excluded.updated_at",
                (model_pk, utc_now_iso()),
            )
        else:
            self._execute(
                "INSERT INTO global_default "
                "(id, model_pk, fallback_model_pk, updated_at) "
                "VALUES (1, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET "
                "model_pk = excluded.model_pk, "
                "fallback_model_pk = excluded.fallback_model_pk, "
                "updated_at = excluded.updated_at",
                (model_pk, fallback_model_pk, utc_now_iso()),
            )

    # ------------------------------------------------------------------ #
    # Audit（detail 必须已脱敏）
    # ------------------------------------------------------------------ #
    def append_audit(
        self,
        audit_event_id: str,
        actor: str,
        kind: str,
        detail: Dict[str, Any],
        agent_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        ts = utc_now_iso()
        self._execute(
            "INSERT INTO audit_events (audit_event_id, ts, actor, agent_id, kind, detail) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (audit_event_id, ts, actor, agent_id, kind, json.dumps(detail)),
        )
        return {
            "audit_event_id": audit_event_id, "ts": ts, "actor": actor,
            "agent_id": agent_id, "kind": kind, "detail": detail,
        }

    def list_audit(
        self, agent_id: Optional[str] = None, limit: int = 200
    ) -> List[Dict[str, Any]]:
        with self._lock:
            if agent_id is None:
                rows = self._conn.execute(
                    "SELECT * FROM audit_events ORDER BY ts, audit_event_id LIMIT ?",
                    (limit,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM audit_events WHERE agent_id = ? "
                    "ORDER BY ts, audit_event_id LIMIT ?",
                    (agent_id, limit),
                ).fetchall()
        out = []
        for row in rows:
            d = dict(row)
            d["detail"] = _loads(d["detail"], {})
            out.append(d)
        return out
