"""H Schema drift gate: ORM metadata vs alembic head (database-12ba53b2cdcd).

Census at head (2027-01-01, alembic 1.20.1 / SQLAlchemy 2.1.10):
ORM declares 46 tables; migrated head has 73. Every ORM table exists at
head with identical column set and type affinity -- table/column/type
drift is ZERO and asserted hard below. Two registered exception classes,
exact-set pinned so any addition/removal turns this gate red:

1. MIGRATION_ONLY_TABLES (27): runtime tables owned by raw-SQL modules
   (006 runtime baseline et al.) plus alembic bookkeeping; deliberately
   not ORM models. Each has a single registered authority + owner in
   src/integrations/db_only_tables.py (MIGRATION_ONLY_TABLE_AUTHORITY,
   database-70d99e54da69) -- this gate consumes that registry, it does
   not duplicate it. Autogenerate would propose dropping them -- never
   accept that; register new runtime tables there, with owner, in the
   same commit as the migration that creates them.
2. MIGRATION_ONLY_INDEXES (0, was 98): indexes migrations create on ORM
   tables that the ORM does not declare. All 98 were declared into ORM
   __table_args__ by database-a9f462ba6c94, so autogenerate no longer
   proposes dropping any of them. The registry stays exact-set pinned at
   zero -- a migration adding an index must declare it in the ORM in the
   same commit or this gate turns red.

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

# Sole authority registry lives in src/integrations/db_only_tables.py
# (database-70d99e54da69): 24 runtime-owner + 2 migration-baseline +
# 1 framework (alembic_version). This gate no longer keeps a second,
# bare copy of the 27 names.
from src.integrations.db_only_tables import (  # noqa: E402
    MIGRATION_ONLY_TABLE_AUTHORITY,
    MIGRATION_ONLY_TABLES,
)

# (index name, table, columns, unique) -- EMPTY since database-a9f462ba6c94:
# all 98 formerly migration-only indexes are now declared in ORM
# __table_args__ (src/integrations/orm_models.py). Exact-set pinned at
# zero: any new migration-only index turns this gate red until declared
# in the ORM in the same commit.
MIGRATION_ONLY_INDEXES = frozenset()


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


def test_migration_only_authority_evidence_per_table():
    """Per-table disposition evidence: owner file exists and names the
    table; classes are the three registered kinds; count pinned 27."""
    assert len(MIGRATION_ONLY_TABLE_AUTHORITY) == 27
    assert set(MIGRATION_ONLY_TABLE_AUTHORITY) == set(MIGRATION_ONLY_TABLES)
    classes = {}
    for table, (kind, owner) in MIGRATION_ONLY_TABLE_AUTHORITY.items():
        assert kind in {"runtime-owner", "migration-baseline", "framework"}, table
        classes[kind] = classes.get(kind, 0) + 1
        owner_path = REPO / owner
        assert owner_path.is_file(), (table, owner)
        assert table in owner_path.read_text(
            encoding="utf-8", errors="ignore"), (table, owner)
    assert classes == {"runtime-owner": 24, "migration-baseline": 2,
                       "framework": 1}, classes
