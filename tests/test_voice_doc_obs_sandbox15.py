"""RAGFlow status entry guard, Hughes 2026-12-30 batch 15."""
import sys

from src.common.ragflow_status import (
    PINNED_IMAGE, PINNED_VERSION, PRESET_ARGS, ragflow_status)


def test_ragflow_status_shape_pinned_no_retrieval():
    out = ragflow_status()
    assert out["provider"] == "ragflow"
    assert out["pinned_version"] == PINNED_VERSION == "v1.1.0"
    assert out["pinned_image"] == PINNED_IMAGE
    assert PINNED_IMAGE == "infiniflow/ragflow:v1.1.0"
    assert out["licence"] == "Apache-2.0"
    assert PINNED_IMAGE in PRESET_ARGS
    assert out["runs_retrieval"] is False
    assert out["bundled"] is False
    assert isinstance(out["installed"], bool)
    assert "ragflow" not in sys.modules


def test_ragflow_status_note_honest_dev_only():
    out = ragflow_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
    assert "placeholder" in out["note"]
    assert "knowledge" in out["note"]
