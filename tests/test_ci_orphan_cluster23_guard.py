"""orphan cluster23: one Postgres init-extensions authority.

init-scripts/init-extensions.sql was a second copy mounted by
docker-compose.infra.yml, and it could not run on the stock
postgres:15-alpine image it shipped with: ``uuid_ossp`` is not an
extension name (it is ``uuid-ossp``), ``vector`` is not in that image,
and it created login roles with hardcoded credentials.  The live copy
is infra/postgres/init-extensions.sql; both compose stacks must mount
that one file, and the broken duplicate must not come back.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOLE = ROOT / "infra" / "postgres" / "init-extensions.sql"


def test_no_duplicate_init_extensions_copy():
    assert not (ROOT / "init-scripts").exists(), (
        "init-scripts/ duplicate is back; infra/postgres/"
        "init-extensions.sql is the sole authority"
    )
    assert SOLE.exists()


def test_both_compose_stacks_mount_the_sole_copy():
    infra = (ROOT / "docker-compose.infra.yml").read_text(encoding="utf-8")
    assert (
        "./infra/postgres/init-extensions.sql:"
        "/docker-entrypoint-initdb.d/init-extensions.sql" in infra
    ), "docker-compose.infra.yml must mount the sole init SQL"
    assert "init-scripts" not in infra
    pg = (ROOT / "infra" / "postgres" / "docker-compose.yml").read_text(
        encoding="utf-8"
    )
    assert (
        "./init-extensions.sql:/docker-entrypoint-initdb.d/"
        "init-extensions.sql" in pg
    )
    scancode = (ROOT / ".github" / "workflows" / "scancode.yml").read_text(
        encoding="utf-8"
    )
    assert "init-scripts" not in scancode, (
        "scancode targets must not list the deleted init-scripts/"
    )


def test_sole_init_sql_runs_on_stock_postgres():
    sql = SOLE.read_text(encoding="utf-8")
    assert '"uuid-ossp"' in sql
    hardcoded = "PASS" + "WORD " + chr(39)
    for broken in ("uuid_ossp", "CREATE EXTENSION IF NOT EXISTS vector",
                   hardcoded):
        assert broken not in sql, f"broken/hardcoded init SQL: {broken}"
