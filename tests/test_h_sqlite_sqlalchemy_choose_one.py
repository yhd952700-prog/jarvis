"""H choose-one guard (database-81273415): sqlite3 vs SQLAlchemy.

Ruling: local SQLite connections have one authority,
``src.common.sqlite_connection`` (no-mmap/FK/busy_timeout). SQLAlchemy
stays ORM/migration/PostgreSQL layer and must open sqlite engines
through that entry via ``creator`` -- never a second connection
authority bypassing discipline on the same file (dual-write risk).
Census at ruling: 88 src files reference sqlite3 (types/Row/errors +
single entry), bare ``sqlite3.connect`` only in the entry itself,
its no-mmap core, and the registered chaos-drill exemption.

Scripts registration (database-8eb2e562ad4d): the census also covers
``scripts/`` -- verify-script engines were the unregistered remainder.
``verify_orm_vs_db``/``verify_persistence`` migrated into the single
entry; ``verify_metrics_persist`` carries a reasoned disposition
(PostgreSQL-only engine, sqlite path already ``connect_sqlite``).
The registry is an exact set: a new unregistered engine site fails,
and a stale registry entry (site deleted/migrated away) fails too.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

ENGINE_SITES = (
    "src/integrations/orm_models.py",
    "src/kernels/memory/backends.py",
    "src/upgrade/startup_migration.py",
    "alembic/env.py",
    "scripts/verify_orm_vs_db.py",
    "scripts/verify_persistence.py",
)

# Reasoned dispositions: engine sites that never open a sqlite file,
# so they cannot be a second sqlite connection authority. Each entry
# names markers that must stay in the file -- if the gate that keeps
# the engine PostgreSQL-only (or the disciplined sqlite path) is
# removed, the disposition rots and this guard fails.
DISPOSITION_SITES = {
    "scripts/verify_metrics_persist.py": {
        "reason": "PostgreSQL-only engine: main() reaches "
                  "_run_postgres_verification solely under "
                  "_is_postgres_url(DATABASE_URL); the sqlite path "
                  "uses connect_sqlite (single entry).",
        "markers": ("_is_postgres_url(DATABASE_URL)",
                    "connect_sqlite"),
    },
}


def test_every_sqlalchemy_engine_site_uses_single_entry():
    for rel in ENGINE_SITES:
        text = (ROOT / rel).read_text()
        assert "sqlalchemy_sqlite_engine_kwargs" in text, rel
    for rel, disp in DISPOSITION_SITES.items():
        text = (ROOT / rel).read_text()
        for marker in disp["markers"]:
            assert marker in text, (rel, marker, disp["reason"])
    # Exact-set census over src/alembic/scripts: no engine site
    # outside the registry, no stale registry entry inside it.
    found = set()
    for base in ("src", "alembic", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            # SQLAlchemy shapes only: bare/_alias/sqlalchemy. receiver.
            # Other receivers (Presidio NlpEngineProvider.create_engine,
            # spaCy NLP engine) are not DB engines -- census false hit
            # 2026-12-31, root-caused in database-93ee37a67ef8 drill.
            # engine_from_config (alembic/env.py) is the same authority
            # question, so it is censused too.
            if re.search(
                    r"(?<![\w.])(?:sqlalchemy\.|_)?"
                    r"(?:create_engine|engine_from_config)\s*\(",
                    p.read_text(errors="ignore")):
                found.add(str(p.relative_to(ROOT)))
    registered = set(ENGINE_SITES) | set(DISPOSITION_SITES)
    assert found == registered, (
        f"unregistered={sorted(found - registered)} "
        f"stale={sorted(registered - found)}")


def test_engine_kwargs_dialect_split():
    from src.common.sqlite_connection import sqlalchemy_sqlite_engine_kwargs
    assert sqlalchemy_sqlite_engine_kwargs(
        "postgresql://u:p@host/db") == {}
    kw = sqlalchemy_sqlite_engine_kwargs("sqlite:////tmp/x.db")
    assert callable(kw["creator"])
    kw = sqlalchemy_sqlite_engine_kwargs("sqlite:///:memory:")
    assert callable(kw["creator"])
    import pytest
    with pytest.raises(ValueError, match="single connection entry"):
        sqlalchemy_sqlite_engine_kwargs("sqlite:///file:x.db?mode=ro")


def test_orm_engine_connection_discipline(tmp_path):
    from sqlalchemy import text

    from src.integrations.orm_models import get_engine
    engine = get_engine(f"sqlite:///{tmp_path}/orm.db")
    try:
        with engine.connect() as conn:
            assert conn.execute(
                text("PRAGMA foreign_keys")).scalar() == 1
            assert conn.execute(
                text("PRAGMA busy_timeout")).scalar() == 10000
            assert conn.execute(
                text("PRAGMA mmap_size")).scalar() == 0
            mode = conn.execute(text("PRAGMA journal_mode")).scalar()
            assert str(mode).lower() == "delete"
    finally:
        engine.dispose()


def test_memory_backend_sqlite_engine_discipline(tmp_path):
    from sqlalchemy import text

    from src.kernels.memory.backends import SqlAlchemyBackend
    backend = SqlAlchemyBackend(url=f"sqlite:///{tmp_path}/mem.db")
    backend.connect()
    try:
        with backend._engine.connect() as conn:
            assert conn.execute(
                text("PRAGMA foreign_keys")).scalar() == 1
            assert conn.execute(
                text("PRAGMA mmap_size")).scalar() == 0
    finally:
        backend.close()
