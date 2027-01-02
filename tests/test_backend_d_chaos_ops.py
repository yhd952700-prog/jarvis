"""后端 D 分片 C：故障自愈演练 + 设置运维面五项单通道状态。

演练只在隔离临时目录替身上跑（杀替身子进程/回环断网/阈值模拟
磁盘满/临时库锁），真数据零触碰；报告入 ops 单账本；五项状态
诚实分档，探针失败 count=None 不冒充 0。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import ops_console as ops
from src.ai.ops_console import OpsStateStore
from src.reliability.chaos_drill import SCENARIO_IDS, run_chaos_drill


@pytest.fixture()
def store(tmp_path):
    return OpsStateStore(tmp_path / "ops.json")


def test_chaos_drill_four_scenarios_pass_isolated():
    report = run_chaos_drill()
    assert report["schema"] == "jarvis.chaos-drill/v1"
    assert report["isolated"] is True
    assert report["real_data_touched"] is False
    assert [s["id"] for s in report["scenarios"]] == list(SCENARIO_IDS)
    assert report["counts"] == {"total": 4, "passed": 4, "failed": 0}
    assert report["tier"] == "ready"
    by_id = {s["id"]: s for s in report["scenarios"]}
    assert by_id["process_kill"]["evidence"]["count_after_restart"] == 2
    assert by_id["network_outage"]["evidence"]["recovered"] is True
    assert by_id["disk_full"]["evidence"]["classified_disk_full"] is True
    assert "threshold" in by_id["disk_full"]["evidence"]["simulation"]
    assert by_id["db_lock"]["evidence"]["integrity_check"] == "ok"


def test_drill_report_single_ledger_capped(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    report = ops.run_and_record_chaos_drill(store=store)
    assert store.last_chaos_drill()["drill_id"] == report["drill_id"]
    assert store.chaos_drill_count() == 1
    # chaos-check: only the exact emitted report shape enters the
    # ledger; cap behaviour is proven with valid-shaped reports.
    for i in range(25):
        extra = dict(report, drill_id=f"{i:016x}")
        store.record_chaos_drill(extra)
    assert store.chaos_drill_count() == 20
    assert store.last_chaos_drill()["drill_id"] == f"{24:016x}"


def test_backend_d_status_five_items_honest_tiers(store):
    def boom():
        raise RuntimeError("probe down")

    status = ops.backend_d_status(store=store, probes={"voice": boom})
    assert status["schema"] == "jarvis.backend-d-status/v1"
    assert [i["id"] for i in status["items"]] == [
        "document_generation", "voice", "retention_deletion",
        "cost_anomaly", "chaos_drill"]
    assert status["counts"]["total"] == 5
    assert sum(status["counts"][t] for t in ops.BACKEND_D_TIERS) == 5
    by_id = {i["id"]: i for i in status["items"]}
    # 探针失败：error 档、count=None，绝不冒充 0
    assert by_id["voice"]["tier"] == "error"
    assert by_id["voice"]["count"] is None
    # 未跑演练 / 未配成本监控：如实 not_run / not_configured
    assert by_id["chaos_drill"]["tier"] == "not_run"
    # Global usage ledger may carry earlier-test rows in-shard:
    # not_configured (empty) or degraded (unknown-price rows)
    # are both honest; ready would be the lie (CI 53253024106).
    assert by_id["cost_anomaly"]["tier"] in (
        "not_configured", "degraded")
    for item in status["items"]:
        assert item["tier"] in ops.BACKEND_D_TIERS
        assert item["source"]


def test_backend_d_chaos_tier_after_drill(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    ops.run_and_record_chaos_drill(store=store)
    status = ops.backend_d_status(store=store)
    chaos = [i for i in status["items"] if i["id"] == "chaos_drill"][0]
    assert chaos["tier"] == "ready"
    assert chaos["count"] == 4


def _client(store, root=True):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.ops_console import build_router

    viewer = (GoalViewer(principal="root", subtree=("root",), is_root=True)
              if root else
              GoalViewer(principal="bob", subtree=("bob",)))
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer,
                                    store=store))
    return TestClient(app, raise_server_exceptions=False)


def test_api_status_drill_and_last(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    client = _client(store)
    resp = client.get("/v1/ops/backend-d-status")
    assert resp.status_code == 200
    assert resp.json()["counts"]["total"] == 5
    resp = client.post("/v1/ops/chaos-drill")
    assert resp.status_code == 200
    assert resp.json()["counts"]["passed"] == 4
    resp = client.get("/v1/ops/chaos-drill/last")
    assert resp.status_code == 200
    assert resp.json()["count"] == 1
    assert resp.json()["report"]["real_data_touched"] is False


def test_api_non_owner_refused(store):
    client = _client(store, root=False)
    assert client.get("/v1/ops/backend-d-status").status_code == 403
    assert client.post("/v1/ops/chaos-drill").status_code == 403
    assert client.get("/v1/ops/chaos-drill/last").status_code == 403


def test_frontend_single_channel_no_fake_d_status():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    island = (root / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    host = (root / "ui2-clean/index.html").read_text(encoding="utf-8")
    # 设置岛五行只渲染后端单通道快照，含演练触发
    assert "backendD" in island
    assert "chaos-drill" in island
    # 宿主单通道：一个状态端点 + 一个演练端点
    assert host.count("/v1/ops/backend-d-status") == 1
    assert host.count("/v1/ops/chaos-drill") == 3  # ci-cz: drill POST + opsChaosLast + chaosDrillLast(iface338 E 簇) 三适配器，页面零直写
    # 旧假状态已删：未加载不再冒充“暂无备份/暂无设备”
    assert ':"暂无备份信息"' not in host
    assert ':"暂无已配对设备"' not in host
