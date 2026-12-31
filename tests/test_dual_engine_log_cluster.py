"""Dual-engine 115A: log cluster judgement TS sole authority."""
from __future__ import annotations

import pytest


def test_analyze_branches():
    from src.tech_ops import log_analysis

    out = log_analysis.analyze("sp-a", [
        "2026-12-21T01:00:00 ERROR worker failed id=123",
        "2026-12-21T01:01:00 ERROR worker failed id=987",
        "2026-12-21T01:02:00 WARN worker slow",
        '{"level":"weird","message":"odd level","space_id":"sp-a"}',
        '{"level":"ERROR","message":"theirs","space_id":"sp-b"}',
        "",
    ])
    assert out["space_id"] == "sp-a"
    assert out["total"] == 4
    assert out["dropped_cross_space"] == 1
    assert out["levels"] == {"ERROR": 2, "WARNING": 1, "INFO": 1}
    assert out["error_count"] == 2
    assert out["error_rate"] == 0.5
    assert out["truncated"] is False
    assert out["cluster_total"] == len(out["clusters"]) == 3
    top = out["clusters"][0]
    assert top["count"] == 2
    assert "worker failed" in top["signature"]
    assert top["first_ts"] == "2026-12-21T01:00:00"
    assert top["last_ts"] == "2026-12-21T01:01:00"
    assert "theirs" not in str(out["clusters"])


def test_analyze_caps_and_requires_space():
    from src.tech_ops import log_analysis

    with pytest.raises(log_analysis.LogAnalysisError):
        log_analysis.analyze("", ["ERROR x"])
    out = log_analysis.analyze("sp-a", ["INFO hi"] * 6000)
    assert out["truncated"] is True
    assert out["total"] == 5000


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.log_cluster as contract
    from src.tech_ops import log_analysis

    def _down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(RuntimeError, match="core down"):
        log_analysis.analyze("sp-a", ["ERROR x"])
