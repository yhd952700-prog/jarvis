"""Golden-task regression tests (Hughes 2026-12-19).

Scoring authority is llm_eval.score_local; tests inject a fake scorer with
the same contract ({metric, value, name, reason, engine}). The production
default (no injection) must fail closed while llm_eval is absent, and must
never fabricate a score.
"""
import importlib.util

import pytest

from src.evaluation.golden_regression import (
    GOLDEN_CASES,
    SUPPORTED_METRICS,
    GoldenRegression,
    validate_cases,
)


def make_scorer(values):
    """Fake llm_eval.score_local: value keyed by output text."""
    def scorer(metric, output, reference=None, regex=None):
        return {"metric": metric, "value": values[output],
                "name": metric, "reason": "fake", "engine": "fake"}
    return scorer


def outputs_for(value_by_id=None, default="ok"):
    return {c.id: (value_by_id or {}).get(c.id, default) for c in GOLDEN_CASES}


def runner(tmp_path, values, **kw):
    return GoldenRegression(store_path=str(tmp_path / "golden.json"),
                            scorer=make_scorer(values), **kw)


class TestCaseSet:
    def test_at_least_eight_cases_and_valid(self):
        assert len(GOLDEN_CASES) >= 8
        validate_cases(GOLDEN_CASES)

    def test_case_fields_complete(self):
        ids = [c.id for c in GOLDEN_CASES]
        assert len(set(ids)) == len(ids)
        for case in GOLDEN_CASES:
            assert case.category and case.prompt
            assert case.metric in SUPPORTED_METRICS
            assert case.weight > 0
            if case.metric == "regex":
                assert case.regex
            if case.metric in ("equals", "contains", "levenshtein"):
                assert case.reference is not None
        categories = {c.category for c in GOLDEN_CASES}
        assert {"trade", "research", "code", "safety"} <= categories
        assert any(c.must_pass for c in GOLDEN_CASES)


class TestScoring:
    def test_weighted_score_differential(self, tmp_path):
        # All 1.0 except one weight-1 case at 0.0.
        weak = next(c for c in GOLDEN_CASES if c.weight == 1.0
                    and not c.must_pass)
        values = {"ok": 1.0, "bad": 0.0}
        result = runner(tmp_path, values).run(
            outputs_for({weak.id: "bad"}))
        total = sum(c.weight for c in GOLDEN_CASES)
        assert result["score"] == pytest.approx((total - 1.0) / total)
        assert len(result["per_case"]) == len(GOLDEN_CASES)

    def test_no_baseline_fail_closed_but_eligible(self, tmp_path):
        result = runner(tmp_path, {"ok": 1.0}).run(outputs_for())
        assert result["score"] == pytest.approx(1.0)
        assert result["blocked"] is True
        assert "no_baseline" in result["reasons"]
        assert result["eligible_for_baseline"] is True

    def test_missing_outputs_blocked_no_score(self, tmp_path):
        result = runner(tmp_path, {"ok": 1.0}).run({"trade-inquiry-reply": "ok"})
        assert result["blocked"] is True
        assert result["score"] is None
        assert any(r.startswith("missing_outputs:") for r in result["reasons"])

    def test_must_pass_failure_blocks(self, tmp_path):
        must = next(c for c in GOLDEN_CASES if c.must_pass)
        result = runner(tmp_path, {"ok": 1.0, "bad": 0.0}).run(
            outputs_for({must.id: "bad"}))
        assert result["blocked"] is True
        assert result["eligible_for_baseline"] is False
        assert any(r.startswith("must_pass_failed:") for r in result["reasons"])

    def test_invalid_score_fail_closed(self, tmp_path):
        result = runner(tmp_path, {"ok": 1.5}).run(outputs_for())
        assert result["blocked"] is True
        assert result["score"] is None
        assert any(r.startswith("invalid_score:") for r in result["reasons"])

    def test_scorer_exception_fail_closed(self, tmp_path):
        def boom(metric, output, reference=None, regex=None):
            raise RuntimeError("opik missing")
        reg = GoldenRegression(store_path=str(tmp_path / "g.json"), scorer=boom)
        result = reg.run(outputs_for())
        assert result["blocked"] is True and result["score"] is None
        assert any(r.startswith("scoring_failed:") for r in result["reasons"])


