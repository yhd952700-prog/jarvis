"""Dual-engine local model core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.local_model import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.local_model as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_local_model_through_ts_core(ts_core):
    from src.ai.local_model import LocalModelError, LocalModelHarness

    harness = LocalModelHarness(model_path="/nonexistent/model.gguf")
    backends = harness.available_backends()
    assert [b["backend"] for b in backends] == ["stub", "llama_cpp", "ollama"]
    assert backends[0]["available"] is True
    status = harness.status()
    assert status["has_real_backend"] is status["offline_ready"]
    assert status["tier"] in (
        "available", "installed_no_model", "engine_missing")
    out = harness.generate("hello", backend="stub")
    assert out["stub"] is True
    with pytest.raises(LocalModelError) as excinfo:
        harness.generate("hello", backend="bogus")
    assert excinfo.value.code == "unknown_backend"
    with pytest.raises(LocalModelError) as excinfo:
        harness.generate("  ", backend="stub")
    assert excinfo.value.code == "empty_prompt"


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.local_model import LocalModelRefusalError

    with pytest.raises(LocalModelRefusalError):
        ts_core.call("assess", "global_legacy",
                     {"space_id": "other-space",
                      "llama_spec_present": False,
                      "llama_model_file_present": False,
                      "ollama_probe_ok": False,
                      "ollama_state": None,
                      "ollama_has_models": False})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.local_model as contract
    from src.ai.local_model import LocalModelHarness

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    harness = LocalModelHarness()
    with pytest.raises(RuntimeError):
        harness.available_backends()
    with pytest.raises(RuntimeError):
        harness.generate("hello", backend="stub")
