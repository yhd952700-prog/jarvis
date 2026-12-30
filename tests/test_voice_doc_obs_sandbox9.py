"""DeepEval status entry guard, Hughes 2026-12-30 batch 9."""
import sys

from src.common.deepeval_status import (
    PINNED_VERSION, PRESET_ARGS, TELEMETRY_ENV, deepeval_status)


def test_deepeval_status_shape_pinned_telemetry_off():
    out = deepeval_status()
    assert out["provider"] == "deepeval"
    assert out["pinned_version"] == PINNED_VERSION == "4.3.7"
    assert out["licence"] == "Apache-2.0"
    assert out["telemetry_env"] == TELEMETRY_ENV
    assert TELEMETRY_ENV == {"DEEPEVAL_TELEMETRY_OPT_OUT": "1"}
    assert f"deepeval=={PINNED_VERSION}" in PRESET_ARGS
    assert out["runs_evaluation"] is False
    assert out["bundled"] is False
    assert isinstance(out["installed"], bool)
    assert "deepeval" not in sys.modules


def test_deepeval_status_note_honest_dev_only():
    out = deepeval_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
