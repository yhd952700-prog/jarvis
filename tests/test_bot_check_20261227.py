"""Bot residual guard (bot-check 20261227): pilot + builtin faces."""
from types import SimpleNamespace as NS

import pytest

from src.ai.builtin_employees import (
    build_agent_executor_resolver,
    build_agent_name_resolver,
    employee_roster,
    ensure_builtin_employees,
)
from src.ai.pilot_bot import ensure_pilot_bot, pilot_bot_spec

SECRET = "SECRET-VALUE"


class FakeStore:
    def __init__(self, created=None, employees=None):
        self.kw = None
        self._created = created
        self._employees = employees

    def create_employee(self, **kw):
        self.kw = kw
        return kw

    def ensure_builtin_employees(self, owner_account_id=""):
        self.kw = {"owner_account_id": owner_account_id}
        return self._created

    def load_many(self):
        return self._employees


def test_pilot_spec_garbage_refused():
    with pytest.raises(ValueError):
        pilot_bot_spec({"secret": SECRET}, "role")
    with pytest.raises(ValueError):
        pilot_bot_spec("  ", "role")
    with pytest.raises(ValueError):
        pilot_bot_spec("bot", ["role"])
    spec = pilot_bot_spec(" 晨间简报 ", "role")
    assert spec["name"] == "晨间简报" and spec["agent_count"] == 1


def test_ensure_pilot_garbage_spec_no_write():
    for spec in (None, "x", {}, {"name": "n"}):
        store = FakeStore()
        with pytest.raises(ValueError):
            ensure_pilot_bot(store, spec)
        assert store.kw is None


def test_ensure_pilot_garbage_fields_judged():
    store = FakeStore()
    spec = {**pilot_bot_spec("n", "r"), "agent_count": True,
            "enable_observability": "false", "agent_types": "general",
            "default_capabilities": [{"secret": SECRET}, "read"]}
    out = ensure_pilot_bot(store, spec, owner_account_id={"secret": SECRET})
    assert out["agent_count"] == 1
    assert out["enable_observability"] is False
    assert out["agent_types"] == ["general"]
    assert out["default_capabilities"] == ["read"]
    assert out["owner_account_id"] == ""
    assert SECRET not in repr(out)


def test_ensure_builtin_return_and_owner_judged():
    store = FakeStore(created="AI全栈")
    assert ensure_builtin_employees(store, owner_account_id=True) == []
    assert store.kw["owner_account_id"] == ""
    store = FakeStore(created=["AI 全栈工程师", {"secret": SECRET}, 3])
    assert ensure_builtin_employees(store, owner_account_id="alice") == ["AI 全栈工程师"]
    assert store.kw["owner_account_id"] == "alice"


def _employees():
    return [
        NS(name="ok", role_description="r", default_capabilities="file_write",
           agents={"a1": object()}, employment_status="active",
           owner_account_id="alice"),
        "junk",
        NS(name={"secret": SECRET}, role_description=["x"],
           default_capabilities=[{"secret": SECRET}], agents="abc",
           employment_status="active", owner_account_id="alice"),
        NS(name="gone", role_description="r", default_capabilities=[],
           agents={"a2": object()}, employment_status="paused",
           owner_account_id="alice"),
        NS(name="bob-bot", role_description="r", default_capabilities=[],
           agents={"a3": object()}, employment_status="active",
           owner_account_id={"secret": SECRET}),
    ]


def test_roster_garbage_rows_skipped():
    rows = employee_roster(FakeStore(employees=_employees()))
    assert [r["name"] for r in rows] == ["ok", "bob-bot"]
    assert rows[0]["capabilities"] == ["file_write"]
    assert rows[0]["agent_ids"] == ["a1"]
    assert SECRET not in repr(rows)
    assert employee_roster(FakeStore(employees="abc")) == []
    rows = employee_roster(FakeStore(employees=_employees()),
                           owner_account_id={"secret": SECRET})
    assert rows == []


def test_resolvers_garbage_fail_closed():
    store = FakeStore(employees=_employees())
    with pytest.raises(TypeError):
        build_agent_executor_resolver(store, "not-callable")
    resolve = build_agent_executor_resolver(
        store, lambda cap, inputs: (cap, inputs))
    assert resolve({"secret": SECRET}) is None
    assert resolve("a1")("read", {}) == ("read", {})
    name_of = build_agent_name_resolver(store)
    assert name_of("a1") == "ok"
    assert name_of({"secret": SECRET}) is None
    assert SECRET not in repr(name_of("a3"))
