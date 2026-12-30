"""LightRAG status entry guard, Hughes 2026-12-30 batch 13."""
import sys

from src.common.lightrag_status import (
    PINNED_VERSION, PRESET_ARGS, lightrag_status)


def test_lightrag_status_shape_pinned_no_rag():
    out = lightrag_status()
    assert out["provider"] == "lightrag"
    assert out["pinned_version"] == PINNED_VERSION == "1.5.8"
    assert out["licence"] == "MIT"
    assert f"lightrag-hku=={PINNED_VERSION}" in PRESET_ARGS
    assert out["runs_rag"] is False
    assert out["bundled"] is False
    assert isinstance(out["installed"], bool)
    assert "lightrag" not in sys.modules


def test_lightrag_status_note_honest_dev_only():
    out = lightrag_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
    assert "src/knowledge" in out["note"]
