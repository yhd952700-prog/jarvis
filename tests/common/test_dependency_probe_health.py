"""依赖缺失健康诚实（2026-12-21 审计 P0-2）负测。

缺核心依赖时：网关模块可 import（懒加载）、指标调用如实报错、
/v1/health 不报 ok 且列明缺失、ready 检查项降级（阻断级参与
503 判定）。用 monkeypatch 模拟缺包，不依赖本机 venv 实际状态。
"""

from __future__ import annotations

import sys

import pytest

from src.common import dependency_probe
from src.common.dependency_probe import dependency_health_check, missing_dependencies


def _hide_modules(monkeypatch, *names):
    # 除隐藏外全报已装：不依赖本机 venv 实际缺哪些包。
    def fake_find_spec(name, package=None):
        if name in names:
            return None
        return object()

    monkeypatch.setattr(dependency_probe.importlib.util, "find_spec", fake_find_spec)


def test_missing_advisory_dependency_degrades_without_blocking(monkeypatch):
    _hide_modules(monkeypatch, "rouge_score")
    missing = missing_dependencies()
    assert [m["package"] for m in missing] == ["rouge-score"]
    check = dependency_health_check()
    assert check["status"] == "degraded"
    assert check["blocks_readiness"] is False
    assert "rouge-score" in check["display_status"]


def test_missing_blocking_dependency_blocks_readiness(monkeypatch):
    _hide_modules(monkeypatch, "casbin", "wcmatch")
    check = dependency_health_check()
    assert check["status"] == "degraded"
    assert check["blocks_readiness"] is True
    assert {m["package"] for m in check["missing"]} == {"pycasbin", "wcmatch"}


def test_all_present_is_healthy(monkeypatch):
    monkeypatch.setattr(
        dependency_probe.importlib.util,
        "find_spec",
        lambda name, package=None: object(),
    )
    assert missing_dependencies() == []
    assert dependency_health_check()["status"] == "healthy"


def test_metrics_import_without_rouge_and_honest_error(monkeypatch):
    """缺 rouge/sacrebleu 时 metrics 模块可 import，调用如实报错不编分。"""
    for name in list(sys.modules):
        if name.startswith(("rouge_score", "sacrebleu")):
            monkeypatch.delitem(sys.modules, name)
    monkeypatch.setitem(sys.modules, "rouge_score", None)
    monkeypatch.setitem(sys.modules, "sacrebleu", None)
    monkeypatch.setitem(sys.modules, "sacrebleu.metrics", None)

    from src.evaluation.metrics import (
        MetricsDependencyUnavailable,
        bleu_score,
        rouge_n,
    )

    with pytest.raises(MetricsDependencyUnavailable):
        bleu_score("hello world", "hello world")
    with pytest.raises(MetricsDependencyUnavailable):
        rouge_n("hello world", "hello world")


def test_path_glob_fail_closed_without_wcmatch(monkeypatch):
    monkeypatch.setitem(sys.modules, "wcmatch", None)
    monkeypatch.setitem(sys.modules, "wcmatch.glob", None)
    from src.common.path_glob import PathGlobUnavailable, protected_path_match

    with pytest.raises(PathGlobUnavailable):
        protected_path_match("data/state.db", ["data"])
    # 无模式/空路径不需判定，不误报
    assert protected_path_match("data/state.db", []) is False
    assert protected_path_match("", ["data"]) is False
