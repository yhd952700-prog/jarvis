"""orphan cluster18: Postgres initdb mounts must not carry SQLite SQL.

docker-compose.yml mounted ./migrations into postgres:15
/docker-entrypoint-initdb.d, but its only file was SQLite dialect
(INTEGER PRIMARY KEY AUTOINCREMENT) for a table the app creates itself
in SQLite -- first-boot init would die on syntax error.  Every .sql
mounted into a Postgres initdb.d must be Postgres dialect, and every
mounted host path must exist.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQLITE_ONLY = ("AUTOINCREMENT", "PRAGMA ", "sqlite_master")


def _initdb_sql_files():
    found = []
    composes = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
        ROOT.glob("infra/*/docker-compose.yml"))
    for compose in composes:
        for line in compose.read_text(encoding="utf-8").splitlines():
            m = re.search(r"-\s+(\S+):/docker-entrypoint-initdb\.d", line)
            if not m:
                continue
            host = (compose.parent / m.group(1)).resolve()
            assert host.exists(), f"{compose.name}: initdb host missing {host}"
            if host.is_dir():
                found.extend(sorted(host.glob("*.sql")))
            elif host.suffix == ".sql":
                found.append(host)
    return found


def test_postgres_initdb_sql_is_not_sqlite_dialect():
    offenders = []
    for sql in _initdb_sql_files():
        text = sql.read_text(encoding="utf-8").upper()
        hits = [tok for tok in SQLITE_ONLY if tok in text]
        if hits:
            offenders.append(f"{sql.relative_to(ROOT)}: {hits}")
    assert offenders == [], f"SQLite SQL in Postgres initdb: {offenders}"


def test_no_orphan_migrations_dir():
    # Alembic (alembic/versions) is the migration authority; a root
    # migrations/ of hand SQL consumed by nobody must not come back.
    assert not (ROOT / "migrations").exists()
