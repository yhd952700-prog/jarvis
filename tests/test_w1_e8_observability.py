"""FULLMARKS Step2-Early Wave 1 · E8 可观测收尾锁测试。

后端活体：/v1/system/health 七字段真实测量 + /v1/status 死亡报告
两态。旧 console 源码/dist 级断言已随旧树删除（2026-12-24）。
"""

from __future__ import annotations

import json
import pathlib
import shutil

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app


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


# ─── 后端活体：七字段 + 死亡报告两态 ───────────────────────────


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
