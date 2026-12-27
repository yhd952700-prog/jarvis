"""budget-check-c guards: BudgetEngine adapter shapes.

Probes before fix: reserve(True) held $1 (bool encoded as
1.0 fact, TS core saw a real amount); consume/release with
unhashable reservation id crashed raw TypeError; a verdict
with accepted="false" (truthy) still reserved; garbage
verdict/total shapes crashed AttributeError/TypeError raw
instead of failing closed.
"""
import pytest

import src.ai.economy as economy
from src.ai.economy import BudgetEngine


def _stub(monkeypatch, verdict):
    monkeypatch.setattr(economy, "_call", lambda m, p: verdict)


_OK = {
    "total": {"status": "ok", "value": 100},
    "accepted": True,
    "remaining": {"status": "ok", "value": 100},
    "reserved": {"status": "ok", "value": 0},
    "reserved_count": 0,
    "consumed": {"status": "ok", "value": 0},
    "blocked": False,
}


def test_bool_amount_and_total_not_money(monkeypatch):
    seen = {}

    def call(method, params):
        seen[method] = params
        return dict(_OK)

    monkeypatch.setattr(economy, "_call", call)
    BudgetEngine(True)
    assert seen["budget_init"]["total"]["status"] != "ok"
    engine = BudgetEngine(100)
    engine.reserve(True)
    assert seen["budget_reserve"]["amount"]["status"] != "ok"
    assert engine._reserved == {}


def test_unhashable_reservation_id_no_crash(monkeypatch):
    _stub(monkeypatch, dict(_OK))
    engine = BudgetEngine(100)
    assert engine.consume(["x"]) is False
    assert engine.release({"k": "SECRET"}) is False
    assert engine.consume(None) is False
    assert engine.release(123) is False


def test_verdict_accepted_only_true(monkeypatch):
    _stub(monkeypatch, {**_OK, "accepted": "false"})
    engine = BudgetEngine(100)
    assert engine.reserve(5) is None
    assert engine._reserved == {}
    rid = "res-x"
    engine._reserved[rid] = 5.0
    assert engine.consume(rid) is False
    assert engine.release(rid) is False
    assert engine._reserved == {rid: 5.0}


def test_garbage_verdict_fails_closed(monkeypatch):
    _stub(monkeypatch, ["notdict"])
    with pytest.raises(RuntimeError):
        BudgetEngine(100)
    _stub(monkeypatch, {"total": "garbage"})
    with pytest.raises(RuntimeError):
        BudgetEngine(100)
    _stub(monkeypatch, {**_OK, "remaining": {"value": {"k": "SECRET"}}})
    engine = BudgetEngine(100)
    with pytest.raises(RuntimeError) as exc:
        engine.remaining()
    assert "SECRET" not in str(exc.value)
