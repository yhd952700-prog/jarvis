"""budget-check-k: shadow field spellings (2026-12-28).

Exact-key reads erased shadow-spelled usage to zero, reset a
shadow policy to defaults, read a shadow top level as an
empty store, carried non-dict secret rows verbatim through
writes, and read a garbage cost_complete flag as complete.
"""
import json

from src.ai import budget as B
from src.common import budget_value as bv


def test_shadow_fields_authority():
    assert bv.shadow_fields_or_none(
        {"ｃｏｓｔ_limit": 0}, ("cost_limit",)) == {"cost_limit": 0}
    assert bv.shadow_fields_or_none(
        {"cost_limit": 0, "ｃｏｓｔ_limit": 9},
        ("cost_limit",)) is None
    assert bv.shadow_fields_or_none("x", ("cost_limit",)) is None


def test_shadow_policy_and_usage_judged():
    policy = B._safe_policy({"ｃｏｓｔ_limit": 0,
                             "ｅｎａｂｌｅｄ": False,
                             "ｐｅｒｉｏｄ": "month"})
    assert policy["cost_limit"] == 0
    assert policy["enabled"] is False
    assert policy["period"] == "month"
    usage = B._normalise_usage({"ｃａｌｌｓ": 999, "ｔｏｋｅｎｓ": 888,
                                "ｃｏｓｔ": 777.0})
    assert usage["calls"] == 999
    assert usage["tokens"] == 888
    assert usage["cost"] == 777.0
    # Exact+shadow conflict is ambiguous spend: poisoned.
    conflict = B._normalise_usage({"calls": 1, "ｃａｌｌｓ": 999})
    assert conflict["calls"] >= 10 ** 12
    assert conflict["cost_complete"] is False
    # Garbage completeness flag is not evidence of completeness.
    assert B._normalise_usage(
        {"calls": 1, "cost_complete": "garbage"}
    )["cost_complete"] is False
    assert B._normalise_usage(
        {"calls": 1})["cost_complete"] is True


def test_shadow_entry_and_patch():
    entry = B._clean_entry({"ｐｏｌｉｃｙ": {"cost_limit": 0},
                            "ｕｓａｇｅ": {"calls": 9},
                            "ａｇｅｎｔ_id": "alice"})
    assert entry["policy"]["cost_limit"] == 0
    assert entry["usage"]["calls"] == 9
    assert entry["agent_id"] == "alice"
    assert B._normalise_policy(
        {"ｃｏｓｔ_limit": 0})["cost_limit"] == 0
    try:
        B._normalise_policy({"cost_limit": 0, "ｃｏｓｔ_limit": 9})
    except B.BudgetError:
        pass
    else:
        raise AssertionError("conflicting patch accepted")


def test_shadow_top_level_and_nondict_rows(tmp_path):
    path = tmp_path / "b.json"
    path.write_text(json.dumps(
        {"ｅｍｐｌｏｙｅｅｓ": {"alice": {"usage": {"calls": 9}}}}),
        encoding="utf-8")
    doc = B._Store(str(path))._load()
    assert doc["employees"]["alice"]["usage"]["calls"] == 9
    path.write_text(json.dumps(
        {"employees": {"alice": {"usage": {"calls": 1}}},
         "ｅｍｐｌｏｙｅｅｓ": {}}), encoding="utf-8")
    try:
        B._Store(str(path))._load()
    except B.BudgetStoreError:
        pass
    else:
        raise AssertionError("conflicting top level accepted")
    secret = "sk-" + "a" * 32
    path.write_text(json.dumps(
        {"employees": {"alice": secret,
                       "bob": [{"api_key": "x"}]}}),
        encoding="utf-8")
    store = B._Store(str(path))
    store._write(store._load())
    written = path.read_text(encoding="utf-8")
    assert secret not in written and "api_key" not in written


def test_shadow_snapshot_costing():
    # Shadow snapshot fields are the snapshot, never absent:
    # unpriced shadow calls read incomplete, not free/complete.
    cost, complete, unknown = B._cost_for_usage(
        {"ｃａｌｌｓ": 5, "ｔｏｔａｌ_tokens": 1000,
         "ｍｏｄｅｌ": "no-such-model-xyz"})
    assert complete is False and unknown == 5
    cost, complete, unknown = B._cost_for_usage(
        {"calls": 5, "ｃａｌｌｓ": 9})
    assert (cost, complete, unknown) == (0.0, False, 1)


def test_evaluate_garbage_fail_closed():
    view = B._evaluate(
        "alice",
        {"enabled": True, "calls_limit": "garbage",
         "cost_limit": float("nan"), "warn_ratio": "x"},
        {"calls": "garbage", "cost": "garbage",
         "cost_complete": "garbage"})
    assert view["exceeded"] is True


def test_summary_includes_unconfigured_paused(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    path = B.default_path()
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"employees": {"alice": {
            "window": B._window_key("day"),
            "usage": {"calls": 1, "cost": 99.0}}}}, handle)
    summary = B.spend_gate_summary()
    assert [e["employee"] for e in summary["employees"]] == ["alice"]
    assert summary["employees"][0]["state"] == "paused"
