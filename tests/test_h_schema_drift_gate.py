"""H Schema drift gate: ORM metadata vs alembic head (database-12ba53b2cdcd).

Census at head (2027-01-01, alembic 1.20.1 / SQLAlchemy 2.1.10):
ORM declares 46 tables; migrated head has 73. Every ORM table exists at
head with identical column set and type affinity -- table/column/type
drift is ZERO and asserted hard below. Two registered exception classes,
exact-set pinned so any addition/removal turns this gate red:

1. MIGRATION_ONLY_TABLES (27): runtime tables owned by raw-SQL modules
   (006 runtime baseline et al.) plus alembic bookkeeping; deliberately
   not ORM models. Autogenerate would propose dropping them -- never
   accept that; add new runtime tables here in the same commit as the
   migration that creates them.
2. MIGRATION_ONLY_INDEXES (98): indexes migrations create on ORM tables
   that the ORM does not declare (002 et al.). Autogenerate would propose
   dropping them. Declaring them in the ORM is the long-term fix; until
   then this registry is the contract -- a migration adding/removing an
   index must update it in the same commit.

ORM-declared indexes must all exist at head (missing = drift, no
exception). A negative control proves the census detects injected drift.
"""
from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _available() -> bool:
    try:
        return (importlib.util.find_spec("alembic.command") is not None
                and importlib.util.find_spec("sqlalchemy") is not None)
    except Exception:
        return False


requires_migrations = pytest.mark.skipif(
    not _available(),
    reason="alembic/sqlalchemy 未安装：装 [migrations] extra 后真跑")

MIGRATION_ONLY_TABLES = frozenset({
    "ai_model_configs",
    "alembic_baseline_tables",
    "alembic_version",
    "audit_events",
    "chain_state",
    "checkpoints",
    "consumed",
    "conversation_turns",
    "dual_signature_evidence",
    "executor_fence",
    "executor_fence_consumed",
    "fence_epoch",
    "human_identities",
    "journal_events",
    "knowledge_vectors",
    "leases",
    "memory_entries",
    "meta",
    "profile_facts",
    "profile_lists",
    "profile_meta",
    "profile_preferences",
    "profile_relationships",
    "provider_metric_samples",
    "revoked_tokens",
    "verification_checkpoints",
    "writer_lease",
})

