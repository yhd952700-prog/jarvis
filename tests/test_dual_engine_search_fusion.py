"""Dual-engine search fusion core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.search_fusion import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.search_fusion as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_weighted_fusion_through_ts_core(ts_core):
    from src.common.backend_suggest_a import weighted_reciprocal_rank_fusion

    strong = weighted_reciprocal_rank_fusion(
        ["a", "b", "c", "d"], [("d", 1.0), ("a", 0.25), ("b", 0.2)])
    assert [doc_id for doc_id, _ in strong][0] == "d"
    fused = dict(weighted_reciprocal_rank_fusion(
        ["a"], [("a", 1.0), ("b", 0.4)]))
    assert fused["a"] == 1 / 61 + 1 / 61
    assert fused["b"] == 0.4 / 62
    with pytest.raises(ValueError, match="lexical weight"):
        weighted_reciprocal_rank_fusion([], [("a", 2.0)])


def test_plain_fusion_through_ts_core(ts_core):
    from src.knowledge.vector_store import reciprocal_rank_fusion

    fused = reciprocal_rank_fusion([["a", "b"], ["b", "c"]])
    assert [doc_id for doc_id, _ in fused][0] == "b"


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.search_fusion import SearchFusionRefusalError

    with pytest.raises(SearchFusionRefusalError):
        ts_core.call("judge", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.search_fusion as contract
    from src.common.backend_suggest_a import weighted_reciprocal_rank_fusion

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        weighted_reciprocal_rank_fusion(["a"], [("a", 1.0)])
