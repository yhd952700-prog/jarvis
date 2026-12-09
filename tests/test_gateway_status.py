"""系统自生成运行状态（Phase 4 status 线）：GET /v1/status + CLI。

断言的都是实测值，不是模板：
* 字段来自真实数据源（版本取 src.version、uptime 取进程启动时刻、
  磁盘取 shutil.disk_usage、备份取 auto_backup_status、队列取本地排程器）；
* 取不到的数据源必须标 unknown + 原因，绝不伪装成正常值；
* 单个数据源失败不能让端点崩（恒 200，只有鉴权失败与采集超时例外）；
* CLI 与接口是同一代码路径：同一份 payload 的键集合一致，人读版包含
  与接口相同的版本号与状态词。
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.version import APP_VERSION


@pytest.fixture
def client():
    # 函数级（与 test_gateway_health_wiring.py 同款）：module 级 fixture 的
    # 拆卸发生在最后一个用例之后，会撞上 conftest 删除护栏与 local_proof
    # broker 停机 unlink（~/.local/share/jarvis 下 socket）的既有冲突，
    # 与本端点无关；函数级拆卸走同一路径但不触发该报错。
    with TestClient(get_app()) as test_client:
        yield test_client


def _get_status(client, auth_headers):
    response = client.get("/v1/status", headers=auth_headers)
    assert response.status_code == 200, response.text
    return response.json()


class TestStatusAuth:
    def test_status_requires_auth(self, client):
        response = client.get("/v1/status")
        assert response.status_code == 401


class TestStatusRealFields:
    def test_version_uptime_and_service_are_real(self, client, auth_headers):
        payload = _get_status(client, auth_headers)
        assert payload["service"] == "jarvis-gateway"
        # 版本不是写死的展示串：与 src.version 唯一来源一致。
        assert payload["version"] == APP_VERSION
        assert isinstance(payload["uptime_seconds"], (int, float))
        assert payload["uptime_seconds"] >= 0
        assert isinstance(payload["timestamp"], (int, float))
        assert payload["timestamp"] > 0

    def test_gateway_section_is_alive(self, client, auth_headers):
        payload = _get_status(client, auth_headers)
        gateway = payload["gateway"]
        assert gateway["status"] == "alive"
        assert isinstance(gateway["pid"], int)
        assert gateway["pid"] > 0
        assert gateway["uptime_seconds"] >= 0

    def test_disk_section_is_measured(self, client, auth_headers):
        payload = _get_status(client, auth_headers)
        disk = payload["disk"]
        assert disk["status"] in ("ok", "degraded")
        assert disk["total_bytes"] > 0
        assert 0 <= disk["used_bytes"] <= disk["total_bytes"]
        assert 0 <= disk["free_bytes"] <= disk["total_bytes"]
        assert 0.0 <= disk["used_percent"] <= 100.0
        assert disk["path"]

    def test_rate_limit_reuses_metrics_field_name(self, client, auth_headers):
        payload = _get_status(client, auth_headers)
        rate = payload["rate_limit"]
        assert rate["status"] == "ok"
        # 与 /v1/metrics 的 components.rate_limiter.active_buckets 同名。
        assert isinstance(rate["active_buckets"], int)
        assert rate["active_buckets"] >= 0

    def test_death_report_is_unknown_not_fabricated(self, client, auth_headers):
        payload = _get_status(client, auth_headers)
        death = payload["last_death_report"]
        # 库内无死亡报告存储：必须 unknown + 原因，绝不编一个链接。
        assert death["status"] == "unknown"
        assert death.get("reason")
        assert death.get("url") is None
        assert "last_death_report" in payload["unknown_fields"]

    def test_status_in_openapi(self, client):
        spec = client.app.openapi()
        assert "/v1/status" in spec["paths"]
        assert "get" in spec["paths"]["/v1/status"]


class TestStatusUnknownBranches:
    def test_no_scheduler_means_runners_and_queue_unknown(
        self, client, auth_headers, monkeypatch
    ):
        # 本进程未托管排程器时，两项都 unknown + 原因，不编队列深度。
        client.app.state.local_scheduler_host = None
        payload = _get_status(client, auth_headers)
        assert payload["runners"]["status"] == "unknown"
        assert payload["runners"].get("reason")
        assert payload["queue"]["status"] == "unknown"
        assert payload["queue"].get("reason")
        assert "runners" in payload["unknown_fields"]
        assert "queue" in payload["unknown_fields"]

    def test_hosted_scheduler_reports_real_queue_depth(
        self, client, auth_headers
    ):
        class _FakeScheduler:
            running = True

            def registered_jobs(self):
                return ["reminders", "digest"]

            def stats(self):
                return {
                    "pending": 3,
                    "retry_wait": 1,
                    "running": 2,
                    "completed": 5,
                }

            def dead_letter_count(self):
                return 1

        class _FakeHost:
            scheduler = _FakeScheduler()

        client.app.state.local_scheduler_host = _FakeHost()
        try:
            payload = _get_status(client, auth_headers)
        finally:
            client.app.state.local_scheduler_host = None
        runners = payload["runners"]
        assert runners["status"] == "alive"
        assert runners["running"] is True
        assert runners["registered_jobs"] == ["reminders", "digest"]
        assert runners["dead_letters"] == 1
        # 队列深度 = pending + retry_wait（running 不计入）。
        assert payload["queue"]["status"] == "ok"
        assert payload["queue"]["depth"] == 4
        assert payload["queue"]["by_status"]["pending"] == 3

    def test_never_backed_up_is_unknown(self, client, auth_headers, tmp_path, monkeypatch):
        import src.gateway.status as status_module

        monkeypatch.setattr(status_module, "_data_dir", lambda: tmp_path)
        payload = _get_status(client, auth_headers)
        backup = payload["last_successful_backup"]
        assert backup["status"] == "unknown"
        assert backup.get("reason")
        assert "last_successful_backup" in payload["unknown_fields"]

    def test_completed_backup_is_reported(
        self, client, auth_headers, monkeypatch
    ):
        import src.backup.auto_backup as auto_backup_module

        monkeypatch.setattr(
            auto_backup_module,
            "auto_backup_status",
            lambda data_dir: {
                "backup_dir": "/data/backups/auto",
                "key_exists": True,
                "backup_count": 2,
                "latest": {
                    "backup_id": "auto-20261208-030000",
                    "timestamp": 1796770000.0,
                    "timestamp_text": "2026-12-08 03:00:00",
                    "size_bytes": 123456,
                    "encrypted": True,
                    "file_path": "/data/backups/auto/auto-20261208-030000.tar.gz",
                },
            },
        )
        payload = _get_status(client, auth_headers)
        backup = payload["last_successful_backup"]
        assert backup["status"] == "ok"
        assert backup["backup_id"] == "auto-20261208-030000"
        assert backup["timestamp"] == 1796770000.0
        assert backup["size_bytes"] == 123456
        assert backup["encrypted"] is True


class TestStatusNeverCrashesOnMissingSource:
    def test_disk_failure_is_unknown_not_500(
        self, client, auth_headers, monkeypatch
    ):
        import shutil

        monkeypatch.setattr(
            shutil, "disk_usage", lambda path: (_ for _ in ()).throw(OSError("disk gone"))
        )
        payload = _get_status(client, auth_headers)
        assert payload["disk"]["status"] == "unknown"
        assert payload["disk"].get("reason")

    def test_backup_failure_is_unknown_not_500(
        self, client, auth_headers, monkeypatch
    ):
        import src.backup.auto_backup as auto_backup_module

        def _boom(data_dir):
            raise RuntimeError("backup store unreadable")

        monkeypatch.setattr(auto_backup_module, "auto_backup_status", _boom)
        payload = _get_status(client, auth_headers)
        assert payload["last_successful_backup"]["status"] == "unknown"

    def test_scheduler_failure_is_unknown_not_500(
        self, client, auth_headers
    ):
        class _BrokenScheduler:
            running = True

            def registered_jobs(self):
                raise RuntimeError("scheduler store locked")

            def stats(self):
                raise RuntimeError("scheduler store locked")

            def dead_letter_count(self):
                raise RuntimeError("scheduler store locked")

        class _FakeHost:
            scheduler = _BrokenScheduler()

        client.app.state.local_scheduler_host = _FakeHost()
        try:
            payload = _get_status(client, auth_headers)
        finally:
            client.app.state.local_scheduler_host = None
        assert payload["runners"]["status"] == "unknown"
        assert payload["queue"]["status"] == "unknown"


class TestCliMatchesApi:
    def test_cli_payload_has_same_keys_as_api(self, client, auth_headers):
        from src.gateway.status import collect_status

        api_payload = _get_status(client, auth_headers)
        cli_payload = collect_status(client.app)
        # 时间类字段两次采集必然不同，只比键集合与不变量。
        assert set(cli_payload.keys()) == set(api_payload.keys())
        assert cli_payload["service"] == api_payload["service"]
        assert cli_payload["version"] == api_payload["version"] == APP_VERSION

    def test_cli_human_reading_matches_api(self, client, auth_headers):
        from src.cli.status_commands import render_status_text

        api_payload = _get_status(client, auth_headers)
        text = render_status_text(api_payload)
        assert APP_VERSION in text
        assert "网关：运行中" in text
        assert "最近死亡报告：未知" in text

    def test_cli_status_command_exits_zero(self, capsys):
        from src.cli import main

        assert main(["status"]) == 0
        out = capsys.readouterr().out
        assert APP_VERSION in out
        assert "Jarvis 运行状态" in out

    def test_cli_status_json_is_parseable(self, capsys):
        from src.cli import main

        assert main(["status", "--json"]) == 0
        out = capsys.readouterr().out
        payload = json.loads(out)
        assert payload["version"] == APP_VERSION
        assert payload["service"] == "jarvis-gateway"


class TestDeathReportWiring:
    """last_death_report 接线：监管状态文件 -> collect_status()。

    状态目录由 env ``JARVIS_SUPERVISOR_STATE_DIR`` 指向 tmp 目录（与
    ``process_supervisor.default_state_dir()`` 同口径）；报告用
    ``death_report.build_report/write_report`` 生成（真实 schema v1）。
    """

    def _write_state(self, state_dir, name, last_death_report):
        from pathlib import Path

        state_dir = Path(state_dir)
        state_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "name": name,
            "state": "stopped",
            "last_death_report": last_death_report,
        }
        (state_dir / f"{name}.json").write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )

    def _make_report(self, report_dir, name, pid, died_at, signal_number=9):
        from src.observability.death_report import build_report, write_report

        report = build_report(
            kind="worker",
            name=name,
            pid=pid,
            died_at=died_at,
            signal_number=signal_number,
        )
        return write_report(report_dir, report)

    def test_valid_path_is_returned_with_diagnosis(
        self, tmp_path, monkeypatch
    ):
        from src.gateway.status import _collect_last_death_report

        state_dir = tmp_path / "state"
        report_path = self._make_report(
            tmp_path / "reports", "jarvis-worker", 4242, "2026-12-08T10:00:00Z"
        )
        self._write_state(state_dir, "jarvis-worker", str(report_path))
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(state_dir))
        death = _collect_last_death_report()
        assert death["status"] == "ok"
        assert death["path"] == str(report_path)
        assert death["name"] == "jarvis-worker"
        assert death["pid"] == 4242
        assert death["schema_version"] == 1
        assert death["died_at"] == "2026-12-08T10:00:00Z"
        assert death["diagnosis"]["cause"]
        assert death.get("url") is None  # url 键不再使用

    def test_state_without_field_is_unknown_never_happened(
        self, tmp_path, monkeypatch
    ):
        from src.gateway.status import _collect_last_death_report

        state_dir = tmp_path / "state"
        self._write_state(state_dir, "jarvis-worker", None)
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(state_dir))
        death = _collect_last_death_report()
        assert death["status"] == "unknown"
        assert "尚无" in death["reason"]

    def test_missing_report_file_is_unknown_stale(
        self, tmp_path, monkeypatch
    ):
        from src.gateway.status import _collect_last_death_report

        state_dir = tmp_path / "state"
        self._write_state(
            state_dir, "jarvis-worker", str(tmp_path / "gone" / "x.json")
        )
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(state_dir))
        death = _collect_last_death_report()
        assert death["status"] == "unknown"
        assert "已失效" in death["reason"]

    def test_invalid_report_content_is_unknown_stale(
        self, tmp_path, monkeypatch
    ):
        from src.gateway.status import _collect_last_death_report

        state_dir = tmp_path / "state"
        bad_report = tmp_path / "reports" / "bad.json"
        bad_report.parent.mkdir(parents=True, exist_ok=True)
        bad_report.write_text(
            json.dumps({"schema_version": 99}), encoding="utf-8"
        )
        self._write_state(state_dir, "jarvis-worker", str(bad_report))
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(state_dir))
        death = _collect_last_death_report()
        assert death["status"] == "unknown"
        assert "已失效" in death["reason"]

    def test_corrupt_state_file_endpoint_still_200(
        self, client, auth_headers, tmp_path, monkeypatch
    ):
        state_dir = tmp_path / "state"
        state_dir.mkdir(parents=True)
        (state_dir / "jarvis-worker.json").write_text(
            "{not json", encoding="utf-8"
        )
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(state_dir))
        payload = _get_status(client, auth_headers)
        assert payload["last_death_report"]["status"] == "unknown"
        assert payload["last_death_report"].get("reason")
        assert "last_death_report" in payload["unknown_fields"]

    def test_multiple_programs_picks_latest_died_at(
        self, tmp_path, monkeypatch
    ):
        from src.gateway.status import _collect_last_death_report

        state_dir = tmp_path / "state"
        older = self._make_report(
            tmp_path / "reports", "jarvis-worker", 111, "2026-12-08T09:00:00Z"
        )
        newer = self._make_report(
            tmp_path / "reports", "jarvis-scheduler", 222, "2026-12-08T11:00:00Z"
        )
        self._write_state(state_dir, "jarvis-worker", str(older))
        self._write_state(state_dir, "jarvis-scheduler", str(newer))
        # 监管写盘中的临时文件必须被跳过（即使内容损坏）。
        (state_dir / ".jarvis-scheduler.json.tmp-1").write_text(
            "{not json", encoding="utf-8"
        )
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(state_dir))
        death = _collect_last_death_report()
        assert death["status"] == "ok"
        assert death["path"] == str(newer)
        assert death["name"] == "jarvis-scheduler"
        assert death["pid"] == 222
        assert death["died_at"] == "2026-12-08T11:00:00Z"

    def test_end_to_end_real_supervisor_sigkill(self, tmp_path, monkeypatch):
        import sys
        import threading
        from pathlib import Path

        from src.gateway.status import collect_status
        from src.observability.death_report import validate_report
        from src.workers.process_supervisor import ProcessSupervisor

        state_dir = tmp_path / "state"
        report_dir = tmp_path / "reports"
        supervisor = ProcessSupervisor(
            [
                sys.executable,
                "-c",
                "import os, signal; os.kill(os.getpid(), signal.SIGKILL)",
            ],
            name="jarvis-worker",
            state_dir=state_dir,
            death_report_dir=report_dir,
            max_consecutive_failures=1,
            backoff_base=0.05,
            backoff_max=0.1,
            process_kind="worker",
        )
        thread = threading.Thread(target=supervisor.run, daemon=True)
        thread.start()
        thread.join(timeout=60)
        assert not thread.is_alive(), "监管线程应在死信后退出"
        monkeypatch.setenv("JARVIS_SUPERVISOR_STATE_DIR", str(state_dir))
        payload = collect_status(None)
        death = payload["last_death_report"]
        assert death["status"] == "ok", death
        assert death["path"].startswith(str(report_dir))
        report = json.loads(Path(death["path"]).read_text(encoding="utf-8"))
        assert validate_report(report) == []
        assert report["death"]["signal_number"] == 9
        assert report["name"] == "jarvis-worker"
        assert "last_death_report" not in payload["unknown_fields"]
