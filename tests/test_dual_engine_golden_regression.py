"""Dual-engine golden regression core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.golden_regression import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.golden_regression as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _outputs(value="ok"):
    from src.evaluation.golden_regression import GOLDEN_CASES

    return {c.id: value for c in GOLDEN_CASES}


def test_run_status_baseline_through_ts_core(ts_core, tmp_path):
    from src.evaluation.golden_regression import GoldenRegression

    reg = GoldenRegression(
        store_path=str(tmp_path / "g.json"),
        scorer=lambda metric, output, reference=None, regex=None:
            {"value": 1.0})
    result = reg.run(_outputs())
    assert result["score"] == 1.0
    assert result["blocked"] is True
    assert result["reasons"] == ["no_baseline"]
    assert result["eligible_for_baseline"] is True
    status = reg.set_baseline()
    assert status["baseline_score"] == 1.0
    assert status["blocked"] is False
    assert reg.run(_outputs())["blocked"] is False


def test_core_unavailable_fails_closed_no_score_no_baseline(
        monkeypatch, tmp_path):
    import src.dual_engine.golden_regression as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.evaluation.golden_regression import GoldenRegression

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(SidecarUnavailableError):
        GoldenRegression(store_path=str(tmp_path / "g.json"))
    assert not (tmp_path / "g.json").exists()
