"""tracing 状态经 API 可读的契约测试（分片 B 前端接通面）。

设置/诊断面消费的 observability API：``/v1/ready/subsystems`` 与
``/v1/observability/metrics``（人类鉴权 JSON）须带 ``tracing`` 状态，
``/v1/metrics/prometheus``（token 鉴权）须真出 Prometheus 文本。
不改 island 文件；此处只证后端契约真可读、状态与 OTel 权威实况一致
（真 setup in-memory exporter 后 provider_configured 必须为 True）。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import observability as gateway_observability
from src.gateway.policy import require_human_principal
from src.observability import tracing as otel_tracing

pytestmark = pytest.mark.skipif(
    not otel_tracing._OTEL_AVAILABLE,
    reason=f"opentelemetry 未真装包（降级环境）: {otel_tracing._OTEL_IMPORT_ERROR}",
)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    app = FastAPI()
    app.include_router(gateway_observability.router)
    # 人类鉴权本身由 policy 测试覆盖；契约测试只证 tracing 字段可读。
    app.dependency_overrides[require_human_principal] = lambda: object()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def in_memory_exporter():
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    exporter = InMemorySpanExporter()
    provider = otel_tracing.setup_tracing(
        service_name="jarvis-test", span_exporter=exporter
    )
    assert provider is not None
    yield exporter
    otel_tracing.shutdown_tracing()


def test_tracing_status_shape():
    status = otel_tracing.tracing_status()
    assert status["available"] is True
    assert isinstance(status["provider_configured"], bool)
    assert isinstance(status["endpoint_configured"], bool)
    assert status["service_name"]
    # 不泄配置值：无 endpoint 原文键
    assert "endpoint" not in status


def test_subsystems_api_exposes_tracing_status(client, in_memory_exporter):
    response = client.get("/v1/ready/subsystems")
    # 子系统探针在稀疏/部分环境可 503；契约是 body 必带 tracing 实况。
    assert response.status_code in (200, 503), response.text
    body = response.json()
    assert "subsystems" in body
    tracing = body["tracing"]
    assert tracing["available"] is True
    assert tracing["provider_configured"] is True
    assert tracing["provider_type"] == "TracerProvider"
    assert tracing["service_name"]


def test_observability_metrics_api_exposes_tracing_status(
    client, in_memory_exporter
):
    response = client.get("/v1/observability/metrics")
    assert response.status_code == 200, response.text
    body = response.json()
    assert "metrics" in body
    assert body["tracing"]["available"] is True
    assert body["tracing"]["provider_configured"] is True


def test_prometheus_api_serves_text(client, monkeypatch):
    monkeypatch.setenv(gateway_observability.METRICS_TOKEN_ENV, "test-scrape-token")
    response = client.get(
        "/v1/metrics/prometheus",
        headers={"Authorization": "Bearer test-scrape-token"},
    )
    assert response.status_code == 200, response.text
    assert "text/plain" in response.headers["content-type"]
    assert "# HELP" in response.text
    # 无 token fail-closed（既有口径不回归）
    assert client.get("/v1/metrics/prometheus").status_code == 403
