"""Ledger-integrity guards (2026-12-24 fail-open fix).

A deleted/corrupt ledger, an invalid baseline/last score, or a
reasons summary cleared over a regressed run must block the gate,
never degrade to bootstrap no-baseline.
"""
import json
import os

import pytest

from src.evaluation.golden_gate import check_golden_gate
from src.evaluation.golden_regression import (
    GOLDEN_CASES,
    GoldenLedgerError,
    GoldenRegression,
)


def _scorer(metric, output, reference=None, regex=None):
    return {"metric": metric, "value": 1.0, "name": metric,
            "reason": "fake", "engine": "fake"}


def _runner(path):
    return GoldenRegression(store_path=str(path), scorer=_scorer)


def _outputs():
    return {c.id: "ok" for c in GOLDEN_CASES}


def _with_baseline(tmp_path):
    path = tmp_path / "golden.json"
    runner = _runner(path)
    runner.run(_outputs())
    runner.set_baseline()
    return path


def _gate(path, monkeypatch):
    monkeypatch.setenv("JARVIS_GOLDEN_STORE", str(path))
    return check_golden_gate("test")


def test_corrupt_ledger_blocks_not_no_baseline(tmp_path, monkeypatch):
    path = _with_baseline(tmp_path)
    path.write_text("{truncated", encoding="utf-8")
    status = _runner(path).status()
    assert status["blocked"] is True
    assert status["baseline_set"] is True
    assert status["reasons"][0].startswith("ledger_unreadable")
    decision = _gate(path, monkeypatch)
    assert decision.allowed is False
    assert decision.state == "blocked"


def test_deleted_ledger_after_baseline_blocks(tmp_path, monkeypatch):
    path = _with_baseline(tmp_path)
    assert os.path.exists(f"{path}.baseline-set")
    path.unlink()
    status = _runner(path).status()
    assert status["blocked"] is True
    assert status["reasons"] == ["baseline_ledger_missing"]
    assert _gate(path, monkeypatch).allowed is False
    with pytest.raises(GoldenLedgerError):
        _runner(path).run(_outputs())


def test_never_set_ledger_is_bootstrap_no_baseline(tmp_path, monkeypatch):
    path = tmp_path / "golden.json"
    decision = _gate(path, monkeypatch)
    assert decision.allowed is True
    assert decision.state == "no_baseline"


@pytest.mark.parametrize("bad", ["0.9", -1, 1.5, False, None])
def test_invalid_baseline_score_blocks(tmp_path, monkeypatch, bad):
    path = _with_baseline(tmp_path)
    ledger = json.loads(path.read_text(encoding="utf-8"))
    ledger["baseline"]["score"] = bad
    ledger["last_run"]["reasons"] = []
    path.write_text(json.dumps(ledger), encoding="utf-8")
    status = _runner(path).status()
    assert status["blocked"] is True
    assert status["reasons"] == ["ledger_integrity:baseline_invalid"]
    assert _gate(path, monkeypatch).allowed is False


def test_nan_baseline_blocks(tmp_path, monkeypatch):
    path = _with_baseline(tmp_path)
    text = path.read_text(encoding="utf-8").replace(
        '"score": 1.0', '"score": NaN', 1)
    path.write_text(text, encoding="utf-8")
    assert _runner(path).status()["blocked"] is True
    assert _gate(path, monkeypatch).allowed is False


def test_cleared_reasons_over_regressed_run_blocks(tmp_path, monkeypatch):
    path = _with_baseline(tmp_path)
    ledger = json.loads(path.read_text(encoding="utf-8"))
    ledger["last_run"].update(
        {"score": 0.0, "blocked": True, "reasons": []})
    path.write_text(json.dumps(ledger), encoding="utf-8")
    status = _runner(path).status()
    assert status["blocked"] is True
    assert _gate(path, monkeypatch).allowed is False


def test_set_baseline_rejects_forged_eligible(tmp_path):
    path = tmp_path / "golden.json"
    path.write_text(json.dumps({"last_run": {
        "score": 99, "eligible_for_baseline": "false",
        "reasons": [], "per_case": []}}), encoding="utf-8")
    with pytest.raises(ValueError):
        _runner(path).set_baseline()


def test_status_reloads_external_write(tmp_path):
    path = _with_baseline(tmp_path)
    runner = _runner(path)
    ledger = json.loads(path.read_text(encoding="utf-8"))
    ledger["last_run"].update(
        {"score": 0.0, "blocked": True,
         "reasons": ["regression: forged"]})
    path.write_text(json.dumps(ledger), encoding="utf-8")
    assert runner.status()["blocked"] is True


def test_structured_json_case_requires_keys():
    case = next(c for c in GOLDEN_CASES
                if c.id == "structured-json-output")
    assert case.metric == "regex"
    import re
    assert not re.search(case.regex, "123")
    assert not re.search(case.regex, "{}")
    assert re.search(
        case.regex,
        '{"sku": "a", "qty": 2, "unit_price_exw": 1.5}')
