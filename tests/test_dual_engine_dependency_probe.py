"""Dual-engine 246A: dependency probe judgement TS sole authority."""
from __future__ import annotations

import importlib.util

import pytest

from src.common import dependency_probe as mod
from src.dual_engine.dependency_probe_judgement import build_request


def test_contract_shape():
    request = build_request("dependency_probe", "global_legacy",
                            {"phase": "probe"})
    assert request["method"] == "dependency_probe"
    assert request["space_id"] == "global_legacy"


def _specs(monkeypatch, outcomes):
    def find_spec(module):
        outcome = outcomes[module]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome
    monkeypatch.setattr(importlib.util, "find_spec", find_spec)


def test_missing_and_swallowed(monkeypatch):
    _specs(monkeypatch, {
        "casbin": object(),
        "wcmatch": None,
        "rouge_score": ImportError("no rouge"),
        "sacrebleu": ValueError("bad parent"),
        "tantivy": object(),
    })
    missing = mod.missing_dependencies()
    assert [item["module"] for item in missing] == [
        "wcmatch", "rouge_score", "sacrebleu"]
    assert missing[0]["blocks_readiness"] is True
    assert missing[1]["blocks_readiness"] is False


def test_other_errors_propagate(monkeypatch):
    _specs(monkeypatch, {
        "casbin": RuntimeError("evil find_spec"),
        "wcmatch": object(),
        "rouge_score": object(),
        "sacrebleu": object(),
        "tantivy": object(),
    })
    with pytest.raises(RuntimeError, match="evil find_spec"):
        mod.missing_dependencies()


def test_health_healthy_and_degraded(monkeypatch):
    _specs(monkeypatch, {name: object() for name in (
        "casbin", "wcmatch", "rouge_score", "sacrebleu", "tantivy")})
    healthy = mod.dependency_health_check()
    assert healthy["status"] == "healthy"
    assert healthy["missing"] == []
    assert "blocks_readiness" not in healthy

    _specs(monkeypatch, {
        "casbin": object(),
        "wcmatch": object(),
        "rouge_score": None,
        "sacrebleu": None,
        "tantivy": object(),
    })
    degraded = mod.dependency_health_check()
    assert degraded["status"] == "degraded"
    assert degraded["blocks_readiness"] is False
    assert degraded["display_status"] == "缺少运行依赖：rouge-score、sacrebleu"
    assert "2 个核心运行依赖" in degraded["user_message"]

    _specs(monkeypatch, {
        "casbin": None,
        "wcmatch": object(),
        "rouge_score": object(),
        "sacrebleu": object(),
        "tantivy": object(),
    })
    blocking = mod.dependency_health_check()
    assert blocking["blocks_readiness"] is True
    assert blocking["display_status"] == "缺少运行依赖：pycasbin"
