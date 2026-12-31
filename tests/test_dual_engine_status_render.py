"""Dual-engine status render core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.status_render import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.status_render as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _payload(**over):
    payload = {
        "service": "jarvis-gateway",
        "version": "9.9.9",
        "uptime_seconds": 90061.9,
        "timestamp": 0,
        "gateway": {"status": "alive", "pid": 42, "uptime_seconds": 61},
        "runners": {"status": "alive", "running": True,
                    "registered_jobs": ["a"], "dead_letters": 0},
        "queue": {"status": "ok", "depth": 2},
        "last_successful_backup": {
            "status": "ok", "timestamp": 0, "backup_id": "b1",
            "size_bytes": 1024, "encrypted": True},
        "disk": {"status": "degraded", "path": "/data",
                 "used_percent": 91.0, "free_bytes": 1, "total_bytes": 2},
        "rate_limit": {"status": "ok", "active_buckets": 3},
        "last_death_report": {"status": "unknown", "reason": "none"},
        "unknown_fields": ["last_death_report"],
    }
    payload.update(over)
    return payload


def test_status_render_through_ts_core(ts_core):
    from src.cli.status_commands import render_status_text

    text = render_status_text(_payload())
    assert "运行时间：1天 1小时 1分" in text
    assert "网关：运行中（pid 42，已运行 1分 1秒）" in text
    assert "最近死亡报告：未知（none）" in text
    assert "未取到数据源的字段：last_death_report" in text
    neg = render_status_text(_payload(uptime_seconds=-1))
    assert "运行时间：-1天 23小时 59分" in neg
    bad = render_status_text(_payload(uptime_seconds="bogus"))
    assert "运行时间：未知" in bad
    with pytest.raises(OverflowError):
        render_status_text(_payload(uptime_seconds=float("inf")))


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.status_render import StatusRenderRefusalError

    with pytest.raises(StatusRenderRefusalError):
        ts_core.call("render", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.status_render as contract
    from src.cli.status_commands import render_status_text

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        render_status_text(_payload())
