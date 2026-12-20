"""Dual-engine knowledge abstention core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.knowledge_abstention import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def test_resolve_and_assess_via_ts_core(monkeypatch):
    from src.knowledge.abstention import (
        AbstentionConfig,
        assess_confidence,
        embedder_identity,
        resolve_abstention_config,
        status_for,
    )

    client = _oneshot()
    for name in (
        "JARVIS_KB_ABSTAIN_CALIBRATED_FOR",
        "JARVIS_KB_ABSTAIN_MIN_SIMILARITY",
        "JARVIS_KB_ABSTAIN_MIN_GAP",
        "JARVIS_KB_ABSTAIN_STRONG_MATCH",
    ):
        monkeypatch.delenv(name, raising=False)
    gate, meta = resolve_abstention_config(
        "ollama", "nomic-embed-text", client=client)
    assert gate == AbstentionConfig(0.65, 0.05, 0.85)
    assert meta["calibrated"] is True
    gate, meta = resolve_abstention_config(
        "openai", "text-embedding-3-large", client=client)
    assert gate == AbstentionConfig(-1.0, 0.0, 0.85)
    assert meta["thresholds_from"] == "uncalibrated"
    assert embedder_identity(" Ollama ", "Nomic-Embed-Text",
                             client=client) == "ollama:nomic-embed-text"
    verdict = assess_confidence(
        {"a#0": 0.7, "a#1": 0.69, "b#0": 0.1}, 0,
        config=AbstentionConfig(0.5, 0.25, 0.85), client=client)
    assert verdict["confident"] is True
    assert verdict["status"] == "ok"
    assert status_for(verdict, client=client) == "ok"
    empty = assess_confidence({}, 0, empty_corpus=True, client=client)
    assert empty["reason"] == "empty_corpus"


def test_core_unavailable_fails_closed():
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.knowledge_abstention import (
        KnowledgeAbstentionClient,
    )
    from src.knowledge.abstention import assess_confidence

    def dead(_request):
        raise RuntimeError("sidecar down")

    client = KnowledgeAbstentionClient(dead)
    with pytest.raises(SidecarUnavailableError):
        assess_confidence({"a#0": 0.9}, 0, client=client)


def test_space_claim_mismatch_refused():
    from src.dual_engine.knowledge_abstention import (
        KnowledgeAbstentionRefusalError,
    )
    from src.knowledge.abstention import assess_confidence

    client = _oneshot()
    # Adapter sends the envelope Space; a payload claim is only
    # possible through the raw client, which the core must refuse.
    with pytest.raises(KnowledgeAbstentionRefusalError):
        client.call(
            "assess", "space-a",
            {"similarities": [], "knowledge_space_id": "space-b"})
    verdict = assess_confidence(
        {"a#0": 0.9}, 0, client=client, space_id="space-a")
    assert verdict["candidate_count"] == 1
