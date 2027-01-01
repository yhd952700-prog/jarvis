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
           "MIGRATION_ONLY_TABLES", "MIGRATION_ONLY_TABLE_AUTHORITY",
           "RUNTIME_TABLE_INDEX_AUTHORITY", "RUNTIME_TABLE_INDEXES",
           "autogenerate_include_object"]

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

# --- 14 runtime-table indexes authority disposition
# (database-a3d848e81f62, closing the remove_index residue of
# database-a9f462ba6c94) ---------------------------------------------
# Autogenerate against migrated head proposed remove_index x14, every
# one on a migration-only runtime table above (006 x11 + 009 x1 +
# 011 x2), plus remove_table x26 for the tables themselves. Each
# index's single authority is the same raw-SQL owner module that owns
# its table: the owner creates the index by this exact name in its
# own DDL (drift gate verifies the name occurs in the owner file),
# and the migration only baselines it. Declaring them in ORM
# metadata was rejected for the same reason as the tables: it would
# create a second, drifting authority. Instead this registry is the
# sole disposition list and autogenerate_include_object() below --
# wired into alembic/env.py -- excludes exactly these registered
# tables/indexes from autogenerate comparison, so autogenerate
# proposes neither remove_index nor remove_table for them (measured
# diff vs head: empty). Measured limit (database-8021434b41bb
# zero-ops regression, disproving the earlier claim here): excluding
# a migration-only table also excludes its indexes from autogenerate
# comparison, so an UNregistered runtime index does NOT surface in
# autogenerate. Its guard is the drift gate's census exact-set
# (RUNTIME_TABLE_INDEXES): register it here with its owner in the
# same commit as the migration/owner change that creates it, or
# that gate turns red.
# index name -> (table, columns, unique); owner is the table's
# registered owner in MIGRATION_ONLY_TABLE_AUTHORITY.
RUNTIME_TABLE_INDEX_AUTHORITY: dict[
    str, tuple[str, tuple[str, ...], bool]] = {
    "idx_principal": ("audit_events", ("principal_id",), False),
    "idx_scope": ("audit_events", ("scope",), False),
    "idx_timestamp": ("audit_events", ("timestamp",), False),
    "idx_correlation": ("audit_events", ("correlation_id",), False),
    "idx_event_type_outcome": (
        "audit_events", ("event_type", "outcome"), False),
    "idx_ckpt_end": ("verification_checkpoints", ("end_seq",), False),
    "idx_memory_tier": ("memory_entries", ("tier",), False),
    "idx_memory_scope": ("memory_entries", ("scope",), False),
    "idx_memory_key": ("memory_entries", ("key",), False),
    "idx_memory_space": ("memory_entries", ("space_id",), False),
    "idx_conv_principal": (
        "conversation_turns", ("principal_id", "turn", "seq"), False),
    "idx_conv_owner": (
        "conversation_turns", ("owner_principal", "turn", "seq"),
        False),
    "idx_journal_exec": (
        "journal_events", ("execution_id", "seq"), False),
    "idx_revoked_expires": ("revoked_tokens", ("expires_at",), False),
}

# (index name, table, columns, unique) exact-set form consumed by
# the drift gate census (tests/test_h_schema_drift_gate.py).
RUNTIME_TABLE_INDEXES: frozenset[tuple[str, str, tuple[str, ...], bool]] = (
    frozenset(
        (name, table, columns, unique)
        for name, (table, columns, unique)
        in RUNTIME_TABLE_INDEX_AUTHORITY.items()))


def autogenerate_include_object(object_, name, type_, reflected,
                                compare_to) -> bool:
    """Alembic ``include_object`` hook (alembic/env.py sole wiring).

    Excludes exactly the registered migration-only runtime tables
    and their 14 registered indexes from autogenerate comparison;
    everything on ORM tables is compared normally, so ORM-side drift
    still surfaces. Limit (measured database-8021434b41bb): an
    excluded table's indexes are not compared at all, registered or
    not -- unregistered runtime indexes are guarded by the drift
    gate census exact-set, not by autogenerate.
    """
    if type_ == "table":
        return name not in MIGRATION_ONLY_TABLES
    if type_ == "index":
        table = getattr(getattr(object_, "table", None), "name", None)
        registered = RUNTIME_TABLE_INDEX_AUTHORITY.get(name)
        if registered is not None and registered[0] == table:
            return False
    return True
