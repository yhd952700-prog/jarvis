"""Dual-engine agreement metrics core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.agreement_metrics import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route agreement adapter calls to the one-shot TS core."""
    import src.dual_engine.agreement_metrics as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_agreement_judgement(ts_core):
    from src.evaluation.human_eval import (
        cohens_kappa,
        fleiss_kappa,
        krippendorffs_alpha,
        majority_vote,
    )

    assert cohens_kappa([1, 0, 1, 1], [1, 0, 1, 1]) == pytest.approx(1.0)
    assert cohens_kappa([1, 1, 1, 1], [0, 0, 0, 0]) == pytest.approx(0.0)
    assert cohens_kappa([1], [1, 0]) == 0.0
    assert cohens_kappa([], []) == 0.0
    assert fleiss_kappa([[1, 1, 1], [0, 0, 0]]) == pytest.approx(1.0)
    assert fleiss_kappa([]) == 0.0
    assert krippendorffs_alpha(
        [[5.0, 5.0], [3.0, 3.0], [1.0, 1.0]]) == pytest.approx(1.0)
    assert krippendorffs_alpha([[5.0, None], [3.0, 3.0]]) == 0.0
    value, confidence = majority_vote(["a", "a", "b", "a", "b"])
    assert value == "a"
    assert confidence == pytest.approx(3 / 5)
    assert majority_vote([]) == (None, 0.0)
    # Tie goes to the earliest-appearing label, as before.
    assert majority_vote(["b", "a", "b", "a"]) == ("b", 0.5)


def test_label_content_never_crosses_ipc(ts_core):
    from src.evaluation.human_eval import cohens_kappa, majority_vote

    # String labels are identity-encoded in Python; the
    # judgement still sees only codes.
    assert cohens_kappa(["secret-a", "secret-b"],
                        ["secret-a", "secret-c"]) == pytest.approx(1 / 3)
    assert majority_vote(["secret-a", "secret-a", "secret-b"]) == (
        "secret-a", pytest.approx(2 / 3))


def test_unhashable_label_semantics_kept(ts_core):
    from src.evaluation.human_eval import cohens_kappa, majority_vote

    with pytest.raises(TypeError, match="unhashable type: 'list'"):
        majority_vote([[1], [2]])
    with pytest.raises(TypeError, match="unhashable type: 'list'"):
        cohens_kappa([[1]], [[1]])


def test_invalid_facts_fail_closed(ts_core):
    from src.evaluation.human_eval import krippendorffs_alpha

    with pytest.raises(TypeError):
        krippendorffs_alpha([["x", 1.0], [2.0, 2.0]])
    with pytest.raises(ValueError, match="finite"):
        krippendorffs_alpha([[float("nan"), 1.0], [2.0, 2.0]])


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.agreement_metrics as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.evaluation.human_eval import cohens_kappa, majority_vote

    class _Down:
        def call(self, *args, **kwargs):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        cohens_kappa([1], [1])
    with pytest.raises(RuntimeError):
        majority_vote(["a"])


def test_python_judgement_deleted():
    text = (ROOT / "src/evaluation/human_eval.py").read_text(encoding="utf-8")
    for marker in ("pe += pa * pb", "p_i = (sum_sq - total)",
                   "alpha = 1 - D_o / D_e", "counter.most_common"):
        assert marker not in text
    ts = (ROOT / "sidecar/src/agreement-metrics.ts").read_text(
        encoding="utf-8")
    assert "cohensKappa" in ts
    assert "krippendorffsAlpha" in ts
