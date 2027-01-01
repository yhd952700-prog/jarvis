"""Route H old-data compatibility reconciliation (2026-12-31).

Every alembic revision 001..head-1 with seeded data upgrades to head
with per-table row counts and pre-existing-column content preserved;
unversioned legacy DBs (no alembic_version, incl. pre-006 shapes)
migrate through the product startup entry with ORM schema reconciled.
Regression for: unversioned path always failing the backup revision
check, and stamp-006 claiming head with 003/004/005 ORM tables missing.
"""
import hashlib
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.upgrade import startup_migration as sm  # noqa: E402

pytest.importorskip(
    "alembic.command",
    reason="alembic 未安装：装 [migrations] extra 后真跑；repo 根 alembic/ 命名空间包不算已装")


def _alembic(db, fn_name, *args):
    from alembic import command

    sm._run_alembic(db, getattr(command, fn_name), *args)


def _head_and_revs():
    head, chain = sm._static_head_and_chain()
    return head, list(reversed(chain))  # 001..head


def _seed(db):
    con = sqlite3.connect(str(db))
    tables = {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    seeds = {
        "goals": {"id": "g-old", "description": "旧目标✓", "priority": 1,
                  "status": "active", "metadata": "{}",
                  "created_at": "2025-01-01 00:00:00",
                  "updated_at": "2025-01-01 00:00:00"},
        "tasks": {"id": "t-old", "goal_id": "g-old",
                  "description": "旧任务✓", "task_type": "legacy",
                  "depends_on": "[]", "status": "pending", "priority": 1,
                  "metadata": "{}", "created_at": "2025-01-01 00:00:00"},
        "rbac_users": {"id": "u-old", "username": "legacy_admin",
                       "email": "old@example.invalid",
                       "password_hash": "h", "is_active": 1,
                       "is_superuser": 1, "metadata": "{}"},
        "system_configurations": {"id": "c-old", "key": "legacy_key",
                                  "value": "旧值✓"},
        "audit_events": {"event_id": "e-old", "event_type": "legacy",
                         "principal_id": "u-old", "scope": "s",
                         "timestamp": 1.0, "correlation_id": "c",
                         "outcome": "ok", "event_hash": "h"},
    }
    for table, vals in seeds.items():
        if table not in tables:
            continue
        cols = {r[1]: r for r in con.execute(f"PRAGMA table_info({table})")}
        row = {k: v for k, v in vals.items() if k in cols}
        for name, r in cols.items():
            if name not in row and r[3] and r[4] is None and not r[5]:
                row[name] = 0 if "INT" in (r[2] or "").upper() else "DRILL"
        con.execute(
            f"INSERT INTO {table} ({','.join(row)}) "
            f"VALUES ({','.join('?' * len(row))})", list(row.values()))
    con.commit()
    con.close()


def _snapshot(db):
    """Per-table count + hash over the columns that exist right now."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    snap = {}
    for (t,) in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        if t in ("alembic_version", "alembic_baseline_tables",
                  "sqlite_sequence"):
            continue
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
        rows = con.execute(
            f"SELECT {','.join(cols)} FROM {t}").fetchall()
        snap[t] = (cols, len(rows), hashlib.sha256(
            repr(sorted(rows, key=repr)).encode()).hexdigest())
    con.close()
    return snap


def _assert_preserved(db, before):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    for t, (cols, n, digest) in before.items():
        rows = con.execute(
            f"SELECT {','.join(cols)} FROM {t}").fetchall()
        assert len(rows) == n, f"{t}: rows {n} -> {len(rows)}"
        assert hashlib.sha256(
            repr(sorted(rows, key=repr)).encode()).hexdigest() == digest, \
            f"{t}: pre-existing column content changed"
    assert con.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []
    con.close()


@pytest.mark.parametrize("rev", _head_and_revs()[1][:-1])
def test_every_old_revision_upgrades_preserving_data(tmp_path, monkeypatch,
                                                      rev):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    head, _ = _head_and_revs()
    db = tmp_path / f"old{rev}.db"
    _alembic(db, "upgrade", rev)
    _seed(db)
    before = _snapshot(db)
    _alembic(db, "upgrade", "head")
    assert sm.revision_of(db) == head
    _assert_preserved(db, before)


@pytest.mark.parametrize("shape", ["006", "003"])
def test_unversioned_legacy_migrates_and_reconciles(tmp_path, monkeypatch,
                                                   shape):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    head, _ = _head_and_revs()
    data = tmp_path / "data"
    data.mkdir()
    db = data / "jarvis_ai_os.db"
    _alembic(db, "upgrade", shape)
    _seed(db)
    con = sqlite3.connect(str(db))
    con.execute("DROP TABLE alembic_version")
    con.execute("DROP TABLE IF EXISTS alembic_baseline_tables")
    con.commit()
    con.close()
    before = _snapshot(db)

    outcome = sm.ensure_data_migrated(data)

    assert outcome.action == "unversioned_migrated"
    assert outcome.to_revision == head
    assert outcome.checks["legacy_orm_schema_complete"]
    assert sm.revision_of(db) == head
    _assert_preserved(db, before)
    # ORM schema complete even when the legacy shape predates 004/005.
    from src.integrations.orm_models import Base

    tables = sm.tables_of(db)
    assert set(Base.metadata.tables) <= tables
    # Idempotent: second startup is a no-op.
    assert sm.ensure_data_migrated(data).action == "up_to_date"
