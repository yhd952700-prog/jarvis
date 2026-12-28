"""metric-check 20261228 guards: residual shadow identity /
split-secret / -0.0 / group duplicates / nested row alias."""
import math

import pytest

from src.common import metrics_value as m

SPLIT = "s.k-" + "A" * 24


def test_label_shadow_identity_folds():
    for bad in ("agent:alice", "human/alice", "agent.alice",
                "null", "none", "global_legacy", "CON",
                "con.txt", "alice.", "alice:ads", "CON:ads",
                "alice%3aads", "\ue000alice", "\u0378alice",
                "\u0301alice", SPLIT):
        assert m.label(bad, default="") == "", bad
    assert m.label("ＡＬＩＣＥ", default="") == "ALICE"
    assert m.label("llama3:8b", default="") == "llama3:8b"
    assert m.label("/api/users", default="") == "/api/users"
    assert m.label("console", default="") == "console"
    assert m.label("café", default="") == "café"
    assert m.system_verdict_or_none(
        {"action": "raise", "source": "agent:alice"},
        "percent") is None


def test_text_split_secret_and_shadow():
    assert m.text_or_empty("x " + SPLIT) == ""
    assert m.text_or_empty("\ue000x") == ""
    assert m.text_or_empty("\u0301x") == ""
    assert m.text_or_empty("docs/guide: intro") == \
        "docs/guide: intro"
    assert m.presentation_refill_text("x " + SPLIT) == ""
    assert m.presentation_refill_text("\ue000x") == ""
    assert m.presentation_refill_text("café 说明") == "café 说明"


def test_negative_zero_normalized():
    for value in (m.finite_or_none(-0.0),
                  m.duration_or_none(-0.0),
                  m.count_or_zero(-0.0),
                  m.gauge_or_none(-0.0),
                  m.rate_or_none(-0.0),
                  m.metric_value_verdict_or_none(
                      {"value": -0.0}, 0, 1),
                  m.majority_verdict_or_none(
                      {"code": 0, "confidence": -0.0}, 2)[1]):
        assert math.copysign(1, value) == 1
    prf = m.prf_verdict_or_none(
        {"precision": -0.0, "recall": 1, "f1": -0.0})
    assert all(math.copysign(1, v) == 1 for v in prf.values())
    assert m._presentation_decimal("-0") is None
    assert m._presentation_decimal("-0.5") == -0.5


def test_groups_shadow_duplicates_one():
    assert m.groups_or_empty(
        ["alice", "ALICE", "ＡＬＩＣＥ", "alice"]) == ["alice"]
    assert m.groups_or_empty(
        ["agent:alice", "null", "CON", "team-a"]) == ["team-a"]


def test_rows_nested_copy_no_alias():
    rows = [{"a": {"n": 1}, "b": [1]}]
    out = m.rows_or_raise(rows, "tasks")
    out[0]["a"]["n"] = 99
    out[0]["b"].append(2)
    assert rows == [{"a": {"n": 1}, "b": [1]}]
    cyclic = {}
    cyclic["self"] = cyclic
    with pytest.raises(ValueError):
        m.rows_or_raise([cyclic], "tasks")