# (index name, table, columns, unique)
MIGRATION_ONLY_INDEXES = frozenset({
    ('ix_agent_audit_log_agent_id', 'agent_audit_log', ('agent_id',), False),
    ('ix_agent_audit_log_timestamp', 'agent_audit_log', ('timestamp',), False),
    ('ix_agent_capabilities_agent_id', 'agent_capabilities', ('agent_id',), False),
    ('ix_agent_capabilities_capability_name', 'agent_capabilities', ('capability_name',), False),
    ('ix_agent_capabilities_is_active', 'agent_capabilities', ('is_active',), False),
    ('ix_agent_sessions_agent_id', 'agent_sessions', ('agent_id',), False),
    ('ix_agent_sessions_session_key', 'agent_sessions', ('session_key',), True),
    ('ix_agent_sessions_status', 'agent_sessions', ('status',), False),
    ('ix_agent_task_queue_agent_id', 'agent_task_queue', ('agent_id',), False),
    ('ix_agent_task_queue_priority', 'agent_task_queue', ('priority',), False),
    ('ix_agent_task_queue_status', 'agent_task_queue', ('status',), False),
    ('ix_agent_task_queue_task_id', 'agent_task_queue', ('task_id',), False),
    ('ix_ai_models_is_active', 'ai_models', ('is_active',), False),
    ('ix_ai_models_provider', 'ai_models', ('provider',), False),
    ('ix_alerts_severity', 'alerts', ('severity',), False),
    ('ix_alerts_state', 'alerts', ('state',), False),
    ('ix_api_keys_name', 'api_keys', ('name',), False),
    ('ix_api_keys_rotated_from', 'api_keys', ('rotated_from',), False),
    ('ix_api_keys_status', 'api_keys', ('status',), False),
    ('ix_audit_trail_action', 'audit_trail', ('action',), False),
    ('ix_audit_trail_changed_at', 'audit_trail', ('changed_at',), False),
    ('ix_audit_trail_entity', 'audit_trail', ('entity_type', 'entity_id'), False),
    ('ix_budgets_is_active', 'budgets', ('is_active',), False),
    ('ix_budgets_limit_usd', 'budgets', ('limit_usd',), False),
    ('ix_config_snapshots_name', 'config_snapshots', ('name',), False),
    ('ix_cost_tracking_model_timestamp', 'cost_tracking', ('model', 'timestamp'), False),
    ('ix_cost_tracking_user_id_timestamp', 'cost_tracking', ('user_id', 'timestamp'), False),
    ('ix_deployment_configs_strategy', 'deployment_configs', ('strategy',), False),
    ('ix_deployment_releases_config_id', 'deployment_releases', ('config_id',), False),
    ('ix_deployment_releases_deployed_at', 'deployment_releases', ('deployed_at',), False),
    ('ix_deployment_releases_status', 'deployment_releases', ('status',), False),
    ('ix_deployment_releases_version', 'deployment_releases', ('version',), False),
    ('ix_deployments_config_snapshot_id', 'deployments', ('config_snapshot_id',), False),
    ('ix_device_adapters_status', 'device_adapters', ('status',), False),
    ('ix_device_adapters_type', 'device_adapters', ('type',), False),
    ('ix_goals_priority', 'goals', ('priority',), False),
    ('ix_goals_status', 'goals', ('status',), False),
    ('ix_jwt_tokens_revoked_at', 'jwt_tokens', ('revoked_at',), False),
    ('ix_metrics_kind', 'spans', ('kind',), False),
    ('ix_metrics_unit', 'metrics', ('unit',), False),
    ('ix_notification_settings_notification_type', 'notification_settings', ('notification_type',), False),
    ('ix_notification_settings_user_id', 'notification_settings', ('user_id',), False),
    ('ix_plugin_categories_name', 'plugin_categories', ('name',), True),
    ('ix_plugin_categories_parent_id', 'plugin_categories', ('parent_id',), False),
    ('ix_plugin_categories_status', 'plugin_categories', ('status',), False),
    ('ix_plugin_configurations_category_id', 'plugin_configurations', ('category_id',), False),
    ('ix_plugin_configurations_config_key', 'plugin_configurations', ('config_key',), False),
    ('ix_plugin_configurations_config_value', 'plugin_configurations', ('config_value',), False),
    ('ix_plugin_configurations_plugin_id', 'plugin_configurations', ('plugin_id',), False),
    ('ix_plugin_dependencies_dependency_name', 'plugin_dependencies', ('dependency_name',), False),
    ('ix_plugin_execution_history_plugin_id', 'plugin_execution_history', ('plugin_id',), False),
    ('ix_plugin_execution_history_started_at', 'plugin_execution_history', ('started_at',), False),
    ('ix_plugin_execution_history_status', 'plugin_execution_history', ('status',), False),
    ('ix_plugin_versions_released_at', 'plugin_versions', ('released_at',), False),
    ('ix_plugin_versions_status', 'plugin_versions', ('status',), False),
    ('ix_plugins_current_version_id', 'plugins', ('current_version_id',), False),
    ('ix_plugins_is_active', 'plugins', ('is_active',), False),
    ('ix_plugins_status', 'plugins', ('status',), False),
    ('ix_rbac_permissions_resource_action', 'rbac_permissions', ('resource', 'action'), True),
    ('ix_rbac_role_permissions_permission_id', 'rbac_role_permissions', ('permission_id',), False),
    ('ix_rbac_role_permissions_role_id', 'rbac_role_permissions', ('role_id',), False),
    ('ix_rbac_roles_is_system', 'rbac_roles', ('is_system',), False),
    ('ix_rbac_user_roles_role_id', 'rbac_user_roles', ('role_id',), False),
    ('ix_rbac_user_roles_user_id', 'rbac_user_roles', ('user_id',), False),
    ('ix_rbac_users_is_active', 'rbac_users', ('is_active',), False),
    ('ix_resource_consumption_agent_id', 'resource_consumption', ('agent_id',), False),
    ('ix_resource_consumption_resource_type', 'resource_consumption', ('resource_type',), False),
    ('ix_resource_consumption_timestamp', 'resource_consumption', ('timestamp',), False),
    ('ix_sandbox_executions_start_time', 'sandbox_executions', ('start_time',), False),
    ('ix_sandbox_executions_status', 'sandbox_executions', ('status',), False),
    ('ix_sandbox_results_success', 'sandbox_results', ('success',), False),
    ('ix_spans_kind', 'spans', ('kind',), False),
    ('ix_spans_name', 'spans', ('name',), False),
    ('ix_spans_start_time', 'spans', ('start_time',), False),
    ('ix_status_transition_logs_entity', 'status_transition_logs', ('entity_type', 'entity_id'), False),
    ('ix_status_transition_logs_from_to', 'status_transition_logs', ('from_status', 'to_status'), False),
    ('ix_status_transition_logs_timestamp', 'status_transition_logs', ('transitioned_at',), False),
    ('ix_storage_entries_tags', 'storage_entries', ('tags',), False),
    ('ix_system_configurations_config_key', 'system_configurations', ('config_key',), True),
    ('ix_system_configurations_is_sensitive', 'system_configurations', ('is_sensitive',), False),
    ('ix_tasks_priority', 'tasks', ('priority',), False),
    ('ix_tasks_status', 'tasks', ('status',), False),
    ('ix_user_preferences_category', 'user_preferences', ('category',), False),
    ('ix_user_preferences_preference_key', 'user_preferences', ('preference_key',), True),
    ('ix_user_preferences_user_id', 'user_preferences', ('user_id',), False),
    ('ix_workflow_definitions_is_active', 'workflow_definitions', ('is_active',), False),
    ('ix_workflow_definitions_name', 'workflow_definitions', ('name',), True),
    ('ix_workflow_definitions_status', 'workflow_definitions', ('status',), False),
    ('ix_workflow_execution_logs_started_at', 'workflow_execution_logs', ('started_at',), False),
    ('ix_workflow_execution_logs_status', 'workflow_execution_logs', ('status',), False),
    ('ix_workflow_execution_logs_workflow_definition_id', 'workflow_execution_logs', ('workflow_definition_id',), False),
    ('ix_workflow_executions_name', 'workflow_executions', ('workflow_name',), False),
    ('ix_workflow_executions_started_at', 'workflow_executions', ('started_at',), False),
    ('ix_workflow_executions_status', 'workflow_executions', ('status',), False),
    ('ix_workflow_step_executions_started_at', 'workflow_step_executions', ('started_at',), False),
    ('ix_workflow_step_executions_status', 'workflow_step_executions', ('status',), False),
    ('ix_workflow_step_executions_step_name', 'workflow_step_executions', ('step_name',), False),
    ('ix_workflow_step_executions_workflow_execution_id', 'workflow_step_executions', ('workflow_execution_id',), False),
})


