"""路线H守卫：连接纪律单权威普查棘轮 + db_only 26表登记。

存量裸连接文件清单锁定于2026-12-31实测81文件，首批8+第二批37自有store+第三批15只读探针+第四批读写混合4文件只读站点+第五批备份/快照11文件逐站点分源只读/目标读写已迁单入口，余3（单入口本体2+演练登记不迁1，第六批基准临时库已迁），逐类迁移见 docs/H-READONLY-PROBE-DESIGN-20261231.md 不盲迁：新增裸连接
文件即红，迁入 src.common.sqlite_connection 后从清单删行。
登记表与 alembic 006 CREATE TABLE 集合逐字对账。
"""
import pathlib
import re
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parents[1]

LEGACY_BARE_CONNECT = frozenset({
    "src/common/sqlite_connection.py",
    "src/common/sqlite_no_mmap.py",
    "src/reliability/chaos_drill.py",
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
    from src.integrations.db_only_tables import DB_ONLY_TABLE_OWNERS, DB_ONLY_TABLES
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
MIGRATED_BATCH4_MIXED = (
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

def test_migrated_batch4_mixed_ro_sites_use_readonly_entry():
    for rel in MIGRATED_BATCH4_MIXED:
        text = (ROOT / rel).read_text()
        assert "sqlite3.connect" not in text, rel
        assert "connect_sqlite_readonly" in text, rel
        assert rel not in LEGACY_BARE_CONNECT, rel

def test_wal_stores_de_wal():
    for rel in ("src/avatar_state/persistence.py", "src/model_hub/store.py"):
        text = (ROOT / rel).read_text()
        assert not re.search(r"journal_mode\s*=\s*WAL", text, re.I), rel


MIGRATED_BATCH3_RO_PROBES = (
    "src/ai/tools/oss_tools.py",
    "src/cli/__init__.py",
    "src/common/backend_suggest_a.py",
    "src/desktop/diagnostics.py",
    "src/documents/sqlite_job.py",
    "src/gateway/a2a.py",
    "src/gateway/employees_ext.py",
    "src/gateway/task_unify_residual.py",
    "src/kernels/audit/durability.py",
    "src/observability/boot_report.py",
    "src/spaces/adapter.py",
    "src/tech_ops/db_guard.py",
    "src/upgrade/compat.py",
    "src/upgrade/startup_migration.py",
    "src/workbench/agent_registry.py",
)


def test_migrated_batch3_ro_probes_use_readonly_entry():
    for rel in MIGRATED_BATCH3_RO_PROBES:
        text = (ROOT / rel).read_text()
        assert "sqlite3.connect" not in text, rel
        assert "connect_sqlite_readonly" in text, rel
        assert rel not in LEGACY_BARE_CONNECT, rel
    assert len(LEGACY_BARE_CONNECT) == 3

MIGRATED_BATCH5_BACKUP = (
    "src/backup/path_rewrite.py",
    "src/desktop/repair.py",
    "src/gateway/account_backup.py",
    "src/gateway/account_memory.py",
    "src/gateway/account_usage.py",
    "src/kernels/identity/shadow_migrate.py",
    "src/tasks/_queue_paths.py",
    "src/team/store.py",
    "src/upgrade/backups.py",
    "src/upgrade/dataguard.py",
    "src/upgrade/selfcheck.py",
)

def test_migrated_batch5_backup_uses_single_entry():
    for rel in MIGRATED_BATCH5_BACKUP:
        text = (ROOT / rel).read_text()
        assert "sqlite3.connect" not in text, rel
        assert "connect_sqlite" in text, rel
        assert rel not in LEGACY_BARE_CONNECT, rel


def _seed_db(path, wal=False):
    conn = sqlite3.connect(str(path))
    try:
        if wal:
            assert conn.execute(
                "PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        conn.execute("CREATE TABLE t (x INTEGER)")
        conn.execute("INSERT INTO t VALUES (7)")
        conn.commit()
    finally:
        conn.close()


def test_readonly_entry_discipline(tmp_path):
    import pytest

    from src.common.sqlite_connection import connect_sqlite_readonly
    db = tmp_path / "a b#c.db"
    _seed_db(db)
    before = (db.stat().st_mtime_ns, db.read_bytes()[:100])
    conn = connect_sqlite_readonly(db, row_factory=True)
    try:
        assert conn.execute("SELECT x FROM t").fetchone()[0] == 7
        assert conn.execute("PRAGMA query_only").fetchone()[0] == 1
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 10000
        assert conn.row_factory is sqlite3.Row
        with pytest.raises(sqlite3.Error):
            conn.execute("INSERT INTO t VALUES (8)")
    finally:
        conn.close()
    assert (db.stat().st_mtime_ns, db.read_bytes()[:100]) == before


def test_readonly_entry_missing_fails_loud_creates_nothing(tmp_path):
    import pytest

    from src.common.sqlite_connection import connect_sqlite_readonly
    missing = tmp_path / "nope.db"
    with pytest.raises(sqlite3.OperationalError):
        connect_sqlite_readonly(missing)
    assert not missing.exists()


def test_readonly_entry_wal_and_immutable(tmp_path):
    from src.common.sqlite_connection import connect_sqlite_readonly
    wal_db = tmp_path / "wal.db"
    _seed_db(wal_db, wal=True)
    conn = connect_sqlite_readonly(wal_db)
    try:
        assert conn.execute("SELECT x FROM t").fetchone()[0] == 7
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "wal"
    finally:
        conn.close()
    snap = tmp_path / "snap.db"
    _seed_db(snap)
    conn = connect_sqlite_readonly(snap, immutable=True)
    try:
        assert conn.execute("SELECT x FROM t").fetchone()[0] == 7
    finally:
        conn.close()


def test_readonly_busy_timeout_ms_param(tmp_path):
    # audit _open_snapshot pre-migration lock patience was 30s; the
    # entry must not silently shrink it to the house 10s default.
    import pytest

    from src.common.sqlite_connection import connect_sqlite_readonly
    db = tmp_path / "busy.db"
    _seed_db(db)
    conn = connect_sqlite_readonly(db, busy_timeout_ms=30000)
    try:
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 30000
    finally:
        conn.close()
    with pytest.raises(ValueError, match="busy timeout"):
        connect_sqlite_readonly(db, busy_timeout_ms=-1)
    with pytest.raises(ValueError, match="busy timeout"):
        connect_sqlite_readonly(db, busy_timeout_ms=True)


def test_readonly_vacuum_into_needs_query_only_off(tmp_path):
    # durability.vacuum_into companion: source mode=ro, destination
    # written by VACUUM INTO; default query_only would block it.
    from src.common.sqlite_connection import connect_sqlite_readonly
    src_db = tmp_path / "src.db"
    _seed_db(src_db)
    dst = tmp_path / "dst.db"
    conn = connect_sqlite_readonly(src_db, query_only=False)
    try:
        conn.execute("VACUUM INTO ?", (str(dst),))
    finally:
        conn.close()
    check = connect_sqlite_readonly(dst)
    try:
        assert check.execute("SELECT x FROM t").fetchone()[0] == 7
    finally:
        check.close()


def test_backup_target_restores_live_wal_db(tmp_path):
    # Upgrade rollback target may be a live WAL db held open by the
    # service: connect_sqlite journal switch fails locked (verified),
    # backup target must not switch journal, backup API overwrites.
    from src.common.sqlite_connection import (
        connect_sqlite_backup_target, connect_sqlite_readonly)
    src_db = tmp_path / "src.db"
    _seed_db(src_db)
    live = tmp_path / "live.db"
    holder = sqlite3.connect(str(live))
    try:
        assert holder.execute(
            "PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        holder.execute("CREATE TABLE t (x INTEGER)")
        holder.execute("INSERT INTO t VALUES (1)")
        holder.commit()
        source = connect_sqlite_readonly(src_db)
        try:
            dest = connect_sqlite_backup_target(live, busy_timeout_ms=5000)
            try:
                assert dest.execute(
                    "PRAGMA busy_timeout").fetchone()[0] == 5000
                source.backup(dest)
            finally:
                dest.close()
        finally:
            source.close()
        assert holder.execute("SELECT x FROM t").fetchone()[0] == 7
    finally:
        holder.close()


def _create_columns(text):
    out = {}
    for m in re.finditer(
            r"CREATE TABLE IF NOT EXISTS (\w+)\s*\((.*?)\)\s*(?:;|\"\"\"|'''|\")",
            text, re.S | re.I):
        cols = []
        for line in m.group(2).splitlines():
            line = line.strip().rstrip(",")
            if not line or line.startswith("--"):
                continue
            word = line.split()[0].strip('"`[]')
            if word.upper() in ("PRIMARY", "UNIQUE", "CHECK",
                                "FOREIGN", "CONSTRAINT"):
                continue
            cols.append(word)
        out[m.group(1)] = cols
    return out


def test_db_only_owner_columns_covered_by_alembic_chain():
    # 26表登记后续: owner CREATE 列必须全在 006+009 链内, 否则
    # alembic head 新库与 owner schema 漂移且漂移门看不见。
    # 唯一链内多余列 api_key_enc: 凭证迁 vault 后 owner 门控真删。
    from src.integrations.db_only_tables import DB_ONLY_TABLE_OWNERS
    chain = _create_columns(
        (ROOT / "alembic/versions/006_runtime_state_baseline.py")
        .read_text())
    nine = (ROOT / "alembic/versions/009_db_only_owner_columns.py"
            ).read_text()
    for table, block in re.findall(
            r'"(\w+)": \[(.*?)\n    \]', nine, re.S):
        chain.setdefault(table, []).extend(
            re.findall(r'\("(\w+)",', block))
    for table, owner in DB_ONLY_TABLE_OWNERS.items():
        if table == "alembic_baseline_tables":
            continue  # 006 marker 本身, 无 owner CREATE
        owner_cols = _create_columns(
            (ROOT / owner).read_text(errors="ignore"))[table]
        missing = [c for c in owner_cols if c not in chain[table]]
        assert not missing, (table, missing)
        extra = [c for c in chain[table] if c not in owner_cols]
        assert extra in ([], ["api_key_enc"]), (table, extra)


def test_migrated_batch6_benchmark_and_drill_exemption():
    text = (ROOT / "src/benchmarks/sizing.py").read_text()
    assert "sqlite3.connect" not in text
    assert "connect_sqlite" in text
    assert "src/benchmarks/sizing.py" not in LEGACY_BARE_CONNECT
    # 演练文件唯一登记不迁: 短 timeout 制造锁竞争是演练目的本身,
    # 理由必须写在代码里, 防止后人误迁掩盖 busy 分类。
    drill = (ROOT / "src/reliability/chaos_drill.py").read_text()
    assert "登记不迁" in drill and "timeout=0.2" in drill
    assert LEGACY_BARE_CONNECT == frozenset({
        "src/common/sqlite_connection.py",
        "src/common/sqlite_no_mmap.py",
        "src/reliability/chaos_drill.py",
    })


def test_db_only_runtime_alter_columns_covered_by_alembic_chain():
    # 26表登记后续第二轮 (011): owner 连接期 ALTER ADD COLUMN
    # 普查, 补列必须全在 006+009+011 链内。实测曾漏 5 列
    # (audit_events.link_hash/chain_state.last_link_hash/
    # conversation_turns.owner_principal/status/attachments)
    # 只靠 owner 打开自愈, head 新库漂移且只读探针报错。
    from src.integrations.db_only_tables import DB_ONLY_TABLE_OWNERS
    chain = _create_columns(
        (ROOT / "alembic/versions/006_runtime_state_baseline.py")
        .read_text())
    for fname in ("009_db_only_owner_columns.py",
                  "011_db_only_runtime_alter_columns.py"):
        text = (ROOT / "alembic/versions" / fname).read_text()
        for table, block in re.findall(
                r'"(\w+)": \[(.*?)\n    \]', text, re.S):
            chain.setdefault(table, []).extend(
                re.findall(r'\("(\w+)",', block))
    # 动态补列元组: model_config legacy 迁移三元组 +
    # human_identities _SQLITE_ADDED_COLUMNS, 字面普查抓不到,
    # 显式登记进普查集 (新增动态补列须同步此处+迁移链)。
    dynamic = {
        "ai_model_configs": {"credential_ref", "owner_principal",
                             "last_verified_at"},
        "human_identities": {"trust_score", "integrity"},
    }
    seen = 0
    for table, owner in DB_ONLY_TABLE_OWNERS.items():
        text = (ROOT / owner).read_text(errors="ignore")
        # 多行字符串拼接的 ALTER 先缝合再普查
        flat = re.sub(r'"\s*\n\s*"', "", text)
        alter_cols = set(re.findall(
            r"ALTER TABLE " + table +
            r"\s+ADD COLUMN (?:IF NOT EXISTS )?(\w+)",
            flat, re.I)) | dynamic.get(table, set())
        seen += len(alter_cols)
        missing = sorted(c for c in alter_cols
                         if c not in chain.get(table, []))
        assert not missing, (table, missing)
    # 普查下限: 正则失效时不许假绿 (2026-12-31 实测 19 列次)
    assert seen >= 19, seen
