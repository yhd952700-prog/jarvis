"""Migration baseline for the *runtime-owned* schema (alembic revision 006).

Migrations 001-005 covered the ORM tables. Everything the product actually
persists at runtime -- the audit chain, memory, conversations, identity, model
registry, personal context, checkpoints, provider metrics, execution journal,
executor fence, revoked tokens, leases, knowledge vectors -- was created ad hoc
by ``CREATE TABLE IF NOT EXISTS`` inside its store. ``alembic upgrade head``
therefore never produced the schema the process uses.

These tests run the real alembic command against a throw-away SQLite file (never
a live store) and pin the three properties that make the baseline safe:

1. ``upgrade head`` creates every runtime table and records it as owned;
2. a table that already existed (with data) is *not* claimed, so
   ``downgrade`` cannot delete it;
3. ``downgrade base`` removes only the tables the revision created, leaving the
   pre-existing data intact.
"""
from __future__ import annotations

import importlib.util
import re
import sqlite3
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ALEMBIC_INI = REPO / "alembic.ini"
VERSIONS = REPO / "alembic" / "versions"

#: Every table the baseline must declare. Kept explicit (not derived from the
#: migration) so deleting a declaration from 006 fails here instead of silently
#: shrinking the baseline.
RUNTIME_TABLES = {
    "audit_events",
    "chain_state",
    "writer_lease",
    "verification_checkpoints",
    "dual_signature_evidence",
    "memory_entries",
    "conversation_turns",
    "human_identities",
    "ai_model_configs",
    "profile_preferences",
    "profile_facts",
    "profile_lists",
    "profile_relationships",
    "profile_meta",
    "checkpoints",
    "provider_metric_samples",
    "knowledge_vectors",
    "journal_events",
    "executor_fence",
    "fence_epoch",
    "executor_fence_consumed",
    "revoked_tokens",
    "leases",
    "meta",
    "consumed",
}


#: alembic 是 [migrations] extra（可选、CI 才装）。repo 根 alembic/ 是
#: 命名空间包，importorskip("alembic") 会被它骗过不 skip，须探子模块。
def _alembic_available() -> bool:
    try:
        return importlib.util.find_spec("alembic.command") is not None
    except Exception:  # 装了但依赖不全同样不可用，按缺 extra 诚实 skip
        return False


requires_alembic = pytest.mark.skipif(
    not _alembic_available(),
    reason="alembic 未安装：装 [migrations] extra 后真跑（pip install -e .[migrations]）；repo 根 alembic/ 命名空间包不算已装",
)

def _alembic_config(db_path: Path):
    from alembic.config import Config

    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(REPO / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path.as_posix()}")
    return cfg


@pytest.fixture()
def db_path(tmp_path, monkeypatch) -> Path:
    """Isolate alembic's target DB; env.py prefers DATABASE_URL over config."""
    path = tmp_path / "migration_scratch.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    return path


def _upgrade(db_path: Path, revision: str = "head") -> None:
    from alembic import command

    command.upgrade(_alembic_config(db_path), revision)


def _downgrade(db_path: Path, revision: str) -> None:
    from alembic import command

    command.downgrade(_alembic_config(db_path), revision)


def _tables(db_path: Path) -> set[str]:
    with sqlite3.connect(db_path) as conn:
        return {row[0] for row in conn.execute(
            "select name from sqlite_master where type='table'")}


def _marker(db_path: Path) -> set[str]:
    with sqlite3.connect(db_path) as conn:
        return {row[0] for row in conn.execute(
            "select table_name from alembic_baseline_tables")}


@requires_alembic
def test_upgrade_head_creates_the_runtime_schema_and_claims_it(db_path):
    _upgrade(db_path)

    present = _tables(db_path)
    missing = RUNTIME_TABLES - present
    assert not missing, f"revision 006 did not create: {sorted(missing)}"
    assert RUNTIME_TABLES <= _marker(db_path), (
        "every table 006 created must be recorded as owned, otherwise "
        "downgrade cannot tell it apart from a runtime-created table")


