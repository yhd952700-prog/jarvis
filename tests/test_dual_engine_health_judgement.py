"""Dual-engine health judgement core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.health_judgement import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.health_judgement as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_health_judgement_through_ts_core(ts_core):
    from src.cli.health_commands import HealthChecker, CliHealthStatus

    checker = HealthChecker()
    status = checker.get_status()
    assert status["overall_status"] == "unknown"
    assert status["unknown_count"] == 5
    assert status["component_count"] == 7
    assert checker.check_liveness()["alive"] is True
    readiness = checker.check_readiness()
    assert readiness["ready"] is False
    assert "database" in readiness["unready_components"]
    checker.set_component_status("database", "unhealthy")
    assert checker.get_status()["overall_status"] == "unhealthy"
    for name in list(checker._components):
        checker.set_component_status(name, "healthy")
    assert checker.get_status()["overall_status"] == "healthy"
    assert checker.check_readiness()["ready"] is True
    checker._components["process"].status = CliHealthStatus.UNHEALTHY
    liveness = checker.check_liveness()
    assert liveness["status"] == "dead"
    assert liveness["alive"] is False
    checker.run_check()
    history = checker.get_history(limit=5)
    assert history["total"] >= 1


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.health_judgement import HealthJudgementRefusalError

    with pytest.raises(HealthJudgementRefusalError):
        ts_core.call("judge", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.health_judgement as contract
    from src.cli.health_commands import HealthChecker

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        HealthChecker()
