"""sample-check-b guards: survey text sample redaction (20261228).

The dataset-sample tests that lived here tested src/datasets, truly
deleted in repay4; they were removed in repay4-next21. The live
survey redaction guard remains.
"""
from src.data_ops.survey_analysis import _redact

TOK = "a" * 24


def test_survey_text_sample_secret_redacted():
    out = _redact("mail a@b.co token ghp_" + TOK)
    assert "ghp_" not in out and TOK not in out
    assert "[已脱敏]" in out and "a@b.co" not in out
    assert _redact("hello world") == "hello world"
