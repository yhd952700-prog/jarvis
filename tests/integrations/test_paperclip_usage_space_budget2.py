"""Core-fusion batch2 shard B: usage space column + budget engine convergence.

Negative-first: Space cross-read, global_legacy claim window, migration
backup/reconcile/rollback, sub-cent cost, unpriced soft warning.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from src.gateway import account_usage


@pytest.fixture()
def usage_db(tmp_path, monkeypatch):
    path = tmp_path / "usage.sqlite3"
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(path))
    account_usage._initialised.clear()
    yield path
    account_usage._initialised.clear()


def _rec(actor="alice", space_id="", session_id="", corr="", tokens=10, model="m"):
    return account_usage.record_usage(
        actor=actor, key_owner=actor, model=model, tokens_in=tokens,
        tokens_out=1, session_id=session_id, correlation_id=corr,
        estimated=False, space_id=space_id,
    )


def test_space_filter_isolates_and_legacy_excluded(usage_db):
    assert _rec(space_id="space-a", corr="a1")
    assert _rec(space_id="space-b", corr="b1")
    assert _rec(space_id="", corr="legacy1")
    a = account_usage.usage_summary("alice", include_callers=True, space_id="space-a")
    assert a["calls"] == 1 and a["space_id"] == "space-a"
    ev = account_usage.usage_events("alice", include_callers=True, space_id="space-b")
    assert ev["total"] == 1 and ev["events"][0]["space_id"] == "space-b"
    # old-scope read: legacy within claim window still visible
    old = account_usage.usage_summary("alice", include_callers=True)
    assert old["calls"] == 3


def test_global_is_not_a_space_id(usage_db):
    assert _rec(space_id="global", corr="g1")
    ev = account_usage.usage_events("alice", include_callers=True, space_id="global")
    assert ev["total"] == 0
    legacy = account_usage.list_legacy_usage()
    assert legacy["count"] == 1


def test_overdue_legacy_invisible_old_scope_but_claimable(usage_db):
    assert _rec(corr="old1")
    past = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    with sqlite3.connect(usage_db) as conn:
        conn.execute("UPDATE account_usage_events SET legacy_registered_at=?", (past,))
    assert account_usage.usage_summary("alice", include_callers=True)["calls"] == 0
    assert account_usage.list_legacy_usage()["count"] == 1  # not deleted
    claimed = account_usage.claim_legacy_usage("space-a", actor="alice")
    assert claimed["claimed"] == 1
    assert account_usage.usage_summary(
        "alice", include_callers=True, space_id="space-a")["calls"] == 1
    assert account_usage.usage_summary(
        "alice", include_callers=True, space_id="space-b")["calls"] == 0


def _make_legacy_db(path):
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE account_usage_events ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,"
            "actor TEXT NOT NULL, key_owner TEXT NOT NULL,"
            "model TEXT NOT NULL DEFAULT '', tokens_in INTEGER NOT NULL DEFAULT 0,"
            "tokens_out INTEGER NOT NULL DEFAULT 0,"
            "estimated INTEGER NOT NULL DEFAULT 1,"
            "session_id TEXT NOT NULL DEFAULT '',"
            "correlation_id TEXT NOT NULL DEFAULT '')")
        rows = [
            ("2026-12-01T00:00:00+00:00", "alice", "alice", "m", 100, 10, 0,
             "workbench-bot-1", "c1"),
            ("2026-12-01T00:00:00+00:00", "bot-2", "alice", "m", 50, 5, 0,
             "", "c2"),
            ("2026-12-01T00:00:00+00:00", "stranger", "stranger", "m", 7, 1, 0,
             "s-x", "c3"),
        ]
        conn.executemany(
            "INSERT INTO account_usage_events (created_at,actor,key_owner,model,"
            "tokens_in,tokens_out,estimated,session_id,correlation_id)"
            " VALUES (?,?,?,?,?,?,?,?,?)", rows)


def test_migration_backup_reconcile_idempotent_rollback(usage_db):
    _make_legacy_db(usage_db)
    mapping = {"bot-1": "space-a", "bot-2": "space-b"}
    report = account_usage.migrate_usage_to_space(
        resolver=lambda bot_id: mapping.get(bot_id, ""))
    assert report["attributed"] == 2 and report["legacy"] == 1
    assert report["before"] == report["after"]
    assert report["before"]["calls"] == 3
    assert report["before"]["tokens_in"] == 157
    assert report["backup_path"] and os.path.exists(report["backup_path"])
    # idempotent: second run attributes nothing new, totals unchanged
    again = account_usage.migrate_usage_to_space(
        resolver=lambda bot_id: mapping.get(bot_id, ""))
    assert again["attributed"] == 0 and again["before"] == again["after"]
    assert account_usage.usage_summary(
        "alice", include_callers=True, space_id="space-a")["calls"] == 1
    # rollback restores pre-migration file (no space column values)
    account_usage.rollback_usage_space_migration(report["backup_path"])
    with sqlite3.connect(usage_db) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(account_usage_events)")}
        total = conn.execute(
            "SELECT COUNT(*), SUM(tokens_in) FROM account_usage_events").fetchone()
    assert "space_id" not in cols
    assert total == (3, 157)


def test_duplicate_correlation_does_not_overwrite_space(usage_db):
    assert _rec(space_id="space-a", corr="dup")
    assert _rec(space_id="space-b", corr="dup")
    ev = account_usage.usage_events("alice", include_callers=True, space_id="space-a")
    assert ev["total"] == 1


# --- budget engine convergence -------------------------------------------

def test_ai_budget_subcent_cost_and_evaluations(tmp_path, monkeypatch):
    from src.ai import budget as budget_mod
    monkeypatch.setattr(budget_mod, "default_path", lambda: str(tmp_path / "b.json"))
    monkeypatch.setattr(budget_mod, "legacy_default_path",
                        lambda: str(tmp_path / "legacy.json"))
    budget_mod.set_employee_budget(
        "Eve", {"cost_limit": 0.0001, "period": "month"},
        agent_id="agent-1", space_id="space-a")
    view = budget_mod.record_goal_usage(
        "Eve", {"calls": 1, "total_tokens": 5, "model": "m"},
        agent_id="agent-1", space_id="space-a")
    # monkeypatch pricing is complex; directly evaluate stored usage instead
    store = budget_mod._Store()
    record = store.read_entry("Eve", "agent-1")
    record["usage"]["cost"] = 0.0009
    record["usage"]["cost_complete"] = False
    record["usage"]["cost_unknown_calls"] = 1
    store.write_entry("Eve", record, agent_id="agent-1")
    view = budget_mod.get_employee_budget("Eve", agent_id="agent-1",
                                          space_id="space-a")
    assert view["exceeded"] is True  # sub-cent must not be lost to cents
    assert view["space_id"] == "space-a"
    evals = view["evaluations"]
    assert evals and evals[0]["source"] == "paperclip_budget_policy"
    assert evals[0]["space_id"] == "space-a"
    assert evals[0]["unpriced_event_count"] == 1
    assert any("无法完全核算" in n for n in view["notes"])


def test_cost_manager_and_tracker_use_engine():
    from src.cost.cost_manager import CostBudgetPolicy, CostManager, Provider, UsageRecord
    from src.cost.cost_tracker import AggregationPeriod, Budget, CostCategory, CostTracker

    policy = CostBudgetPolicy(name="p", max_cost=1.0, space_id="space-a")
    assert policy.check_budget(1.0) is True   # at limit: within (legacy <=)
    assert policy.check_budget(1.000001) is False
    mgr = CostManager(budget_policies={"p": policy})
    mgr.track(UsageRecord(provider=Provider.OPENAI, model="gpt-4",
                          input_tokens=1000, output_tokens=0))
    status = mgr.budget_status("p")
    assert status["space_id"] == "space-a"
    assert status["source"] == "paperclip_budget_policy"

    budget = Budget(name="b", limit=10.0, period=AggregationPeriod.MONTHLY,
                    space_id="space-a")
    budget.current_spend = 10.0
    assert budget.is_over_budget is False  # legacy strict >
    budget.current_spend = 10.000001
    assert budget.is_over_budget is True
    tracker = CostTracker()
    tracker.set_budget("b", 100.0, AggregationPeriod.MONTHLY)
    tracker.record_cost(CostCategory.API_CALLS, 85.0, "openai")
    levels = {a.threshold_pct for a in tracker.alerts}
    assert 50.0 in levels and 80.0 in levels and 100.0 not in levels
    tracker.record_cost(CostCategory.API_CALLS, 20.0, "openai")
    assert 100.0 in {a.threshold_pct for a in tracker.alerts}


def test_a2a_cap_status_engine_unpriced_soft(usage_db, monkeypatch):
    from src.gateway import a2a
    monkeypatch.setattr(a2a, "load_state",
                        lambda: {"caps": {"bot-1": {"cap_usd": 1.0, "owner": "alice"}}})
    assert _rec(actor="bot-1", space_id="space-a", corr="cap1", tokens=10)
    monkeypatch.setattr(account_usage, "_price_table", lambda models: {})
    status = a2a.bot_cap_status("bot-1")
    assert status["capped"] is False          # unpriced never hard-blocks
    assert status["cost_complete"] is False
    assert status["evaluation"]["source"] == "paperclip_budget_policy"
    assert status["evaluation"]["unpriced_event_count"] >= 1
    # space-filtered summary: other space sees nothing
    other = a2a.bot_usage_summary("bot-1", space_id="space-b")
    assert other["calls"] == 0
    same = a2a.bot_usage_summary("bot-1", space_id="space-a")
    assert same["calls"] == 1


def test_alembic_008_conditional_columns(tmp_path):
    """008: table present -> add columns+register; absent -> no-op."""
    import importlib.util
    import sys
    import types

    import sqlalchemy as sa

    for with_table in (True, False):
        db = tmp_path / f"m{with_table}.db"
        engine = sa.create_engine(f"sqlite:///{db}")
        with engine.begin() as conn:
            if with_table:
                conn.execute(sa.text(
                    "CREATE TABLE account_usage_events "
                    "(id INTEGER PRIMARY KEY, actor TEXT)"))
                conn.execute(sa.text(
                    "INSERT INTO account_usage_events VALUES (1,'alice')"))

        class FakeOp:
            def __init__(self, conn):
                self._conn = conn

            def get_bind(self):
                return self._conn

            def add_column(self, table, column):
                self._conn.execute(sa.text(
                    f"ALTER TABLE {table} ADD COLUMN {column.name} "
                    f"{column.type.compile(dialect=sa.dialects.sqlite.dialect())}"))

            def create_index(self, name, table, cols, unique=False,
                             if_not_exists=False):
                self._conn.execute(sa.text(
                    f"CREATE INDEX IF NOT EXISTS {name} "
                    f"ON {table}({','.join(cols)})"))

            def drop_index(self, name, table_name=None, if_exists=False):
                self._conn.execute(sa.text(
                    f"DROP INDEX IF EXISTS {name}"))

            def drop_column(self, table, column):
                self._conn.execute(sa.text(
                    f"ALTER TABLE {table} DROP COLUMN {column}"))

        stub = types.ModuleType("alembic")
        spec = importlib.util.spec_from_file_location(
            "mig008", "alembic/versions/008_usage_space_columns.py")
        module = importlib.util.module_from_spec(spec)
        with engine.begin() as conn:
            stub.op = FakeOp(conn)
            sys.modules["alembic"] = stub
            try:
                spec.loader.exec_module(module)
                module.upgrade()
            finally:
                sys.modules.pop("alembic", None)
        with engine.connect() as conn:
            cols = {r[1] for r in conn.execute(sa.text(
                "PRAGMA table_info(account_usage_events)"))}
            if with_table:
                assert {"space_id", "legacy_registered_at"} <= cols
                row = conn.execute(sa.text(
                    "SELECT space_id, legacy_registered_at IS NOT NULL "
                    "FROM account_usage_events")).fetchone()
                assert row == ("", 1)
            else:
                assert cols == set()  # no second-truth empty table
        with engine.begin() as conn:
            stub.op = FakeOp(conn)
            module.op = stub.op
            sys.modules["alembic"] = stub
            try:
                module.downgrade()
            finally:
                sys.modules.pop("alembic", None)
        with engine.connect() as conn:
            cols = {r[1] for r in conn.execute(sa.text(
                "PRAGMA table_info(account_usage_events)"))}
            assert "space_id" not in cols
        engine.dispose()
