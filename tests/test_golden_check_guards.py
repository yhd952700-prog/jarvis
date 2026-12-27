"""golden-check 守卫: 黄金门残留面垃圾形状 fail-closed 不骑行。"""
from __future__ import annotations

import pytest

from src.evaluation.golden_regression import GoldenRegression, validate_cases


def _runner():
    return GoldenRegression(scorer=lambda *a, **k: {"value": 1.0})


def test_init_garbage_rejected():
    for kwargs in ({"store_path": {"token": "x"}},
                   {"tolerance": "false"},
                   {"tolerance": float("nan")},
                   {"tolerance": -1},
                   {"max_age_days": {"x": 1}},
                   {"scorer": "x"},
                   {"cases": None}):
        with pytest.raises((TypeError, ValueError)):
            GoldenRegression(**kwargs)
    with pytest.raises((TypeError, ValueError)):
        validate_cases("abcdefgh")


def test_run_garbage_no_repr_no_fake():
    g = _runner()
    for bad in ("abc", None, [("a", "b")]):
        with pytest.raises((TypeError, ValueError)):
            g.run(bad)
    with pytest.raises((TypeError, ValueError)):
        g.run({c.id: {"token": "v"} for c in g.cases})
    result = g.run({c.id: "x" for c in g.cases},
                   source={"token": "s"}, model={"token": "m"})
    assert "token" not in repr(result)
    assert result["model"] is None


def test_provider_container_not_scored_as_answer():
    class P:
        model = {"token": "m"}

        def chat(self, messages):
            return {"token": "answer"}

    result = _runner().run_with_provider(P())
    assert result["blocked"] is True
    assert result["score"] is None
    assert "token" not in repr(result)


def test_status_tampered_echo_cleaned():
    g = _runner()
    g._ledger = {
        "baseline": {"score": 0.9, "model": {"token": "bm"}},
        "last_run": {"score": "x", "model": {"token": "lm"},
                     "source": {"token": "src"},
                     "run_at": {"token": "t"}, "blocked": False,
                     "reasons": [{"token": "r"}, "real_reason"],
                     "per_case": []}}
    status = g.status()
    assert "token" not in repr(status)
    assert status["baseline_model"] is None
    assert status["last_score"] is None
    assert status["last_run_at"] is None


def test_adapter_facts_and_verdict_garbage(monkeypatch):
    from src.evaluation.golden_gate import (
        GoldenGateDecision, _facts, normalize_status)
    import src.dual_engine.golden_gate as dg

    facts, detail = _facts({"detail": {"token": "d"},
                            "state": {"token": "s"},
                            "reasons": "abc"})
    assert "token" not in repr((facts, detail))
    assert detail == "abc"

    class Fake:
        def call(self, *a):
            return {"allowed": "true", "state": {"token": "s"},
                    "baseline_set": "false", "blocked": "false",
                    "reason_code": "passed"}

    monkeypatch.setattr(dg, "default_client", lambda: Fake())
    decision = normalize_status({"passed": True},
                                context={"token": "c"})
    assert decision.allowed is False
    assert decision.state == "unknown"
    assert decision.baseline_set is False
    assert "token" not in repr(decision)

    class Fake2:
        def call(self, *a):
            return "nope"

    monkeypatch.setattr(dg, "default_client", lambda: Fake2())
    assert normalize_status({"passed": True}).allowed is False
    direct = GoldenGateDecision("false", {"token": "s"}, {"token": "r"})
    assert direct.allowed is False and direct.state == "unknown"
    assert "token" not in repr(direct)


def test_dual_wrappers_garbage():
    from src.dual_engine import golden_gate as gg
    from src.dual_engine import golden_regression as gr

    for mod, err in ((gg, gg.GoldenGateContractError),
                     (gr, gr.GoldenRegressionContractError)):
        assert mod.envelope_space_id({"token": "x"}) == "global_legacy"
        with pytest.raises(err):
            mod.build_request({"x": 1}, "global_legacy", {})
        with pytest.raises(err):
            mod.build_request(
                sorted(mod.METHODS)[0], "global_legacy", [("a", 1)])
        with pytest.raises(err):
            mod.unwrap_response("nope")
        with pytest.raises(err) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": {"token": "n"}, "message": {"token": "m"}}})
        assert "token" not in str(exc.value)
