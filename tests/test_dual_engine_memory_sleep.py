"""Dual-engine 112A: memory sleep cluster TS sole authority."""
from __future__ import annotations

import pytest


def test_duplicate_clusters_basic():
    from src.kernels.memory.sleep import duplicate_clusters

    assert duplicate_clusters(
        ["alpha beta gamma", "alpha beta gamma", "delta epsilon"],
    ) == [[0, 1]]
    assert duplicate_clusters(["", "  ", "alpha"]) == []
    assert duplicate_clusters([]) == []


def test_threshold_fail_closed_messages():
    from src.kernels.memory.sleep import (
        SleepJudgementError,
        duplicate_clusters,
    )

    with pytest.raises(SleepJudgementError, match="必须是数值"):
        duplicate_clusters(["a b", "a b"], threshold=True)
    with pytest.raises(SleepJudgementError, match=r"须在 \(0,1\]"):
        duplicate_clusters(["a b", "a b"], threshold=0)
    with pytest.raises(SleepJudgementError, match=r"须在 \(0,1\]"):
        duplicate_clusters(["a b", "a b"], threshold=float("nan"))


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.memory_sleep as contract
    from src.kernels.memory.sleep import duplicate_clusters

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        duplicate_clusters(["alpha beta", "alpha beta"])
