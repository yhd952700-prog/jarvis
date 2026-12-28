"""Simulation-check-c guards: residual exact/unbounded/consistency."""
import pytest

from src.common import simulation_value as sv


def _report(did, finished):
    scenarios = [{
        "id": sid, "label": label, "status": "passed",
        "detail": "ok", "evidence": {"x": 1}, "duration_ms": 1,
    } for sid, label in sv.CHAOS_SCENARIOS]
    return {
        "schema": "jarvis.chaos-drill/v1", "drill_id": did,
        "started_at": "2026-12-27T00:00:00+00:00",
        "finished_at": finished, "isolated": True,
        "real_data_touched": False,
        "isolation": "temporary directory stand-ins only",
        "scenarios": scenarios,
        "counts": {"total": 4, "passed": 4, "failed": 0},
        "tier": "ready"}


def test_temperature_and_text_shapes():
    assert sv.temperature_ok(10**400) is False
    assert sv.temperature_ok(1) is True
    assert sv.temperature_ok(0.5) is True
    # Lone surrogates / NUL crash utf-8/JSON downstream; multiline
    # prompt text stays legal.
    assert sv.prompt_or_none("\ud800x") is None
    assert sv.prompt_or_none("a\x00b") is None
    assert sv.prompt_or_none("line1\nline2\tok") is not None
    assert sv.texts_or_none(["ok", "\udfff"]) is None
    # Total embedding input is bounded, not 256 x 100k.
    assert sv.texts_or_none(["x" * 100_000] * 256) is None
    assert sv.texts_or_none(["x" * 1000] * 10) is not None
    # Every message judged, content must be present text.
    assert sv.last_content_or_none(
        [{"role": "user", "content": 123},
         {"role": "user", "content": "hi"}]) is None
    assert sv.last_content_or_none(["junk",
                                    {"content": "hi"}]) is None
    assert sv.last_content_or_none([{}]) is None
    assert sv.last_content_or_none(
        [{"role": "user", "content": "hi"}]) == "hi"
    # Embedding output product bounded (count x dimension).
    assert sv.embeddings_bounded(256, 8192) is False
    assert sv.embeddings_bounded(10, 1536) is True
    assert sv.embeddings_bounded(True, 4) is False


def test_verdict_copy_exact_and_elapsed():
    verdict = {"error": None, "code": None, "ok": True,
               "failure": None, "error_kind": None}
    out = sv.chaos_verdict_or_none(
        verdict, "spawn_ready", {"ready_present": True})
    assert out == verdict and out is not verdict
    out["ok"] = False
    assert verdict["ok"] is True

    class EvilStr(str):
        def __eq__(self, other):
            raise AssertionError("evil eq hook ran")
        __hash__ = str.__hash__

    assert sv.chaos_verdict_or_none(
        {"error": None, "code": None,
         "counts": {"total": 1, "passed": 1, "failed": 0},
         "tier": "ready"},
        "report", {"statuses": [EvilStr("passed")]}) is None
    assert sv.chaos_verdict_or_none(
        {EvilStr("error"): None, "code": None, "ok": True,
         "failure": None, "error_kind": None},
        "spawn_ready", {"ready_present": True}) is None
    base = {"error": None, "code": None, "status": "passed",
            "detail_source": "default", "error_keep": 0,
            "duration_ms": 1}
    facts = {"failed": False, "detail_present": False,
             "error_len": 0}
    assert sv.chaos_verdict_or_none(
        dict(base), "scenario",
        {**facts, "elapsed_ms": True}) is None
    # Producer stages repr(float) text: canonical numeric
    # text is the true shape, padded/underscore/nan is not.
    assert sv.chaos_verdict_or_none(
        dict(base), "scenario",
        {**facts, "elapsed_ms": "1.4"}) is not None
    for bad in (" 1", "1_0", "nan", "inf", ""):
        assert sv.chaos_verdict_or_none(
            dict(base), "scenario",
            {**facts, "elapsed_ms": bad}) is None
    assert sv.chaos_verdict_or_none(
        dict(base), "scenario",
        {**facts, "elapsed_ms": 10**400}) is None
    assert sv.chaos_verdict_or_none(
        dict(base), "scenario",
        {**facts, "elapsed_ms": 1.4}) is not None


def test_error_text_and_history_order():
    for raw in ("boom\ufffe", "boom\ufdd0", "\u0301\u0301"):
        text = sv.chaos_error_text(raw)
        assert sv.chaos_evidence_or_none({"error": text}) is not None
    assert sv.chaos_error_text("plain boom") == "plain boom"
    newer = _report("a" * 16, "2026-12-27T02:00:00+00:00")
    older = _report("b" * 16, "2026-12-27T01:00:00+00:00")
    history = sv.judged_chaos_history([newer, older])
    assert [r["drill_id"][0] for r in history] == ["b", "a"]


def test_simulate_body_requires_options():
    pytest.importorskip("fastapi")
    from pydantic import ValidationError
    from src.gateway.simulation_api import SimulateBody
    with pytest.raises(ValidationError):
        SimulateBody(options=[])
    assert SimulateBody(
        options=[{"name": "a", "unit_cost": 1}]).options
