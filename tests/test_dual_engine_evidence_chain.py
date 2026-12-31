"""Dual-engine evidence chain core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.evidence_chain import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.evidence_chain as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_tier_and_guard_through_ts_core(ts_core, tmp_path):
    from src.ai import evidence_chain as ev

    assert ev.classify_tier("https://arxiv.org/abs/1") == "authoritative"
    assert ev.classify_tier("https://www.gov.uk/x") == "secondary"
    assert ev.classify_tier("https://example.gov/x") == "primary"
    assert ev.classify_tier("") == "unknown"
    run = ev.record_run(
        space_id="sp-a", question="moons?",
        claims=[
            {"text": "293", "topic": "moons", "value": "293",
             "sources": [{"url": "https://science.nasa.gov/x",
                          "excerpt": "293 confirmed moons"}]},
            {"text": "274", "topic": "moons", "value": "274",
             "sources": [{"url": "https://www.space.com/x",
                          "excerpt": "274 moons total"}]},
        ],
        path=tmp_path / "ev.json")
    assert run["status"] == "conflict"
    assert [c["status"] for c in run["claims"]] == ["conflict"] * 2
    assert run["claims"][0]["sources"][0]["trust_tier"] == "primary"
    assert run["counts"]["conflict"] == 2


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.evidence_chain import EvidenceChainRefusalError

    with pytest.raises(EvidenceChainRefusalError):
        ts_core.call("judge", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.evidence_chain as contract
    from src.ai import evidence_chain as ev

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        ev.record_run(
            space_id="sp-a", question="q",
            claims=[{"text": "x", "sources": [
                {"url": "https://example.com", "excerpt": "x"}]}],
            path=tmp_path / "ev.json")
    with pytest.raises(RuntimeError):
        ev.classify_tier("https://example.com")
