"""Budget check e residual: store file / snapshot / releases.

Probes before the fix: duplicate JSON keys silently let the
second employee policy win, NaN/Infinity loaded and were
written back as invalid JSON, the store read was unbounded
and extra top-level secret keys rode through every write,
snapshot counts accepted "5"/1.9/1e30 (huge buckets crashed
costing with RuntimeError, usage never recorded), evil dict
subclasses crashed costing echoing secret, _price_table
crashed on non-iterables, active releases echoed raw rows
(api_key included) into the budget view, and parameter
errors / stored-policy logs echoed raw values.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest

from src.ai import budget

SECRET = "sk-budget-e-secret"


def _store(tmp_path, content, name="b.json"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return budget._Store(str(path)), path


def test_store_duplicate_keys_and_nonfinite_rejected(tmp_path):
    store, _ = _store(tmp_path, '{"employees":{"a":{"policy":{}},'
                                '"a":{"policy":{"enabled":false}}}}')
    with pytest.raises(budget.BudgetStoreError):
        store._load()
    store, _ = _store(tmp_path, '{"employees":{"a":{"usage":'
                                '{"cost":NaN}}}}', "n.json")
    doc = store._load()
    usage = budget._normalise_usage(
        doc["employees"]["a"]["usage"])
    assert usage["cost"] == budget._POISONED_COST
    store, _ = _store(tmp_path, '{"employees":{},"tasks":"x"}', "t.json")
    with pytest.raises(budget.BudgetStoreError):
        store._load()


def test_store_extra_keys_dropped_and_write_strict_json(tmp_path):
    store, path = _store(
        tmp_path, json.dumps({"employees": {}, "api_key": SECRET}))
    doc = store._load()
    assert SECRET not in json.dumps(doc)
    store._write(doc)
    assert SECRET not in path.read_text(encoding="utf-8")
    with pytest.raises(budget.BudgetStoreError):
        store._write({"employees": {"a": {"cost": float("nan")}}})
    assert "NaN" not in path.read_text(encoding="utf-8")


def test_store_oversized_rejected(tmp_path):
    store, _ = _store(tmp_path, '{"employees":{"a":"' + "x" * (17 * 1024 * 1024) + '"}}')
    with pytest.raises(budget.BudgetStoreError):
        store._load()


def test_snapshot_counts_judged():
    assert budget._snapshot_count(5) == 5
    assert budget._snapshot_count(5.0) == 5
    for bad in ("5", 1.9, True, -1, float("nan"), 10**30, 1e30,
                {"api_key": SECRET}):
        assert budget._snapshot_count(bad) == 0


def test_cost_for_usage_evil_and_huge_never_crash():
    class Evil(dict):
        def get(self, *a, **k):
            raise RuntimeError(SECRET)
    cost, complete, unknown = budget._cost_for_usage(Evil())
    assert (cost, unknown) == (0.0, 0)
    cost, complete, unknown = budget._cost_for_usage({
        "by_label": {"x": {"model": "m", "calls": 10**30,
                           "tokens_in": 10**30}},
        "calls": 1})
    assert cost == 0.0 and complete is False and unknown >= 1
    assert budget._price_table(123) == {}
    assert budget._price_table({"api_key": SECRET}) == {}


def test_active_releases_cleaned():
    exp = (datetime.now() + timedelta(hours=1)).isoformat()
    rows = budget._active_releases([
        {"expires_at": exp, "api_key": SECRET, "extra_cost": 2,
         "extra_calls": 3, "reason": "ok"},
        {"expires_at": {"api_key": SECRET}},
        "junk",
    ])
    assert len(rows) == 1
    assert SECRET not in json.dumps(rows)
    assert rows[0]["extra_cost"] == 2
    assert budget._active_releases("abc") == []


def test_parameter_errors_do_not_echo_secret():
    with pytest.raises(budget.BudgetError) as exc:
        budget._optional_int({"api_key": SECRET}, "x", maximum=10)
    assert SECRET not in str(exc.value)
    with pytest.raises(budget.BudgetError) as exc:
        budget._optional_cost({"api_key": SECRET})
    assert SECRET not in str(exc.value)


def test_stored_count_garbage_poisoned_not_counted():
    assert budget._stored_count(5) == 5
    assert budget._stored_count("5") == budget._POISONED_COUNT
    assert budget._stored_count(10**40) == budget._POISONED_COUNT
    assert budget._stored_count(None) == 0
