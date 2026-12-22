"""LLM eval validation: TS sole authority (dual157 A)."""
from __future__ import annotations

import sys
import types

import pytest

from src.dual_engine import llm_eval_judgement as contract
from src.evaluation import llm_eval


class _Result:
    def __init__(self, value, name="", reason=None):
        self.value = value
        self.name = name
        self.reason = reason


def _metric_class(value):
    class _Metric:
        def __init__(self, regex=None, track=True):
            self.regex = regex

        def score(self, output, reference=None):
            if isinstance(value, Exception):
                raise value
            return _Result(value)

    return _Metric


@pytest.fixture
def fake_opik(monkeypatch):
    values = {"value": 1.0}
    metrics = types.ModuleType("opik.evaluation.metrics")
    for name in ("Contains", "Equals", "IsJson",
                 "LevenshteinRatio", "RegexMatch"):
        setattr(metrics, name, _metric_class(values["value"]))
    evaluation = types.ModuleType("opik.evaluation")
    evaluation.metrics = metrics
    opik = types.ModuleType("opik")
    opik.evaluation = evaluation
    monkeypatch.setitem(sys.modules, "opik", opik)
    monkeypatch.setitem(sys.modules, "opik.evaluation", evaluation)
    monkeypatch.setitem(
        sys.modules, "opik.evaluation.metrics", metrics)

    def set_value(value):
        for name in ("Contains", "Equals", "IsJson",
                     "LevenshteinRatio", "RegexMatch"):
            setattr(metrics, name, _metric_class(value))

    return set_value


def test_contract_methods_and_envelope():
    assert frozenset({
        "validate", "finalize", "require_space", "record_fields",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp-a ") == "sp-a"


def test_valid_scores_through_core(fake_opik):
    got = llm_eval.score_local(" Equals ", "hi", reference="hi")
    assert got == {"metric": "equals", "value": 1.0,
                   "name": "equals", "reason": None,
                   "engine": "opik-local"}
    assert llm_eval.score_local(
        "is_json", '{"a": 1}')["metric"] == "is_json"
    assert llm_eval.score_local(
        "regex", "abc123", regex=r"\d+")["value"] == 1.0


def test_rejections_through_core(fake_opik):
    cases = [
        (dict(metric="hallucination", output="x", reference="y"),
         "不支持的评估指标"),
        (dict(metric="equals", output=3, reference="y"),
         "output 必须是字符串"),
        (dict(metric="equals", output="x"), "reference"),
        (dict(metric="regex", output="x"), "regex 模式"),
    ]
    for kwargs, fragment in cases:
        with pytest.raises(llm_eval.LlmEvalError) as caught:
            llm_eval.score_local(**kwargs)
        assert fragment in str(caught.value)
    fake_opik(float("nan"))
    with pytest.raises(llm_eval.LlmEvalError, match="非有限"):
        llm_eval.score_local("equals", "x", reference="x")
    fake_opik(RuntimeError("boom"))
    with pytest.raises(llm_eval.LlmEvalError, match="评估计算失败"):
        llm_eval.score_local("equals", "x", reference="x")


def test_record_space_and_field_cuts_through_core(
        fake_opik, tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    with pytest.raises(llm_eval.LlmEvalError, match="space_id 必填"):
        llm_eval.record_score(
            space_id=" ", metric="equals", output="a", reference="a")
    got = llm_eval.record_score(
        space_id="space-a", metric="equals", output="a",
        reference="a", dataset="d" * 200, model="m" * 5,
        actor="u" * 129)
    assert got["space_id"] == "space-a"
    summary = llm_eval.eval_summary(space_id="space-a")
    assert summary["total"] == 1
    import sqlite3

    row = sqlite3.connect(
        tmp_path / "usage.sqlite3").execute(
            "SELECT dataset, model, actor FROM llm_eval_scores"
        ).fetchone()
    assert [len(cell) for cell in row] == [128, 5, 128]


def test_core_unavailable_fails_closed(monkeypatch, fake_opik):
    def boom(*args, **kwargs):
        raise contract.LlmEvalContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.LlmEvalContractError):
        llm_eval.score_local("equals", "x", reference="x")
