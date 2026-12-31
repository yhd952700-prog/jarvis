"""Dual-engine backend-D status core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.backend_d_status import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.backend_d_status as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_status_judges_through_ts_core(ts_core, tmp_path):
    from src.ai import ops_console as ops
    from src.ai.ops_console import OpsStateStore

    def boom():
        raise RuntimeError("probe down")

    status = ops.backend_d_status(
        store=OpsStateStore(tmp_path / "ops.json"), probes={"voice": boom})
    assert [i["id"] for i in status["items"]] == [
        "document_generation", "voice", "retention_deletion",
        "cost_anomaly", "chaos_drill"]
    by_id = {i["id"]: i for i in status["items"]}
    assert by_id["voice"]["tier"] == "error"
    assert by_id["voice"]["count"] is None
    assert by_id["voice"]["detail"] == "状态读取失败：RuntimeError"
    assert by_id["chaos_drill"]["tier"] == "not_run"
    assert status["counts"]["total"] == 5
    assert sum(status["counts"][t] for t in ops.BACKEND_D_TIERS) == 5


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.backend_d_status import BackendDStatusRefusalError

    with pytest.raises(BackendDStatusRefusalError):
        ts_core.call("status", "global_legacy",
                     {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.backend_d_status as contract
    from src.ai import ops_console as ops
    from src.ai.ops_console import OpsStateStore

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        ops.backend_d_status(store=OpsStateStore(tmp_path / "ops.json"))
