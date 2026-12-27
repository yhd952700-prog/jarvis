"""eval-check guards: evaluation residual shapes fail closed.

Probe-proven defects: bare-string visible_space_ids widened the
llm-eval summary to single-character spaces, container space/dataset
reprs became ledger identity/fields, MetricAggregator accepted
NaN/string/bool values and container metadata, sizing counts
accepted bool and crashed on string/float, MlopsEvaluator echoed a
container experiment_id.
"""
import sqlite3

import pytest


def _summary_conn(monkeypatch):
    import src.evaluation.llm_eval as le

    def connect():
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute(
            "CREATE TABLE llm_eval_scores(created_at TEXT,space_id TEXT,"
            "metric TEXT,value REAL,dataset TEXT,model TEXT,actor TEXT)")
        conn.executemany(
            "INSERT INTO llm_eval_scores VALUES('t',?,?,?,'','','')",
            [("a", "m", 1.0), ("alice", "m", 0.0), ("l", "m", 1.0),
             ("s1", None, None), ("s1", "bad", "nan")])
        conn.commit()
        return conn

    monkeypatch.setattr(le, "_connect", connect)
    return le


def test_summary_bare_string_visible_is_one_space(monkeypatch):
    le = _summary_conn(monkeypatch)
    out = le.eval_summary(visible_space_ids="alice")
    assert out["total"] == 1
    assert out["by_metric"][0]["avg"] == 0.0


def test_summary_garbage_scope_fails_closed(monkeypatch):
    le = _summary_conn(monkeypatch)
    assert le.eval_summary(space_id=["x"])["total"] == 0
    assert le.eval_summary(space_id=["x"])["space_id"] is None
    assert le.eval_summary(visible_space_ids=[["a"], 123, None])["total"] == 0
    # Stored bad rows never crash or ride into the summary.
    out = le.eval_summary(space_id="s1")
    assert out["total"] == 0 and out["by_metric"] == []


def test_aggregator_rejects_garbage():
    from src.evaluation.metrics import MetricAggregator

    agg = MetricAggregator()
    agg.add_result("bleu", 0.5, {"k": 1})
    for name, value, meta in [
            (["x"], 1.0, None), ("", 1.0, None), (123, 1.0, None),
            ("m", float("nan"), None), ("m", float("inf"), None),
            ("m", "bad", None), ("m", True, None),
            ("m", 1.0, ["notdict"])]:
        with pytest.raises((TypeError, ValueError)):
            agg.add_result(name, value, meta)
    assert list(agg._results) == ["bleu"]


def test_sizing_counts_judged():
    from src.benchmarks.sizing import (
        benchmark_audit_append, benchmark_verify_cost)

    for bad in ["5", 5.5, True, float("nan"), 0, -1, 10 ** 12]:
        with pytest.raises((TypeError, ValueError)):
            benchmark_audit_append(sqlite3.connect(":memory:"), bad)
        with pytest.raises((TypeError, ValueError)):
            benchmark_verify_cost(sqlite3.connect(":memory:"), bad)
    conn = sqlite3.connect(":memory:")
    assert benchmark_audit_append(conn, 3)["events_written"] == 3.0
    assert benchmark_verify_cost(conn, 3)["broken_links"] == 0.0


def test_mlops_experiment_id_judged():
    from src.mlops.evaluator import MlopsEvaluator

    class Exp:
        experiment_id = ["secret-token"]

    with pytest.raises((TypeError, ValueError)):
        MlopsEvaluator().evaluate(Exp())
    with pytest.raises((TypeError, ValueError)):
        MlopsEvaluator().evaluate(None)

    class Good:
        experiment_id = "exp-1"

    assert MlopsEvaluator().evaluate(Good())["experiment_id"] == "exp-1"


def test_record_fields_never_repr(monkeypatch):
    """Container dataset/model/actor read empty, never stored repr."""
    from src.common.eval_value import field_text, scope_ids

    assert field_text(["secret"]) == ""
    assert field_text(123) == ""
    assert field_text("ok") == "ok"
    assert scope_ids("alice") == ["alice"]
    assert scope_ids([["a"], "b", "b", 123, ""]) == ["b"]
    assert scope_ids(None) is None
