"""工作流与审批的本地持久化（SQLite，DELETE journal，无 mmap；单连接 + RLock）。

为什么单独一个库
================
流程定义、运行实例、步骤记录、审批待办是"编排层"自己的真相，和任务台账
（``jarvis_tasks.db``，由 ``AIStateManager`` 从 goal 投影）职责不同：台账是
执行层结果的只读投影，这里记录的是"谁在什么时候让哪条流程走到了哪一步"。
两者通过 goal_id 关联，不互相写。

时间统一存 epoch 秒（REAL），对外展示由 API 层转 ISO。
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional, Sequence

from src.common.sqlite_connection import connect_sqlite
from src.common.ids import prefixed_id as _new_id
from src.common.coded_error import CodedError
from src.common.data_paths import repo_root, resolve_store_path
from src.common.json_codec import loads_or as _loads
from src.common.pagination import clamp_page
from src.common.principal_names import (
    principal_or_none as _principal_or_none,
    principals_list_or_none as _principals_list_or_none,
    principals_or_empty as _principals_or_empty,
)
from src.common.sqlite_no_mmap import apply_no_mmap
from src.common.sqlite_store import SqliteTxMixin
from src.common.ttl_value import approval_timeout_or_raise
from src.common.step_value import (
    PLAN_STATUSES as _PLAN_STATUSES,
    STEP_ATTEMPT_MAX as _STEP_ATTEMPT_MAX,
    STEP_SEQ_MAX as _STEP_SEQ_MAX,
    plan_goal_or_none as _plan_goal,
    plan_steps_in as _plan_steps_in,
    plan_steps_out as _plan_steps_out,
    plan_title_or_none as _plan_title,
    step_epoch_or_none as _step_epoch,
    step_id_or_none as _step_id,
    step_int_or_none as _step_int,
    step_label_or_none as _step_label,
    step_payload_or_none as _step_payload,
    step_text_or_none as _step_text,
    step_type_or_none as _step_type,
    workflow_step_out as _workflow_step_out,
)
from src.common.workflow_value import (
    DURABLE_STATES as _DURABLE_STATES,
    TRIGGER_TYPES as _TRIGGER_TYPES,
    owners_or_none as _owners_or_none,
    trigger_rows_or_none as _trigger_rows,
    workflow_bool_or_none as _workflow_bool,
    workflow_definition_out as _definition_out,
    workflow_id_or_none as _workflow_id,
    workflow_label_or_none as _workflow_label,
    workflow_name_or_none as _workflow_name,
    workflow_payload_or_none as _workflow_payload,
    workflow_run_out as _run_out,
    workflow_text_or_none as _workflow_text,
    workflow_trigger_out as _trigger_out,
    workflow_version_or_none as _workflow_version,
)

logger = logging.getLogger(__name__)

WORKFLOW_FILENAME = "jarvis_workflows.db"
WORKFLOW_ENV_VAR = "JARVIS_WORKFLOW_DB"
SCHEMA_VERSION = 1

RUN_STATUSES = (
    "pending",
    "running",
    "waiting_approval",
    "completed",
    "failed",
    "cancelled",
)
TERMINAL_RUN_STATUSES = frozenset({"completed", "failed", "cancelled"})

STEP_STATUSES = (
    "pending",
    "running",
    "waiting_approval",
    "completed",
    "failed",
    "rejected",
    "cancelled",
)

APPROVAL_STATUSES = (
    "pending", "approved", "rejected", "expired", "superseded", "invalidated",
)
TERMINAL_APPROVAL_STATUSES = frozenset(
    {"approved", "rejected", "expired", "superseded", "invalidated"}
)


class StoreError(CodedError):
    """存储层稳定错误（API 层翻译成 HTTP）。"""


def _principal_or_raise(value: Any, field: str) -> str:
    """Principal write-face judgement (principal-check-d): canonical
    via the single authority, garbage/reserved refused neutrally --
    never str()-ified into a repr principal riding the row/audit."""
    judged = _principal_or_none(value)
    if judged is None:
        raise StoreError(400, "invalid_principal",
                         f"{field} 不是有效主体")
    return judged


def _optional_principal_or_raise(value: Any, field: str) -> str:
    if value is None or value == "":
        return ""
    return _principal_or_raise(value, field)


def _reason_text(value: Any) -> str:
    judged = _workflow_text(value)
    return judged if judged is not None else ""


def default_workflow_path() -> str:
    root = repo_root()
    # 缺省库文件放 <root>/data/：容器镜像里 /app 根目录属 root 不可写（USER app），
    # /app/data 已预建并赋权（见 Dockerfile）；桌面/开发布局同样存在 data/。
    # 直接落根上的旧布局（.<文件名>）若已存在则继续沿用，避免已有数据被静默遗弃。
    # CI 证据：Build Verification 曾因 /app/.jarvis_workflows.db 建不了文件而
    # sqlite3.OperationalError: unable to open database file（2026-11-12 定位）。
    modern = str(root / "data" / WORKFLOW_FILENAME)
    legacy = str(root / f".{WORKFLOW_FILENAME}")
    fallback = (
        legacy if os.path.exists(legacy) and not os.path.exists(modern) else modern
    )
    return resolve_store_path(
        WORKFLOW_FILENAME,
        fallback,
        env_var=WORKFLOW_ENV_VAR,
        workspace=True,
    )


def new_approval_id() -> str:
    """Allocate an approval id ahead of the INSERT (Phase 1 item 2).

    The gateway writes the ``card_created`` audit event BEFORE creating the
    card (write-ahead, fail-closed), so it needs the id up front. The id
    space is identical to ``create_approval``'s (``ap_`` + 12 hex chars).
    """
    return _new_id("ap", 12)


def _dumps(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return json.dumps(str(value), ensure_ascii=False)


def _row(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    return dict(row) if row is not None else None


_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workflow_defs (
    def_id            TEXT PRIMARY KEY,
    name              TEXT NOT NULL,
    description       TEXT NOT NULL DEFAULT '',
    enabled           INTEGER NOT NULL DEFAULT 1,
    version           INTEGER NOT NULL DEFAULT 1,
    definition_json   TEXT NOT NULL,
    owner_account_id  TEXT NOT NULL DEFAULT '',
    created_by        TEXT NOT NULL DEFAULT '',
    created_at        REAL NOT NULL,
    updated_at        REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_wf_defs_owner ON workflow_defs(owner_account_id);

CREATE TABLE IF NOT EXISTS workflow_runs (
    run_id             TEXT PRIMARY KEY,
    def_id             TEXT NOT NULL,
    def_version        INTEGER NOT NULL DEFAULT 1,
    definition_json    TEXT NOT NULL,
    name               TEXT NOT NULL DEFAULT '',
    status             TEXT NOT NULL,
    trigger_type       TEXT NOT NULL DEFAULT 'manual',
    trigger_payload_json TEXT NOT NULL DEFAULT '{}',
    inputs_json        TEXT NOT NULL DEFAULT '{}',
    variables_json     TEXT NOT NULL DEFAULT '{}',
    owner_account_id   TEXT NOT NULL DEFAULT '',
    submitted_by       TEXT NOT NULL DEFAULT '',
    space_id           TEXT NOT NULL DEFAULT '',
    durable_state      TEXT NOT NULL DEFAULT '',
    durable_segment    INTEGER NOT NULL DEFAULT 0,
    durable_segment_start TEXT NOT NULL DEFAULT '',
    current_node_id    TEXT,
    outcome            TEXT NOT NULL DEFAULT '',
    error              TEXT,
    error_code         TEXT,
    created_at         REAL NOT NULL,
    started_at         REAL,
    finished_at        REAL,
    updated_at         REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_wf_runs_def ON workflow_runs(def_id, created_at);
CREATE INDEX IF NOT EXISTS idx_wf_runs_status ON workflow_runs(status);
CREATE INDEX IF NOT EXISTS idx_wf_runs_owner ON workflow_runs(owner_account_id);

CREATE TABLE IF NOT EXISTS workflow_steps (
    step_id      TEXT PRIMARY KEY,
    run_id       TEXT NOT NULL,
    node_id      TEXT NOT NULL,
    node_type    TEXT NOT NULL,
    name         TEXT NOT NULL DEFAULT '',
    seq          INTEGER NOT NULL DEFAULT 0,
    status       TEXT NOT NULL,
    attempt      INTEGER NOT NULL DEFAULT 1,
    retryable    INTEGER,
    inputs_json  TEXT NOT NULL DEFAULT '{}',
    outputs_json TEXT NOT NULL DEFAULT '{}',
    error        TEXT,
    error_code   TEXT,
    duration_ms  REAL,
    started_at   REAL,
    finished_at  REAL,
    updated_at   REAL NOT NULL,
    UNIQUE(run_id, node_id)
);
CREATE INDEX IF NOT EXISTS idx_wf_steps_run ON workflow_steps(run_id, seq);

CREATE TABLE IF NOT EXISTS workflow_approvals (
    approval_id      TEXT PRIMARY KEY,
    run_id           TEXT NOT NULL,
    step_id          TEXT NOT NULL,
    node_id          TEXT NOT NULL,
    def_id           TEXT NOT NULL,
    title            TEXT NOT NULL DEFAULT '',
    operation        TEXT NOT NULL DEFAULT '',
    reason           TEXT NOT NULL DEFAULT '',
    approvers_json   TEXT NOT NULL DEFAULT '[]',
    status           TEXT NOT NULL DEFAULT 'pending',
    submitted_by     TEXT NOT NULL DEFAULT '',
    owner_account_id TEXT NOT NULL DEFAULT '',
    decided_by       TEXT NOT NULL DEFAULT '',
    comment          TEXT NOT NULL DEFAULT '',
    created_at       REAL NOT NULL,
    expires_at       REAL,
    decided_at       REAL,
    updated_at       REAL NOT NULL,
    kind             TEXT NOT NULL DEFAULT 'workflow',
    proposer         TEXT NOT NULL DEFAULT '',
    impact           TEXT NOT NULL DEFAULT '',
    consequence      TEXT NOT NULL DEFAULT '',
    targets_json     TEXT NOT NULL DEFAULT '[]',
    action_text      TEXT NOT NULL DEFAULT '',
    source           TEXT NOT NULL DEFAULT 'user_said',
    ref_id           TEXT NOT NULL DEFAULT '',
    superseded_by    TEXT NOT NULL DEFAULT '',
    space_id         TEXT NOT NULL DEFAULT '',
    agent_id         TEXT NOT NULL DEFAULT '',
    amount           REAL,
    risk_level       TEXT NOT NULL DEFAULT '',
    summary_json     TEXT NOT NULL DEFAULT '{}',
    consumed_at      REAL
);
CREATE INDEX IF NOT EXISTS idx_wf_approvals_status ON workflow_approvals(status, created_at);
CREATE INDEX IF NOT EXISTS idx_wf_approvals_run ON workflow_approvals(run_id);
CREATE INDEX IF NOT EXISTS idx_wf_approvals_kind ON workflow_approvals(kind, ref_id);

-- 分步计划（任务 3）：计划本身一张表，计划的“审批”复用 workflow_approvals
--（kind='plan'、ref_id=plan_id），不另起第二套审批。
CREATE TABLE IF NOT EXISTS workflow_plans (
    plan_id          TEXT PRIMARY KEY,
    title            TEXT NOT NULL DEFAULT '',
    goal             TEXT NOT NULL DEFAULT '',
    created_by       TEXT NOT NULL DEFAULT '',
    owner_account_id TEXT NOT NULL DEFAULT '',
    status           TEXT NOT NULL DEFAULT 'draft',
    version          INTEGER NOT NULL DEFAULT 1,
    steps_json       TEXT NOT NULL DEFAULT '[]',
    approval_id      TEXT NOT NULL DEFAULT '',
    created_at       REAL NOT NULL,
    updated_at       REAL NOT NULL,
    started_at       REAL,
    finished_at      REAL
);
CREATE INDEX IF NOT EXISTS idx_wf_plans_status ON workflow_plans(status, created_at);
CREATE INDEX IF NOT EXISTS idx_wf_plans_owner ON workflow_plans(owner_account_id);

CREATE TABLE IF NOT EXISTS workflow_triggers (
    trigger_key   TEXT PRIMARY KEY,
    def_id        TEXT NOT NULL,
    trigger_type  TEXT NOT NULL,
    config_json   TEXT NOT NULL DEFAULT '{}',
    enabled       INTEGER NOT NULL DEFAULT 1,
    last_fired_at REAL,
    next_due_at   REAL,
    updated_at    REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_wf_triggers_due ON workflow_triggers(enabled, next_due_at);
"""


