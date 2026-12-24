"""FULLMARKS Phase 4 — metrics 线：结构化日志 + /v1/metrics + 健康栏接线。

覆盖：
- ``StructuredJsonFormatter``：每行合法 JSON，字段 ts/level/component/event/
  message（人读摘要）齐全；extra 字段透传；脱敏仍生效；不可序列化值不丢日志。
- ``log_event``：关键事件唯一入口；保留属性名作字段名时显性报错。
- 分端点延迟窗：``record_http_request`` 喂数，``http_latency_snapshot``
  给出 count/avg/p50/p95/p99/max；标签有界（路由模板，溢出进 __other__）。
- 进程内计数器：审批决定 / 限流触发。
- ``GET /v1/metrics``：未鉴权 401；鉴权 200 且九段齐全、数值为真；
  计数器与延迟窗在端点上如实反映；进 OpenAPI 且字段名冻结。
- 结构化事件：disk.degraded / memory.flush / rate_limit.triggered /
  approval.decision 四类关键事件确有 JSON 行。
- 健康栏数据源映射：HealthBar.tsx 取 GET /v1/system/health 的七字段
  （FULLMARKS Step2 E8 重钉；Phase 4 曾取 /v1/metrics，源码与已发 dist
  背离，E8 按计划目标句与已发 dist 实态接回七字段端点），取不到时
  显示未知态，不伪造数值；-1.0 哨兵值显示 "—" 而非 -1%。
"""

from __future__ import annotations

