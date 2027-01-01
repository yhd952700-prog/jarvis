"""H Postgres dual-track guard (database-55676139).

Root cause proven in Actions run 53089157813 (P0 Gate, PostgreSQL 16
service container): alembic 009 -> 010 died with
``relation "sqlite_master" does not exist`` -- migration 010 queried
sqlite_master/PRAGMA unconditionally, so the PostgreSQL track never
reached head while local SQLite passed. The metrics write/read step in
the same job succeeded, so the second authority was half-proven.

Ruling: one alembic chain, both dialects. SQLite-specific SQL in a
migration must sit behind a dialect check; PostgreSQL alters the named
FK constraint in place. Real PostgreSQL proof runs in Actions
(verify_metrics_persist.yml dispatch + ci.yml P0 Gate service
container), never a heavy local PG.
"""
import importlib.util
import pathlib
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSIONS = ROOT / "alembic" / "versions"


def test_sqlite_specific_sql_requires_dialect_check():
    offenders = []
    for p in sorted(VERSIONS.glob("*.py")):
        text = p.read_text()
        if "sqlite_master" in text or "PRAGMA" in text:
            if "dialect.name" not in text:
                offenders.append(p.name)
    assert offenders == [], offenders


def _load_010():
    # Stub alembic.op: repo alembic/ dir shadows the package from repo
    # root and light envs may lack the migrations extra. The PG branch
    # logic under test only needs op.get_bind/drop/create, which the
    # tests monkeypatch on this stub.
    import sys
    stub = types.ModuleType("alembic")
    stub.op = types.SimpleNamespace(
        get_bind=None, drop_constraint=None, create_foreign_key=None)
    saved = sys.modules.get("alembic")
    sys.modules["alembic"] = stub
    try:
        spec = importlib.util.spec_from_file_location(
            "mig010", VERSIONS / "010_fk_ondelete_indexes.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        if saved is None:
            del sys.modules["alembic"]
        else:
            sys.modules["alembic"] = saved


def test_postgres_branch_alters_named_fk_not_sqlite_master(monkeypatch):
    mod = _load_010()
    calls = []
    fake_bind = types.SimpleNamespace(
        dialect=types.SimpleNamespace(name="postgresql"))
    fake_inspector = types.SimpleNamespace(get_foreign_keys=lambda t: [{
        "name": "plugin_execution_history_plugin_id_fkey",
        "constrained_columns": ["plugin_id"],
        "options": {"ondelete": None},
    }])
    monkeypatch.setattr(mod.op, "get_bind", lambda: fake_bind)
    monkeypatch.setattr(mod.sa, "inspect", lambda bind: fake_inspector)
    monkeypatch.setattr(
        mod.op, "drop_constraint",
        lambda name, table, type_: calls.append(("drop", name, table, type_)))
    monkeypatch.setattr(
        mod.op, "create_foreign_key",
        lambda name, table, parent, cols, pcols, ondelete=None:
        calls.append(("create", name, table, parent, cols, pcols, ondelete)))
    mod._set_ondelete(
        "plugin_execution_history", "plugin_id", "plugins.id", "CASCADE")
    assert calls == [
        ("drop", "plugin_execution_history_plugin_id_fkey",
         "plugin_execution_history", "foreignkey"),
        ("create", "plugin_execution_history_plugin_id_fkey",
         "plugin_execution_history", "plugins", ["plugin_id"], ["id"],
         "CASCADE"),
    ]


def test_postgres_branch_noop_when_already_cascade(monkeypatch):
    mod = _load_010()
    fake_bind = types.SimpleNamespace(
        dialect=types.SimpleNamespace(name="postgresql"))
    fake_inspector = types.SimpleNamespace(get_foreign_keys=lambda t: [{
        "name": "fk1", "constrained_columns": ["plugin_id"],
        "options": {"ondelete": "CASCADE"},
    }])
    monkeypatch.setattr(mod.op, "get_bind", lambda: fake_bind)
    monkeypatch.setattr(mod.sa, "inspect", lambda bind: fake_inspector)
    monkeypatch.setattr(
        mod.op, "drop_constraint",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("dropped")))
    mod._set_ondelete(
        "plugin_execution_history", "plugin_id", "plugins.id", "CASCADE")


def test_actions_workflows_carry_postgres_service_proof():
    for rel in (".github/workflows/verify_metrics_persist.yml",
                ".github/workflows/ci.yml"):
        text = (ROOT / rel).read_text()
        assert "postgres:16-alpine@sha256:" in text, rel
        assert "alembic upgrade head" in text, rel
