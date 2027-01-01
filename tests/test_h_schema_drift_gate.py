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
3. RUNTIME_TABLE_INDEXES (14): indexes on the migration-only runtime
   tables (006 x11 + 009 x1 + 011 x2) that autogenerate proposed as
   remove_index after database-a9f462ba6c94. Dispositioned by
   database-a3d848e81f62 in the same sole registry
   (src/integrations/db_only_tables.py): each index's authority is its
   table's raw-SQL owner module, which creates it by that exact name;
   alembic/env.py wires the registry's autogenerate_include_object so
   autogenerate proposes neither remove_index nor remove_table for the
   registered set -- measured compare_metadata diff vs head is EMPTY,
   asserted below. An unregistered runtime index turns this gate
   red via the census exact-set (negative control below); it does
   not surface in autogenerate itself (see zero-ops note).

ORM-declared indexes must all exist at head (missing = drift, no
exception). A negative control proves the census detects injected drift.

Zero-ops regression (database-8021434b41bb): autogenerate against
migrated head -- with env.py's exact compare options
(compare_type/compare_server_default/include_object) -- yields zero
operations through every entry point (compare_metadata diff empty,
produce_migrations upgrade+downgrade ops empty, ``alembic check``
clean). Without the include_object hook the same comparison proposes
exactly the registered exceptions and nothing else (remove_table =
27 registered minus alembic_version, which alembic itself excludes;
remove_index = the 14 registered), exact-set pinned by name. Negative
controls prove injected ORM-side drift (extra column/table/index)
still surfaces through the hook and fails ``alembic check``, and that
the hook excludes only the exact registered (index name, table)
pairs -- a registered name on the wrong table is not excluded.
Measured limit of the hook (database-8021434b41bb): excluding a
migration-only table also excludes its indexes from autogenerate
comparison, so an unregistered runtime-table index does NOT surface
in autogenerate -- the census above (exact-set RUNTIME_TABLE_INDEXES)
is its guard, asserted in the negative control. Earlier registry
comments claiming autogenerate surfaces it were disproven by this
regression and corrected in db_only_tables.py.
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
    RUNTIME_TABLE_INDEX_AUTHORITY,
    RUNTIME_TABLE_INDEXES,
    autogenerate_include_object,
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
        "runtime_table_indexes": frozenset(
            v for v in db_indexes.values()
            if v[1] in MIGRATION_ONLY_TABLES),
    }


def _alembic_cfg(db: Path):
    from alembic.config import Config

    cfg = Config(str(REPO / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db.as_posix()}")
    return cfg


def _migrate_head(tmp_path: Path, monkeypatch) -> Path:
    from alembic import command

    db = tmp_path / "drift_gate.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db.as_posix()}")
    command.upgrade(_alembic_cfg(db), "head")
    return db


# env.py configure parity (both offline and online): the zero-ops
# regression must compare exactly what real autogenerate compares.
_AUTOGENERATE_OPTS = {"compare_type": True,
                      "compare_server_default": True}


def _compare(db: Path, *, filtered: bool):
    from alembic.autogenerate import compare_metadata
    from alembic.runtime.migration import MigrationContext
    from sqlalchemy import create_engine

    from src.integrations.orm_models import Base

    opts = dict(_AUTOGENERATE_OPTS)
    if filtered:
        opts["include_object"] = autogenerate_include_object
    engine = create_engine(f"sqlite:///{db.as_posix()}")
    with engine.connect() as conn:
        return compare_metadata(
            MigrationContext.configure(conn, opts=opts), Base.metadata)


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
    assert census["runtime_table_indexes"] == RUNTIME_TABLE_INDEXES, (
        "unregistered runtime-table indexes: "
        f"{sorted(census['runtime_table_indexes'] - RUNTIME_TABLE_INDEXES)}"
        " / stale registry entries: "
        f"{sorted(RUNTIME_TABLE_INDEXES - census['runtime_table_indexes'])}")