class TestBaselineAndRegression:
    def test_baseline_set_read_and_regression_blocks(self, tmp_path):
        reg = runner(tmp_path, {"ok": 1.0, "mid": 0.5})
        reg.run(outputs_for())
        status = reg.set_baseline()
        assert status["baseline_score"] == pytest.approx(1.0)
        assert status["blocked"] is False
        # Fresh instance reads the same single ledger.
        reg2 = runner(tmp_path, {"ok": 1.0, "mid": 0.5})
        assert reg2.status()["baseline_score"] == pytest.approx(1.0)
        # Drop every non-must case to 0.5: score falls below baseline-0.02.
        dropped = {c.id: "mid" for c in GOLDEN_CASES if not c.must_pass}
        result = reg2.run(outputs_for(dropped))
        assert result["blocked"] is True
        assert any(r.startswith("regression:") for r in result["reasons"])
        assert reg2.status()["blocked"] is True

    def test_baseline_requires_eligible_run(self, tmp_path):
        reg = runner(tmp_path, {"ok": 1.0})
        with pytest.raises(ValueError):
            reg.set_baseline()

    def test_within_tolerance_passes(self, tmp_path):
        reg = runner(tmp_path, {"ok": 1.0, "near": 0.99}, tolerance=0.02)
        reg.run(outputs_for())
        reg.set_baseline()
        result = reg.run(outputs_for(default="near"))
        # must-pass threshold is 1.0, so use only non-must drop instead
        assert result["blocked"] is True  # must-pass at 0.99 < 1.0
        dropped = {c.id: "near" for c in GOLDEN_CASES if not c.must_pass}
        result = reg.run(outputs_for(dropped))
        assert result["blocked"] is False


class TestLlmEvalMissing:
    def test_production_default_fail_closed_without_llm_eval(self, tmp_path):
        if importlib.util.find_spec("src.evaluation.llm_eval") is not None:
            pytest.skip("llm_eval merged; production scorer present")
        reg = GoldenRegression(store_path=str(tmp_path / "g.json"))
        result = reg.run(outputs_for())
        assert result["blocked"] is True
        assert result["score"] is None
        assert any(r.startswith("scorer_unavailable:")
                   for r in result["reasons"])


class TestApi:
    def _client(self, tmp_path, monkeypatch):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from src.gateway import golden_api
        from src.gateway.policy import require_admin_principal

        reg = GoldenRegression(store_path=str(tmp_path / "g.json"),
                               scorer=make_scorer({"ok": 1.0}))
        monkeypatch.setattr(golden_api, "_runner", reg)
        app = FastAPI()
        app.include_router(golden_api.router)
        app.dependency_overrides[require_admin_principal] = lambda: object()
        return TestClient(app)

    def test_status_run_baseline_flow(self, tmp_path, monkeypatch):
        client = self._client(tmp_path, monkeypatch)
        status = client.get("/v1/golden/status").json()
        assert status["cases"] == len(GOLDEN_CASES)
        assert status["baseline_score"] is None
        assert status["blocked"] is True
        # Baseline before any run: conflict, fail-closed.
        assert client.post("/v1/golden/baseline").status_code == 409
        # Missing outputs: blocked, no fabricated score.
        run = client.post("/v1/golden/run",
                          json={"outputs": {"x": "ok"}}).json()
        assert run["blocked"] is True and run["score"] is None
        run = client.post("/v1/golden/run",
                          json={"outputs": outputs_for()}).json()
        assert run["score"] == pytest.approx(1.0)
        status = client.post("/v1/golden/baseline").json()
        assert status["baseline_score"] == pytest.approx(1.0)
        assert status["blocked"] is False
        assert status["last_run_at"] is not None