class WorkflowStore(SqliteTxMixin):
    """流程定义 / 运行实例 / 步骤 / 审批 / 触发器 的唯一存储。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = str(db_path or default_workflow_path())
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None
        self._ensure_schema()

    # ── 连接 ────────────────────────────────────────────────

    @property
    def path(self) -> str:
        return self._db_path

    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            directory = os.path.dirname(os.path.abspath(self._db_path))
            if directory:
                os.makedirs(directory, exist_ok=True)
            conn = connect_sqlite(str(self._db_path), timeout=10.0, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            # Charter decision 2 (base): never WAL -- WAL mmaps -shm and dies
            # SIGBUS under quota. apply_no_mmap embodies the same measured
            # rules this block used to (read the current mode first, bounded
            # retry: a journal-mode switch does not honour busy_timeout, so
            # two processes creating the same DB at once race with
            # "database is locked"), plus mmap_size=0 and a read-back check.
            # synchronous=NORMAL + busy_timeout=10000 are set inside it.
            try:
                apply_no_mmap(conn)
            except Exception:
                conn.close()
                raise
            self._conn = conn
        return self._conn

    def _ensure_schema(self) -> None:
        with self._lock:
            conn = self._connection()
            # 旧库迁移必须在建表脚本之前：_SCHEMA 里有引用新列的索引
            # （idx_wf_approvals_kind），先 ALTER 补列，脚本才能跑通。
            # 新库上表还不存在，跳过迁移（建表时新列已有）。
            # durable 接线列（2026-12-19 全球扩展第三批分片 A）：run 的
            # Space 身份与 durable 登记是业务真相，落 store；DBOS 只记
            # 步骤凭据。旧行 space 为空 = 无 Space 身份，如实不用
            # durable，绝不回填伪造。steps.retryable 供 checkpoint
            # 提交窗崩溃后按原语义决定重试与否。
            for table, columns in (
                (
                    "workflow_runs",
                    (
                        ("space_id", "TEXT NOT NULL DEFAULT ''"),
                        ("durable_state", "TEXT NOT NULL DEFAULT ''"),
                        ("durable_segment", "INTEGER NOT NULL DEFAULT 0"),
                        ("durable_segment_start", "TEXT NOT NULL DEFAULT ''"),
                    ),
                ),
                ("workflow_steps", (("retryable", "INTEGER"),)),
            ):
                exists = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone()
                if not exists:
                    continue
                have = {
                    str(row[1]) for row in conn.execute(f"PRAGMA table_info({table})")
                }
                for column, ddl in columns:
                    if column not in have:
                        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
            table_exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table'"
                " AND name='workflow_approvals'"
            ).fetchone()
            if table_exists:
                existing = {
                    str(row[1])
                    for row in conn.execute("PRAGMA table_info(workflow_approvals)")
                }
                for column, ddl in (
                    ("kind", "TEXT NOT NULL DEFAULT 'workflow'"),
                    ("proposer", "TEXT NOT NULL DEFAULT ''"),
                    ("impact", "TEXT NOT NULL DEFAULT ''"),
                    ("consequence", "TEXT NOT NULL DEFAULT ''"),
                    ("targets_json", "TEXT NOT NULL DEFAULT '[]'"),
                    ("action_text", "TEXT NOT NULL DEFAULT ''"),
                    ("source", "TEXT NOT NULL DEFAULT 'user_said'"),
                    ("ref_id", "TEXT NOT NULL DEFAULT ''"),
                    ("superseded_by", "TEXT NOT NULL DEFAULT ''"),
                    # allow-always 作用域绑定（止血线2）：Space/agent/金额
                    # 进指纹，旧行 space/agent 为空、amount 为空，
                    # 只与同为无作用域的规则同桶，跨 Space 不命中。
                    ("space_id", "TEXT NOT NULL DEFAULT ''"),
                    ("agent_id", "TEXT NOT NULL DEFAULT ''"),
                    ("amount", "REAL"),
                    # B21: ai gate rows share this ledger (kind=ai_gate);
                    # risk_level is their gate field, old rows blank.
                    ("risk_level", "TEXT NOT NULL DEFAULT ''"),
                    # B21 remainder: host-command rows share this ledger
                    # (kind=host_command); summary_json is their request
                    # fingerprint, consumed_at their one-shot marker.
                    ("summary_json", "TEXT NOT NULL DEFAULT '{}'"),
                    ("consumed_at", "REAL"),
                ):
                    if column not in existing:
                        conn.execute(
                            f"ALTER TABLE workflow_approvals ADD COLUMN {column} {ddl}"
                        )
            conn.executescript(_SCHEMA)
            conn.execute(
                "INSERT INTO schema_meta(key, value) VALUES('schema_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (str(SCHEMA_VERSION),),
            )
            conn.commit()

    # ── 定义 ────────────────────────────────────────────────

    @staticmethod
    def _judged_definition(definition, owner_account_id, created_by):
        """Store shape judgement (workflow_value); graph
        judgement stays with the TS definition core.  Triggers
        are judged here, before any row lands, so a garbage
        interval/daily can no longer crash sync_triggers after
        the definition was inserted (half-created definition).
        """
        payload = _workflow_payload(definition)
        name = _workflow_name(
            definition.get("name") if isinstance(definition, dict)
            else None)
        description = _workflow_text(
            definition.get("description")
            if isinstance(definition, dict) else None)
        enabled = _workflow_bool(
            definition.get("enabled", True)
            if isinstance(definition, dict) else None)
        owner = _workflow_label(owner_account_id)
        creator = _workflow_label(created_by)
        triggers = _trigger_rows(
            definition.get("triggers")
            if isinstance(definition, dict) else None,
            now=time.time())
        if payload is None or name is None or description is None \
                or enabled is None or owner is None \
                or creator is None or triggers is None:
            raise StoreError(422, "invalid_workflow", "流程形状不合法")
        payload = dict(payload)
        payload["name"] = name
        payload["description"] = description
        payload["enabled"] = enabled
        payload["owner_account_id"] = owner
        payload["created_by"] = creator
        return payload, name, description, enabled, owner, creator

    def create_definition(
        self,
        definition: Dict[str, Any],
        *,
        owner_account_id: str = "",
        created_by: str = "",
    ) -> Dict[str, Any]:
        payload, name, description, enabled, owner, creator = \
            self._judged_definition(
                definition, owner_account_id, created_by)
        def_id = _new_id("wf", 10)
        now = time.time()
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO workflow_defs(def_id, name, description, enabled, version,"
                " definition_json, owner_account_id, created_by, created_at, updated_at)"
                " VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    def_id,
                    name,
                    description,
                    1 if enabled else 0,
                    1,
                    _dumps(payload),
                    owner,
                    creator,
                    now,
                    now,
                ),
            )
        self.sync_triggers(def_id, payload)
        return self.get_definition(def_id) or {}

    def update_definition(
        self, def_id: str, definition: Dict[str, Any],
        *, expected_version: Optional[int] = None,
    ) -> Dict[str, Any]:
        """更新定义；expected_version 给定时原子乐观并发校验。

        版本不符抛 409 ``workflow_version_conflict`` 且零写入——
        图编辑保存不静默覆盖别人（或员工）刚保存的新版。
        """
        judged_id = _workflow_id(def_id)
        if judged_id is None:
            raise StoreError(404, "workflow_not_found", "流程不存在")
        if expected_version is not None:
            expected_version = _workflow_version(expected_version)
            if expected_version is None:
                raise StoreError(
                    422, "invalid_workflow", "流程版本不合法")
        now = time.time()
        with self._tx() as conn:
            current = conn.execute(
                "SELECT * FROM workflow_defs WHERE def_id = ?",
                (judged_id,)
            ).fetchone()
            if current is None:
                raise StoreError(
                    404, "workflow_not_found", f"流程不存在：{judged_id}")
            current_version = _workflow_version(current["version"])
            if current_version is None:
                current_version = 1
            if expected_version is not None \
                    and current_version != expected_version:
                raise StoreError(
                    409, "workflow_version_conflict",
                    f"流程已被修改（当前版本 {current_version}，"
                    f"你编辑的是版本 {expected_version}）；"
                    "请重新加载后再改，保存未覆盖新内容。")
            payload, name, description, enabled, _o, _c = \
                self._judged_definition(
                    definition, current["owner_account_id"]
                    if isinstance(current["owner_account_id"], str)
                    else "",
                    current["created_by"]
                    if isinstance(current["created_by"], str) else "")
            version = current_version + 1
            cursor = conn.execute(
                "UPDATE workflow_defs SET name=?, description=?, enabled=?, version=?,"
                " definition_json=?, updated_at=? WHERE def_id=? AND version=?",
                (
                    name,
                    description,
                    1 if enabled else 0,
                    version,
                    _dumps(payload),
                    now,
                    judged_id,
                    current["version"],
                ),
            )
            if cursor.rowcount != 1:  # 并发竞态下版本已被推进
                raise StoreError(
                    409, "workflow_version_conflict",
                    "流程已被修改；请重新加载后再改，保存未覆盖新内容。")
        self.sync_triggers(judged_id, payload)
        return self.get_definition(judged_id) or {}

    def get_definition(self, def_id: str) -> Optional[Dict[str, Any]]:
        judged_id = _workflow_id(def_id)
        if judged_id is None:
            return None
        with self._lock:
            row = self._connection().execute(
                "SELECT * FROM workflow_defs WHERE def_id = ?",
                (judged_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["definition"] = _loads(item.pop("definition_json"), {})
        return _definition_out(item)

    def list_definitions(
        self,
        *,
        owners: Optional[Sequence[str]] = None,
        include_disabled: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if owners is not None:
            judged = _owners_or_none(owners)
            if not judged:
                return []
            placeholders = ",".join("?" for _ in judged)
            clauses.append(f"owner_account_id IN ({placeholders})")
            params.extend(judged)
        if _workflow_bool(include_disabled) is not True:
            clauses.append("enabled = 1")
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend(clamp_page(limit, offset))
        with self._lock:
            rows = self._connection().execute(
                "SELECT * FROM workflow_defs" + where + " ORDER BY updated_at DESC, def_id DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["definition"] = _loads(item.pop("definition_json"), {})
            items.append(_definition_out(item))
        return items

    def set_definition_enabled(self, def_id: str, enabled: bool) -> Dict[str, Any]:
        judged_id = _workflow_id(def_id)
        judged_enabled = _workflow_bool(enabled)
        if judged_id is None:
            raise StoreError(404, "workflow_not_found", "流程不存在")
        if judged_enabled is None:
            raise StoreError(422, "invalid_workflow", "启用旗标不合法")
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT definition_json FROM workflow_defs WHERE def_id = ?",
                (judged_id,)
            ).fetchone()
            if row is None:
                raise StoreError(
                    404, "workflow_not_found", f"流程不存在：{judged_id}")
            payload = _loads(row["definition_json"], {})
            if not isinstance(payload, dict):
                payload = {}
            payload["enabled"] = judged_enabled
            conn.execute(
                "UPDATE workflow_defs SET enabled=?, definition_json=?, updated_at=? WHERE def_id=?",
                (1 if judged_enabled else 0, _dumps(payload), now,
                 judged_id),
            )
        return self.get_definition(judged_id) or {}

    # ── 运行实例 ────────────────────────────────────────────

    def create_run(
        self,
        definition: Dict[str, Any],
        *,
        def_id: str,
        def_version: int,
        trigger_type: str,
        trigger_payload: Dict[str, Any],
        inputs: Dict[str, Any],
        owner_account_id: str,
        submitted_by: str,
        space_id: str = "",
        durable_state: str = "",
    ) -> Dict[str, Any]:
        judged_definition = _workflow_payload(definition)
        name = _workflow_name(
            definition.get("name")
            if isinstance(definition, dict) else None)
        judged_def_id = _workflow_id(def_id)
        judged_version = _workflow_version(def_version)
        judged_payload = _workflow_payload(trigger_payload)
        judged_inputs = _workflow_payload(inputs)
        owner = _workflow_label(owner_account_id)
        submitter = _workflow_label(submitted_by)
        space = _workflow_label(space_id)
        if judged_definition is None or name is None \
                or judged_def_id is None or judged_version is None \
                or trigger_type not in _TRIGGER_TYPES \
                or judged_payload is None or judged_inputs is None \
                or owner is None or submitter is None \
                or space is None or durable_state not in _DURABLE_STATES:
            raise StoreError(422, "invalid_workflow", "运行形状不合法")
        run_id = _new_id("run", 12)
        now = time.time()
        variables = {"input": dict(judged_inputs), "steps": {},
                     "definition": {"name": name}}
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO workflow_runs(run_id, def_id, def_version, definition_json, name,"
                " status, trigger_type, trigger_payload_json, inputs_json, variables_json,"
                " owner_account_id, submitted_by, space_id, durable_state, current_node_id,"
                " outcome, error, error_code, created_at, started_at, finished_at, updated_at)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    run_id,
                    judged_def_id,
                    judged_version,
                    _dumps(judged_definition),
                    name,
                    "pending",
                    trigger_type,
                    _dumps(judged_payload),
                    _dumps(judged_inputs),
                    _dumps(variables),
                    owner,
                    submitter,
                    space,
                    durable_state,
                    None,
                    "",
                    None,
                    None,
                    now,
                    None,
                    None,
                    now,
                ),
            )
        return self.get_run(run_id) or {}

    def set_run_durable_segment(
        self, run_id: str, *, segment: int, segment_start: str
    ) -> None:
        """登记当前 durable 分段与段首节点（审批通过推进分段时写）。

        分段号与段首是业务真相：进程重启后据此重驱未在 DBOS 启动
        的分段；已启动分段的段首以 DBOS workflow 参数为准，两者
        由同一写入点保持一致。
        """
        judged_id = _workflow_id(run_id)
        judged_segment = _step_int(segment, 0, 1000000)
        judged_start = _workflow_label(segment_start)
        if judged_id is None or judged_segment is None \
                or judged_start is None:
            raise StoreError(422, "invalid_workflow", "分段形状不合法")
        with self._tx() as conn:
            conn.execute(
                "UPDATE workflow_runs SET durable_segment=?,"
                " durable_segment_start=?, updated_at=? WHERE run_id=?",
                (judged_segment, judged_start, time.time(), judged_id),
            )

    def set_run_durable_state(self, run_id: str, durable_state: str) -> None:
        judged_id = _workflow_id(run_id)
        if judged_id is None or durable_state not in _DURABLE_STATES:
            raise StoreError(422, "invalid_workflow", "durable 状态不合法")
        with self._tx() as conn:
            conn.execute(
                "UPDATE workflow_runs SET durable_state=?, updated_at=?"
                " WHERE run_id=?",
                (durable_state, time.time(), judged_id),
            )

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        judged_id = _workflow_id(run_id)
        if judged_id is None:
            return None
        with self._lock:
            row = self._connection().execute(
                "SELECT * FROM workflow_runs WHERE run_id = ?",
                (judged_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["definition"] = _loads(item.pop("definition_json"), {})
        item["inputs"] = _loads(item.pop("inputs_json"), {})
        item["variables"] = _loads(item.pop("variables_json"), {})
        item["trigger_payload"] = _loads(
            item.pop("trigger_payload_json"), {})
        return _run_out(item)

    @staticmethod
    def _visible_space_clause(visible_space_ids):
        """Space 成员门 SQL 子句（与 task_ledger 同形）：None 不限域；
        清单内 Space + 无 Space 行可见，其余 space-bound 行不进
        列表/计数——owner/子树命中不绕成员门。"""
        if visible_space_ids is None:
            return None, []
        # Bare string is one Space, never split per character;
        # a bad shape sees only no-Space rows (fail-closed).
        allowed = _owners_or_none(visible_space_ids) or []
        if not allowed:
            return "(space_id IS NULL OR space_id = '')", []
        return ("(space_id IS NULL OR space_id = '' OR space_id IN "
                f"({','.join('?' for _ in allowed)}))"), allowed

    def list_runs(
        self,
        *,
        owners: Optional[Sequence[str]] = None,
        def_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        visible_space_ids: Optional[Sequence[str]] = None,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if owners is not None:
            judged = _owners_or_none(owners)
            if not judged:
                return []
            placeholders = ",".join("?" for _ in judged)
            clauses.append(f"owner_account_id IN ({placeholders})")
            params.extend(judged)
        if def_id:
            if _workflow_id(def_id) is None:
                return []
            clauses.append("def_id = ?")
            params.append(def_id)
        if status:
            if _workflow_label(status) is None:
                return []
            clauses.append("status = ?")
            params.append(status)
        space_clause, space_params = self._visible_space_clause(
            visible_space_ids)
        if space_clause:
            clauses.append(space_clause)
            params.extend(space_params)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend(clamp_page(limit, offset))
        with self._lock:
            rows = self._connection().execute(
                "SELECT * FROM workflow_runs" + where + " ORDER BY created_at DESC, run_id DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["definition"] = _loads(item.pop("definition_json"), {})
            item["inputs"] = _loads(item.pop("inputs_json"), {})
            item["variables"] = _loads(item.pop("variables_json"), {})
            item["trigger_payload"] = _loads(
                item.pop("trigger_payload_json"), {})
            items.append(_run_out(item))
        return items

    def mark_run_running(self, run_id: str, *, current_node_id: Optional[str] = None) -> None:
        judged_id = _workflow_id(run_id)
        judged_node = None if current_node_id is None \
            else _workflow_id(current_node_id)
        if judged_id is None or (current_node_id is not None
                                 and judged_node is None):
            raise StoreError(422, "invalid_workflow", "运行节点不合法")
        now = time.time()
        with self._tx() as conn:
            conn.execute(
                "UPDATE workflow_runs SET status='running', started_at=COALESCE(started_at, ?),"
                " current_node_id=?, updated_at=? WHERE run_id=?",
                (now, judged_node, now, judged_id),
            )

    def _update_run_node(
        self, run_id: str, node_id: Optional[str], *, status: Optional[str] = None
    ) -> None:
        """run 当前节点写唯一判定（backend-five24）。"""
        judged_id = _workflow_id(run_id)
        judged_node = None if node_id is None else _workflow_id(node_id)
        if judged_id is None or (node_id is not None
                                 and judged_node is None):
            raise StoreError(422, "invalid_workflow", "运行节点不合法")
        run_id, node_id = judged_id, judged_node
        with self._tx() as conn:
            if status is None:
                conn.execute(
                    "UPDATE workflow_runs SET current_node_id=?, updated_at=?"
                    " WHERE run_id=?",
                    (node_id, time.time(), run_id),
                )
            else:
                conn.execute(
                    "UPDATE workflow_runs SET status=?, current_node_id=?,"
                    " updated_at=? WHERE run_id=?",
                    (status, node_id, time.time(), run_id),
                )

    def set_run_node(self, run_id: str, node_id: Optional[str]) -> None:
        self._update_run_node(run_id, node_id)

    def update_run_variables(self, run_id: str, variables: Dict[str, Any]) -> None:
        judged_id = _workflow_id(run_id)
        if judged_id is None or not isinstance(variables, dict) \
                or any(not isinstance(key, str) for key in variables):
            raise StoreError(422, "invalid_workflow", "运行变量不合法")
        encoded = _dumps(variables)
        if len(encoded) > 2000000:
            raise StoreError(422, "invalid_workflow", "运行变量过大")
        with self._tx() as conn:
            conn.execute(
                "UPDATE workflow_runs SET variables_json=?, updated_at=? WHERE run_id=?",
                (encoded, time.time(), judged_id),
            )

    def claim_run_variable(
        self, run_id: str, key: str, value: Dict[str, Any], *,
        approval_id: Optional[str] = None,
    ) -> str:
        """跨进程 CAS 认领 run variable（MCP 写 claim 唯一认领面）。

        读-判-写全在同一 BEGIN IMMEDIATE 事务内（``_tx``），且
        UPDATE 带 ``variables_json`` 原值 CAS 条件：两进程同时认领
        只许一个 ``claimed``，另一个 ``already_claimed`` 且不覆盖
        赢家。此前 approval_flow 仅线程锁 + 分离的 get/update，
        跨进程两网关可双认领双执行，at-most-once 被破。
        带 ``approval_id`` 时同事务复核该单仍 approved/未过期/
        属本 run（防认领瞬间被 supersede/invalidate/过期）。
        返回 claimed/already_claimed/not_found/approval_<status>/
        approval_expired。
        """
        judged_id = _workflow_id(run_id)
        judged_key = _workflow_label(key)
        if judged_id is None or not judged_key \
                or not isinstance(value, dict) \
                or (approval_id is not None
                    and _workflow_id(approval_id) is None):
            raise StoreError(422, "invalid_workflow", "认领形状不合法")
        run_id, key = judged_id, judged_key
        now = time.time()
        with self._tx() as conn:
            if approval_id is not None:
                row = conn.execute(
                    "SELECT run_id, status, expires_at"
                    " FROM workflow_approvals WHERE approval_id=?",
                    (approval_id,)).fetchone()
                if row is None or str(row[0]) != str(run_id):
                    return "not_found"
                if str(row[1]) != "approved":
                    return f"approval_{row[1]}"
                from src.common.expiry import epoch_expired

                if epoch_expired(row[2], now=now):
                    return "approval_expired"
            row = conn.execute(
                "SELECT variables_json FROM workflow_runs WHERE run_id=?",
                (run_id,)).fetchone()
            if row is None:
                return "not_found"
            raw = row[0]
            variables = _loads(raw, {})
            if not isinstance(variables, dict):
                variables = {}
            if variables.get(key):
                return "already_claimed"
            variables[key] = value
            cur = conn.execute(
                "UPDATE workflow_runs SET variables_json=?, updated_at=?"
                " WHERE run_id=? AND variables_json=?",
                (_dumps(variables), now, run_id, raw))
            return "claimed" if cur.rowcount == 1 else "already_claimed"

    def release_run_variable_claim(
        self, run_id: str, key: str, token: str,
    ) -> bool:
        """跨进程 CAS 释放认领：仅当现存 claim 的 token 与之一致
        才摘除（同事务读-判-写 + 原值 CAS），他人 claim 绝不误放。
        返回是否真释放。"""
        judged_id = _workflow_id(run_id)
        judged_key = _workflow_label(key)
        if judged_id is None or not judged_key \
                or not isinstance(token, str) or not token:
            return False
        run_id, key = judged_id, judged_key
        with self._tx() as conn:
            row = conn.execute(
                "SELECT variables_json FROM workflow_runs WHERE run_id=?",
                (run_id,)).fetchone()
            if row is None:
                return False
            raw = row[0]
            variables = _loads(raw, {})
            if not isinstance(variables, dict):
                return False
            claim = variables.get(key)
            if not isinstance(claim, dict) \
                    or claim.get("token") != token:
                return False
            variables.pop(key, None)
            cur = conn.execute(
                "UPDATE workflow_runs SET variables_json=?, updated_at=?"
                " WHERE run_id=? AND variables_json=?",
                (_dumps(variables), time.time(), run_id, raw))
            return cur.rowcount == 1

    def set_run_waiting_approval(self, run_id: str, node_id: str) -> None:
        self._update_run_node(run_id, node_id, status="waiting_approval")

    def finish_run(
        self,
        run_id: str,
        *,
        status: str,
        outcome: str = "",
        error: Optional[str] = None,
        error_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        judged_id = _workflow_id(run_id)
        if judged_id is None:
            raise StoreError(404, "run_not_found", "运行实例不存在")
        if status not in TERMINAL_RUN_STATUSES:
            raise StoreError(
                400, "invalid_status", f"未知运行状态：{status}")
        judged_outcome = _workflow_label(outcome)
        judged_error = None if error is None else _workflow_text(error)
        judged_code = None if error_code is None \
            else _workflow_label(error_code)
        if judged_outcome is None or (error is not None
                                      and judged_error is None) \
                or (error_code is not None and judged_code is None):
            raise StoreError(422, "invalid_workflow", "运行收尾不合法")
        now = time.time()
        with self._tx() as conn:
            cursor = conn.execute(
                "UPDATE workflow_runs SET status=?, outcome=?, error=?, error_code=?,"
                " finished_at=?, updated_at=? WHERE run_id=?",
                (status, judged_outcome, judged_error, judged_code,
                 now, now, judged_id),
            )
            if cursor.rowcount == 0:
                raise StoreError(
                    404, "run_not_found", f"运行实例不存在：{judged_id}")
        return self.get_run(judged_id) or {}

    # ── 步骤 ────────────────────────────────────────────────

    def begin_step(
        self,
        run_id: str,
        *,
        node: Dict[str, Any],
        seq: int,
        inputs: Dict[str, Any],
        attempt: int = 1,
    ) -> Dict[str, Any]:
        # Step shape judgement: src/common/step_value.py.
        run_id = _step_id(run_id)
        node_id = _step_id(node.get("id")) \
            if isinstance(node, dict) else None
        name = _step_label(node.get("name", "")) \
            if isinstance(node, dict) else None
        node_type = _step_type(node.get("type", "")) \
            if isinstance(node, dict) else None
        seq = _step_int(seq, 0, _STEP_SEQ_MAX)
        attempt = _step_int(attempt, 1, _STEP_ATTEMPT_MAX)
        inputs = _step_payload(inputs)
        if run_id is None or node_id is None or name is None \
                or node_type is None or seq is None \
                or attempt is None or inputs is None:
            raise StoreError(422, "invalid_step", "步骤形状不合法")
        now = time.time()
        step_id = _new_id("st", 12)
        with self._tx() as conn:
            existing = conn.execute(
                "SELECT step_id FROM workflow_steps WHERE run_id=? AND node_id=?",
                (run_id, node_id),
            ).fetchone()
            if existing is not None:
                step_id = str(existing["step_id"])
                conn.execute(
                    "UPDATE workflow_steps SET status='running', attempt=?, inputs_json=?,"
                    " outputs_json='{}', error=NULL, error_code=NULL, retryable=NULL,"
                    " started_at=?, finished_at=NULL, duration_ms=NULL, updated_at=?,"
                    " name=?, node_type=? WHERE step_id=?",
                    (
                        attempt,
                        _dumps(inputs),
                        now,
                        now,
                        name,
                        node_type,
                        step_id,
                    ),
                )
            else:
                conn.execute(
                    "INSERT INTO workflow_steps(step_id, run_id, node_id, node_type, name,"
                    " seq, status, attempt, inputs_json, outputs_json, started_at, updated_at)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        step_id,
                        run_id,
                        node_id,
                        node_type,
                        name,
                        seq,
                        "running",
                        attempt,
                        _dumps(inputs),
                        "{}",
                        now,
                        now,
                    ),
                )
        return self.get_step(step_id) or {}

    def finish_step(
        self,
        step_id: str,
        *,
        status: str,
        outputs: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        error_code: Optional[str] = None,
        retryable: Optional[bool] = None,
    ) -> Dict[str, Any]:
        if not isinstance(status, str) or status not in STEP_STATUSES:
            raise StoreError(400, "invalid_status", f"未知步骤状态：{status}")
        step_id = _step_id(step_id)
        if step_id is None:
            raise StoreError(404, "step_not_found", "步骤不存在")
        outputs = _step_payload(outputs)
        if outputs is None:
            raise StoreError(422, "invalid_step", "步骤输出必须是对象")
        if error is not None:
            error = _step_text(error)
            if error is None:
                raise StoreError(422, "invalid_step", "步骤错误文本不合法")
        if error_code is not None:
            error_code = _step_type(error_code)
            if error_code is None:
                raise StoreError(422, "invalid_step", "步骤错误码不合法")
        if retryable is not None and not isinstance(retryable, bool):
            raise StoreError(422, "invalid_step", "retryable 必须是布尔")
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT started_at FROM workflow_steps WHERE step_id=?", (step_id,)
            ).fetchone()
            if row is None:
                raise StoreError(404, "step_not_found", f"步骤不存在：{step_id}")
            started_at = _step_epoch(row["started_at"])
            duration_ms = (
                max(0.0, (now - started_at) * 1000.0)
                if started_at is not None
                else None
            )
            conn.execute(
                "UPDATE workflow_steps SET status=?, outputs_json=?, error=?, error_code=?,"
                " retryable=?, finished_at=?, duration_ms=?, updated_at=? WHERE step_id=?",
                (
                    status,
                    _dumps(outputs),
                    error,
                    error_code,
                    None if retryable is None else (1 if retryable else 0),
                    now,
                    duration_ms,
                    now,
                    step_id,
                ),
            )
        return self.get_step(step_id) or {}

    def mark_step_waiting(self, step_id: str) -> Dict[str, Any]:
        step_id = _step_id(step_id)
        if step_id is None:
            raise StoreError(404, "step_not_found", "步骤不存在")
        with self._tx() as conn:
            cursor = conn.execute(
                "UPDATE workflow_steps SET status='waiting_approval', updated_at=? WHERE step_id=?",
                (time.time(), step_id),
            )
            if cursor.rowcount == 0:
                raise StoreError(404, "step_not_found",
                                 f"步骤不存在：{step_id}")
        return self.get_step(step_id) or {}

    def get_step(self, step_id: str) -> Optional[Dict[str, Any]]:
        step_id = _step_id(step_id)
        if step_id is None:
            return None
        with self._lock:
            row = self._connection().execute(
                "SELECT * FROM workflow_steps WHERE step_id=?", (step_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["inputs"] = _loads(item.pop("inputs_json"), {})
        item["outputs"] = _loads(item.pop("outputs_json"), {})
        return _workflow_step_out(item)

    def get_step_by_node(self, run_id: str, node_id: str) -> Optional[Dict[str, Any]]:
        run_id = _step_id(run_id)
        node_id = _step_id(node_id)
        if run_id is None or node_id is None:
            return None
        with self._lock:
            row = self._connection().execute(
                "SELECT * FROM workflow_steps WHERE run_id=? AND node_id=?",
                (run_id, node_id),
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["inputs"] = _loads(item.pop("inputs_json"), {})
        item["outputs"] = _loads(item.pop("outputs_json"), {})
        return _workflow_step_out(item)

    def list_steps(self, run_id: str) -> List[Dict[str, Any]]:
        run_id = _step_id(run_id)
        if run_id is None:
            return []
        with self._lock:
            rows = self._connection().execute(
                "SELECT * FROM workflow_steps WHERE run_id=? "
                "ORDER BY seq ASC, started_at ASC LIMIT 10000",
                (run_id,),
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["inputs"] = _loads(item.pop("inputs_json"), {})
            item["outputs"] = _loads(item.pop("outputs_json"), {})
            items.append(_workflow_step_out(item))
        return items

    # ── 审批 ────────────────────────────────────────────────

    def create_approval(
        self,
        *,
        run_id: str,
        step_id: str,
        node_id: str,
        def_id: str,
        title: str,
        operation: str,
        reason: str,
        approvers: Sequence[str],
        submitted_by: str,
        owner_account_id: str,
        timeout_seconds: int,
        kind: str = "workflow",
        proposer: str = "",
        impact: str = "",
        consequence: str = "",
        targets: Sequence[str] = (),
        action_text: str = "",
        source: str = "user_said",
        ref_id: str = "",
        approval_id: Optional[str] = None,
        space_id: str = "",
        agent_id: str = "",
        amount: Optional[float] = None,
    ) -> Dict[str, Any]:
        approval_id = approval_id or _new_id("ap", 12)
        now = time.time()
        judged_timeout = approval_timeout_or_raise(timeout_seconds)
        expires_at = (now + judged_timeout
                      if judged_timeout is not None else None)
        # Empty approvers is the owner-fallback contract (owner
        # decides), not garbage; garbage entries still refuse.
        judged_approvers = [] if approvers == [] or approvers == () \
            else _principals_list_or_none(approvers)
        if judged_approvers is None:
            raise StoreError(400, "invalid_principal",
                             "approvers 不是有效主体名单")
        submitted_by = _optional_principal_or_raise(
            submitted_by, "submitted_by")
        owner_account_id = _principal_or_raise(
            owner_account_id, "owner_account_id")
        proposer = _optional_principal_or_raise(proposer, "proposer")
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO workflow_approvals(approval_id, run_id, step_id, node_id, def_id,"
                " title, operation, reason, approvers_json, status, submitted_by,"
                " owner_account_id, created_at, expires_at, updated_at,"
                " kind, proposer, impact, consequence, targets_json, action_text,"
                " source, ref_id, space_id, agent_id, amount)"
                " VALUES(?,?,?,?,?,?,?,?,?,'pending',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    approval_id,
                    run_id,
                    step_id,
                    node_id,
                    def_id,
                    title,
                    operation,
                    reason,
                    _dumps(judged_approvers),
                    submitted_by,
                    owner_account_id,
                    now,
                    expires_at,
                    now,
                    kind,
                    proposer,
                    impact,
                    consequence,
                    _dumps(list(targets)),
                    action_text,
                    source,
                    ref_id,
                    str(space_id or ""),
                    str(agent_id or ""),
                    amount,
                ),
            )
        created = self.get_approval(approval_id) or {}
        self._notify_approval_pending(created)
        return created

    @staticmethod
    def _notify_approval_pending(created: Dict[str, Any]) -> None:
        # S3-2 手机批文：任一审批进入待批 → Web Push 直达机主手机。
        # 建单口（create_approval / create_decision_approval_once）
        # 共用此一处挂钩。best-effort：推送模块自身永不抛异常，
        # 此处再兜一层，推送出任何问题都不许影响审批创建。
        try:
            from src.tasks.approval_push import notify_workflow_approval_pending

            notify_workflow_approval_pending(created)
        except Exception:  # noqa: BLE001 - 推送是增强，不是审批的前置
            pass

    def create_decision_approval_once(
        self,
        *,
        definition: Dict[str, Any],
        def_id: str,
        node_id: str,
        node_name: str,
        title: str,
        operation: str,
        reason: str,
        inputs: Dict[str, Any],
        approvers: Sequence[str],
        submitted_by: str,
        owner_account_id: str,
        timeout_seconds: int,
        space_id: str = "",
        agent_id: str = "",
        reusable_matcher: Any = None,
        max_pending: Any = None,
    ) -> Any:
        """幂等建决策单：查可复用单 + 建 run/step/approval 同一事务。

        ``reusable_matcher(candidates)`` 在 BEGIN IMMEDIATE 事务内
        收到同 def_id 的 pending/approved 候选（审批行 + run
        inputs/variables），返回命中的 approval_id 或 None。命中
        则不建新单，返回 ``(False, 既有审批行)``；未命中在同一
        事务内建齐三行，返回 ``(True, 新审批行)``。

        此前调用方在进程内线程锁下先查后建（且建单本身三事务），
        两网关进程同调用可各建一张待批单、各批一次即双执行。
        SQLite 写锁串行化本事务后，跨进程只许一张。matcher 只做
        纯判定，不得回调本 store（事务内重入会自锁/嵌套事务）。
        """
        now = time.time()
        run_id = _new_id("run", 12)
        step_id = _new_id("st", 12)
        approval_id = _new_id("ap", 12)
        judged_timeout = approval_timeout_or_raise(timeout_seconds)
        expires_at = (now + judged_timeout
                      if judged_timeout is not None else None)
        judged_approvers = [] if approvers == [] or approvers == () \
            else _principals_list_or_none(approvers)
        if judged_approvers is None:
            raise StoreError(400, "invalid_principal",
                             "approvers 不是有效主体名单")
        submitted_by = _optional_principal_or_raise(
            submitted_by, "submitted_by")
        owner_account_id = _principal_or_raise(
            owner_account_id, "owner_account_id")
        with self._tx() as conn:
            if reusable_matcher is not None:
                rows = conn.execute(
                    "SELECT a.*, r.inputs_json AS run_inputs_json,"
                    " r.variables_json AS run_variables_json"
                    " FROM workflow_approvals a"
                    " JOIN workflow_runs r ON r.run_id = a.run_id"
                    " WHERE a.def_id = ?"
                    " AND a.status IN ('pending', 'approved')"
                    " ORDER BY a.created_at DESC",
                    (def_id,),
                ).fetchall()
                candidates = []
                for row in rows:
                    item = dict(row)
                    item["approvers"] = _loads(item.pop("approvers_json"), [])
                    item["targets"] = _loads(item.pop("targets_json"), [])
                    item["inputs"] = _loads(
                        item.pop("run_inputs_json"), {})
                    item["variables"] = _loads(
                        item.pop("run_variables_json"), {})
                    candidates.append(item)
                matched_id = reusable_matcher(candidates)
                if matched_id:
                    for item in candidates:
                        if str(item["approval_id"]) == str(matched_id):
                            item.pop("inputs", None)
                            item.pop("variables", None)
                            return False, item
                    raise StoreError(
                        500, "reusable_matcher_unknown_id",
                        "reusable_matcher 返回了候选集外的 approval_id")
            if max_pending is not None:
                # 待批准入有界（I/J v64）：计数与建单同事务，
                # 并发/重启不能竞过或重置预算；复用命中已在
                # 上面返回，不占新槽。已过期 pending 不计数
                # （批不了的单不该永久堵死新写单）。
                pending_count = conn.execute(
                    "SELECT COUNT(*) FROM workflow_approvals"
                    " WHERE def_id = ? AND status = 'pending'"
                    " AND (expires_at IS NULL OR expires_at > ?)",
                    (def_id, now),
                ).fetchone()[0]
                if pending_count >= max_pending:
                    raise StoreError(
                        503, "mcp_write_pending_busy",
                        "待批准的 MCP 写单已达上限，"
                        "请先处理已有待批单后重试",
                        retryable=True)
            variables = {
                "input": dict(inputs or {}), "steps": {},
                "definition": {"name": definition.get("name", "")}}
            conn.execute(
                "INSERT INTO workflow_runs(run_id, def_id, def_version,"
                " definition_json, name, status, trigger_type,"
                " trigger_payload_json, inputs_json, variables_json,"
                " owner_account_id, submitted_by, space_id, durable_state,"
                " current_node_id, outcome, error, error_code, created_at,"
                " started_at, finished_at, updated_at)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, def_id, 1, _dumps(definition),
                 definition.get("name", ""), "pending", "manual",
                 _dumps({"title": title, "operation": operation}),
                 _dumps(inputs or {}), _dumps(variables),
                 owner_account_id, submitted_by, "", "", None, "",
                 None, None, now, None, None, now),
            )
            conn.execute(
                "INSERT INTO workflow_steps(step_id, run_id, node_id,"
                " node_type, name, seq, status, attempt, inputs_json,"
                " outputs_json, started_at, updated_at)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (step_id, run_id, node_id, "approval", node_name, 1,
                 "running", 1,
                 _dumps({"title": title, "operation": operation}),
                 "{}", now, now),
            )
            conn.execute(
                "INSERT INTO workflow_approvals(approval_id, run_id,"
                " step_id, node_id, def_id, title, operation, reason,"
                " approvers_json, status, submitted_by, owner_account_id,"
                " created_at, expires_at, updated_at, kind, proposer,"
                " impact, consequence, targets_json, action_text, source,"
                " ref_id, space_id, agent_id, amount)"
                " VALUES(?,?,?,?,?,?,?,?,?,'pending',?,?,?,?,?,?,?,?,?,"
                "?,?,?,?,?,?,?)",
                (approval_id, run_id, step_id, node_id, def_id, title,
                 operation, reason, _dumps(judged_approvers), submitted_by,
                 owner_account_id, now, expires_at, now, "workflow", "",
                 "", "", _dumps([]), "", "user_said", "",
                 str(space_id or ""), str(agent_id or ""), None),
            )
        created = self.get_approval(approval_id) or {}
        self._notify_approval_pending(created)
        return True, created

    def create_action_card(
        self,
        *,
        title: str,
        action_text: str,
        targets: Sequence[str],
        risk_note: str,
        impact: str,
        consequence: str,
        proposer: str,
        source: str,
        submitted_by: str,
        owner_account_id: str,
        timeout_seconds: int = 1800,
        approval_id: Optional[str] = None,
        space_id: str = "",
        agent_id: str = "",
        amount: Optional[float] = None,
    ) -> Dict[str, Any]:
        """建一张危险动作确认卡：不挂任何工作流运行，30 分钟过期。

        卡片与工作流审批共用 workflow_approvals 一张表（kind='action_card'），
        决定走同一条 decide_approval，审批中心与聊天卡片看到的是同一条记录。
        ``approval_id`` 可由调用方预分配（Phase 1 item 2：网关先写
        card_created 审计事件再建卡，审计写失败时卡不创建）。
        """
        return self.create_approval(
            run_id="",
            step_id="",
            node_id="",
            def_id="adhoc",
            title=title,
            operation=action_text,
            reason=risk_note,
            approvers=[owner_account_id],
            submitted_by=submitted_by,
            owner_account_id=owner_account_id,
            timeout_seconds=timeout_seconds,
            kind="action_card",
            proposer=proposer,
            impact=impact,
            consequence=consequence,
            targets=targets,
            action_text=action_text,
            source=source,
            approval_id=approval_id,
            space_id=space_id,
            agent_id=agent_id,
            amount=amount,
        )

    def get_approval(self, approval_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._connection().execute(
                "SELECT * FROM workflow_approvals WHERE approval_id=?", (approval_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["approvers"] = _loads(item.pop("approvers_json"), [])
        item["targets"] = _loads(item.pop("targets_json"), [])
        return item

    def list_approvals(
        self,
        *,
        status: Optional[str] = None,
        owners: Optional[Sequence[str]] = None,
        approver: Optional[str] = None,
        run_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if status:
            clauses.append("status = ?")
            params.append(status)
        # principal-check-d: owners bare string is ONE owner, never
        # its characters (owner "a" leaked to owners="alice");
        # approver canonicalises (human:alice == alice); garbage
        # reads empty, fail-closed.
        judged_approver = _principal_or_none(approver) if approver else None
        if owners is not None:
            judged_owners = sorted(_principals_or_empty(owners))
            if not judged_owners and not judged_approver:
                return []
            # 可见性 OR：owner 在子树内，或本人是 approvers 名单成员。
            # approver 命中必须在 SQL 里与 owner 同级参与（旧写法先按
            # owner 过滤、再在 Python 里筛 approver，approver 非 owner
            # 时整行根本查不出来——审批人看不见要自己批的单）。
            visibility = []
            if judged_owners:
                placeholders = ",".join("?" for _ in judged_owners)
                visibility.append(
                    f"owner_account_id IN ({placeholders})")
                params.extend(judged_owners)
            if judged_approver:
                visibility.append(
                    "EXISTS (SELECT 1 FROM json_each(approvers_json) "
                    "WHERE value = ?)")
                params.append(judged_approver)
            clauses.append(f"({' OR '.join(visibility)})")
        elif approver:
            if not judged_approver:
                return []
            clauses.append(
                "EXISTS (SELECT 1 FROM json_each(approvers_json) "
                "WHERE value = ?)")
            params.append(judged_approver)
        if run_id:
            clauses.append("run_id = ?")
            params.append(run_id)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend(clamp_page(limit, offset))
        with self._lock:
            rows = self._connection().execute(
                "SELECT * FROM workflow_approvals" + where
                + " ORDER BY created_at DESC, approval_id DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["approvers"] = _loads(item.pop("approvers_json"), [])
            item["targets"] = _loads(item.pop("targets_json"), [])
            items.append(item)
        return items

    def decide_approval(
        self,
        approval_id: str,
        *,
        decision: str,
        decided_by: str,
        comment: str = "",
    ) -> Dict[str, Any]:
        """原子地把待办置为通过/拒绝；已决定或已过期一律拒绝（幂等安全）。"""
        if decision not in ("approved", "rejected"):
            raise StoreError(400, "invalid_decision", "审批结论只能是 approved 或 rejected")
        decided_by = _principal_or_raise(decided_by, "decided_by")
        comment = _reason_text(comment)
        now = time.time()
        expired = False
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM workflow_approvals WHERE approval_id=?", (approval_id,)
            ).fetchone()
            if row is None:
                raise StoreError(404, "approval_not_found", f"审批不存在：{approval_id}")
            if row["status"] != "pending":
                raise StoreError(
                    409,
                    "approval_already_decided",
                    f"该审批已是 {row['status']}，不能重复处理",
                )
            if str(row["kind"] or "") in ("ai_gate", "host_command"):
                # B21 single ledger, separate decision authorities:
                # gate rows only via ProbationGate.decide (counting),
                # host-command rows only via ApprovalInterface
                # (fingerprint + one-shot consume). Direct store
                # decision would bypass both; engine guard is the
                # first line, this is the backstop for direct callers.
                raise StoreError(
                    409,
                    "approval_not_decidable_here",
                    "该审批须走其专属决定入口，本面不直批",
                )
            from src.common.expiry import epoch_expired

            if epoch_expired(row["expires_at"], now=now):
                # F4：expired 必须真落盘。旧写法在 _tx 内 UPDATE 后
                # raise，事务回滚把 expired 一并撤销，单仍 pending。
                # 现只标记并正常退出事务（提交 expired），出事务后
                # 再抛 409；决定本身不生效、不误放行。
                conn.execute(
                    "UPDATE workflow_approvals SET status='expired', updated_at=?"
                    " WHERE approval_id=? AND status='pending'",
                    (now, approval_id),
                )
                expired = True
            if not expired:
                conn.execute(
                    "UPDATE workflow_approvals SET status=?, decided_by=?, comment=?,"
                    " decided_at=?, updated_at=? WHERE approval_id=?",
                    (decision, decided_by, comment, now, now, approval_id),
                )
                # 计划审批与计划状态同一事务同步：审批中心点通过/拒绝，计划页同步变；
                # 计划页点通过/拒绝同样走本方法（经引擎），审批中心同步变。
                # 只同步尚在待批的计划，防止已叫停/已完成的计划被旧审批翻回去。
                kind = str(row["kind"] or "workflow")
                ref_id = str(row["ref_id"] or "")
                if kind == "plan" and ref_id:
                    plan_status = "approved" if decision == "approved" else "rejected"
                    conn.execute(
                        "UPDATE workflow_plans SET status=?, updated_at=?"
                        " WHERE plan_id=? AND status='pending_approval'",
                        (plan_status, now, ref_id),
                    )
        if expired:
            raise StoreError(
                409, "approval_expired", "该审批已超时自动失效，不能再处理"
            )
        return self.get_approval(approval_id) or {}

    def consume_approval(
        self,
        approval_id: str,
        *,
        operation: str,
        def_id: Optional[str] = None,
        owner_account_id: Optional[str] = None,
        submitted_by: Optional[str] = None,
        decided_after: float = 0,
    ) -> bool:
        """原子消费一条已批准审批：approved → executed，只成功一次。

        单条 UPDATE 把全部绑定谓词写进 WHERE（状态、操作类型、定义、
        归属人、提交人、批准时刻下限、未过期），行数 1 才算消费成功。
        并发或重放的第二个调用者谓词不再成立（状态已是 executed），
        返回 False —— 「批准一次、执行一次」由数据库保证，不靠调用方
        先查后改。绑定不符 / 已过期（decided_at 早于 decided_after，
        或 expires_at 已过）同样返回 False 且不改状态，调用方据先读
        到的记录区分原因。def_id/owner/submitted_by 传 None 表示该面
        无此绑定维度（operation 与一单一次恒绑，不可省）。
        """
        now = time.time()
        clauses = [
            "approval_id=?", "status='approved'", "operation=?",
            "decided_at IS NOT NULL", "decided_at >= ?",
            "(expires_at IS NULL OR expires_at > ?)",
        ]
        params: List[Any] = [
            now, approval_id, operation, float(decided_after), now]
        for column, value in (
            ("def_id", def_id),
            ("owner_account_id", owner_account_id),
            ("submitted_by", submitted_by),
        ):
            if value is not None:
                clauses.append(f"{column}=?")
                params.append(value)
        with self._tx() as conn:
            cursor = conn.execute(
                "UPDATE workflow_approvals SET status='executed', updated_at=?"
                " WHERE " + " AND ".join(clauses),
                tuple(params),
            )
            return int(cursor.rowcount or 0) == 1

    def supersede_approval(
        self,
        approval_id: str,
        *,
        superseded_by: str = "",
        comment: str = "",
    ) -> Dict[str, Any]:
        """R6 Fix-C (R6-4 re-review-after-edit): 把一条审批标记为「已被取代」。

        只有待批 / 已批准 / 已驳回的审批能被取代 -- 已过期与已取代的再
        取代一律 409（它们已经是终态，改了也没有意义）。取代不碰计划
        状态（计划状态由改计划的调用方自己流转），不改 decided_by /
        decided_at（批准/驳回的历史原样保留；待批的本来就没有）；
        superseded_by 指向取代它的新审批，comment 记取代原因。
        """
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM workflow_approvals WHERE approval_id=?", (approval_id,)
            ).fetchone()
            if row is None:
                raise StoreError(404, "approval_not_found", f"审批不存在：{approval_id}")
            if row["status"] not in ("pending", "approved", "rejected"):
                raise StoreError(
                    409,
                    "approval_already_decided",
                    f"该审批已是 {row['status']}，不能再取代",
                )
            conn.execute(
                "UPDATE workflow_approvals SET status='superseded', superseded_by=?,"
                " comment=?, updated_at=? WHERE approval_id=?",
                (superseded_by, comment, now, approval_id),
            )
        return self.get_approval(approval_id) or {}

    def _disposable_approval_row(
        self,
        conn: sqlite3.Connection,
        approval_id: str,
        *,
        actor: str,
        owners: Optional[Sequence[str]],
        space_id: Optional[str],
    ) -> sqlite3.Row:
        """删除/失效的共同门（fail-closed，事务内复核）：

        * actor 必填（403）：无身份处置不执行；
        * owners 给定时卡 owner 不在其中 → 404（与不存在同形，不泄漏
          他人卡的存在）；owners=None 只供已在上层完成 owner 门的
          内部调用方；
        * space_id 给定时与卡的 space_id 不符 → 404（跨 Space 同形）；
        * 非 pending（已决定/已失效/已执行）→ 409，已决定卡不可删改；
        * run 绑定卡 → 409（删了运行永远停在 waiting_approval，取消
          运行走 cancel_pending_approvals）；plan 卡 → 409（删了计划
          永远停在 pending_approval）。
        """
        judged_actor = _principal_or_none(actor)
        if judged_actor is None:
            raise StoreError(403, "approval_actor_required",
                             "删除/失效审批必须有明确操作者")
        row = conn.execute(
            "SELECT * FROM workflow_approvals WHERE approval_id=?",
            (approval_id,),
        ).fetchone()
        if row is None or (
            owners is not None
            and _principal_or_none(row["owner_account_id"])
            not in _principals_or_empty(owners)
        ) or (
            space_id is not None
            and str(row["space_id"] or "") != str(space_id or "")
        ):
            raise StoreError(404, "approval_not_found",
                             f"审批不存在：{approval_id}")
        if row["status"] != "pending":
            raise StoreError(
                409, "approval_already_decided",
                f"该审批已是 {row['status']}，不能删除或失效")
        if str(row["run_id"] or ""):
            raise StoreError(
                409, "approval_bound_to_run",
                "该审批绑定工作流运行，不能单独删除或失效；请取消运行")
        if str(row["kind"] or "") == "plan":
            raise StoreError(
                409, "approval_bound_to_plan",
                "该审批绑定计划，不能单独删除或失效；请处理计划本身")
        return row, judged_actor

    def delete_approval(
        self,
        approval_id: str,
        *,
        actor: str,
        owners: Optional[Sequence[str]] = None,
        space_id: Optional[str] = None,
        reason: str = "",
    ) -> Dict[str, Any]:
        """真删除一张 pending 审批卡，返回删除前快照（供审计留痕）。

        门见 :meth:`_disposable_approval_row`。删除后决定漏斗
        ``apply_approval_decision`` 对该 id 404，绝不执行。审计由
        调用方在删除前写（write-ahead fail-closed，同 card_created
        口径）；本方法只做状态事务，不写审计链。
        """
        with self._tx() as conn:
            row, judged_actor = self._disposable_approval_row(
                conn, approval_id, actor=actor, owners=owners,
                space_id=space_id)
            snapshot = dict(row)
            snapshot["approvers"] = _loads(snapshot.pop("approvers_json"), [])
            snapshot["targets"] = _loads(snapshot.pop("targets_json"), [])
            cursor = conn.execute(
                "DELETE FROM workflow_approvals"
                " WHERE approval_id=? AND status='pending'",
                (approval_id,),
            )
            if int(cursor.rowcount or 0) != 1:
                raise StoreError(409, "approval_already_decided",
                                 "该审批状态已变化，不能删除")
        snapshot["deleted_by"] = judged_actor
        snapshot["delete_reason"] = _reason_text(reason)
        return snapshot

    def invalidate_approval(
        self,
        approval_id: str,
        *,
        actor: str,
        owners: Optional[Sequence[str]] = None,
        space_id: Optional[str] = None,
        reason: str = "",
    ) -> Dict[str, Any]:
        """把 pending 卡置终态 ``invalidated``（保留记录可查）。

        门与删除相同；失效后决定漏斗 409。decided_by/decided_at 记
        失效操作者与时刻（不是批准/拒绝结论，status 明示区别），
        comment 记失效原因。审计由调用方先行（同 delete 口径）。
        """
        now = time.time()
        with self._tx() as conn:
            _row, judged_actor = self._disposable_approval_row(
                conn, approval_id, actor=actor, owners=owners,
                space_id=space_id)
            cursor = conn.execute(
                "UPDATE workflow_approvals SET status='invalidated',"
                " decided_by=?, comment=?, decided_at=?, updated_at=?"
                " WHERE approval_id=? AND status='pending'",
                (judged_actor, _reason_text(reason), now, now, approval_id),
            )
            if int(cursor.rowcount or 0) != 1:
                raise StoreError(409, "approval_already_decided",
                                 "该审批状态已变化，不能失效")
        return self.get_approval(approval_id) or {}

    def cancel_pending_approvals(self, run_id: str, *, comment: str = "") -> int:
        """运行被取消时，把它的待办一并失效，避免待办里残留永远点不动的条目。"""
        now = time.time()
        with self._tx() as conn:
            rows = conn.execute(
                "SELECT approval_id FROM workflow_approvals WHERE run_id=? AND status='pending'",
                (run_id,),
            ).fetchall()
            for row in rows:
                conn.execute(
                    "UPDATE workflow_approvals SET status='expired', comment=?, updated_at=?"
                    " WHERE approval_id=?",
                    (comment, now, row["approval_id"]),
                )
        return len(rows)

    def expire_overdue_approvals(self, now: Optional[float] = None) -> List[Dict[str, Any]]:
        """把超时未处理的待办置为 expired，返回被过期的记录（供引擎终止运行）。"""
        moment = float(now if now is not None else time.time())
        with self._tx() as conn:
            rows = conn.execute(
                "SELECT * FROM workflow_approvals WHERE status='pending'"
                " AND expires_at IS NOT NULL AND expires_at <= ?",
                (moment,),
            ).fetchall()
            ids = [str(row["approval_id"]) for row in rows]
            for approval_id in ids:
                conn.execute(
                    "UPDATE workflow_approvals SET status='expired', updated_at=?"
                    " WHERE approval_id=?",
                    (moment, approval_id),
                )
        return [self.get_approval(approval_id) for approval_id in ids if approval_id]

    # ── 分步计划 ─────────────────────────────────────────────

    def create_plan(
        self,
        *,
        title: str,
        goal: str,
        created_by: str,
        owner_account_id: str,
        steps: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """建草稿计划。步骤容器形状（1..50 步/编号/初始状态/失败
        计数）由 step_value 判定；内容校验（四角色、必填字段）
        在网关层 TS 核心做。"""
        title = _plan_title(title)
        goal = _plan_goal(goal)
        created_by = _step_label(created_by)
        owner_account_id = _step_label(owner_account_id)
        normalized = _plan_steps_in(steps, fresh=True)
        if title is None or goal is None or created_by is None \
                or owner_account_id is None or normalized is None:
            raise StoreError(422, "invalid_plan", "计划形状不合法")
        plan_id = _new_id("pl", 12)
        now = time.time()
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO workflow_plans(plan_id, title, goal, created_by,"
                " owner_account_id, status, version, steps_json, approval_id,"
                " created_at, updated_at)"
                " VALUES(?,?,?,?,?,'draft',1,?,'',?,?)",
                (
                    plan_id,
                    title,
                    goal,
                    created_by,
                    owner_account_id,
                    _dumps(normalized),
                    now,
                    now,
                ),
            )
        return self.get_plan(plan_id) or {}

    def get_plan(self, plan_id: str) -> Optional[Dict[str, Any]]:
        plan_id = _step_id(plan_id)
        if plan_id is None:
            return None
        with self._lock:
            row = self._connection().execute(
                "SELECT * FROM workflow_plans WHERE plan_id=?", (plan_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["steps"] = _plan_steps_out(
            _loads(item.pop("steps_json"), []))
        return item

    def list_plans(
        self,
        *,
        status: Optional[str] = None,
        owners: Optional[Sequence[str]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if status:
            if not isinstance(status, str):
                return []
            clauses.append("status = ?")
            params.append(status)
        if owners is not None:
            # Bare string is one owner, never split per character.
            if isinstance(owners, str):
                owners = [owners]
            if not isinstance(owners, (list, tuple)) or not owners:
                return []
            judged = [_step_label(owner) for owner in owners]
            if any(owner is None for owner in judged):
                return []
            placeholders = ", ".join("?" for _ in judged)
            clauses.append(f"owner_account_id IN ({placeholders})")
            params.extend(judged)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend(clamp_page(limit, offset))
        with self._lock:
            rows = self._connection().execute(
                "SELECT * FROM workflow_plans" + where
                + " ORDER BY created_at DESC, plan_id DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["steps"] = _plan_steps_out(
                _loads(item.pop("steps_json"), []))
            items.append(item)
        return items

    def update_plan(
        self,
        plan_id: str,
        *,
        status: Optional[str] = None,
        steps: Optional[Sequence[Dict[str, Any]]] = None,
        title: Optional[str] = None,
        goal: Optional[str] = None,
        approval_id: Optional[str] = None,
        version: Optional[int] = None,
        started_at: Optional[float] = None,
        finished_at: Optional[float] = None,
    ) -> Dict[str, Any]:
        """只写字段，不校验状态机——状态机在网关层。字段形状
        （状态词表/步骤容器/版本/时刻）由 step_value 判定。"""
        plan_id = _step_id(plan_id)
        if plan_id is None:
            raise StoreError(404, "plan_not_found", "计划不存在")
        if status is not None and status not in _PLAN_STATUSES:
            raise StoreError(422, "invalid_plan", f"未知计划状态：{status}")
        if steps is not None:
            steps = _plan_steps_in(steps, fresh=False)
            if steps is None:
                raise StoreError(422, "invalid_plan", "计划步骤形状不合法")
        if title is not None:
            title = _plan_title(title)
            if title is None:
                raise StoreError(422, "invalid_plan", "计划标题不合法")
        if goal is not None:
            goal = _plan_goal(goal)
            if goal is None:
                raise StoreError(422, "invalid_plan", "计划目标不合法")
        if approval_id is not None and approval_id != "":
            approval_id = _step_id(approval_id)
            if approval_id is None:
                raise StoreError(422, "invalid_plan", "审批编号不合法")
        if version is not None:
            version = _step_int(version, 1, 1000000)
            if version is None:
                raise StoreError(422, "invalid_plan", "计划版本不合法")
        if started_at is not None:
            started_at = _step_epoch(started_at)
            if started_at is None:
                raise StoreError(422, "invalid_plan", "开始时刻不合法")
        if finished_at is not None:
            finished_at = _step_epoch(finished_at)
            if finished_at is None:
                raise StoreError(422, "invalid_plan", "结束时刻不合法")
        now = time.time()
        sets: List[str] = ["updated_at=?"]
        params: List[Any] = [now]
        if status is not None:
            sets.append("status=?")
            params.append(status)
        if steps is not None:
            sets.append("steps_json=?")
            params.append(_dumps(list(steps)))
        if title is not None:
            sets.append("title=?")
            params.append(title)
        if goal is not None:
            sets.append("goal=?")
            params.append(goal)
        if approval_id is not None:
            sets.append("approval_id=?")
            params.append(approval_id)
        if version is not None:
            sets.append("version=?")
            params.append(version)
        if started_at is not None:
            sets.append("started_at=?")
            params.append(started_at)
        if finished_at is not None:
            sets.append("finished_at=?")
            params.append(finished_at)
        params.append(plan_id)
        with self._tx() as conn:
            cursor = conn.execute(
                f"UPDATE workflow_plans SET {', '.join(sets)} WHERE plan_id=?",
                params,
            )
            if cursor.rowcount == 0:
                raise StoreError(404, "plan_not_found", f"计划不存在：{plan_id}")
        return self.get_plan(plan_id) or {}

    # ── 触发器 ──────────────────────────────────────────────

    def sync_triggers(self, def_id: str, definition: Dict[str, Any]) -> None:
        """按定义重建触发器行；manual 不落行（它由 API 直接触发）。

        触发器形状先判定（workflow_value）再删旧行：垃圾
        interval/daily/未知类型拒绝且旧触发器原样保留，
        不再 int()/datetime 崩在删行之后。
        """
        judged_id = _workflow_id(def_id)
        now = time.time()
        rows = _trigger_rows(
            definition.get("triggers")
            if isinstance(definition, dict) else None, now=now)
        if judged_id is None or rows is None:
            raise StoreError(422, "invalid_workflow", "触发器形状不合法")
        with self._tx() as conn:
            conn.execute(
                "DELETE FROM workflow_triggers WHERE def_id=?",
                (judged_id,))
            for index, kind, trigger, next_due in rows:
                conn.execute(
                    "INSERT INTO workflow_triggers(trigger_key, def_id, trigger_type,"
                    " config_json, enabled, last_fired_at, next_due_at, updated_at)"
                    " VALUES(?,?,?,?,1,NULL,?,?)",
                    (
                        f"{judged_id}:{index}",
                        judged_id,
                        kind,
                        _dumps(trigger),
                        next_due,
                        now,
                    ),
                )

    def due_triggers(self, now: Optional[float] = None) -> List[Dict[str, Any]]:
        moment = _step_epoch(now) if now is not None else time.time()
        if moment is None:
            return []
        with self._lock:
            rows = self._connection().execute(
                "SELECT t.*, d.enabled AS def_enabled, d.definition_json"
                " FROM workflow_triggers t JOIN workflow_defs d ON d.def_id = t.def_id"
                " WHERE t.enabled=1 AND d.enabled=1 AND t.next_due_at IS NOT NULL"
                " AND t.next_due_at <= ? ORDER BY t.next_due_at ASC LIMIT 20",
                (moment,),
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["config"] = _loads(item.pop("config_json"), {})
            item["definition"] = _loads(item.pop("definition_json"), {})
            items.append(_trigger_out(item))
        return items

    def event_triggers(self, event_name: str) -> List[Dict[str, Any]]:
        judged_event = _workflow_label(event_name)
        if not judged_event:
            return []
        with self._lock:
            rows = self._connection().execute(
                "SELECT t.*, d.definition_json FROM workflow_triggers t"
                " JOIN workflow_defs d ON d.def_id = t.def_id"
                " WHERE t.enabled=1 AND d.enabled=1 AND t.trigger_type='event'"
                " LIMIT 10000",
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            config = _loads(item.pop("config_json"), {})
            if not isinstance(config, dict) \
                    or config.get("event") != judged_event:
                continue
            item["config"] = config
            item["definition"] = _loads(item.pop("definition_json"), {})
            items.append(_trigger_out(item))
        return items

    def list_triggers(self, *, kind: Optional[str] = None) -> List[Dict[str, Any]]:
        sql = (
            "SELECT t.*, d.enabled AS def_enabled, d.definition_json FROM workflow_triggers t"
            " JOIN workflow_defs d ON d.def_id = t.def_id WHERE 1=1"
        )
        params: List[Any] = []
        if kind:
            if _workflow_label(kind) is None:
                return []
            sql += " AND t.trigger_type = ?"
            params.append(kind)
        sql += " LIMIT 10000"
        with self._lock:
            rows = self._connection().execute(sql, params).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["config"] = _loads(item.pop("config_json"), {})
            item["definition"] = _loads(item.pop("definition_json"), {})
            items.append(_trigger_out(item))
        return items

    def mark_trigger_fired(
        self, trigger_key: str, *, retire: bool = False
    ) -> None:
        judged_key = _workflow_label(trigger_key)
        judged_retire = _workflow_bool(retire)
        if not judged_key or judged_retire is None:
            raise StoreError(422, "invalid_workflow", "触发器标记不合法")
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT config_json FROM workflow_triggers WHERE trigger_key=?",
                (judged_key,),
            ).fetchone()
            if row is None:
                return
            config = _loads(row["config_json"], {})
            next_due: Optional[float] = None
            if not judged_retire and isinstance(config, dict):
                rows = _trigger_rows([config], now=now)
                if rows:
                    next_due = rows[0][3]
            conn.execute(
                "UPDATE workflow_triggers SET last_fired_at=?, next_due_at=?, updated_at=?"
                " WHERE trigger_key=?",
                (now, next_due, now, judged_key),
            )

    # ── 概览 ────────────────────────────────────────────────

    def summary(self, *, owners: Optional[Sequence[str]] = None,
                visible_space_ids: Optional[Sequence[str]] = None
                ) -> Dict[str, Any]:
        run_clauses: List[str] = []
        approval_clauses: List[str] = []
        params_runs: List[Any] = []
        params_approvals: List[Any] = []
        judged_owners = None
        if owners is not None:
            judged_owners = _owners_or_none(owners)
            if not judged_owners:
                return {
                    "definitions": 0,
                    "runs": {status: 0 for status in RUN_STATUSES},
                    "pending_approvals": 0,
                }
            placeholders = ",".join("?" for _ in judged_owners)
            run_clauses.append(f"owner_account_id IN ({placeholders})")
            approval_clauses.append(
                f"owner_account_id IN ({placeholders})")
            params_runs.extend(judged_owners)
            params_approvals.extend(judged_owners)
        space_clause, space_params = self._visible_space_clause(
            visible_space_ids)
        if space_clause:
            run_clauses.append(space_clause)
            approval_clauses.append(space_clause)
            params_runs.extend(space_params)
            params_approvals.extend(space_params)
        run_where = f" WHERE {' AND '.join(run_clauses)}" if run_clauses else ""
        approval_where = f" WHERE {' AND '.join(approval_clauses)}" if approval_clauses else ""
        with self._lock:
            conn = self._connection()
            counts = {status: 0 for status in RUN_STATUSES}
            for row in conn.execute(
                "SELECT status, COUNT(*) AS n FROM workflow_runs" + run_where + " GROUP BY status",
                params_runs,
            ).fetchall():
                if row["status"] in counts:
                    counts[row["status"]] = int(row["n"])
            pending_row = conn.execute(
                "SELECT COUNT(*) AS n FROM workflow_approvals"
                + (approval_where + " AND " if approval_where else " WHERE ")
                + "status='pending'",
                params_approvals,
            ).fetchone()
            if judged_owners is not None:
                placeholders = ",".join("?" for _ in judged_owners)
                defs_row = conn.execute(
                    "SELECT COUNT(*) AS n FROM workflow_defs "
                    f"WHERE owner_account_id IN ({placeholders})",
                    list(judged_owners)).fetchone()
            else:
                defs_row = conn.execute(
                    "SELECT COUNT(*) AS n FROM workflow_defs").fetchone()
        return {
            "definitions": int(defs_row["n"]) if defs_row is not None else 0,
            "runs": counts,
            "pending_approvals": int(pending_row["n"]) if pending_row is not None else 0,
        }


_stores: Dict[str, WorkflowStore] = {}
_stores_lock = threading.Lock()


def get_workflow_store(path: Optional[str] = None) -> WorkflowStore:
    key = str(path or default_workflow_path())
    with _stores_lock:
        store = _stores.get(key)
        if store is None:
            store = WorkflowStore(key)
            _stores[key] = store
        return store


def reset_workflow_stores() -> None:
    """测试用：关闭并清空单例缓存。"""
    with _stores_lock:
        for store in _stores.values():
            try:
                store.close()
            except Exception:  # noqa: BLE001 - 关闭失败不影响测试
                pass
        _stores.clear()
