"""Promptfoo status entry guard, Hughes 2026-12-30 batch 8."""
import sys

from src.common.promptfoo_status import (
    PINNED_VERSION, PRESET_ARGS, TELEMETRY_ENV, promptfoo_status)


def test_promptfoo_status_shape_pinned_telemetry_off():
    out = promptfoo_status()
    assert out["provider"] == "promptfoo"
    assert out["pinned_version"] == PINNED_VERSION == "0.128.0"
    assert out["licence"] == "MIT"
    assert out["telemetry_env"] == TELEMETRY_ENV
    assert TELEMETRY_ENV == {"PROMPTFOO_DISABLE_TELEMETRY": "1"}
    assert f"promptfoo@{PINNED_VERSION}" in PRESET_ARGS
    assert out["runs_evaluation"] is False
    assert out["bundled"] is False
    assert "promptfoo" not in sys.modules


def test_promptfoo_status_note_honest_dev_only():
    out = promptfoo_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
