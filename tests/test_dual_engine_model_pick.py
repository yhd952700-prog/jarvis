"""Dual-engine model pick core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest

CHEAP = {"model_id": "cheap-1", "model_name": "cheap-model",
         "price_per_1k_tokens": 0.0004}
STRONG = {"model_id": "strong-1", "model_name": "strong-model",
          "price_per_1k_tokens": 0.005}
UNPRICED = {"model_id": "x-1", "model_name": "x-model",
            "price_per_1k_tokens": None}


def _oneshot():
    from src.dual_engine.model_pick import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.model_pick as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_pick_through_ts_core(ts_core):
    from src.ai.auto_pick import pick_model

    light = pick_model("帮我把这句话翻译成英文",
                       candidates=[CHEAP, STRONG], default_model=STRONG)
    assert light["difficulty"] == "light"
    assert light["model_id"] == "cheap-1"
    assert light["estimated_savings_usd"] > 0
    assert light["price_known"] is True
    assert "cheap-model" in light["reason"]

    hard = pick_model(
        "请写一份详细的市场分析报告，包含竞争格局、定价策略与三年规划",
        candidates=[CHEAP, STRONG], default_model=STRONG)
    assert hard["difficulty"] == "hard"
    assert hard["model_id"] == "strong-1"
    assert hard["estimated_savings_usd"] == 0.0

    unknown = pick_model("翻译一下", candidates=[UNPRICED],
                         default_model=UNPRICED)
    assert unknown["estimated_savings_usd"] is None
    assert unknown["price_known"] is False
    assert "未知价" in unknown["note"]

    empty = pick_model("你好", candidates=[], default_model=None)
    assert empty["model_id"] is None
    assert empty["estimated_savings_usd"] is None
    assert "reference_model_name" not in empty


def test_reference_fallback_through_ts_core(ts_core, monkeypatch):
    from src.ai import auto_pick

    monkeypatch.setattr(
        "src.ai.model_config.get_model_config_store",
        lambda: type("S", (), {"list_models": lambda self: []})(),
    )
    assert auto_pick._discover_default([dict(CHEAP), dict(STRONG)]) == STRONG
    assert auto_pick._discover_default([dict(UNPRICED)]) == UNPRICED
    assert auto_pick._discover_default([]) is None


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.model_pick import ModelPickRefusalError

    with pytest.raises(ModelPickRefusalError):
        ts_core.call("pick", "global_legacy",
                     {"space_id": "other-space", "difficulty": "light",
                      "estimated_tokens": 1, "candidates": [],
                      "reference": None})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.model_pick as contract
    from src.ai.auto_pick import pick_model

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        pick_model("翻译一下", candidates=[CHEAP], default_model=STRONG)
