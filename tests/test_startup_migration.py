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
    assert sm.revision_of(db) == outcome.to_revision == "008"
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


# ----------------------------------------------------------------------
# p2：缺 [migrations] extra（alembic 未装）诚实降级。
# 本组不依赖真 alembic：以 _head_and_chain 抛 ModuleNotFoundError
# 模拟缺包（CI 装了 extra 也能跑）；真缺包环境另有实测记录。
# ----------------------------------------------------------------------

import logging as _logging  # noqa: E402


def _seed_rev(tmp_path, rev):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    db = data / "jarvis_ai_os.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE rbac_users (id TEXT)")
    con.execute("INSERT INTO rbac_users VALUES ('u1')")
    if rev is not None:
        con.execute("CREATE TABLE alembic_version (version_num TEXT)")
        con.execute("INSERT INTO alembic_version VALUES (?)", (rev,))
    con.commit()
    con.close()
    return data


def _simulate_alembic_missing(monkeypatch):
    def _raise(db):
        raise ModuleNotFoundError(
            "No module named 'alembic.command'", name="alembic.command")

    monkeypatch.setattr(sm, "_head_and_chain", _raise)


def test_missing_alembic_at_head_degrades_with_warning(
        tmp_path, monkeypatch, caplog):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _simulate_alembic_missing(monkeypatch)
    head, _chain = sm._static_head_and_chain()
    data = _seed_rev(tmp_path, head)
    man_before = sm.manifest(data)
    with caplog.at_level(_logging.WARNING,
                         logger="src.upgrade.startup_migration"):
        outcome = sm.ensure_data_migrated(data)
    assert outcome.action == "up_to_date"
    assert outcome.from_revision == outcome.to_revision == head
    assert "未执行迁移" in outcome.detail  # 不冒充迁移成功
    assert any("降级" in r.getMessage() and "[migrations]" in r.getMessage()
               for r in caplog.records if r.levelno == _logging.WARNING)
    assert sm.manifest(data) == man_before
    assert not (tmp_path / "backups").exists()


def test_missing_alembic_behind_head_blocks_honestly(
        tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _simulate_alembic_missing(monkeypatch)
    head, chain = sm._static_head_and_chain()
    assert len(chain) >= 2
    data = _seed_rev(tmp_path, chain[1])
    man_before = sm.manifest(data)
    with pytest.raises(sm.StartupMigrationBlocked) as ei:
        sm.ensure_data_migrated(data)
    msg = str(ei.value)
    assert chain[1] in msg and head in msg
    assert "[migrations]" in msg and "pip install" in msg
    assert "没有修改任何数据" in msg
    assert sm.manifest(data) == man_before  # 不丢数据
    assert not (tmp_path / "backups").exists()  # 未动数据不建备份


def test_missing_alembic_unversioned_blocks(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _simulate_alembic_missing(monkeypatch)
    data = _seed_rev(tmp_path, None)
    man_before = sm.manifest(data)
    with pytest.raises(sm.StartupMigrationBlocked) as ei:
        sm.ensure_data_migrated(data)
    assert "未版本化" in str(ei.value)
    assert "[migrations]" in str(ei.value)
    assert sm.manifest(data) == man_before


def test_missing_alembic_unknown_revision_blocks(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _simulate_alembic_missing(monkeypatch)
    data = _seed_rev(tmp_path, "999_unknown")
    man_before = sm.manifest(data)
    with pytest.raises(sm.StartupMigrationBlocked) as ei:
        sm.ensure_data_migrated(data)
    assert "无法识别" in str(ei.value)
    assert sm.manifest(data) == man_before


def test_missing_alembic_unparseable_chain_blocks(tmp_path, monkeypatch):
    # 静态链解析不出时 fail-closed：不能证明已在 head 就不放行。
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _simulate_alembic_missing(monkeypatch)
    monkeypatch.setattr(sm, "_static_head_and_chain", lambda: None)
    head = "007"
    data = _seed_rev(tmp_path, head)
    with pytest.raises(sm.StartupMigrationBlocked) as ei:
        sm.ensure_data_migrated(data)
    assert "无法确认" in str(ei.value)
    assert "[migrations]" in str(ei.value)


def test_missing_alembic_fresh_install_untouched(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _simulate_alembic_missing(monkeypatch)
    data = tmp_path / "data"
    data.mkdir()
    outcome = sm.ensure_data_migrated(data)
    assert outcome.action == "fresh_install"


def test_static_chain_real_repo():
    head, chain = sm._static_head_and_chain()
    assert chain[0] == head
    assert sm.BASELINE_REVISION in chain
    assert len(chain) == len(set(chain))


def test_static_chain_rejects_ambiguity(tmp_path):
    def _write(name, body):
        (tmp_path / name).write_text(body, encoding="utf-8")

    _write("001_a.py", "revision = '001'\ndown_revision = None\n")
    _write("002_b.py", "revision = '002'\ndown_revision = '001'\n")
    assert sm._static_head_and_chain(tmp_path) == ("002", ["002", "001"])
    # 多 head 不猜
    _write("003_c.py", "revision = '003'\ndown_revision = '001'\n")
    assert sm._static_head_and_chain(tmp_path) is None
    (tmp_path / "003_c.py").unlink()
    # tuple down_revision（分支合并）不猜
    _write("002_b.py", "revision = '002'\ndown_revision = ('001',)\n")
    assert sm._static_head_and_chain(tmp_path) is None
    # 非字面量 revision 不猜
    _write("002_b.py", "revision = '00' + '2'\ndown_revision = '001'\n")
    assert sm._static_head_and_chain(tmp_path) is None
    # 缺目录
    assert sm._static_head_and_chain(tmp_path / "nope") is None