import io
import json
import logging
import pathlib
import time
from types import SimpleNamespace
from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.logging_config import StructuredJsonFormatter, log_event
from src.observability.metrics import (
    http_latency_snapshot,
    record_http_request,
    reset_http_latency,
)
from src.gateway.metrics_counters import (
    approval_decision_counts,
    note_approval_decision,
    note_rate_limit_trigger,
    rate_limit_triggered_total,
    reset_metrics_counters,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
# ci-cj: 旧 HealthBar.tsx 已随 console 整删；ui2 等价面是
# host-settings.js opsHealthView（/v1/system/health 七字段）。
HEALTHBAR = REPO_ROOT / "ui2-clean" / "assets" / "host-settings.js"


def _auth_headers() -> Dict[str, str]:
    """真实 bearer 令牌（与网关 require_human_principal 同一签发路径）。"""
    from src.security import get_jwt_handler

    token, _ = get_jwt_handler().create_token(
        subject="test-human", metadata={"kind": "human", "scope": "L0"}
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client():
    with TestClient(get_app()) as test_client:
        yield test_client


class _JsonCapture:
    """把 StructuredJsonFormatter 挂到指定 logger 上，收 JSON 行。"""

    def __init__(self, logger_name: str):
        self.logger = logging.getLogger(logger_name)
        self.buf = io.StringIO()
        self.handler = logging.StreamHandler(self.buf)
        self.handler.setFormatter(StructuredJsonFormatter())
        self.handler.setLevel(logging.DEBUG)
        self._level = self.logger.level

    def __enter__(self):
        self.logger.addHandler(self.handler)
        self.logger.setLevel(logging.DEBUG)
        return self

    def __exit__(self, *exc):
        self.logger.removeHandler(self.handler)
        self.logger.setLevel(self._level)
        return False

    def lines(self):
        out = []
        for raw in self.buf.getvalue().splitlines():
            raw = raw.strip()
            if raw:
                out.append(json.loads(raw))
        return out

    def events(self, name: str):
        return [row for row in self.lines() if row.get("event") == name]


# ─── 1. 结构化日志 formatter ────────────────────────────────────────


class TestStructuredJsonFormatter:
    def test_json_line_has_frozen_fields(self):
        record = logging.LogRecord(
            name="unit.test", level=logging.INFO, pathname="x.py", lineno=1,
            msg="人读摘要 %s", args=("A",), exc_info=None,
        )
        line = StructuredJsonFormatter().format(record)
        row = json.loads(line)
        assert set(row) >= {"ts", "level", "component", "event", "message"}
        assert row["level"] == "INFO"
        assert row["component"] == "unit.test"
        assert row["event"] is None  # 普通日志无事件名，不编一个
        assert row["message"] == "人读摘要 A"

    def test_event_and_extra_fields_pass_through(self):
        logger = logging.getLogger("unit.event")
        with _JsonCapture("unit.event") as cap:
            log_event(logger, "unit.probe", "摘要文本", approval_id="a-1", count=3)
        rows = cap.events("unit.probe")
        assert len(rows) == 1
        row = rows[0]
        assert row["component"] == "unit.event"
        assert row["message"] == "摘要文本"
        assert row["approval_id"] == "a-1"
        assert row["count"] == 3

    def test_unserializable_extra_does_not_drop_the_line(self):
        logger = logging.getLogger("unit.unserializable")

        class Weird:
            def __str__(self):
                return "weird-obj"

        with _JsonCapture("unit.unserializable") as cap:
            log_event(logger, "unit.weird", "摘要", weird=Weird(), plain=1)
        rows = cap.events("unit.weird")
        assert len(rows) == 1
        assert rows[0]["weird"] == "weird-obj"
        assert rows[0]["plain"] == 1

    def test_reserved_field_name_is_rejected(self):
        logger = logging.getLogger("unit.reserved")
        with pytest.raises(ValueError):
            log_event(logger, "unit.bad", "摘要", levelname="撞名")

    def test_redaction_still_applies_inside_json(self):
        # 绝对路径必须被折叠（与 RedactingFormatter 同一口径），不能原样进 JSON。
        from src.common.redaction import redact_log_text

        logger = logging.getLogger("unit.redact")
        suspicious = "C:\\Users\\someone\\secret\\file.txt"
        with _JsonCapture("unit.redact") as cap:
            log_event(logger, "unit.redact", f"路径 {suspicious}")
        row = cap.events("unit.redact")[0]
        assert suspicious not in row["message"]
        assert row["message"] == redact_log_text(f"路径 {suspicious}")

    def test_jsonl_config_declares_structured_channel(self):
        import yaml

        config = yaml.safe_load(
            (REPO_ROOT / "config" / "logging.yaml").read_text(encoding="utf-8")
        )
        assert config["formatters"]["json"]["()"] == (
            "src.logging_config.StructuredJsonFormatter"
        )
        handler = config["handlers"]["structured_file"]
        assert handler["formatter"] == "json"
        assert handler["filename"] == "logs/jarvis.jsonl"
        assert handler["maxBytes"] == 10 * 1024 * 1024
        assert handler["backupCount"] == 5
        assert "structured_file" in config["root"]["handlers"]


# ─── 2. 分端点延迟窗 ────────────────────────────────────────────────


def _scope(template: str) -> Dict[str, Any]:
    return {"route": SimpleNamespace(path=template)}


class TestHttpLatencySnapshot:
    def test_counts_and_percentiles(self):
        reset_http_latency()
        for ms in (10, 20, 30, 40, 50):
            record_http_request("GET", _scope("/v1/chat"), 200, ms / 1000.0)
        record_http_request("GET", _scope("/v1/chat"), 500, 0.060)
        snap = http_latency_snapshot()
        assert snap["total_requests"] == 6
        assert snap["by_status"] == {"2xx": 5, "5xx": 1}
        chat = snap["endpoints"]["/v1/chat"]
        assert chat["count"] == 6
        assert chat["avg_ms"] == pytest.approx(35.0)
        assert chat["p50_ms"] == pytest.approx(40.0)
        assert chat["p95_ms"] == pytest.approx(60.0)
        assert chat["p99_ms"] == pytest.approx(60.0)
        assert chat["max_ms"] == pytest.approx(60.0)

    def test_unmatched_paths_fold_into_one_label(self):
        reset_http_latency()
        record_http_request("GET", {}, 404, 0.005)
        record_http_request("GET", {}, 404, 0.007)
        snap = http_latency_snapshot()
        assert snap["endpoints"]["__unmatched__"]["count"] == 2

    def test_endpoint_cardinality_is_bounded(self):
        reset_http_latency()
        for i in range(1100):
            record_http_request("GET", _scope(f"/v1/fake-{i}"), 200, 0.001)
        snap = http_latency_snapshot()
        assert len(snap["endpoints"]) <= 1001  # 1000 桶 + __other__
        assert snap["endpoints"]["__other__"]["count"] == 100
        assert snap["total_requests"] == 1100


# ─── 3. 进程内计数器 ────────────────────────────────────────────────


class TestMetricsCounters:
    def test_approval_decisions(self):
        reset_metrics_counters()
        note_approval_decision("approved")
        note_approval_decision("approved")
        note_approval_decision("rejected")
        note_approval_decision("bogus")  # 非法值静默丢弃，不计入
        assert approval_decision_counts() == {
            "approved": 2, "rejected": 1, "total_decided": 3,
        }

    def test_rate_limit_triggers(self):
        reset_metrics_counters()
        assert rate_limit_triggered_total() == 0
        note_rate_limit_trigger()
        note_rate_limit_trigger()
        assert rate_limit_triggered_total() == 2


# ─── 4. GET /v1/metrics ────────────────────────────────────────────


class TestMetricsEndpoint:
    def test_requires_auth(self, client):
        assert client.get("/v1/metrics").status_code == 401

    def test_all_sections_present_with_real_values(self, client):
        # 延迟窗是进程内全局态：先清零，避免同进程先跑的用例留下的
        # 假端点占满桶位（真实网关里路由模板数 < 上限，不会发生）。
        reset_http_latency()
        # 先发一个真实请求，让 http 段有据可查。
        assert client.get("/v1/health").status_code == 200
        body = client.get("/v1/metrics", headers=_auth_headers()).json()
        # 旧段保持兼容。
        assert body["service"] == "jarvis-gateway"
        assert 0 <= body["uptime_seconds"] < 86_400
        assert body["components"]["api_key_manager"]["expired_count"] == int(
            body["components"]["api_key_manager"]["by_status"].get("expired", 0)
        )
        # 新段：九段齐全。
        process = body["process"]
        assert process["rss_bytes"] > 0
        assert process["rss_mb"] == pytest.approx(
            process["rss_bytes"] / (1024 * 1024), rel=0.01
        )
        host = body["host"]
        for key in ("cpu_percent", "memory_percent"):
            assert host[key] is None or 0.0 <= host[key] <= 100.0
        http = body["http"]
        assert http["total_requests"] >= 1
        assert "/v1/health" in http["endpoints"]
        assert http["endpoints"]["/v1/health"]["count"] >= 1
        assert http["endpoints"]["/v1/health"]["avg_ms"] > 0
        approvals = body["approvals"]
        assert set(approvals) == {"approved", "rejected", "total_decided"}
        assert approvals["total_decided"] == (
            approvals["approved"] + approvals["rejected"]
        )
        pool = body["export_pool"]
        assert pool["max_workers"] == 2
        assert pool["pending"] >= 0
        assert pool["live_workers"] >= 0
        assert body["rate_limit"]["triggered_total"] >= 0
        assert body["rate_limit"]["active_buckets"] >= 0
        disk = body["disk"]
        assert disk["status"] in ("healthy", "degraded", "unknown")
        assert disk["total_bytes"] >= 0
        assert disk["used_bytes"] >= 0
        assert disk["free_bytes"] >= 0
        if disk["used_percent"] is not None:
            assert 0.0 <= disk["used_percent"] <= 100.0
        watchdog = body["watchdog"]
        assert watchdog["status"] in ("ok", "stalled", "unknown")
        assert watchdog["loop_stall_threshold_seconds"] == pytest.approx(15.0)
        if watchdog["status"] == "ok":
            assert watchdog["loop_last_heartbeat_at"] is not None
            assert watchdog["loop_last_heartbeat_age_seconds"] is not None
            assert watchdog["loop_last_heartbeat_age_seconds"] < 15.0
        assert body["gateway"]["status"] in ("ok", "degraded")

    def test_counters_are_reflected_live(self, client):
        reset_metrics_counters()
        reset_http_latency()
        note_approval_decision("approved")
        note_approval_decision("rejected")
        note_rate_limit_trigger()
        client.get("/v1/health")
        body = client.get("/v1/metrics", headers=_auth_headers()).json()
        assert body["approvals"] == {
            "approved": 1, "rejected": 1, "total_decided": 2,
        }
        assert body["rate_limit"]["triggered_total"] == 1
        assert body["http"]["total_requests"] >= 1
        assert body["http"]["endpoints"]["/v1/health"]["count"] >= 1

    def test_in_openapi_with_frozen_fields(self, client):
        spec = client.app.openapi()
        assert "/v1/metrics" in spec["paths"]
        assert "get" in spec["paths"]["/v1/metrics"]
        schemas = spec["components"]["schemas"]
        assert "MetricsResponse" in schemas
        props = schemas["MetricsResponse"]["properties"]
        for field in (
            "service", "version", "timestamp", "trace_id", "uptime_seconds",
            "process", "host", "http", "approvals", "export_pool",
            "rate_limit", "disk", "watchdog", "gateway", "components",
        ):
            assert field in props, field
        http_props = schemas["_HttpMetrics"]["properties"]
        assert set(http_props) == {"total_requests", "by_status", "endpoints"}
        latency_props = schemas["_EndpointLatencySummary"]["properties"]
        assert set(latency_props) == {
            "count", "avg_ms", "p50_ms", "p95_ms", "p99_ms", "max_ms",
        }


# ─── 5. 结构化事件 ────────────────────────────────────────────────


class TestStructuredEvents:
    def test_disk_degraded_event(self):
        from src.common.disk_pressure import DiskPressureMonitor

        def _fail():
            raise OSError(122, "Disk quota exceeded")

        monitor = DiskPressureMonitor(probe_fn=_fail)
        with _JsonCapture("src.common.disk_pressure") as cap:
            assert monitor.check_once() == "degraded-confirming"
            assert monitor.check_once() == "degraded"
        rows = cap.events("disk.degraded")
        assert len(rows) == 1
        assert rows[0]["level"] == "CRITICAL"
        assert rows[0]["reason"] == "probe_failed"
        assert rows[0]["fail_streak"] == 2
        assert "Disk quota exceeded" in rows[0]["message"]

    def test_disk_recovered_event(self):
        from src.common.disk_pressure import DiskPressureMonitor

        state = {"fail": True}

        def _probe():
            if state["fail"]:
                raise OSError(122, "Disk quota exceeded")

        monitor = DiskPressureMonitor(probe_fn=_probe)
        monitor.check_once()
        monitor.check_once()
        assert monitor.status()["degraded"] is True
        state["fail"] = False
        with _JsonCapture("src.common.disk_pressure") as cap:
            assert monitor.check_once() == "recovering"
            assert monitor.check_once() == "recovered"
        rows = cap.events("disk.recovered")
        assert len(rows) == 1
        assert rows[0]["ok_streak"] == 2

    def test_memory_flush_event(self):
        from src.gateway.memory_watchdog import MemoryWatchdog

        watchdog = MemoryWatchdog(
            warn_bytes=1 * 1024 * 1024,
            flush_bytes=2 * 1024 * 1024,
            restart_bytes=3 * 1024 * 1024,
            rss_fn=lambda: int(2.5 * 1024 * 1024),
        )
        with _JsonCapture("src.gateway.memory_watchdog") as cap:
            assert watchdog.check_once() == "flush"
        rows = cap.events("memory.flush")
        assert len(rows) == 1
        assert rows[0]["rss_mb"] == pytest.approx(2.5)
        assert rows[0]["threshold_mb"] == pytest.approx(2.0)

    def test_rate_limit_triggered_event(self, monkeypatch):
        from src.gateway import rate_limiter

        monkeypatch.setattr(
            rate_limiter,
            "_default_limiter",
            rate_limiter.RateLimiter(default_capacity=1, default_rate=0.001),
        )
        reset_metrics_counters()
        with _JsonCapture("src.gateway.rate_limiter") as cap:
            with TestClient(get_app()) as local_client:
                first = local_client.post("/v1/chat", json={"message": "hi"})
                assert first.status_code in (401, 429)
                second = local_client.post("/v1/chat", json={"message": "hi"})
                assert second.status_code == 429
        rows = cap.events("rate_limit.triggered")
        assert len(rows) == 1
        assert rows[0]["path"] == "/v1/chat"
        assert rows[0]["level"] == "WARNING"
        assert rate_limit_triggered_total() == 1

    def test_approval_decision_event_and_counter(self, tmp_path):
        from src.workflow.definition import (
            builtin_submit_approve_execute_archive,
            normalise_definition,
        )
        from src.workflow.engine import ExecutionBridge, WorkflowRuntime
        from src.workflow.store import WorkflowStore

        class _Bridge(ExecutionBridge):
            def submit_task(self, **kw):
                return {"goal_id": "g", "state": "running"}

            def run_agent(self, **kw):
                return {"goal_id": "g", "state": "completed", "summary": "ok"}

            def notify(self, **kw):
                return {"delivered": ["event"], "message": kw.get("message", "")}

        store = WorkflowStore(str(tmp_path / "workflow_test.db"))
        runtime = WorkflowRuntime(store, _Bridge())
        record = store.create_definition(
            normalise_definition(
                builtin_submit_approve_execute_archive(),
                owner_account_id="root", created_by="root",
            ),
            owner_account_id="root", created_by="root",
        )
        run = runtime.start_run(
            record, inputs={"instruction": "x"}, submitted_by="root",
            owner_account_id="root", background=False,
        )
        approval = store.list_approvals(status="pending")[0]
        reset_metrics_counters()
        with _JsonCapture("src.workflow.engine") as cap:
            runtime.apply_approval_decision(
                approval["approval_id"], decision="approved",
                decided_by="test-approver", comment="ok",
            )
        rows = cap.events("approval.decision")
        assert len(rows) == 1
        assert rows[0]["approval_id"] == approval["approval_id"]
        assert rows[0]["decision"] == "approved"
        # decided_by 用非系统用户名：脱敏会把本机 OS 用户名（如 root）折叠，
        # 事件字段本身仍须原样可查。
        assert rows[0]["decided_by"] == "test-approver"
        assert rows[0]["run_id"] == run["run_id"]
        assert approval_decision_counts()["approved"] == 1


# ─── 6. 健康栏数据源映射（FULLMARKS Step2 E8 重钉）─────────────────
#
# Phase 4（3c307555）曾把 HealthBar 源码改成取 /v1/metrics、dist 未动，
# 致源码与已发 dist（取 /v1/system/health 七字段，2026-12-04 批末关闭
# 348bab49 重建）背离。E8 按计划目标句（B15 后端 GET /v1/system/health
# 七字段已在）与已发 dist 实态，把源码接回七字段端点；/v1/metrics 端点
# 本身与 MetricsResponse 冻结模型不受影响，见 TestMetricsResponseModelFrozen。


class TestHealthBarDataSource:
    def test_fetches_system_health_not_metrics(self):
        src = HEALTHBAR.read_text(encoding="utf-8")
        # ui2 链：host-settings 调 A.systemHealth()，adapter
        # systemHealth 真请求 /v1/system/health（非 /v1/metrics）。
        assert "A.systemHealth()" in src
        assert '"/v1/metrics"' not in src
        host = (REPO_ROOT / "ui2-clean" / "index.html").read_text(
            encoding="utf-8")
        assert 'function systemHealth() { return request("/v1/system/health"); }' in host

    def test_each_slot_maps_to_a_system_health_field(self):
        src = HEALTHBAR.read_text(encoding="utf-8")
        for fragment in (
            "d.cpu_percent",
            "d.memory_percent",
            "d.disk_used_percent",
            "d.gateway_status",
        ):
            assert fragment in src, fragment

    def test_health_bar_consumes_all_seven_fields(self):
        src = HEALTHBAR.read_text(encoding="utf-8")
        for field in (
            "cpu_percent",
            "memory_percent",
            "disk_used_percent",
            "disk_free_gb",
            "gateway_status",
            "gateway_port",
            "uptime_seconds",
        ):
            assert field in src, field

    def test_unknown_state_is_explicit_not_faked(self):
        src = HEALTHBAR.read_text(encoding="utf-8")
        # ui2 口径：读不到明示失败、未返回明示、网关未知回「未知」，
        # 不编数字、不伪装正常（等价于旧「健康检查未就绪」+「—」）。
        assert "读不到系统健康：" in src
        assert "后端未返回系统健康" in src
        assert '(d.gateway_status||"未知")' in src
        assert '"测不到"' in src

    def test_unavailable_sentinel_renders_dash_not_minus_one_percent(self):
        # /v1/system/health 测不到时回 -1.0（哨兵值）：pct() 必须把它当未知，
        # 不许渲染成 -1%。
        src = HEALTHBAR.read_text(encoding="utf-8")
        # ui2 num(): null 或负哨兵一律回 null，pct() 渲染「测不到」。
        assert "function num(v){return v==null||Number(v)<0?null:Number(v)}" in src
        assert 'function pct(v){return v==null?"测不到":v+"%"}' in src


class TestMetricsResponseModelFrozen:
    def test_mapped_fields_exist_in_metrics_response_model(self):
        from src.gateway.health import MetricsResponse

        fields = MetricsResponse.model_fields
        assert {"host", "disk", "gateway"} <= set(fields)
        assert {"cpu_percent", "memory_percent"} <= set(
            fields["host"].annotation.model_fields
        )
        assert "used_percent" in fields["disk"].annotation.model_fields
        assert "status" in fields["gateway"].annotation.model_fields
