"""路线H守卫：连接纪律单权威普查棘轮 + db_only 26表登记。

存量裸连接文件清单锁定于2026-12-31实测81文件，首批8+第二批37自有store已迁单入口，余33（单入口本体1+只读探针/备份/升级/演练类28+读写混合4的只读站点），只读探针设计见 docs/H-READONLY-PROBE-DESIGN-20261231.md 不盲迁：新增裸连接
文件即红，迁入 src.common.sqlite_connection 后从清单删行。
登记表与 alembic 006 CREATE TABLE 集合逐字对账。
"""
import pathlib
import re
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parents[1]

LEGACY_BARE_CONNECT = frozenset({
    "src/ai/key_limits.py",
    "src/ai/team_store.py",
    "src/ai/tools/oss_tools.py",
    "src/backup/path_rewrite.py",
    "src/benchmarks/sizing.py",
    "src/cli/__init__.py",
    "src/common/backend_suggest_a.py",
    "src/common/sqlite_no_mmap.py",
    "src/company_space/store.py",
    "src/desktop/diagnostics.py",
    "src/desktop/repair.py",
    "src/documents/sqlite_job.py",
    "src/gateway/a2a.py",
    "src/gateway/account_backup.py",
    "src/gateway/account_memory.py",
    "src/gateway/account_usage.py",
    "src/gateway/employees_ext.py",
    "src/gateway/task_unify_residual.py",
    "src/kernels/audit/__init__.py",
    "src/kernels/audit/durability.py",
    "src/kernels/identity/shadow_migrate.py",
    "src/observability/boot_report.py",
    "src/reliability/chaos_drill.py",
    "src/spaces/adapter.py",
    "src/tasks/_queue_paths.py",
    "src/team/store.py",
    "src/tech_ops/db_guard.py",
    "src/upgrade/backups.py",
    "src/upgrade/compat.py",
    "src/upgrade/dataguard.py",
    "src/upgrade/selfcheck.py",
    "src/upgrade/startup_migration.py",
    "src/workbench/agent_registry.py",
})


def test_no_new_bare_sqlite_connect():
    found = {
        str(p.relative_to(ROOT))
        for p in (ROOT / "src").rglob("*.py")
        if "sqlite3.connect" in p.read_text(errors="ignore")
    }
    assert found <= LEGACY_BARE_CONNECT, (
        f"new bare connect files: {sorted(found - LEGACY_BARE_CONNECT)}; "
        "use src.common.sqlite_connection.connect_sqlite")


def test_connect_sqlite_discipline(tmp_path):
    from src.common.sqlite_connection import connect_sqlite
    conn = connect_sqlite(str(tmp_path / "t.db"), row_factory=True)
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 10000
        assert conn.execute("PRAGMA mmap_size").fetchone()[0] == 0
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "delete"
        assert conn.row_factory is sqlite3.Row
    finally:
        conn.close()


def test_db_only_tables_registered():
    from src.integrations.db_only_tables import DB_ONLY_TABLES
    src = (ROOT / "alembic/versions/006_runtime_state_baseline.py").read_text()
    created = set(re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", src))
    marker = re.search(r'_MARKER_TABLE = "(\w+)"', src).group(1)
    created.add(marker)
    assert created == set(DB_ONLY_TABLES)
    assert len(DB_ONLY_TABLES) == 26
    orm = (ROOT / "src/integrations/orm_models.py").read_text()
    orm_tables = set(re.findall(r'__tablename__\s*=\s*["\'](\w+)["\']', orm))
    assert not (orm_tables & set(DB_ONLY_TABLES))


def test_db_only_table_owners_annotated():
    from src.integrations.db_only_tables import (
        DB_ONLY_TABLE_OWNERS, DB_ONLY_TABLES)
    assert set(DB_ONLY_TABLE_OWNERS) == set(DB_ONLY_TABLES)
    assert len(DB_ONLY_TABLE_OWNERS) == 26
    for table, owner in DB_ONLY_TABLE_OWNERS.items():
        owner_path = ROOT / owner
        assert owner_path.is_file(), (table, owner)
        assert re.search(r"\b" + table + r"\b",
                         owner_path.read_text(errors="ignore")), (table, owner)


MIGRATED_BATCH1 = (
    "src/api/providers_metrics.py",
    "src/automation/confirm.py",
    "src/gateway/export_authorization.py",
    "src/kernels/audit/dual_signature.py",
    "src/music/playlists.py",
    "src/office/doc_comments.py",
    "src/office/esign.py",
    "src/spaces/store.py",
)


def test_migrated_batch1_uses_single_entry():
    for rel in MIGRATED_BATCH1:
        text = (ROOT / rel).read_text()
        assert "sqlite3.connect" not in text, rel
        assert "connect_sqlite" in text, rel
        assert rel not in LEGACY_BARE_CONNECT, rel

MIGRATED_BATCH2 = (
    "src/ai/approval.py",
    "src/ai/conversation_store.py",
    "src/ai/host_command/approval.py",
    "src/ai/knowledge/store.py",
    "src/ai/model_config.py",
    "src/ai/personal_context.py",
    "src/artifacts/index.py",
    "src/avatar_state/persistence.py",
    "src/common/sqlite_store.py",
    "src/computer/lease.py",
    "src/data_retention.py",
    "src/distribution/coordination.py",
    "src/evaluation/llm_eval.py",
    "src/gateway/auth.py",
    "src/gateway/be_suggest_c.py",
    "src/gateway/idempotency.py",
    "src/gateway/org.py",
    "src/gateway/task_ledger.py",
    "src/integrations/connection_center.py",
    "src/integrations/paperclip/task_dispatch.py",
    "src/integrations/test_field.py",
    "src/intel/store.py",
    "src/kernels/execution/_journal.py",
    "src/kernels/identity/_persistence.py",
    "src/kernels/memory/store.py",
    "src/knowledge/vector_store.py",
    "src/model_hub/store.py",
    "src/permission_center/store.py",
    "src/security/jwt_handler.py",
    "src/selfmod/ledger.py",
    "src/tasks/local_scheduler.py",
    "src/tasks/reminders.py",
    "src/tasks/routines.py",
    "src/tasks/teach.py",
    "src/upgrade/ledger.py",
    "src/workbench/store.py",
    "src/workflow/store.py",
)
MIXED_RO_REMAINING = (
    "src/ai/key_limits.py",
    "src/ai/team_store.py",
    "src/company_space/store.py",
    "src/kernels/audit/__init__.py",
)

def test_migrated_batch2_uses_single_entry():
    for rel in MIGRATED_BATCH2:
        text = (ROOT / rel).read_text()
        assert "sqlite3.connect" not in text, rel
        assert "connect_sqlite" in text, rel
        assert rel not in LEGACY_BARE_CONNECT, rel

def test_mixed_files_rw_migrated_ro_probe_pending():
    for rel in MIXED_RO_REMAINING:
        text = (ROOT / rel).read_text()
        assert "connect_sqlite" in text, rel
        assert rel in LEGACY_BARE_CONNECT, rel

def test_wal_stores_de_wal():
    for rel in ("src/avatar_state/persistence.py", "src/model_hub/store.py"):
        text = (ROOT / rel).read_text()
        assert not re.search(r"journal_mode\s*=\s*WAL", text, re.I), rel
