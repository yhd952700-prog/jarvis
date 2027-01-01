"""db_only 26 表显式登记 + owner 标注（路线H，2026-12-31）。

H 演练实测：ORM Base 46 表全在库，DB 另有 26 表不在 ORM
metadata（alembic 006 runtime baseline 收进的游离 store 表），
autogenerate 漂移门看不见。此登记是这 26 表的唯一清单，
每表标注 owner store（建表/读写出处模块，006 注释与 src
CREATE TABLE 出处对账）；新增游离表必须先登记此处并标 owner，
tests/test_h_connection_discipline.py 校验登记与 006
CREATE TABLE 集合逐字一致、owner 文件存在且含表名、
与 ORM tablename 不重叠。checkpoints/alembic_baseline_tables
src 内无建表出处，owner 如实标 006 本身，不虚构 store。
"""

from __future__ import annotations

__all__ = ["DB_ONLY_TABLES", "DB_ONLY_TABLE_OWNERS",
           "MIGRATION_ONLY_TABLES", "MIGRATION_ONLY_TABLE_AUTHORITY"]

DB_ONLY_TABLE_OWNERS: dict[str, str] = {
    "ai_model_configs": "src/ai/model_config.py",
    "alembic_baseline_tables": "alembic/versions/006_runtime_state_baseline.py",
    "audit_events": "src/kernels/audit/__init__.py",
    "chain_state": "src/kernels/audit/__init__.py",
    "checkpoints": "alembic/versions/006_runtime_state_baseline.py",
    "consumed": "src/distribution/coordination.py",
    "conversation_turns": "src/ai/conversation_store.py",
    "dual_signature_evidence": "src/kernels/audit/dual_signature.py",
    "executor_fence": "src/kernels/execution/fence.py",
    "executor_fence_consumed": "src/kernels/execution/fence.py",
    "fence_epoch": "src/kernels/execution/fence.py",
    "human_identities": "src/kernels/identity/_persistence.py",
    "journal_events": "src/kernels/execution/_journal.py",
    "knowledge_vectors": "src/knowledge/vector_store.py",
    "leases": "src/distribution/coordination.py",
    "memory_entries": "src/kernels/memory/store.py",
    "meta": "src/distribution/coordination.py",
    "profile_facts": "src/ai/personal_context.py",
    "profile_lists": "src/ai/personal_context.py",
    "profile_meta": "src/ai/personal_context.py",
    "profile_preferences": "src/ai/personal_context.py",
    "profile_relationships": "src/ai/personal_context.py",
    "provider_metric_samples": "src/api/providers_metrics.py",
    "revoked_tokens": "src/security/jwt_handler.py",
    "verification_checkpoints": "src/kernels/audit/verification.py",
    "writer_lease": "src/kernels/audit/__init__.py",
}

DB_ONLY_TABLES: frozenset[str] = frozenset(DB_ONLY_TABLE_OWNERS)

# --- 27 migration-only runtime tables authority disposition
# (database-70d99e54da69) -------------------------------------------------
# Every table at alembic head that ORM metadata does not declare has
# exactly one registered authority below; no table is left as a bare
# name in a test-side exception set. Disposition classes:
#   runtime-owner       raw-SQL store module owns DDL/read/write; the
#                       006 migration only baselines its schema.
#   migration-baseline  no src store creates it; 006 itself is owner.
#   framework           alembic bookkeeping, owned by alembic; read
#                       (never written) by src/upgrade/startup_migration.py.
# Declaring these in ORM was rejected per-table: each already has a
# single raw-SQL owner whose CREATE TABLE is the live DDL authority, so
# an ORM declaration would create a second, drifting authority (the
# exact patch/overlap this registry exists to prevent). The drift gate
# (tests/test_h_schema_drift_gate.py) consumes THIS registry as its
# sole exception list and verifies owner evidence per table.
MIGRATION_ONLY_TABLE_AUTHORITY: dict[str, tuple[str, str]] = {
    table: (
        "migration-baseline"
        if owner.startswith("alembic/versions/")
        else "runtime-owner",
        owner,
    )
    for table, owner in DB_ONLY_TABLE_OWNERS.items()
}
MIGRATION_ONLY_TABLE_AUTHORITY["alembic_version"] = (
    "framework", "src/upgrade/startup_migration.py")

MIGRATION_ONLY_TABLES: frozenset[str] = frozenset(
    MIGRATION_ONLY_TABLE_AUTHORITY)
