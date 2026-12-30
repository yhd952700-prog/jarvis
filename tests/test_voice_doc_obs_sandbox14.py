"""LiteLLM status entry guard, Hughes 2026-12-30 batch 14."""
import sys

from src.common.litellm_status import (
    PINNED_VERSION, PRESET_ARGS, litellm_status)


def test_litellm_status_shape_pinned_no_routing():
    out = litellm_status()
    assert out["provider"] == "litellm"
    assert out["pinned_version"] == PINNED_VERSION == "1.116.0"
    assert out["licence"] == "MIT"
    assert f"litellm=={PINNED_VERSION}" in PRESET_ARGS
    assert out["routes_models"] is False
    assert out["bundled"] is False
    assert isinstance(out["installed"], bool)
    assert "litellm" not in sys.modules


def test_litellm_status_note_honest_dev_only():
    out = litellm_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
    assert "enterprise" in out["note"]
    assert "model_router" in out["note"]
