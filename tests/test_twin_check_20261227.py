"""twin-check 20261227: residual twin shapes fail-closed."""
import pytest
from fastapi import HTTPException

from src.ai import decision_twin as dt
from src.common.scenario_value import (
    kept_indices_or_none, space_id_or_none, twin_id_or_none,
    twin_row_or_none, twin_rows_or_empty, twin_text_or_none,
)
from src.gateway import simulation_api

K = dt.KINDS
SECRET = "SECRET-twin"


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError(SECRET)


class EvilDict(dict):
    def get(self, *a):
        raise RuntimeError(SECRET)


class EvilList(list):
    def __iter__(self):
        raise RuntimeError(SECRET)


class EvilKind:
    def __eq__(self, other):
        raise RuntimeError(SECRET)


def test_evil_subclasses_never_run_hooks():
    assert twin_id_or_none(EvilStr("a1")) is None
    assert space_id_or_none(EvilStr("s1")) == (False, None)
    assert twin_text_or_none(EvilStr("x")) is None
    assert twin_row_or_none(
        EvilDict(id="a", kind="boundary", text="x"), K) is None
    assert twin_row_or_none(
        {"id": "a", "kind": EvilKind(), "text": "x"}, K) is None
    assert twin_rows_or_empty(EvilList(
        [{"id": "a", "kind": "boundary", "text": "x"}]), K) == []
    assert kept_indices_or_none(EvilList([0]), 2) is None
    row = twin_row_or_none(
        {"id": "a", "kind": EvilStr("boundary"), "text": "x"}, K)
    assert row is None


def test_text_bidi_surrogate_and_bounds():
    clean = twin_text_or_none("abc\u202eevil\u2066x\u200b")
    assert clean == "abcevilx"
    assert twin_text_or_none("a\ud800b") is None
    assert twin_text_or_none("x" * 100000) is None
    assert twin_id_or_none(" " * 100000 + "a") is None
    rows = twin_rows_or_empty(
        [{"bad": 1}] * 200000
        + [{"id": "a", "kind": "boundary", "text": "x"}], K)
    assert rows == []  # bounded scan, garbage flood cannot ride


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


def test_kernel_garbage_is_neutral_error():
    class BadRecall:
        def recall(self, *a, **kw):
            raise RuntimeError(SECRET)

    class EvilEntry:
        @property
        def value(self):
            raise RuntimeError(SECRET)

    class K2:
        def recall(self, *a, **kw):
            return EvilEntry()

    for kernel in (BadRecall(), K2()):
        with pytest.raises(dt.DecisionTwinError) as exc:
            dt.list_entries(kernel=kernel)
        assert SECRET not in str(exc.value)
    for val in (object(), {"value": []}, "rows", 123):
        class K3:
            def recall(self, *a, **kw):
                return val
        with pytest.raises(dt.DecisionTwinError):
            dt.list_entries(kernel=K3())


def test_add_id_collision_regenerates(monkeypatch):
    monkeypatch.setattr(dt, "_judge",
                        lambda m, sp, p: {"ok": True, "reason": None})
    ids = iter(["aaaaaaaaaaaa" + "0" * 20,
                "bbbbbbbbbbbb" + "0" * 20])

    class U:
        @property
        def hex(self):
            return next(ids)

    monkeypatch.setattr(dt.uuid, "uuid4", lambda: U())
    k = _K([{"id": "aaaaaaaaaaaa", "kind": "boundary",
             "text": "old"}])
    row = dt.add_entry("boundary", "new", consent=True, kernel=k)
    assert row["id"] == "bbbbbbbbbbbb"
    assert [r["text"] for r in dt.list_entries(kernel=k)] == [
        "old", "new"]


def test_gateway_delete_echoes_clean_id(monkeypatch):
    monkeypatch.setattr(
        simulation_api.decision_twin, "delete_entry",
        lambda entry_id, space_id=None: True)
    monkeypatch.setattr(
        simulation_api.decision_twin, "summary",
        lambda space_id=None: {"total": 0})
    out = simulation_api.twin_delete("  a1  ")
    assert out["deleted"] == "a1"
    with pytest.raises(HTTPException):
        simulation_api.twin_delete("bad id\u202e")
