"""Dual-engine knowledge gate core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.knowledge_gate import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.knowledge_gate as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _service(monkeypatch, result):
    from src.gateway import knowledge_context as kc
    from src.knowledge import documents

    class _Svc:
        def status(self):
            return {"enabled": True}

        def search(self, query, *, top_k, threshold, scope):
            return result

    monkeypatch.setattr(documents, "get_knowledge_service", lambda: _Svc())
    return kc


def test_gate_through_ts_core(ts_core, monkeypatch):
    hit = {"doc_id": "d1#0", "score": 0.9, "text": "alpha beta",
           "metadata": {"document_id": "d1", "chunk_index": 0}}
    kc = _service(monkeypatch, {"hits": [hit]})
    out = kc.build_knowledge_context("q")
    assert out["used"] is True
    assert out["diagnostics"]["gate"] == "gateway"
    assert out["diagnostics"]["top_score"] == 0.9

    kc = _service(monkeypatch, {
        "hits": [],
        "retrieval": {"status": "no_relevant", "reason": "empty_corpus",
                      "top_score": None, "runner_up_score": None,
                      "thresholds": {}},
    })
    out = kc.build_knowledge_context("q")
    assert out["used"] is False
    assert out["reason"] == "empty_corpus"
    assert out["diagnostics"]["gate"] == "knowledge"


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.knowledge_gate import KnowledgeGateRefusalError

    with pytest.raises(KnowledgeGateRefusalError):
        ts_core.call("config", "global_legacy", {"space_id": "other-space"})