@requires_migrations
def test_census_detects_injected_drift(tmp_path, monkeypatch):
    """Negative control: the gate must see drift, not just pass clean."""
    db = _migrate_head(tmp_path, monkeypatch)
    with sqlite3.connect(db) as conn:
        conn.execute("ALTER TABLE goals ADD COLUMN drift_probe TEXT")
        conn.execute("CREATE TABLE drift_probe_table (id TEXT)")
        conn.execute("CREATE INDEX ix_drift_probe ON tasks (status)")
        conn.execute(
            "CREATE INDEX ix_drift_probe_runtime "
            "ON audit_events (principal_id)")
        conn.commit()
    census = _census(db)
    assert census["column_drift"]["goals"] == ([], ["drift_probe"])
    assert "drift_probe_table" in census["migration_only_tables"]
    assert ("ix_drift_probe", "tasks", ("status",), False) in (
        census["migration_only_indexes"])
    assert census["migration_only_tables"] != MIGRATION_ONLY_TABLES
    assert census["migration_only_indexes"] != MIGRATION_ONLY_INDEXES
    # Unregistered runtime-table index: seen by the census exact-set
    # (autogenerate does not compare excluded tables' indexes).
    assert ("ix_drift_probe_runtime", "audit_events",
            ("principal_id",), False) in census["runtime_table_indexes"]
    assert census["runtime_table_indexes"] != RUNTIME_TABLE_INDEXES


@requires_migrations
def test_autogenerate_proposes_no_drops_at_head(tmp_path, monkeypatch):
    """database-a3d848e81f62: with the registry's include_object wired
    (alembic/env.py), compare_metadata vs migrated head is empty --
    remove_index 14 -> 0 and remove_table 26 -> 0, no other diff.
    Without the hook the same comparison proposed exactly those 40
    drops (measured baseline), so this is not a vacuous pass."""
    from alembic.autogenerate import compare_metadata
    from alembic.runtime.migration import MigrationContext
    from sqlalchemy import create_engine

    from src.integrations.orm_models import Base

    db = _migrate_head(tmp_path, monkeypatch)
    engine = create_engine(f"sqlite:///{db.as_posix()}")
    with engine.connect() as conn:
        unfiltered = compare_metadata(
            MigrationContext.configure(conn), Base.metadata)
        filtered = compare_metadata(
            MigrationContext.configure(
                conn, opts={
                    "include_object": autogenerate_include_object}),
            Base.metadata)
    drop_kinds = [d[0] for d in unfiltered
                  if isinstance(d, tuple) and d]
    assert drop_kinds.count("remove_index") == 14, drop_kinds
    assert drop_kinds.count("remove_table") == 26, drop_kinds
    assert filtered == [], filtered
    # env.py must wire the same hook in both offline and online
    # configure calls, not a test-only copy.
    env_src = (REPO / "alembic" / "env.py").read_text(encoding="utf-8")
    assert env_src.count(
        "include_object=autogenerate_include_object") == 2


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


def test_runtime_table_index_authority_evidence_per_index():
    """Per-index disposition evidence (database-a3d848e81f62): all 14
    registered runtime indexes sit on migration-only tables, their
    authority is the table's registered raw-SQL owner, and that owner
    file creates the index by its exact name."""
    assert len(RUNTIME_TABLE_INDEX_AUTHORITY) == 14
    assert len(RUNTIME_TABLE_INDEXES) == 14
    for name, (table, columns, unique) in (
            RUNTIME_TABLE_INDEX_AUTHORITY.items()):
        assert table in MIGRATION_ONLY_TABLES, (name, table)
        assert columns and unique is False, (name, columns, unique)
        _kind, owner = MIGRATION_ONLY_TABLE_AUTHORITY[table]
        owner_path = REPO / owner
        assert owner_path.is_file(), (name, owner)
        owner_src = owner_path.read_text(
            encoding="utf-8", errors="ignore")
        assert name in owner_src, (name, owner)
        assert table in owner_src, (name, table, owner)


