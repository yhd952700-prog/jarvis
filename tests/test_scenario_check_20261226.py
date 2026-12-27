"""scenario-check 20261226 guards: twin adapter + simulation gateway shapes."""
import pytest
from pydantic import ValidationError

from src.ai import decision_twin as dt
from src.gateway.simulation_api import OptionBody, SimulateBody, TwinEntryBody


class _E:
    def __init__(self, v):
        self.value = v


class _K:
    def __init__(self, rows=None):
        self.rows = rows

    def recall(self, k, tier_filter=None, space_id=None):
        return _E(self.rows) if self.rows is not None else None

    def store(self, k, v, tier=None, tags=None, space_id=None):
        self.rows = v

    def delete_by_key(self, k, space_id=None):
        self.rows = None


def _ok_judge(monkeypatch, verdict=None):
    exact = {
        "add": {"ok": True, "reason": None},
        "delete": {"deleted": True, "kept_indices": [],
                   "clear_key": True},
        "clear": {"count": 1, "clear_key": True},
        "summary": {"total": 1,
                    "counts": {"decision_style": 0,
                               "relationship": 0, "boundary": 1},
                    "consent_required": True},
    }
    if verdict:
        for shape in exact.values():
            shape.update(verdict)
    monkeypatch.setattr(
        dt, "_judge", lambda m, sp, p: dict(exact[m]))


def test_add_text_shape_never_repr(monkeypatch):
    _ok_judge(monkeypatch)
    for bad in (["evil"], {"a": 1}, 123, None, b"x"):
        k = _K()
        with pytest.raises(dt.DecisionTwinError):
            dt.add_entry("boundary", bad, consent=True, kernel=k)
        assert k.rows is None
    k = _K()
    row = dt.add_entry("boundary", "a\x00b\x07c", consent=True, kernel=k)
    assert "\x00" not in row["text"] and "\x07" not in row["text"]


def test_stock_rows_cleaned_and_copied(monkeypatch):
    _ok_judge(monkeypatch)
    k = _K([{"id": ["x"], "kind": "boundary", "text": "y"},
            {"id": "", "kind": "boundary", "text": "y"},
            {"id": "a1", "kind": "bogus", "text": "y"},
            {"id": "a2", "kind": "boundary", "text": {"x": 1}},
            {"id": "a3", "kind": "boundary", "text": "ok",
             "extra": {"nested": [1]}},
            {"id": "a3", "kind": "boundary", "text": "dup"}])
    rows = dt.list_entries(kernel=k)
    assert rows == [{"id": "a3", "kind": "boundary", "text": "ok"}]
    rows[0]["text"] = "mutated"
    assert k.rows[4]["text"] == "ok"


def test_delete_garbage_id_and_row_cap(monkeypatch):
    _ok_judge(monkeypatch)
    k = _K([{"id": "", "kind": "boundary", "text": "y"}])
    assert dt.delete_entry("", kernel=k) is False
    assert dt.delete_entry(["a"], kernel=k) is False
    assert k.rows is not None
    full = _K([{"id": str(i), "kind": "boundary", "text": "x"}
               for i in range(1000)])
    with pytest.raises(dt.DecisionTwinError):
        dt.add_entry("boundary", "x", consent=True, kernel=full)
    assert len(full.rows) == 1000


def test_verdict_shape_fail_closed(monkeypatch):
    for verdict in ({"ok": "false"}, {"ok": 1}, None, "ok"):
        monkeypatch.setattr(dt, "_judge",
                            lambda m, sp, p, v=verdict: v)
        k = _K()
        with pytest.raises(dt.DecisionTwinError):
            dt.add_entry("boundary", "x", consent=True, kernel=k)
        assert k.rows is None
    _ok_judge(monkeypatch, {"deleted": "false"})
    k = _K([{"id": "a", "kind": "boundary", "text": "x"}])
    with pytest.raises(dt.DecisionTwinError):
        dt.delete_entry("a", kernel=k)
    assert k.rows == [{"id": "a", "kind": "boundary", "text": "x"}]
    assert k.rows is not None
    _ok_judge(monkeypatch, {"total": "x", "counts": [],
                            "consent_required": "false"})
    with pytest.raises(dt.DecisionTwinError):
        dt.summary(kernel=k)
    _ok_judge(monkeypatch, {"count": "x", "clear_key": "false"})
    with pytest.raises(dt.DecisionTwinError):
        dt.clear_entries(kernel=k)


def test_gateway_option_shapes():
    for kw in ({"name": "A", "unit_cost": True},
               {"name": "A", "unit_cost": "nan"},
               {"name": "A", "unit_cost": float("inf")},
               {"name": "   ", "unit_cost": 1},
               {"name": "A", "unit_cost": 1, "evil": 1},
               {"name": "A\nB", "unit_cost": 1}):
        with pytest.raises(ValidationError):
            OptionBody(**kw)
    assert OptionBody(name=" A ", unit_cost=1).name == "A"


def test_gateway_simulate_bounds():
    opt = [{"name": "A", "unit_cost": 1}]
    for kw in ({"trials": True}, {"trials": 0}, {"trials": 200001},
               {"seed": -1}, {"seed": 2 ** 63},
               {"deadline_days": float("inf")},
               {"deadline_days": -1}):
        with pytest.raises(ValidationError):
            SimulateBody(options=opt, **kw)


def test_gateway_twin_shapes():
    for kw in ({"kind": "boundary", "text": "x" * 501, "consent": True},
               {"kind": "k" * 65, "text": "x", "consent": True},
               {"kind": "boundary", "text": "x", "consent": 1},
               {"kind": "boundary", "text": "x", "consent": True,
                "space_id": "s\n1"},
               {"kind": "boundary", "text": "x", "consent": True,
                "evil": 1}):
        with pytest.raises(ValidationError):
            TwinEntryBody(**kw)
