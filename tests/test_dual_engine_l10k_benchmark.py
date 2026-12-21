"""Dual-engine l10k benchmark core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.l10k_benchmark import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.l10k_benchmark as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_l10k_judgement_via_ts_core(ts_core):
    from src.ai.l10k import L10KRegistry

    r = L10KRegistry()
    tid = r.register_task("build", "hard", weight=2.0)
    held = r.register_task("held", "hard", weight=2.0, held_out=True)
    trivial = r.register_task("tiny", "trivial")
    assert r.record_verified_output(tid, 3.0) is True
    assert r.record_verified_output(tid, 3.0) is False
    assert r.record_verified_output(trivial, 3.0) is False
    assert r.record_verified_output(held, 1.0) is True
    report = r.baseline_report()
    assert report["main"]["weighted_units"] == 6.0
    assert report["held_out"]["verified_units"] == 1.0
    assert L10KRegistry.compute_vhl(10.0, 0.0) == 0.0
    assert L10KRegistry.compute_vhl(10.0, 4.0) == 2.5


def test_refusal_keeps_value_error_contract(ts_core):
    from src.ai.l10k import L10KRegistry

    with pytest.raises(ValueError, match="unknown level"):
        L10KRegistry().register_task("x", "bogus")
    with pytest.raises(ValueError, match="weight must be > 0"):
        L10KRegistry().register_task("x", "easy", weight=0)
    with pytest.raises(ValueError, match="verified_units must be >= 0"):
        L10KRegistry.compute_vhl(-1.0, 1.0)


def test_no_name_or_id_crosses_ipc(monkeypatch):
    import src.dual_engine.l10k_benchmark as contract
    from src.ai.l10k import L10KRegistry

    seen = []

    def transport(request):
        seen.append(request)
        return {"ok": True, "result": {"valid": True, "code": None}}

    client = contract.L10kBenchmarkClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    L10KRegistry().register_task("secret-task-name", "easy")
    assert seen[0]["space_id"] == "global_legacy"
    assert set(seen[0]["params"]) == {"level_code", "weight", "name_present"}


def test_space_mismatch_refused(ts_core):
    from src.dual_engine.l10k_benchmark import (
        GLOBAL_SPACE,
        L10kBenchmarkRefusalError,
    )

    with pytest.raises(L10kBenchmarkRefusalError):
        ts_core.call("vhl", GLOBAL_SPACE, {
            "l10k_benchmark_space_id": "space-other",
            "verified_units": 1, "human_minutes": 1,
        })


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.l10k_benchmark as contract
    from src.ai.l10k import L10KRegistry

    def transport(request):
        raise RuntimeError("sidecar down")

    client = contract.L10kBenchmarkClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    with pytest.raises(contract.SidecarUnavailableError):
        L10KRegistry().register_task("x", "easy")