@requires_migrations
def test_autogenerate_zero_ops_at_head_exact_exceptions(
        tmp_path, monkeypatch):
    """database-8021434b41bb: autogenerate vs migrated head is zero
    operations through every entry point, and the unfiltered diff is
    exactly the registered exceptions (by name, nothing else)."""
    from alembic import command
    from alembic.autogenerate import produce_migrations
    from alembic.runtime.migration import MigrationContext
    from sqlalchemy import create_engine

    from src.integrations.orm_models import Base

    db = _migrate_head(tmp_path, monkeypatch)

    # Unfiltered: exactly the registered exceptions, exact-set by
    # name. alembic_version is excluded by alembic itself, so the
    # remove_table set is the 27 registered minus that one.
    unfiltered = _compare(db, filtered=False)
    remove_tables = {d[1].name for d in unfiltered
                     if isinstance(d, tuple) and d[0] == "remove_table"}
    remove_indexes = {(d[1].name, d[1].table.name) for d in unfiltered
                      if isinstance(d, tuple) and d[0] == "remove_index"}
    other = [d for d in unfiltered
             if not (isinstance(d, tuple)
                     and d[0] in ("remove_table", "remove_index"))]
    assert remove_tables == set(MIGRATION_ONLY_TABLES) - {
        "alembic_version"}, sorted(remove_tables)
    assert len(remove_tables) == 26
    assert remove_indexes == {(name, table) for name, table, _c, _u
                              in RUNTIME_TABLE_INDEXES}, (
        sorted(remove_indexes))
    assert len(remove_indexes) == 14
    assert other == [], other

    # Filtered (env.py wiring): zero diff, zero produced ops.
    assert _compare(db, filtered=True) == []
    engine = create_engine(f"sqlite:///{db.as_posix()}")
    with engine.connect() as conn:
        script = produce_migrations(
            MigrationContext.configure(
                conn, opts={**_AUTOGENERATE_OPTS,
                            "include_object":
                                autogenerate_include_object}),
            Base.metadata)
    assert (script.upgrade_ops.ops if script.upgrade_ops else []) == []
    assert (script.downgrade_ops.ops
            if script.downgrade_ops else []) == []

    # True autogenerate entry point through alembic/env.py itself:
    # ``alembic check`` must find no pending upgrade ops at head.
    command.check(_alembic_cfg(db))

    # env.py parity: both configure calls carry the exact options
    # this regression compares with, not a test-only approximation.
    env_src = (REPO / "alembic" / "env.py").read_text(encoding="utf-8")
    assert env_src.count("compare_type=True") == 2
    assert env_src.count("compare_server_default=True") == 2
    assert env_src.count(
        "include_object=autogenerate_include_object") == 2


@requires_migrations
def test_autogenerate_negative_control_injected_drift_surfaces(
        tmp_path, monkeypatch):
    """Injected drift must surface through the include_object hook
    (zero-ops above is not the hook swallowing everything) and fail
    ``alembic check``."""
    from alembic import command
    from alembic.util.exc import AutogenerateDiffsDetected

    db = _migrate_head(tmp_path, monkeypatch)
    assert _compare(db, filtered=True) == []
    with sqlite3.connect(db) as conn:
        conn.execute("ALTER TABLE goals ADD COLUMN drift_probe TEXT")
        conn.execute("CREATE TABLE drift_probe_table (id TEXT)")
        conn.execute("CREATE INDEX ix_drift_probe ON tasks (status)")
        conn.execute(
            "CREATE INDEX ix_drift_probe_runtime "
            "ON audit_events (principal_id)")
        conn.commit()
    diff = _compare(db, filtered=True)
    kinds = sorted(d[0] for d in diff if isinstance(d, tuple) and d)
    # ORM-side drift surfaces through the hook. The runtime-table
    # index does not (its table is excluded from comparison -- see
    # module docstring); the census exact-set is its guard.
    assert kinds == ["remove_column", "remove_index",
                     "remove_table"], diff
    names = {getattr(d[-1], "name", None) for d in diff
             if isinstance(d, tuple) and d}
    assert names == {"drift_probe", "drift_probe_table",
                     "ix_drift_probe"}, diff
    census = _census(db)
    assert ("ix_drift_probe_runtime", "audit_events",
            ("principal_id",), False) in census["runtime_table_indexes"]
    assert census["runtime_table_indexes"] != RUNTIME_TABLE_INDEXES
    with pytest.raises(AutogenerateDiffsDetected):
        command.check(_alembic_cfg(db))


def test_include_object_excludes_exact_registered_pairs_only():
    """Precision pin: the hook excludes only the exact registered
    tables and (index name, table) pairs; everything else -- a
    registered index name on the wrong table, an unregistered
    index, ORM tables, columns -- is compared normally."""
    from types import SimpleNamespace

    def idx(name, table):
        return SimpleNamespace(
            name=name, table=SimpleNamespace(name=table))

    for table in MIGRATION_ONLY_TABLES:
        assert autogenerate_include_object(
            None, table, "table", True, None) is False, table
    assert autogenerate_include_object(
        None, "tasks", "table", True, None) is True
    assert autogenerate_include_object(
        None, "drift_probe_table", "table", True, None) is True
    for name, table, _cols, _unique in RUNTIME_TABLE_INDEXES:
        assert autogenerate_include_object(
            idx(name, table), name, "index", True, None) is False, name
        # Same registered name on a different table: not excluded.
        assert autogenerate_include_object(
            idx(name, "tasks"), name, "index", True, None) is True, name
    assert autogenerate_include_object(
        idx("ix_unregistered", "audit_events"),
        "ix_unregistered", "index", True, None) is True
    assert autogenerate_include_object(
        None, "status", "column", True, None) is True