def _affinity(declared: str) -> str:
    ty = (declared or "").upper()
    for key in ("INT", "CHAR", "TEXT", "CLOB", "BLOB", "REAL", "FLOA",
                "DOUB", "BOOL", "DATE", "TIME", "JSON", "NUMERIC"):
        if key in ty:
            return key
    return ty


def _census(db_path: Path) -> dict:
    """Drift census of a migrated DB against ORM metadata."""
    from src.integrations.orm_models import Base

    orm = {t.name: {c.name: c for c in t.columns}
           for t in Base.metadata.tables.values()}
    orm_indexes = {i.name for t in Base.metadata.tables.values()
                   for i in t.indexes}
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'")}
        columns, types = {}, {}
        for table in tables:
            info = conn.execute(f"PRAGMA table_info({table})").fetchall()
            columns[table] = {r[1] for r in info}
            types[table] = {r[1]: r[2] for r in info}
        db_indexes = {}
        for name, tbl in conn.execute(
                "SELECT name, tbl_name FROM sqlite_master "
                "WHERE type='index' AND sql IS NOT NULL"):
            cols = tuple(r[2] for r in conn.execute(
                f"PRAGMA index_info({name})"))
            unique = [r[2] for r in conn.execute(
                f"PRAGMA index_list({tbl})") if r[1] == name][0]
            db_indexes[name] = (name, tbl, cols, bool(unique))
    column_drift, type_drift = {}, {}
    for table in sorted(set(orm) & tables):
        if set(orm[table]) != columns[table]:
            column_drift[table] = (
                sorted(set(orm[table]) - columns[table]),
                sorted(columns[table] - set(orm[table])))
        for col in sorted(set(orm[table]) & columns[table]):
            if _affinity(str(orm[table][col].type)) != _affinity(
                    types[table][col]):
                type_drift[f"{table}.{col}"] = (
                    str(orm[table][col].type), types[table][col])
    return {
        "orm_only_tables": sorted(set(orm) - tables),
        "migration_only_tables": frozenset(tables - set(orm)),
        "column_drift": column_drift,
        "type_drift": type_drift,
        "orm_indexes_missing": sorted(orm_indexes - set(db_indexes)),
        "migration_only_indexes": frozenset(
            v for v in db_indexes.values()
            if v[1] in orm and v[0] not in orm_indexes),
    }


