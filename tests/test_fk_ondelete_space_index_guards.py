"""FK ondelete policy + Space index surface guard (route H, 2026-12-31).

Policy (migration 010): NOT NULL owned-child FK -> CASCADE; nullable
reference -> NO ACTION / SET NULL. Retention exceptions (history must
not vanish with parent): workflow_execution_logs.workflow_definition_id.
Every FK column has a leading index; every space_id column leads an
index (Space isolation query surface). Runs real alembic on a scratch
DB; never a live store.
"""
from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
RETENTION = {("workflow_execution_logs", "workflow_definition_id")}


def _alembic_available() -> bool:
    try:
        return importlib.util.find_spec("alembic.command") is not None
    except Exception:
        return False


requires_alembic = pytest.mark.skipif(
    not _alembic_available(), reason="alembic [migrations] extra not installed")


@pytest.fixture(scope="module")
def migrated_db(tmp_path_factory):
    from alembic import command
    from alembic.config import Config

    path = tmp_path_factory.mktemp("fk") / "scratch.db"
    cfg = Config(str(REPO / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO / "alembic"))
    import os
    os.environ["DATABASE_URL"] = f"sqlite:///{path.as_posix()}"
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{path.as_posix()}")
    command.upgrade(cfg, "head")
    return path


def _schema(path):
    conn = sqlite3.connect(path)
    tables = [r[0] for r in conn.execute(
        "select name from sqlite_master where type='table' "
        "and name not like 'sqlite_%'").fetchall()]
    out = {}
    for t in tables:
        cols = {c[1]: c for c in conn.execute(
            f"PRAGMA table_info('{t}')").fetchall()}
        leading = []
        for ix in conn.execute(f"PRAGMA index_list('{t}')").fetchall():
            ic = [c[2] for c in conn.execute(
                f"PRAGMA index_info('{ix[1]}')").fetchall()]
            if ic:
                leading.append(ic[0])
        fks = conn.execute(f"PRAGMA foreign_key_list('{t}')").fetchall()
        out[t] = (cols, leading, fks)
    conn.close()
    return out


@requires_alembic
def test_not_null_fk_cascade_except_retention(migrated_db):
    bad = []
    for t, (cols, _leading, fks) in _schema(migrated_db).items():
        for fk in fks:
            col, ondelete = fk[3], fk[6]
            if cols[col][3] and ondelete != "CASCADE" \
                    and (t, col) not in RETENTION:
                bad.append((t, col, ondelete))
    assert not bad, f"NOT NULL FK must CASCADE (or register retention): {bad}"


@requires_alembic
def test_every_fk_column_has_leading_index(migrated_db):
    bad = []
    for t, (cols, leading, fks) in _schema(migrated_db).items():
        pk = [c for c, info in cols.items() if info[5]]
        for fk in fks:
            if fk[3] not in leading and fk[3] not in pk:
                bad.append((t, fk[3]))
    assert not bad, f"FK columns without leading index: {bad}"


@requires_alembic
def test_space_id_columns_lead_an_index(migrated_db):
    bad = [t for t, (cols, leading, _fks) in _schema(migrated_db).items()
           if "space_id" in cols and "space_id" not in leading]
    assert not bad, f"space_id tables without space-leading index: {bad}"
