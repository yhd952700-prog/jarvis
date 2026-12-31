"""db_only 26 表显式登记（路线H下游，2026-12-31）。

H 演练实测：ORM Base 46 表全在库，DB 另有 26 表不在 ORM
metadata（alembic 006 runtime baseline 收进的游离 store 表），
autogenerate 漂移门看不见。此登记是这 26 表的唯一清单：
新增游离表必须先登记此处并说明 owner store，
tests/test_h_connection_discipline.py 校验登记与 006
CREATE TABLE 集合逐字一致、与 ORM tablename 不重叠。
"""

from __future__ import annotations

__all__ = ["DB_ONLY_TABLES"]

DB_ONLY_TABLES: frozenset[str] = frozenset({
    "ai_model_configs",
    "alembic_baseline_tables",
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
