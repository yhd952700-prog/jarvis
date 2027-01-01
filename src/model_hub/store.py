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

import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from src.common.sqlite_connection import connect_sqlite
from src._time import utc_now_iso_aware as utc_now_iso
from src.common.data_paths import hidden_repo_store_path
from src.common.json_codec import dumps_json
from src.common.json_codec import loads_or as _loads
from src.common.catalog_value import (
    base_url_or_none, capability_map_or_empty, capability_map_or_none,
    context_length_or_none, enabled_or_false, label_or_empty,
    label_or_none, preset_row_or_none, pricing_or_none,
    task_rules_or_empty, task_rules_or_none,
)
from src.common.close_context import CloseContextMixin
from src.common.sqlite_store import SqliteCloseMixin

DB_ENV_VAR = "JARVIS_MODEL_HUB_DB"
DB_FILENAME = "model_hub.db"


def default_db_path() -> str:
    """解析 Model Hub DB 路径：JARVIS_MODEL_HUB_DB > JARVIS_DATA_DIR > 仓库根。"""
    return hidden_repo_store_path(DB_FILENAME, env_var=DB_ENV_VAR)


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
                       CHECK (source IN ('discovered', 'manual', 'subscription', 'local_weights')),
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
-- B23 非凭证存储合并：运行时新厂商预设原独立 JSON overlay
-- （vendor_presets_custom.json），现并入 Hub catalogue DB；
-- 旧 JSON 只作一次性迁移源（INSERT OR IGNORE），不再写。
CREATE TABLE IF NOT EXISTS custom_vendor_presets (
    preset_id  TEXT PRIMARY KEY,
    label      TEXT,
    base_url   TEXT,
    model      TEXT,
    hint       TEXT,
    created_at TEXT NOT NULL
);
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


def _provider_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    from src.common.mock_value import stored_is_mock
    d["is_mock"] = stored_is_mock(d["is_mock"])
    # catalog-check-c: stored garbage never rides into the catalogue
    # payload (javascript: base_url, list oauth_config, repr names).
    for key in ("provider_id", "display_name", "adapter_type", "protocol",
                "auth_kind", "status"):
        d[key] = label_or_empty(d.get(key), 200)
    # ci35: auth_kind="none" is a real enum value, not a reserved
    # placeholder -- label judging swallowed it to "", so local
    # (Ollama/weights) providers read as credential-needing and
    # resolve refused them. Exact enum spellings survive.
    for key in ("auth_kind", "status"):
        if d.get(key) == "" and row[key] in _ENUMS[key]:
            d[key] = row[key]
    d["base_url"] = base_url_or_none(d.get("base_url")) or None
    oauth = _loads(d["oauth_config"], None)
    d["oauth_config"] = oauth if isinstance(oauth, dict) else None
    error = _loads(d["last_error"], None)
    d["last_error"] = error if isinstance(error, dict) else None
    return d


def _account_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["credential_present"] = enabled_or_false(d["credential_present"])
    return d


def _model_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["capabilities"] = capability_map_or_empty(_loads(d["capabilities"], {}))
    d["pricing"] = pricing_or_none(_loads(d["pricing"], None))
    d["context_length"] = context_length_or_none(d.get("context_length"))
    d["enabled"] = enabled_or_false(d["enabled"])
    return d


def _binding_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["task_rules"] = task_rules_or_empty(_loads(d["task_rules"], []))
    return d


# catalog-check-c: Hub catalogue write shapes judged at the store
# boundary (service validation stays, this is defence in depth so a
# list name / javascript: base_url / banana enum never crashes
# sqlite binding or rides into the catalogue).
_ENUMS = {
    "auth_kind": ("api_key", "subscription_oauth", "none"),
    "status": ("not_connected", "testing", "connected", "failed", "disabled"),
    "capability_source": ("provider", "manual", "unknown"),
    "source": ("discovered", "manual", "subscription", "local_weights"),
    "mode": ("inherit_global", "independent"),
    "fallback_policy": ("on_error", "on_rate_limit", "never"),
}
_LABEL_FIELDS = {
    "provider_id", "display_name", "adapter_type", "protocol",
    "account_id", "label", "credential_ref", "space_id", "company_id",
    "agent_id", "model_pk", "upstream_model_id", "default_model_pk",
    "fallback_model_pk", "created_at", "updated_at",
}
_NULLABLE_LABELS = {"account_id", "space_id", "company_id", "agent_id",
                    "default_model_pk", "fallback_model_pk"}
