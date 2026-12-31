"""other-cluster-b9 guard: *_error_parts copies stay one authority.

8 labelled + 15 fallback per-family faces copied the same body;
an evil str-subclass label crashed the f-string, a giant label
rode unbounded, an evil fallback rode into the envelope. Faces
now alias failure_value.labelled/fallback_error_parts.
"""
import ast
import importlib
from pathlib import Path

from src.common.failure_value import fallback_error_parts, labelled_error_parts

ROOT = Path(__file__).resolve().parents[1]

LABELLED = [
    ("window_value", "window_error_parts"),
    ("summary_value", "summary_error_parts"),
    ("spend_value", "spend_error_parts"),
    ("speech_value", "speech_error_parts"),
    ("rule_value", "rule_error_parts"),
    ("preset_value", "preset_error_parts"),
    ("daily_value", "daily_error_parts"),
    ("correction_value", "correction_error_parts"),
]
FALLBACK = [
    ("trace_value", "trace_error_parts"),
    ("signal_value", "signal_error_parts"),
    ("session_value", "session_error_parts"),
    ("radar_value", "radar_error_parts"),
    ("pool_bounds", "pool_error_parts"),
    ("plugin_value", "plugin_error_parts"),
    ("health_value", "health_error_parts"),
    ("event_value", "event_error_parts"),
    ("duration_value", "duration_error_parts"),
    ("snapshot_value", "snapshot_error_parts"),
    ("calendar_value", "calendar_error_parts"),
    ("backup_value", "backup_error_parts"),
    ("alert_value", "alert_error_parts"),
    ("planner_value", "planner_error_parts"),
    ("memory_value", "memory_error_parts"),
]


class _EvilStr(str):
    def __format__(self, spec=""):
        raise RuntimeError("boom")

    def __str__(self):
        raise RuntimeError("boom2")


def test_faces_alias_single_authority():
    for mod, name in LABELLED:
        m = importlib.import_module("src.common." + mod)
        assert getattr(m, name) is labelled_error_parts, (mod, name)
    for mod, name in FALLBACK:
        m = importlib.import_module("src.common." + mod)
        assert getattr(m, name) is fallback_error_parts, (mod, name)
    # No copied body remains in the 23 modules.
    for mod, name in LABELLED + FALLBACK:
        tree = ast.parse(
            (ROOT / "src" / "common" / (mod + ".py")).read_text())
        defs = [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef)]
        assert name not in defs, (mod, name)


def test_evil_and_giant_labels_fail_closed():
    neutral = "model failure core refused"
    assert labelled_error_parts(None, _EvilStr("x"))["message"] == neutral
    assert fallback_error_parts(
        None, _EvilStr("secret-ride"))["message"] == neutral
    assert labelled_error_parts(None, "A" * 100000)["message"] == neutral
    assert fallback_error_parts(None, None)["message"] == neutral
    assert labelled_error_parts(
        None, "sliding window")["message"] == "sliding window core refused"
    assert fallback_error_parts(
        None, "trace core refused")["message"] == "trace core refused"
    # Real error message is never overwritten.
    assert labelled_error_parts(
        {"message": "real err"}, "x")["message"] == "real err"
    assert fallback_error_parts(
        {"message": "real err"}, "y")["message"] == "real err"
