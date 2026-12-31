"""Dual-engine reasoning params core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.reasoning_params import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.reasoning_params as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_params_through_ts_core(ts_core):
    from src.ai.reasoning_params import reasoning_label, reasoning_params

    assert reasoning_params("openai", "gpt-5", "hard") == {
        "reasoning_effort": "high"}
    assert reasoning_params("anthropic", "claude-opus-4-6", "hard") == {}
    assert reasoning_params("openai", "gpt-5", "light") == {}
    assert reasoning_params("ollama", "qwen3:32b", "hard") == {"think": True}
    assert reasoning_label("deepseek", "deepseek-chat", "hard") == (
        "deepseek:thinking={type=enabled};reasoning_effort=high")
    assert reasoning_label("openai", "gpt-4", "hard") == ""
    # Weird typed inputs keep the old str(x or "") surface.
    assert reasoning_params(None, None, None) == {}
    assert reasoning_params("openai", 0, "hard") == {}


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.reasoning_params import ReasoningParamsRefusalError

    with pytest.raises(ReasoningParamsRefusalError):
        ts_core.call("params", "global_legacy",
                     {"space_id": "other-space", "provider": "openai",
                      "model": "gpt-5", "grade": "hard"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.reasoning_params as contract
    from src.ai.reasoning_params import reasoning_label, reasoning_params

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        reasoning_params("openai", "gpt-5", "hard")
    with pytest.raises(RuntimeError):
        reasoning_label("openai", "gpt-5", "hard")