_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_CREDENTIAL_REF_RE = re.compile(
    r"model_hub:account:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}"
    r"-[0-9a-f]{4}-[0-9a-f]{12}")


def _judge_field(key, value):
    """Judged write value or raise ValueError (never sqlite-crash)."""
    if key in _ENUMS:
        if value not in _ENUMS[key]:
            raise ValueError(f"{key} shape is invalid")
        return value
    if key == "base_url":
        judged = base_url_or_none(value)
        if judged is None:
            raise ValueError("base_url shape is invalid")
        return judged or None
    if key in _LABEL_FIELDS:
        if value is None and key in _NULLABLE_LABELS:
            return None
        # System-generated exact shapes (ci40266): provider/account
        # ids are uuid4 strings and credential_ref embeds one
        # (``model_hub:account:<uuid>``). The generic label secret
        # scan refused ~1-2% of random uuids (leet-folded label
        # shapes in the hex), so account creation randomly failed
        # with "credential_ref shape is invalid". These exact forms
        # are identifiers, not secret values; every other label
        # keeps the full judgement below.
        if type(value) is str and (
                _UUID_RE.fullmatch(value)
                or (key == "credential_ref"
                    and _CREDENTIAL_REF_RE.fullmatch(value))):
            return value
        judged = label_or_none(value, 512 if key.endswith("_at") else 200)
        if judged is None:
            raise ValueError(f"{key} shape is invalid")
        return judged
    if key == "capabilities":
        judged = capability_map_or_none(value)
        if judged is None:
            raise ValueError("capabilities shape is invalid")
        return judged
    if key == "pricing":
        if value is None:
            return None
        judged = pricing_or_none(value)
        if judged is None:
            raise ValueError("pricing shape is invalid")
        return judged
    if key == "context_length":
        if value is None:
            return None
        judged = context_length_or_none(value)
        if judged is None:
            raise ValueError("context_length shape is invalid")
        return judged
    if key in ("oauth_config", "last_error"):
        if value is not None and not isinstance(value, dict):
            raise ValueError(f"{key} shape is invalid")
        return value
    if key == "task_rules":
        judged = task_rules_or_none(value)
        if judged is None:
            raise ValueError("task_rules shape is invalid")
        return judged
    return value


def _judge_row(row, keys):
    return {k: _judge_field(k, row.get(k)) for k in keys}


