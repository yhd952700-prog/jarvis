"""FULLMARKS Step2-Early Wave 1 · E8 可观测收尾锁测试。

钉三件事（计划 E8 验收逐字）：
1. 健康栏取 GET /v1/system/health 七字段（源码级）且已发 dist 的
   Workbench 分块与之一致（dist 级）；/v1/metrics 不再是健康栏数据源。
2. 死亡报告可查：GET /v1/status 的 last_death_report 在 ok/unknown 两态
   下均有真实形状；系统状态页源码确有"最近死亡报告"区并读 /v1/status。
3. 后端活体：/v1/system/health 恰好七字段且为真实测量（磁盘数与
   shutil.disk_usage 交叉核对）。

dist 级断言只在重建 promote 之后成立；跑本文件前须已重建。
"""

from __future__ import annotations

import json
import pathlib
import shutil

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
HEALTHBAR = REPO_ROOT / "console-src" / "src" / "components" / "HealthBar.tsx"
DIAGNOSTICS = REPO_ROOT / "console-src" / "src" / "pages" / "SystemDiagnostics.tsx"
CONSOLE = REPO_ROOT / "console"

SEVEN_FIELDS = {
    "cpu_percent",
    "memory_percent",
    "disk_used_percent",
    "disk_free_gb",
    "gateway_status",
    "gateway_port",
    "uptime_seconds",
}


@pytest.fixture
def client():
    with TestClient(get_app()) as test_client:
        yield test_client


def _workbench_chunk() -> str:
    chunks = list((CONSOLE / "assets").glob("Workbench-*.js"))
    assert len(chunks) == 1, f"Workbench chunk 应恰好一个，实得 {[c.name for c in chunks]}"
    return chunks[0].read_text(encoding="utf-8")


def _diagnostics_chunk() -> str:
    chunks = list((CONSOLE / "assets").glob("SystemDiagnostics-*.js"))
    assert len(chunks) == 1, f"SystemDiagnostics chunk 应恰好一个，实得 {[c.name for c in chunks]}"
    return chunks[0].read_text(encoding="utf-8")


# ─── 1. 健康栏源码接线 ─────────────────────────────────────────────


class TestHealthBarSource:
    def test_fetches_system_health_seven_fields(self):
        src = HEALTHBAR.read_text(encoding="utf-8")
        assert 'api("/v1/system/health")' in src
        assert 'api("/v1/metrics")' not in src
        for field in SEVEN_FIELDS:
            assert field in src, field

    def test_sentinel_minus_one_renders_dash(self):
        src = HEALTHBAR.read_text(encoding="utf-8")
        assert "v>=0" in src


# ─── 2. 死亡报告页源码接线 ─────────────────────────────────────────


class TestDeathReportPageSource:
    def test_diagnostics_queries_status_and_renders_death_report(self):
        src = DIAGNOSTICS.read_text(encoding="utf-8")
        assert 'api("/v1/status")' in src
        assert "last_death_report" in src
        assert "最近死亡报告" in src
        assert "暂无死亡报告" in src
        assert "重新查询" in src

    def test_diagnostics_also_dumps_system_health(self):
        src = DIAGNOSTICS.read_text(encoding="utf-8")
        assert "'/v1/system/health'" in src


# ─── 3. 后端活体：七字段 + 死亡报告两态 ───────────────────────────


class TestHealthEndpointLive:
    def test_system_health_shape_and_real_values(self, client, auth_headers):
        response = client.get("/v1/system/health", headers=auth_headers)
        assert response.status_code == 200, response.text
        body = response.json()
        assert set(body.keys()) == SEVEN_FIELDS | {
            "sidecar", "go_engine", "backend_suggest_a"}
        for key in ("sidecar", "go_engine", "backend_suggest_a"):
            assert isinstance(body[key], dict), key
        for key in ("cpu_percent", "memory_percent", "disk_used_percent"):
            assert isinstance(body[key], (int, float)), key
            assert -1.0 <= body[key] <= 100.0, key
        assert body["gateway_status"] in ("ok", "degraded")
        assert isinstance(body["gateway_port"], int)
        assert 1 <= body["gateway_port"] <= 65535
        assert isinstance(body["uptime_seconds"], (int, float))
        assert body["uptime_seconds"] >= 0
        from src.common.engines import data_dir

        usage = shutil.disk_usage(str(data_dir()))
        assert abs(body["disk_free_gb"] - usage.free / (1024 ** 3)) < 0.05
        assert abs(body["disk_used_percent"] - 100.0 * usage.used / usage.total) < 0.2


class TestDeathReportEndpointLive:
    def _write_state(self, state_dir, name, last_death_report):
        state_dir = pathlib.Path(state_dir)
        state_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "name": name,
            "state": "stopped",
            "last_death_report": last_death_report,
        }
        (state_dir / f"{name}.json").write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )

    def test_status_death_report_ok_when_report_seeded(
        self, client, auth_headers, tmp_path, monkeypatch
    ):
        from src.observability.death_report import build_report, write_report

        report = build_report(
            kind="worker",
            name="jarvis-worker",
            pid=4242,
            died_at="2026-12-08T10:00:00Z",
            signal_number=9,
        )
        report_path = write_report(tmp_path / "reports", report)
        self._write_state(tmp_path / "state", "jarvis-worker", str(report_path))
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(tmp_path / "state"))
        response = client.get("/v1/status", headers=auth_headers)
        assert response.status_code == 200, response.text
        death = response.json()["last_death_report"]
        assert death["status"] == "ok"
        assert death["name"] == "jarvis-worker"
        assert death["pid"] == 4242
        assert death["died_at"] == "2026-12-08T10:00:00Z"
        assert death["diagnosis"]["cause"]
        assert isinstance(death["diagnosis"]["located"], bool)

    def test_status_death_report_unknown_without_reports(
        self, client, auth_headers, tmp_path, monkeypatch
    ):
        monkeypatch.setenv(
            "JARVIS_SUPERVISOR_STATE_DIR", str(tmp_path / "no-such-state-dir")
        )
        response = client.get("/v1/status", headers=auth_headers)
        assert response.status_code == 200, response.text
        death = response.json()["last_death_report"]
        assert death["status"] == "unknown"
        assert death.get("reason")


# ─── 4. 已发 dist 分块 ─────────────────────────────────────────────


class TestShippedDistChunks:
    def test_workbench_chunk_uses_system_health(self):
        text = _workbench_chunk()
        assert '"/v1/system/health"' in text
        for fragment in ("cpu_percent", "memory_percent", "disk_used_percent", "gateway_status"):
            assert fragment in text, fragment
        assert '"/v1/metrics"' not in text
        assert "wb-health-bar" in text

    def test_diagnostics_chunk_wires_death_report(self):
        text = _diagnostics_chunk()
        assert '"/v1/status"' in text
        assert "last_death_report" in text
        assert "最近死亡报告" in text
        assert "暂无死亡报告" in text
