"""Simulation-check-e guards: filler/QP/entity residual shapes."""
from src.common import simulation_value as sv
from tests.test_simulation_check_c_20261227 import _report

SECRET = "sk-" + "1234567890abcdefghij"
QP = "=73k-" + "1234567890abcdefghij"
FILLERS = ("\u2800", "\u3164", "\uffa0", "\u115f", "\u1160",
           "\ufffc", "\u17b4", "\u17b5")


def test_filler_text_never_fake_success():
    for filler in FILLERS:
        assert sv.prompt_or_none(filler * 3) is None
        assert sv.prompt_or_none(f"hi{filler}there") is None
        assert sv.texts_or_none([f"hi{filler}there"]) is None
    assert sv.prompt_or_none("family \U0001f468\u200d\U0001f469 ok")
    assert sv.prompt_or_none("café ok") is not None


def test_message_name_identity_and_secret():
    assert sv.last_content_or_none(
        [{"role": "user", "name": "alice.bob", "content": "hi"}]) == "hi"
    assert sv.last_content_or_none(
        [{"role": "tool", "name": "llama3:8b", "content": "hi"}]) == "hi"
    for name in ("alice&ampbob", "alice;bob", "alice|bob",
                 "alice,bob", "alice?bob", "alice#bob",
                 "alice。bob", "alice‐bob", "=61lice",
                 "ａlice", SECRET, QP):
        assert sv.last_content_or_none(
            [{"role": "user", "name": name, "content": "hi"}]) is None, name


def test_space_identity_second_spelling():
    assert sv.judged_simulation_space("alice.bob") == "alice.bob"
    assert sv.judged_simulation_space(None) == "global_legacy"
    for space in ("alice&ampbob", "=61lice", "alice;bob",
                  "alice。bob", "alice‐bob", SECRET, QP):
        assert sv.judged_simulation_space(space) is None, space


def test_params_qp_secret_never_rides():
    assert sv.judged_simulation_params({"note": QP}) == {}
    assert sv.judged_simulation_params(
        {"a": {"b": QP, "ok": 1}}) == {"a": {"ok": 1}}
    assert sv.judged_simulation_params(
        {"a": [QP, "ok"]}) == {"a": ["ok"]}
    assert sv.judged_simulation_params({"note": "a=20b"}) == \
        {"note": "a=20b"}
    parts = sv.simulation_error_parts({
        "name": "ChaosDrillCoreError", "reason": "space_missing",
        "message": "x", "params": {"note": QP, "ok": 1}})
    assert parts["params"] == {"ok": 1}


def test_elapsed_canonical_spelling_only():
    base = {"error": None, "code": None, "status": "passed",
            "detail_source": "default", "error_keep": 0,
            "duration_ms": 1000}
    facts = {"failed": False, "detail_present": False,
             "error_len": 0, "elapsed_ms": "1000.0"}
    assert sv.chaos_verdict_or_none(dict(base), "scenario", facts)
    for elapsed in ("1e3", "+1000", "01000", "1000.", "1_000"):
        assert sv.chaos_verdict_or_none(
            dict(base), "scenario",
            {**facts, "elapsed_ms": elapsed}) is None, elapsed


def test_history_garbage_suffix_never_hides_valid_wide():
    valid = _report("a" * 16, "2026-12-27T01:00:00+00:00")
    history = sv.judged_chaos_history(
        [valid] + [{"junk": i} for i in range(100_001)])
    assert [r["drill_id"] for r in history] == ["a" * 16]