class ModelHubStore(SqliteCloseMixin, CloseContextMixin):
    """SQLite 实体存取。线程安全（单连接 + 锁串行化）。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or default_db_path()
        if self.db_path != ":memory:":
            Path(self.db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = connect_sqlite(str(self.db_path), check_same_thread=False, timeout=5.0)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA foreign_keys = ON")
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
            # 本地权重来源迁移（global29B）：旧库 models.source CHECK
            # 不含 local_weights 时重建表保数据（备份先行、幂等）。
            row = self._conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' "
                "AND name='models'").fetchone()
            if row and "local_weights" not in (row[0] or ""):
                if self.db_path != ":memory:":
                    import shutil
                    backup = f"{self.db_path}.pre-local-weights.bak"
                    if not os.path.exists(backup):
                        self._conn.commit()
                        shutil.copyfile(self.db_path, backup)
                self._conn.execute("PRAGMA foreign_keys = OFF")
                self._conn.execute(
                    "ALTER TABLE models RENAME TO models_pre_local_weights")
                self._conn.executescript(_SCHEMA)
                cols = ", ".join(_MODEL_COLS)
                self._conn.execute(
                    f"INSERT INTO models ({cols}) "
                    f"SELECT {cols} FROM models_pre_local_weights")
                self._conn.execute("DROP TABLE models_pre_local_weights")
                self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.commit()

    # ------------------------------------------------------------------ #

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
        row = {**row, **_judge_row(row, (
            "provider_id", "display_name", "adapter_type", "protocol",
            "base_url", "auth_kind", "oauth_config", "last_error",
            "created_at", "updated_at")),
            "status": _judge_field("status", row.get("status", "not_connected"))}
        values = (
            row["provider_id"], row["display_name"], row["adapter_type"],
            row["protocol"], row.get("base_url"), row["auth_kind"],
            1 if enabled_or_false(row.get("is_mock")) else 0, row["status"],
            dumps_json(row["oauth_config"]) if row.get("oauth_config") is not None else None,
            dumps_json(row["last_error"]) if row.get("last_error") is not None else None,
            row["created_at"], row["updated_at"],
        )
        self._execute(
            f"INSERT INTO providers ({', '.join(_PROVIDER_COLS)}) "
            f"VALUES ({', '.join('?' * len(_PROVIDER_COLS))})",
            values,
        )
        return self.get_provider(row["provider_id"])  # type: ignore[return-value]

    def _get_row(self, table: str, column: str, value: str, row_fn):
        """get_provider/account/model/binding 唯一判定（backend-five22）：
        表名/列名只来自内部常量绑定。"""
        with self._lock:
            row = self._conn.execute(
                f"SELECT * FROM {table} WHERE {column} = ?", (value,)
            ).fetchone()
        return row_fn(row) if row else None

    def _list_rows(self, table, order, row_fn, where_col=None, where_value=None):
        """list_* 唯一判定（backend-five23）：表名/列名/排序只来自
        内部常量绑定；where_value 非 None 才过滤（空串也过滤，
        与旧 list_accounts/models 口径一致）。"""
        with self._lock:
            if where_col is None or where_value is None:
                rows = self._conn.execute(
                    f"SELECT * FROM {table} ORDER BY {order}").fetchall()
            else:
                rows = self._conn.execute(
                    f"SELECT * FROM {table} WHERE {where_col} = ? "
                    f"ORDER BY {order}", (where_value,)).fetchall()
        return [row_fn(r) for r in rows]

    def _delete_row(self, table, column, value) -> bool:
        """delete_* 唯一判定（backend-five23）。"""
        cur = self._execute(
            f"DELETE FROM {table} WHERE {column} = ?", (value,))
        return cur.rowcount > 0

    def _update_row(self, table, pk_col, pk, fields, cols, exclude,
                    json_fields, bool_fields, getter):
        """update_* 唯一判定（backend-five23）：provider/account/
        model 此前三份复制——白名单列外忽略、JSON 列 dumps（None
        保留）、bool 列转 0/1、无可更新字段回当前行。"""
        allowed = {c for c in cols if c not in exclude}
        sets, params = [], []
        for key, value in fields.items():
            if key not in allowed:
                continue
            value = _judge_field(key, value)
            if key in json_fields:
                value = dumps_json(value) if value is not None else None
            elif key in bool_fields:
                # catalog-check-b: a written "false" never enables.
                value = 1 if enabled_or_false(value) else 0
            sets.append(f"{key} = ?")
            params.append(value)
        if not sets:
            return getter(pk)
        params.append(pk)
        self._execute(
            f"UPDATE {table} SET {', '.join(sets)} WHERE {pk_col} = ?",
            tuple(params))
        return getter(pk)

    # ------------------------------------------------------------------ #
    # Custom vendor presets (B23: merged from JSON overlay into Hub DB)
    # ------------------------------------------------------------------ #
    def list_custom_presets(self) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT preset_id, label, base_url, model, hint "
                "FROM custom_vendor_presets ORDER BY created_at, preset_id"
            ).fetchall()
        # catalog-check-b: stored bad rows are skipped, never crash
        # or ride a javascript:/userinfo endpoint into the payload.
        out = []
        for r in rows:
            row = preset_row_or_none(
                {"id": r["preset_id"], "label": r["label"],
                 "base_url": r["base_url"], "model": r["model"],
                 "hint": r["hint"]})
            if row is not None:
                out.append(row)
        return out

    def insert_custom_preset(self, item: Dict[str, Any], *,
                             ignore_existing: bool = False) -> None:
        row = preset_row_or_none(item)
        if row is None:
            raise ValueError("custom preset shape is invalid")
        verb = "INSERT OR IGNORE" if ignore_existing else "INSERT"
        self._execute(
            f"{verb} INTO custom_vendor_presets "
            "(preset_id, label, base_url, model, hint, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (row["id"], row["label"], row["base_url"],
             row["model"], row["hint"], utc_now_iso()),
        )

    def _global_pk(self, column):
        """get_global_default/fallback_pk 唯一判定（backend-five23）。"""
        with self._lock:
            row = self._conn.execute(
                f"SELECT {column} FROM global_default WHERE id = 1"
            ).fetchone()
        return row[column] if row else None

    def get_provider(self, provider_id: str) -> Optional[Dict[str, Any]]:
        return self._get_row("providers", "provider_id", provider_id, _provider_row)

    def list_providers(self) -> List[Dict[str, Any]]:
        return self._list_rows(
            "providers", "created_at, provider_id", _provider_row)

    def update_provider(self, provider_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return self._update_row(
            "providers", "provider_id", provider_id, fields, _PROVIDER_COLS,
            ("provider_id", "created_at"), ("oauth_config", "last_error"),
            ("is_mock",), self.get_provider)

    def delete_provider(self, provider_id: str) -> bool:
        return self._delete_row("providers", "provider_id", provider_id)

    # ------------------------------------------------------------------ #
    # ProviderAccount
    # ------------------------------------------------------------------ #
    def insert_account(self, row: Dict[str, Any]) -> Dict[str, Any]:
        row = {**row, **_judge_row(row, (
            "account_id", "provider_id", "label", "credential_ref",
            "space_id", "company_id", "agent_id",
            "created_at", "updated_at"))}
        values = (
            row["account_id"], row["provider_id"], row["label"],
            row["credential_ref"],
            1 if enabled_or_false(row.get("credential_present")) else 0,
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
        return self._get_row("provider_accounts", "account_id", account_id, _account_row)

    def list_accounts(self, provider_id: Optional[str] = None) -> List[Dict[str, Any]]:
        return self._list_rows(
            "provider_accounts", "created_at, account_id", _account_row,
            "provider_id", provider_id)

    def update_account(self, account_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return self._update_row(
            "provider_accounts", "account_id", account_id, fields,
            _ACCOUNT_COLS, ("account_id", "provider_id", "created_at"),
            (), ("credential_present",), self.get_account)

    def delete_account(self, account_id: str) -> bool:
        return self._delete_row("provider_accounts", "account_id", account_id)

    # ------------------------------------------------------------------ #
    # Model
    # ------------------------------------------------------------------ #
    def insert_model(self, row: Dict[str, Any]) -> Dict[str, Any]:
        row = {**row, **_judge_row(row, (
            "model_pk", "provider_id", "account_id", "upstream_model_id",
            "display_name", "capabilities", "context_length", "pricing",
            "created_at", "updated_at")),
            "capability_source": _judge_field(
                "capability_source", row.get("capability_source", "unknown")),
            "source": _judge_field("source", row.get("source", "manual"))}
        values = (
            row["model_pk"], row["provider_id"], row.get("account_id"),
            row["upstream_model_id"], row["display_name"],
            dumps_json(row["capabilities"]),
            row["capability_source"], row["context_length"],
            dumps_json(row["pricing"]) if row["pricing"] is not None else None,
            1 if enabled_or_false(row.get("enabled", True)) else 0,
            row["source"],
            row["created_at"], row["updated_at"],
        )
        self._execute(
            f"INSERT INTO models ({', '.join(_MODEL_COLS)}) "
            f"VALUES ({', '.join('?' * len(_MODEL_COLS))})",
            values,
        )
        return self.get_model(row["model_pk"])  # type: ignore[return-value]

    def get_model(self, model_pk: str) -> Optional[Dict[str, Any]]:
        return self._get_row("models", "model_pk", model_pk, _model_row)

    def get_model_by_ref(self, provider_id: str, upstream_model_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM models WHERE provider_id = ? AND upstream_model_id = ?",
                (provider_id, upstream_model_id),
            ).fetchone()
        return _model_row(row) if row else None

    def list_models(self, provider_id: Optional[str] = None) -> List[Dict[str, Any]]:
        return self._list_rows(
            "models", "created_at, model_pk", _model_row,
            "provider_id", provider_id)

    def update_model(self, model_pk: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return self._update_row(
            "models", "model_pk", model_pk, fields, _MODEL_COLS,
            ("model_pk", "provider_id", "created_at"),
            ("capabilities", "pricing"), ("enabled",), self.get_model)

    def delete_model(self, model_pk: str) -> bool:
        return self._delete_row("models", "model_pk", model_pk)

    # ------------------------------------------------------------------ #
    # AgentModelBinding / GlobalDefault（不设 FK，删除后悬空待 resolve 报错）
    # ------------------------------------------------------------------ #
    def upsert_binding(self, row: Dict[str, Any]) -> Dict[str, Any]:
        row = {**row, **_judge_row(row, (
            "agent_id", "default_model_pk", "fallback_model_pk",
            "task_rules", "created_at", "updated_at")),
            "mode": _judge_field("mode", row.get("mode", "inherit_global")),
            "fallback_policy": _judge_field(
                "fallback_policy", row.get("fallback_policy", "on_error"))}
        self._execute(
            f"INSERT INTO agent_model_bindings ({', '.join(_BINDING_COLS)}) "
            f"VALUES ({', '.join('?' * len(_BINDING_COLS))}) "
            "ON CONFLICT(agent_id) DO UPDATE SET "
            "mode = excluded.mode, default_model_pk = excluded.default_model_pk, "
            "fallback_model_pk = excluded.fallback_model_pk, "
            "fallback_policy = excluded.fallback_policy, "
            "task_rules = excluded.task_rules, updated_at = excluded.updated_at",
            (
                row["agent_id"], row["mode"],
                row.get("default_model_pk"), row.get("fallback_model_pk"),
                row["fallback_policy"],
                dumps_json(row["task_rules"]),
                row["created_at"], row["updated_at"],
            ),
        )
        return self.get_binding(row["agent_id"])  # type: ignore[return-value]

    def get_binding(self, agent_id: str) -> Optional[Dict[str, Any]]:
        return self._get_row("agent_model_bindings", "agent_id", agent_id, _binding_row)

    def list_bindings(self) -> List[Dict[str, Any]]:
        return self._list_rows(
            "agent_model_bindings", "agent_id", _binding_row)

    def delete_binding(self, agent_id: str) -> bool:
        return self._delete_row("agent_model_bindings", "agent_id", agent_id)

    def get_global_default_pk(self) -> Optional[str]:
        return self._global_pk("model_pk")

    def get_global_fallback_pk(self) -> Optional[str]:
        return self._global_pk("fallback_model_pk")

    def set_global_default_pk(self, model_pk: Optional[str],
                              fallback_model_pk: Any = ...) -> None:
        """fallback_model_pk 省略（...）= 保持原备用；显式 None = 清除。"""
        model_pk = _judge_field("default_model_pk", model_pk)
        if fallback_model_pk is not ...:
            fallback_model_pk = _judge_field(
                "fallback_model_pk", fallback_model_pk)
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
            (audit_event_id, ts, actor, agent_id, kind, dumps_json(detail)),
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
