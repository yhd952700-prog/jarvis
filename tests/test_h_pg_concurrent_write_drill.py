"""H PG concurrency drill guard (database-d3b3ac4fc9fa).

Pinned unlock from docs/database-not-verified-terminal-audit-20270101.md
item 4: the 300/300 hash-set concurrent-write drill ran on SQLite
(database-93ee37a67ef8) and must not be quoted as PG-proven. This
guard pins the PG face: scripts/pg_concurrent_write_drill.py runs the
same 6x50 drill against the CI PostgreSQL service container, fails
closed on a non-PostgreSQL URL, and both Actions faces that carry a
PG service (verify_metrics_persist.yml dispatch + ci.yml P0 Gate)
must wire it. Removing any leg fails here, not silently in CI.
"""
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "pg_concurrent_write_drill.py"

# Rowset digest of the SQLite drill (database-93ee37a67ef8 evidence).
# Same payload formula => the PG drill's expected set must digest
# identically; a drift here means the two faces no longer test the
# same row set.
SQLITE_DRILL_DIGEST = (
    "682065cda341b49e11c48a3dcd2f494cf71e92856f21babb25128a90ea3ecbbc")


def _load():
    spec = importlib.util.spec_from_file_location(
        "pg_concurrent_write_drill", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_expected_set_matches_sqlite_drill_rowset():
    mod = _load()
    rows = mod.expected_rows()
    assert len(rows) == mod.WORKERS * mod.ROWS_PER_WORKER == 300
    assert mod.rowset_digest(rows) == SQLITE_DRILL_DIGEST


def test_pg_url_fails_closed_on_non_postgres():
    mod = _load()
    assert mod.pg_url(
        "postgresql+psycopg://u:p@localhost:5432/db"
    ) == "postgresql://u:p@localhost:5432/db"
    assert mod.pg_url(
        "postgresql://u:p@localhost:5432/db"
    ) == "postgresql://u:p@localhost:5432/db"
    for bad in ("sqlite:///drill.db", "", "mysql://u:p@h/db"):
        with pytest.raises(SystemExit):
            mod.pg_url(bad)


def test_drill_script_carries_evidence_and_invariants():
    text = SCRIPT.read_text()
    assert "PG_DRILL_EVIDENCE" in text
    assert "hash_set_equal" in text
    assert "ForeignKeyViolation" in text
    assert "ON CONFLICT DO NOTHING" in text  # no arbiter: PK too
    # Single PG driver authority: psycopg v3, never psycopg2.
    assert "import psycopg" in text
    assert "psycopg2" not in text.replace("no psycopg2", "")


def test_both_actions_faces_wire_pg_drill():
    for rel in (".github/workflows/verify_metrics_persist.yml",
                ".github/workflows/ci.yml"):
        text = (ROOT / rel).read_text()
        assert "postgres:16-alpine@sha256:" in text, rel
        assert "scripts/pg_concurrent_write_drill.py" in text, rel
        assert "PG_DRILL_EVIDENCE" in text, rel
