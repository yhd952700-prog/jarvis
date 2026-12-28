"""Simulation-check-d guards: residual invisible/empty/secret/history."""
import math

from src.common import simulation_value as sv
from tests.test_simulation_check_c_20261227 import _report

SECRET = "sk-" + "1234567890abcdefghij"


def test_text_empty_invisible_and_message_shape():
    for bad in ("", " ", "\xa0\u3000", "hi\u202eevil", "hi\u200b",
                "hi\ue000", "hi\ufdd0", "hi\ufeff", "hi\u2060"):
        assert sv.prompt_or_none(bad) is None, repr(bad)
    assert sv.texts_or_none(["ok", ""]) is None
    # Emoji ZWJ / variation selector and multiline prose keep.
    assert sv.prompt_or_none("family \U0001f468\u200d\U0001f469 ok")
    assert sv.prompt_or_none("line1\nline2") is not None
    # Role, when present, is a known exact role; extra keys
    # (secret-named or otherwise) never ride a judged message.
    assert sv.last_content_or_none([{"content": "hi"}]) == "hi"
    assert sv.last_content_or_none(
        [{"role": "user", "name": "alice", "content": "hi"}]) == "hi"
    for bad in ([{"role": {"x": 1}, "content": "hi"}],
                [{"role": "ｕser", "content": "hi"}],
                [{"role": "owner", "content": "hi"}],
                [{"role": "user", "content": "hi",
                  "api_key": SECRET}],
                [{"role": "user", "content": "hi", "extra": 1}]):
        assert sv.last_content_or_none(bad) is None, bad
    # Message total is bounded like embedding texts.
    assert sv.last_content_or_none(
        [{"content": "x" * 100_000}] * 256) is None
    assert sv.last_content_or_none(
        [{"content": "x" * 1000}] * 10) is not None


def test_chaos_secret_split_shadow_dup_and_neg_zero():
    split = "s,k-" + "1234567890abcdefghij"
    encoded = "&#115;k-" + "1234567890abcdefghij"
    for bad in (split, encoded, "%73k-" + "1234567890abcdefghij"):
        assert sv.chaos_text_or_none(bad, 512) is None, bad
        assert sv.chaos_evidence_or_none({"note": bad}) is None
        assert sv.chaos_error_text("boom " + bad) == \
            "Error: [redacted]"
    assert sv.chaos_text_or_none("100% coverage", 512) is not None
    assert sv.chaos_error_text("plain boom") == "plain boom"
    # Shadow duplicate evidence keys are one identity.
    assert sv.chaos_evidence_or_none({"a": 1, "ａ": 2}) is None
    assert sv.chaos_evidence_or_none({"a": 1, "a\u200d": 2}) is None
    assert sv.chaos_evidence_or_none({"a": 1, "b": 2}) == \
        {"a": 1, "b": 2}
    out = sv.chaos_evidence_or_none({"x": -0.0})
    assert out == {"x": 0.0} and math.copysign(1, out["x"]) > 0


def test_verdict_exact_fact_params():
    verdict = {"error": None, "code": None, "ok": True,
               "failure": None, "error_kind": None}
    assert sv.chaos_verdict_or_none(
        verdict, "spawn_ready", {"ready_present": True}) is not None
    for params in ({"ready_present": True, "api_key": SECRET},
                   {"ready_present": True, "ｒeady_present": False},
                   {"ready_present": True, "extra": 1}):
        assert sv.chaos_verdict_or_none(
            verdict, "spawn_ready", params) is None, params
    base = {"error": None, "code": None, "status": "passed",
            "detail_source": "default", "error_keep": 0,
            "duration_ms": 1}
    facts = {"failed": False, "detail_present": False,
             "error_len": 0, "elapsed_ms": "1.4"}
    assert sv.chaos_verdict_or_none(
        dict(base), "scenario", facts) is not None
    assert sv.chaos_verdict_or_none(
        dict(base), "scenario", {**facts, "extra": 1}) is None
    report = {"error": None, "code": None,
              "counts": {"total": 1, "passed": 1, "failed": 0},
              "tier": "ready"}
    assert sv.chaos_verdict_or_none(
        report, "report", {"statuses": ["passed"]}) is not None
    assert sv.chaos_verdict_or_none(
        report, "report",
        {"statuses": ["passed"], "extra": 1}) is None


def test_history_garbage_suffix_never_hides_valid():
    valid = _report("a" * 16, "2026-12-27T01:00:00+00:00")
    history = sv.judged_chaos_history(
        [valid] + [{"junk": i} for i in range(1001)])
    assert [r["drill_id"] for r in history] == ["a" * 16]
    newer = _report("b" * 16, "2026-12-27T02:00:00+00:00")
    history = sv.judged_chaos_history(
        [{"junk": i} for i in range(1001)] + [valid, newer])
    assert [r["drill_id"][0] for r in history] == ["a", "b"]