def test_002_tags_index_is_postgresql_valid(monkeypatch):
    """002 must not create a btree index on the JSON tags column under
    PostgreSQL (no btree operator class for json; fresh PG installs died
    there until the P0 ephemeral-DB gate caught it, 2026-12-18)."""
    import sys
    import types
    fake_op = types.SimpleNamespace()
    fake_alembic = types.ModuleType("alembic")
    fake_alembic.op = fake_op
    monkeypatch.setitem(sys.modules, "alembic", fake_alembic)
    spec = importlib.util.spec_from_file_location(
        "mig002", VERSIONS / "002_add_indexes_and_constraints.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    statements = []

    class _Dialect:
        name = "postgresql"

    class _Bind:
        dialect = _Dialect()

    fake_op.execute = statements.append
    fake_op.get_bind = lambda: _Bind()
    mod.upgrade()
    tags = [x for x in statements if "ix_storage_entries_tags" in x]
    assert len(tags) == 1
    assert "USING gin ((tags::jsonb))" in tags[0]


def test_006_ddl_translates_sqlite_idioms_for_postgresql():
    spec = importlib.util.spec_from_file_location(
        "mig006", VERSIONS / "006_runtime_state_baseline.py")
    import sys
    import types
    fake_alembic = types.ModuleType("alembic")
    fake_alembic.op = types.SimpleNamespace()
    old = sys.modules.get("alembic")
    sys.modules["alembic"] = fake_alembic
    try:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        if old is None:
            sys.modules.pop("alembic", None)
        else:
            sys.modules["alembic"] = old
    for _name, ddl in mod._TABLE_DDL:
        pg = mod._ddl_for_dialect(ddl, "postgresql")
        assert "AUTOINCREMENT" not in pg
        assert "strftime" not in pg
        assert "datetime('now')" not in pg
        assert mod._ddl_for_dialect(ddl, "sqlite") == ddl


def test_no_fk_targets_a_non_unique_column():
    """Every FK in 001-011 must target a PK/unique column (PostgreSQL
    rejects the rest; SQLite silently allowed agent_capabilities ->
    agent_sessions.agent_id until the P0 ephemeral-DB gate, 2026-12-18)."""
    import ast
    tables, fks = {}, []
    for f in sorted(VERSIONS.glob("0*.py")):
        for node in ast.walk(ast.parse(f.read_text())):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            if getattr(fn, "attr", "") != "create_table":
                continue
            if not (node.args and isinstance(node.args[0], ast.Constant)):
                continue
            cols = tables.setdefault(node.args[0].value, {})
            for a in node.args[1:]:
                if getattr(a.func, "attr", "") != "Column" if isinstance(a, ast.Call) else True:
                    continue
                if not (a.args and isinstance(a.args[0], ast.Constant)):
                    continue
                flags = {kw.arg for kw in a.keywords
                         if kw.arg in ("primary_key", "unique")
                         and isinstance(kw.value, ast.Constant) and kw.value.value}
                cols[a.args[0].value] = flags
                for sub_ in a.args[1:]:
                    if (isinstance(sub_, ast.Call)
                            and getattr(sub_.func, "attr", "") == "ForeignKey"
                            and sub_.args and isinstance(sub_.args[0], ast.Constant)):
                        fks.append((node.args[0].value, a.args[0].value, sub_.args[0].value))
    assert fks
    for table, col, ref in fks:
        rt, _, rc = ref.partition(".")
        assert rc in tables.get(rt, {}), (table, col, ref)
        assert tables[rt][rc] & {"primary_key", "unique"}, (table, col, ref)


def test_revision_chain_has_exactly_one_head():
    revisions = {}
    for path in sorted(VERSIONS.glob("[0-9][0-9][0-9]_*.py")):
        text = path.read_text(encoding="utf-8")
        rev = re.search(r"revision:\s*str\s*=\s*['\"]([^'\"]+)['\"]", text)
        down = re.search(r"down_revision:\s*Union\[str,\s*None\]\s*=\s*['\"]([^'\"]+)['\"]", text)
        assert rev, f"{path.name} has no revision id"
        revisions[rev.group(1)] = down.group(1) if down else None

    assert "006" in revisions, "the runtime baseline revision is missing"
    downs = {down for down in revisions.values() if down}
    heads = set(revisions) - downs
    # 011（db_only runtime-ALTER 列）叠在 010 之上，是当前唯一 head；
    # 006 的 baseline 地位由本文件其他断言继续钉住。
    assert heads == {"011"}, (
        "alembic requires a single head for `upgrade head`; got %s" % sorted(heads))
    for rev, down in revisions.items():
        if down is not None:
            assert down in revisions, f"revision {rev} points at unknown parent {down}"


@requires_alembic
def test_preexisting_table_is_not_claimed_and_survives_downgrade(db_path):
    """A store file that already holds data must never lose it to a downgrade."""
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE memory_entries (key_hash TEXT PRIMARY KEY, value TEXT)")
        conn.execute("INSERT INTO memory_entries (key_hash, value) VALUES ('k', 'v')")
        conn.commit()

    _upgrade(db_path)

    assert "memory_entries" not in _marker(db_path), (
        "006 claimed a table it did not create -- downgrade would drop real data")
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("select count(*) from memory_entries").fetchone()[0] == 1

    _downgrade(db_path, "base")

    present = _tables(db_path)
    assert "memory_entries" in present, "pre-existing table must not be dropped"
    assert "audit_events" not in present, "baseline-owned table should be dropped"
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("select key_hash, value from memory_entries").fetchall()
    assert rows == [("k", "v")], "pre-existing data must survive downgrade"


@requires_alembic
def test_downgrade_to_005_leaves_only_the_orm_schema(db_path):
    _upgrade(db_path)
    _downgrade(db_path, "005")

    assert not (RUNTIME_TABLES & _tables(db_path)), (
        "downgrading past 006 must remove the tables it created")
    assert "alembic_baseline_tables" not in _tables(db_path)


@requires_alembic
def test_upgrade_is_idempotent(db_path):
    _upgrade(db_path)
    _upgrade(db_path)  # alembic no-ops at head; must not raise

    assert RUNTIME_TABLES <= _tables(db_path)


@requires_alembic
def test_running_alembic_does_not_silence_loggers_created_before_it(db_path):
    """In-process alembic must not disable loggers that already exist.

    Regression (found 2026-11-06): ``alembic/env.py`` called
    ``fileConfig(config_file_name)``, whose default is
    ``disable_existing_loggers=True``. Running one migration test in-process
    disabled every logger created during collection for the rest of the pytest
    process; ``caplog.at_level()`` only sets levels, so their warnings vanished
    and 12 unrelated tests failed. The same leak would silence a real app that
    applies migrations in-process.

    ``fileConfig`` also swaps the root handlers for its own console handler.
    That is per-test state pytest replaces on the next item, so it is not the
    leak under test; this test attaches its own root handler after the upgrade
    to prove the record still propagates.
    """
    import logging

    sentinel = logging.getLogger("jarvis.tests.migration_logging_sentinel")
    sentinel.disabled = False

    _upgrade(db_path)

    assert not sentinel.disabled, (
        "alembic's fileConfig disabled a pre-existing logger; the whole "
        "process is now deaf to it")

    captured: list = []
    root = logging.getLogger()
    handler = logging.Handler()
    handler.emit = captured.append
    root.addHandler(handler)
    try:
        sentinel.warning("sentinel survived alembic")
    finally:
        root.removeHandler(handler)

    assert any("sentinel survived alembic" in r.getMessage() for r in captured)


def test_docker_image_ships_the_migration_graph_and_applies_it_before_start():
    dockerfile = (REPO / "Dockerfile").read_text(encoding="utf-8")

    assert "COPY --chown=app:app alembic.ini ./alembic.ini" in dockerfile
    assert "COPY --chown=app:app alembic/ ./alembic/" in dockerfile

    cmd = re.search(r'CMD\s*\[\s*(.+?)\s*\]\s*$', dockerfile, re.S)
    assert cmd, "Dockerfile has no CMD"
    assert "alembic" in cmd.group(1) and "upgrade" in cmd.group(1), (
        "the container must apply migrations before serving; got %s" % cmd.group(1))
    assert "src.gateway" in cmd.group(1)
