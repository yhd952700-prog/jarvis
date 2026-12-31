"""Dual-engine evaluation metrics core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.evaluation_metrics import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route evaluation-metrics adapter calls to the one-shot TS core."""
    import src.dual_engine.evaluation_metrics as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_numeric_metrics_judgement(ts_core):
    from src.evaluation.metrics import (
        accuracy,
        auc_roc,
        mrr,
        ndcg_at_k,
        pass_at_k,
        precision_at_k,
        precision_recall_f1,
        recall_at_k,
    )

    assert pass_at_k(10, 0, k=1) == 0.0
    assert pass_at_k(10, 10, k=1) == 1.0
    assert pass_at_k(10, 3, k=5) == pytest.approx(
        1 - (7 * 6 * 5 * 4 * 3) / (10 * 9 * 8 * 7 * 6))
    assert accuracy([1, 0, 1], [1, 1, 1]) == pytest.approx(2 / 3)
    assert accuracy([], []) == 0.0
    assert precision_recall_f1([1, 1, 0, 0], [1, 0, 1, 0]) == {
        "precision": 0.5, "recall": 0.5, "f1": 0.5}
    macro = precision_recall_f1([0, 1, 2, 2], [0, 1, 2, 1],
                                average="macro")
    assert macro["f1"] == pytest.approx((1 + 2 / 3 + 2 / 3) / 3)
    assert auc_roc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == 1.0
    assert auc_roc([1, 1], [0.1, 0.2]) == 0.5
    assert recall_at_k({1, 2, 3}, [3, 9, 2], k=2) == pytest.approx(1 / 3)
    assert precision_at_k({1, 2}, [1, 9, 2], k=3) == pytest.approx(2 / 3)
    assert mrr({2}, [9, 8, 2]) == pytest.approx(1 / 3)
    ndcg = ndcg_at_k({1: 3.0, 2: 2.0, 3: 1.0}, [2, 1, 3], k=3)
    assert 0.0 < ndcg < 1.0


def test_label_content_never_crosses_ipc(ts_core):
    from src.evaluation.metrics import accuracy, recall_at_k

    # String labels/items are identity-encoded in Python; the
    # judgement still sees only codes.
    assert accuracy(["secret-a", "secret-b"],
                    ["secret-a", "secret-c"]) == 0.5
    assert recall_at_k({"doc-secret"}, ["doc-secret"], k=1) == 1.0


def test_unhashable_container_semantics_kept(ts_core):
    from src.evaluation.metrics import mrr, precision_recall_f1

    with pytest.raises(TypeError, match="unhashable type: 'list'"):
        precision_recall_f1([[1], [2]], [[1], [2]], average="macro")
    with pytest.raises(TypeError, match="unhashable type: 'list'"):
        mrr({1}, [[9], 1])
    # Binary comparison never hashed labels, and still does not.
    result = precision_recall_f1([[1], [2]], [[1], [1]],
                                 positive_label=[1])
    assert result["precision"] == 0.5


def test_invalid_facts_fail_closed(ts_core):
    from src.evaluation.metrics import auc_roc, pass_at_k

    with pytest.raises((TypeError, ValueError)):
        pass_at_k("10", 1, k=1)
    with pytest.raises(ValueError, match="y_scores"):
        auc_roc([0, 1], [0.1, float("nan")])


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.evaluation_metrics as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.evaluation.metrics import accuracy

    class _Down:
        def call(self, *args, **kwargs):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        accuracy([1], [1])


def test_python_judgement_deleted():
    text = (ROOT / "src/evaluation/metrics.py").read_text(encoding="utf-8")
    for marker in ("product *= (n - c - i)", "tp / (tp + fp)",
                   "prev_tpr", "math.log2(i + 2)"):
        assert marker not in text
    ts = (ROOT / "sidecar/src/evaluation-metrics.ts").read_text(encoding="utf-8")
    assert "ndcg" in ts.lower()
    assert "precision_recall_f1" in ts
