"""Dual-engine 233A: survey analysis judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.data_ops.survey_analysis import SurveyError, analyze
from src.dual_engine.survey_analysis_judgement import build_request


def test_contract_shape():
    request = build_request("survey_analysis", "space-1",
                            {"phase": "analyze"})
    assert request["method"] == "survey_analysis"
    assert request["space_id"] == "space-1"


def test_gates_fail_closed():
    with pytest.raises(SurveyError, match="space_id"):
        analyze(space_id=" ", questions=[], responses=[])
    with pytest.raises(SurveyError, match="questions"):
        analyze(space_id="s", questions={}, responses=[])
    with pytest.raises(SurveyError, match="id/type"):
        analyze(space_id="s", responses=[],
                questions=[{"id": "q", "type": "bogus"}])
    with pytest.raises(SurveyError, match="options"):
        analyze(space_id="s", responses=[],
                questions=[{"id": "q", "type": "choice"}])
    with pytest.raises(SurveyError, match="min 须小于 max"):
        analyze(space_id="s", responses=[],
                questions=[{"id": "q", "type": "scale", "min": 5,
                            "max": 5}])
    with pytest.raises(SurveyError, match="responses"):
        analyze(space_id="s", questions=[], responses={})
    with pytest.raises(SurveyError, match="min_sample"):
        analyze(space_id="s", questions=[], responses=[], min_sample=0)


def test_choice_scale_text_and_suppression():
    questions = [
        {"id": "c", "type": "choice", "options": ["a", "b", "a"]},
        {"id": "n", "type": "scale", "min": 1, "max": 5},
        {"id": "t", "type": "text"},
        {"id": "few", "type": "choice", "options": ["x"]},
    ]
    responses = [
        {"c": "a", "n": 1, "t": "mail me a@b.co please", "few": "x"},
        {"c": "b", "n": 3, "t": "call +852 9871 8421 now"},
        {"c": "zzz", "n": 9, "t": "  "},
        {"c": "a", "n": "4", "t": "short"},
    ]
    out = analyze(space_id=" s1 ", questions=questions,
                  responses=responses, min_sample=3)
    assert out["space_id"] == "s1"
    assert out["response_count"] == 4
    assert out["questions"]["c"] == {
        "type": "choice", "answered": 4, "suppressed": False,
        "counts": {"a": 2, "b": 1}, "invalid": 1,
        "percents": {"a": 66.7, "b": 33.3}}
    assert out["questions"]["n"] == {
        "type": "scale", "answered": 4, "suppressed": False,
        "count": 2, "invalid": 2, "mean": 2.0, "median": 2.0,
        "min": 1.0, "max": 3.0}
    text = out["questions"]["t"]
    assert text["answered"] == 3
    assert text["suppressed"] is False
    assert "[已脱敏]" in text["samples"][0]
    assert "a@b.co" not in text["samples"][0]
    assert out["questions"]["few"] == {
        "type": "choice", "answered": 1, "suppressed": True}


def test_raw_id_and_type_quirks():
    # Check strips id/type, analysis keys/branches on the raw values:
    # a padded type falls through to the text branch.
    out = analyze(
        space_id="s",
        questions=[{"id": " q ", "type": " choice ",
                    "options": ["a"]}],
        responses=[{" q ": "hello world"}], min_sample=1)
    assert list(out["questions"]) == [" q "]
    assert out["questions"][" q "]["type"] == " choice "
    assert out["questions"][" q "]["samples"] == ["hello world"]


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.survey_analysis_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        analyze(space_id="s", questions=[], responses=[])
