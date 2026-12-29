"""Dual-engine verification verdict core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.verification_verdict import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.verification_verdict as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_verdict_through_ts_core(ts_core):
    from src.ai.verification import Verdict, VerificationEngine

    engine = VerificationEngine()
    out = engine.verify({"success": True})
    assert out["verdict"] == Verdict.VERIFIED
    assert out["score"] == 1.0
    assert out["reasons"] == [
        "no criteria: result marked successful -> VERIFIED"]

    out = engine.verify({"failed": True})
    assert out["verdict"] == Verdict.FAILED
    assert out["reasons"] == ["no criteria: result marked failed -> FAILED"]

    out = engine.verify({"output": {"note": "done"}})
    assert out["verdict"] == Verdict.UNKNOWN

    criteria = {f"k{i}": i for i in range(10)}
    output = {f"k{i}": i for i in range(8)}
    out = engine.verify({"success": True, "output": output},
                        criteria=criteria)
    assert out["verdict"] == Verdict.PARTIAL
    assert out["score"] == 0.8
    assert "criteria matched 8/10 (score=0.80) -> partial" in out["reasons"]

    # Explicit failure with criteria never reaches the kernel match.
    out = engine.verify({"success": False}, criteria={"a": 1})
    assert out["verdict"] == Verdict.FAILED
    assert out["reasons"] == [
        "criteria provided but result marked failed -> FAILED"]


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.verification_verdict import (
        VerificationVerdictContractError,
    )

    # verdict-check-d: disagreeing params Space refuses in
    # build_request before any IPC (zero sidecar touch), so
    # the contract error replaces the TS refusal; still
    # fail-closed, never a fabricated verdict.
    with pytest.raises(VerificationVerdictContractError):
        ts_core.call("precheck", "global_legacy",
                     {"space_id": "other-space", "is_dict": True,
                      "has_success": True, "success_truthy": True,
                      "has_failed": False, "failed_truthy": False,
                      "has_criteria": False})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.verification_verdict as contract
    from src.ai.verification import VerificationEngine

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        VerificationEngine().verify({"success": True})
