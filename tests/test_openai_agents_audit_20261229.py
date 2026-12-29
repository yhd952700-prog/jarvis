"""OpenAI Agents SDK audit guard: tracing export judgement.

Lesson (MIT, design learned): their tracing is on by default and
exports sensitive inputs/outputs unless opted out. Jarvis inverse:
export only on exact True, sensitive only on exact True, garbage
never exports.
"""
from src.common.trace_value import judged_trace_export


def test_default_and_garbage_never_export():
    assert judged_trace_export(None, None) == {"export": False, "sensitive": False}
    assert judged_trace_export("true", "true") == {"export": False, "sensitive": False}
    assert judged_trace_export(1, 1) == {"export": False, "sensitive": False}
    assert judged_trace_export(False, True) == {"export": False, "sensitive": False}


def test_explicit_enable_without_sensitive():
    assert judged_trace_export(True, None) == {"export": True, "sensitive": False}
    assert judged_trace_export(True, "yes") == {"export": True, "sensitive": False}


def test_sensitive_only_exact_true_and_export_on():
    assert judged_trace_export(True, True) == {"export": True, "sensitive": True}
