"""S3-2 D1 产品启动自动迁移验收（src/upgrade/startup_migration.py）。

以 scripts/upgrade_drill.py 的旧形态样本口径为脚手架：同链停在 006、
哨兵行 + 非 DB 文件；但迁移走的是**产品启动入口** ensure_data_migrated，
不是演练脚本的子进程 alembic。
"""
import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.instance_lock import InstanceLock  # noqa: E402
from src.upgrade import startup_migration as sm  # noqa: E402


def _alembic(db: Path, fn_name: str, *args):
    from alembic import command

    fn = getattr(command, fn_name)
    sm._run_alembic(db, fn, *args)


def _insert(con, table, vals):
    cols = {r[1]: r for r in con.execute(f"PRAGMA table_info({table})")}
    row = {k: v for k, v in vals.items() if k in cols}
    for name, r in cols.items():
        if name in row:
            continue
        notnull, dflt, pk = r[3], r[4], r[5]
        if notnull and dflt is None and not pk:
            typ = (r[2] or "").upper()
            row[name] = 0 if ("INT" in typ or "REAL" in typ or "FLOA" in typ) else "DRILL"
    con.execute(
        f"INSERT INTO {table} ({','.join(row)}) VALUES ({','.join('?' * len(row))})",
        list(row.values()))


def _seed(db: Path):
    con = sqlite3.connect(str(db))
    _insert(con, "rbac_users", {
        "id": "DRILL-user-1", "username": "drill_admin",
        "email": "drill@example.invalid", "password_hash": "DRILL-hash",
        "is_active": 1, "is_superuser": 1, "metadata": "{}"})
    _insert(con, "memory_items", {
        "id": "DRILL-mem-1", "content": "DRILL knowledge sentinel zebra-731",
        "tier": "semantic", "metadata": "{}", "tags": "[]",
        "user_id": "DRILL-user-1"})
    _insert(con, "system_configurations", {
        "id": "DRILL-cfg-1", "key": "drill_setting", "value": "DRILL-value-1"})
    con.commit()
    con.close()


@pytest.fixture()
def old_data_dir(tmp_path, monkeypatch):
    # alembic 是 [migrations] extra（可选、CI 才装）；repo 根 alembic/
    # 命名空间包会骗过 importorskip("alembic")，须探子模块诚实 skip。
    pytest.importorskip("alembic.command", reason="alembic 未安装：装 [migrations] extra 后真跑（pip install -e .[migrations]）；repo 根 alembic/ 命名空间包不算已装")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    db = data / "jarvis_ai_os.db"
    _alembic(db, "upgrade", "006")
    assert sm.revision_of(db) == "006"
    _seed(db)
    (data / "settings.json").write_text(
        json.dumps({"drill_setting": "DRILL-value-1"}), encoding="utf-8")
    return data


def test_product_startup_migrates_old_form_to_head(old_data_dir):
    outcome = sm.ensure_data_migrated(old_data_dir)
    assert outcome.action == "migrated"
    assert outcome.from_revision == "006"
    db = old_data_dir / "jarvis_ai_os.db"
    assert sm.revision_of(db) == outcome.to_revision == "007"
    assert sm.integrity_ok(db)
    con = sqlite3.connect(str(db))
    assert con.execute(
        "SELECT username FROM rbac_users WHERE id='DRILL-user-1'"
    ).fetchone() == ("drill_admin",)
    assert con.execute(
        "SELECT id FROM memory_items WHERE content LIKE '%zebra-731%'"
    ).fetchone() == ("DRILL-mem-1",)
    cols = {r[1] for r in con.execute("PRAGMA table_info(tasks)")}
    con.close()
    assert "due_date" in cols  # 007 新列存在
    assert json.loads((old_data_dir / "settings.json").read_text())[
        "drill_setting"] == "DRILL-value-1"
    # 备份在数据目录之外，且含归档 + 快照 + 日志
    backup = Path(outcome.backup_dir)
    assert backup.parent.parent == old_data_dir.parent
    assert (backup / "snapshot" / "jarvis_ai_os.db").exists()
    assert (backup / "migration.log").exists()
    assert (backup / "manifest-before.json").exists()


def test_head_startup_is_noop_no_backup(old_data_dir):
    first = sm.ensure_data_migrated(old_data_dir)
    assert first.action == "migrated"
    backups_before = sorted((old_data_dir.parent / "backups").iterdir())
    man_before = sm.manifest(old_data_dir)
    second = sm.ensure_data_migrated(old_data_dir)
    assert second.action == "up_to_date"
    assert sorted((old_data_dir.parent / "backups").iterdir()) == backups_before
    assert sm.manifest(old_data_dir) == man_before


def test_failed_migration_rolls_back_hash_identical(old_data_dir, monkeypatch):
    # 注入迁移失败：把 upgrade 换成先改库再抛错，模拟半途失败。
    real_run = sm._run_alembic
    from alembic import command

    def boom(db, fn, *args):
        if fn is command.upgrade:
            con = sqlite3.connect(str(db))
            con.execute("DELETE FROM rbac_users WHERE id='DRILL-user-1'")
            con.commit()
            con.close()
            raise RuntimeError("injected migration failure")
        return real_run(db, fn, *args)

    monkeypatch.setattr(sm, "_run_alembic", boom)
    man_before = sm.manifest(old_data_dir)
    with pytest.raises(sm.StartupMigrationBlocked) as ei:
        sm.ensure_data_migrated(old_data_dir)
    assert "已自动回滚" in str(ei.value)
    man_after = sm.manifest(old_data_dir)
    assert {k: v["sha256"] for k, v in man_after.items()} == \
        {k: v["sha256"] for k, v in man_before.items()}
    assert sm.revision_of(old_data_dir / "jarvis_ai_os.db") == "006"
    # 失败现场已改名留存
    assert list(old_data_dir.parent.glob("data.failed-*"))


def test_unknown_revision_aborts_without_touching_data(old_data_dir):
    db = old_data_dir / "jarvis_ai_os.db"
    con = sqlite3.connect(str(db))
    con.execute("UPDATE alembic_version SET version_num='999_unknown'")
    con.commit()
    con.close()
    man_before = sm.manifest(old_data_dir)
    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(old_data_dir)
    assert sm.manifest(old_data_dir) == man_before


def test_fresh_install_no_db_no_backup(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    outcome = sm.ensure_data_migrated(data)
    assert outcome.action == "fresh_install"
    assert not (tmp_path / "backups").exists()


def test_concurrent_startup_lock_blocks_second_migration(old_data_dir):
    held = InstanceLock(old_data_dir, name="migration")
    held.acquire()
    try:
        with pytest.raises(sm.StartupMigrationBlocked) as ei:
            sm.ensure_data_migrated(old_data_dir)
        assert "正在" in str(ei.value)
    finally:
        held.release()
    assert sm.revision_of(old_data_dir / "jarvis_ai_os.db") == "006"