def _migrate_head(tmp_path: Path, monkeypatch) -> Path:
    from alembic import command
    from alembic.config import Config

    db = tmp_path / "drift_gate.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db.as_posix()}")
    cfg = Config(str(REPO / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db.as_posix()}")
    command.upgrade(cfg, "head")
    return db


@requires_migrations
def test_orm_metadata_matches_alembic_head(tmp_path, monkeypatch):
    census = _census(_migrate_head(tmp_path, monkeypatch))
    assert census["orm_only_tables"] == [], census["orm_only_tables"]
    assert census["column_drift"] == {}, census["column_drift"]
    assert census["type_drift"] == {}, census["type_drift"]
    assert census["orm_indexes_missing"] == [], (
        census["orm_indexes_missing"])
    assert census["migration_only_tables"] == MIGRATION_ONLY_TABLES, (
        "unregistered migration-only tables: "
        f"{sorted(census['migration_only_tables'] - MIGRATION_ONLY_TABLES)}"
        " / stale registry entries: "
        f"{sorted(MIGRATION_ONLY_TABLES - census['migration_only_tables'])}")
    assert census["migration_only_indexes"] == MIGRATION_ONLY_INDEXES, (
        "unregistered migration-only indexes: "
        f"{sorted(census['migration_only_indexes'] - MIGRATION_ONLY_INDEXES)}"
        " / stale registry entries: "
        f"{sorted(MIGRATION_ONLY_INDEXES - census['migration_only_indexes'])}")


@requires_migrations
def test_census_detects_injected_drift(tmp_path, monkeypatch):
    """Negative control: the gate must see drift, not just pass clean."""
    db = _migrate_head(tmp_path, monkeypatch)
    with sqlite3.connect(db) as conn:
        conn.execute("ALTER TABLE goals ADD COLUMN drift_probe TEXT")
        conn.execute("CREATE TABLE drift_probe_table (id TEXT)")
        conn.execute("CREATE INDEX ix_drift_probe ON tasks (status)")
        conn.commit()
    census = _census(db)
    assert census["column_drift"]["goals"] == ([], ["drift_probe"])
    assert "drift_probe_table" in census["migration_only_tables"]
    assert ("ix_drift_probe", "tasks", ("status",), False) in (
        census["migration_only_indexes"])
    assert census["migration_only_tables"] != MIGRATION_ONLY_TABLES
    assert census["migration_only_indexes"] != MIGRATION_ONLY_INDEXES
