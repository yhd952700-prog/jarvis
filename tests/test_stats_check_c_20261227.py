"""stats-check-c: shadow fields/vocab, split secret, prefix shadowing."""
from src.common.audit_value import (
    stats_breakdown, stats_presentation, stats_principals)


def test_shadow_fields_read_true_values():
    out = stats_presentation({
        "ｔｏｔａｌ＿ｅｖｅｎｔｓ": 42, "ｆａｉｌｕｒｅｓ": 3,
        "evidence_status": "ａｖａｉｌａｂｌｅ",
        "ｂｒｅａｋｄｏｗｎ": {"state_change:ok": 2}})
    assert out["total_events"] == 42
    assert out["failures"] == 3
    assert out["evidence_status"] == "available"
    assert out["noise_events"] == 2
    # Conflicting exact+shadow spellings fail closed, never pick one.
    clash = stats_presentation(
        {"total_events": 1, "ｔｏｔａｌ＿ｅｖｅｎｔｓ": 999})
    assert clash["total_events"] == 0
    assert clash["evidence_status"] == "unavailable"


def test_breakdown_no_substance_split_secret_one_identity():
    secret = "sk-|" + "a" * 30
    out = stats_breakdown({
        "!!!": 3, secret: 2, "a  b": 1, "a b": 2, "a\u00a0b": 3,
        "café:ok": 4, "★:ok": 5})
    assert out == {"a b": 6, "café:ok": 4, "★:ok": 5}


def test_breakdown_padded_legit_key_not_miskilled():
    assert stats_breakdown({" " * 5000 + "a:ok": 1}) == {"a:ok": 1}
    assert stats_breakdown({" " * 9000 + "a:ok": 1}) == {}


def test_prefix_garbage_does_not_shadow_real_rows():
    breakdown = {f"garbage{i}": "x" for i in range(1000)}
    breakdown["real:ok"] = 7
    assert stats_breakdown(breakdown) == {"real:ok": 7}
    assert stats_principals(["!!!"] * 10000 + ["alice"]) == ["alice"]


def test_evil_keys_never_run_hooks():
    class Evil(str):
        def __eq__(self, other):
            raise AssertionError("evil eq ran")

        def __hash__(self):
            return hash("evil-distinct-hash")

    out = stats_presentation({Evil("total_events"): 42,
                              "total_events": 5})
    # Evil key claiming the same field conflicts: fail closed.
    assert out["total_events"] == 0
    assert stats_breakdown({Evil("x"): 1, "y:ok": 2}) == {"y:ok": 2}
