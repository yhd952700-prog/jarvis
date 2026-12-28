"""presentation-check-c 20261227 guards: forecast presentation
residual invisible/shadow, garbage cap/default and verdict
consistency shapes (metrics_value sole authority)."""
from __future__ import annotations

SECRET = "sk-live-1234567890abcdef"
BASIS5 = ("5 个时间点最小二乘趋势投影（forecast 单出口）；"
          "区间=投影±1.96×残差σ 预测区间，下限钳 0")
BASE = {"error": None, "status": "ok", "sample": 5,
        "trend": "increasing", "confidence": "0.5",
        "historical_avg": "1.5", "projected": ["2"],
        "interval": [{"step": 1, "projected": "2",
                      "low": "1", "high": "3"}],
        "basis": BASIS5}


def test_label_invisible_shadow_and_default():
    from src.common.metrics_value import groups_or_empty, label
    for bad in ("a\u2028b", "a\u2029b", "admin\u034f",
                "admin\ufe0f", "a\ufdd0b", "\u0301",
                "a\U000e0020b"):
        assert label(bad, default="DEF") == "DEF", repr(bad)
    # canonical folds: NFD and NBSP spellings are one identity
    assert label("cafe\u0301") == "caf\u00e9"
    assert label("a\u00a0b") == "a b"
    # legitimate joiners in names stay
    assert label("a\u200db") == "a\u200db"
    # garbage default never rides exposition
    assert label({}, default=SECRET) == "unknown"
    assert label({}, default="a\u202eb") == "unknown"
    assert label({}, default="") == ""
    assert groups_or_empty(
        ["a", "a", "cafe\u0301", "caf\u00e9"]) == ["a", "caf\u00e9"]


def test_refill_cap_and_name_default_judged():
    from src.common.metrics_value import (
        presentation_name_or, presentation_refill_text,
        text_or_empty)
    for cap in ("x", -1, True, 1.5, None):
        assert presentation_refill_text("hello", cap=cap) == "hello"
    assert presentation_refill_text("x" * 5000, cap=10**9) == ""
    for bad in ("a\u2028b", "a\u034f", "a\ufdd0b"):
        assert presentation_refill_text(bad) == ""
    assert presentation_refill_text("cafe\u0301") == "caf\u00e9"
    assert presentation_name_or("bad name!", {"k": SECRET}) == "object"
    assert presentation_name_or("bad name!", "a\u202eb") == "object"
    assert presentation_name_or("ValueError", "Exception") == "ValueError"
    assert text_or_empty(SECRET) == ""
    assert text_or_empty("a\u202eb") == ""
    assert text_or_empty("plain text") == "plain text"


def test_verdict_consistency_exact():
    from src.common.metrics_value import (
        presentation_gate_or_none as gate,
        presentation_verdict_or_none as verdict)
    assert verdict(dict(BASE))["status"] == "ok"
    # interval projected must reconcile with projected list
    bad = {**BASE, "interval": [{"step": 1, "projected": "9",
                                 "low": "1", "high": "3"}]}
    assert verdict(bad) is None
    # basis is the core's exact sample-bound text
    assert verdict({**BASE, "basis": "fake"}) is None
    assert verdict({**BASE, "sample": 6}) is None
    # notes are the core's exact texts; unavailable needs
    # the gate's minimum sample
    assert verdict({"error": None, "status": "insufficient_sample",
                    "sample": 2, "required_sample": 4,
                    "projected": None, "interval": None,
                    "note": "样本 2 个，少于 4 个，不给假预测"}
                   )["sample"] == 2
    assert verdict({"error": None, "status": "insufficient_sample",
                    "sample": 2, "required_sample": 4,
                    "note": "whatever"}) is None
    assert verdict({"error": None, "status": "unavailable",
                    "sample": 0,
                    "note": "预测核心不可用：ValueError"}) is None
    assert verdict({"error": None, "status": "unavailable",
                    "sample": 5, "projected": None,
                    "interval": None,
                    "note": "预测核心不可用：ValueError"}
                   )["status"] == "unavailable"
    assert verdict({"error": None, "status": "unavailable",
                    "sample": 5, "note": "all good"}) is None
    # exact key sets; extra tampered keys fail closed
    assert verdict({**BASE, "secret": SECRET}) is None
    assert verdict({"error": "ValueError", "message": "x",
                    "status": "ok"}) is None
    assert gate({"error": None, "proceed": True, "sample": 5,
                 "status": "ok"}) is None
    assert gate({"error": None, "proceed": True,
                 "sample": 5})["proceed"] is True


def test_decimal_canonical_places():
    from src.common.metrics_value import (
        presentation_verdict_or_none as verdict)
    # roundDecimal strips trailing zeros, never exponent /
    # leading zeros; confidence 4 places, others 6
    for mod in ({"confidence": "0.5000"},
                {"confidence": "0.12345"},
                {"confidence": "01.5"},
                {"confidence": "1e2"},
                {"historical_avg": "1.5000000"},
                {"projected": ["2.0"],
                 "interval": [{"step": 1, "projected": "2.0",
                               "low": "1", "high": "3"}]}):
        assert verdict({**BASE, **mod}) is None, mod
    assert verdict({**BASE, "confidence": "0.1234"}) is not None
    # ci38: roundDecimal emits canonical "0", never "-0"
    # (metric-check non-canonical zero); producer fixed.
    assert verdict({**BASE, "historical_avg": "-0"}) is None
    assert verdict({**BASE, "historical_avg": "0"}) is not None
