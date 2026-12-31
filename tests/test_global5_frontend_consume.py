"""全球扩展第五批分片C契约测试：设置页消费 OTel tracing 状态。

后端 ``tracing_status()``（OTel 唯一追踪权威）此前只经
``/v1/ready/subsystems`` 与 ``/v1/observability/metrics`` 暴露，
前端零消费（ui2-clean/index.html 与全部 island grep tracing 零命中）。
本批在既有设置>通用 ops 行内真接「链路追踪」一行（不新增一级入口、
不改工作台形态，桌面/手机同一 settings island）：

* adapter ``opsTracing`` 只读 ``/v1/observability/metrics`` 的
  ``tracing`` 块（服务端 require_human_principal 裁定；tracing 是
  全局基础设施状态、无 Space 归属，前端不伪造 Space 字段）；
* 标签按后端布尔实况如实分档（导出中/本地记录/待初始化/
  未启用导出/已禁用/不可用/读取失败），不冒充已导出；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import observability as gateway_observability
from src.gateway.policy import require_human_principal
from src.observability import tracing as otel_tracing

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_tracing_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 设置岛 ops 行：链路追踪 + 机读状态
    assert "链路追踪" in island
    assert "tracingState" in island
    # adapter 单通道读后端 tracing 块
    assert 'request("/v1/observability/metrics")' in page
    assert "opsTracing" in page
    # 如实分档标签齐全，不冒充
    for label in ("导出中", "本地记录", "待初始化", "未启用导出",
                  "已禁用", "不可用", "读取失败"):
        assert label in page, label
    assert "不出网" in page
    # 不新增一级入口：菜单形态未动
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    app = FastAPI()
    app.include_router(gateway_observability.router)
    app.dependency_overrides[require_human_principal] = lambda: object()
    with TestClient(app) as test_client:
        yield test_client


def test_metrics_tracing_block_honest_booleans(client):
    response = client.get("/v1/observability/metrics")
    assert response.status_code == 200, response.text
    tracing = response.json()["tracing"]
    for key in ("available", "provider_configured",
                "endpoint_configured", "sdk_disabled"):
        assert isinstance(tracing[key], bool), key
    # 未设端点如实未配置；不泄端点配置值
    assert tracing["endpoint_configured"] is False
    assert "endpoint" not in tracing
    assert tracing["available"] is otel_tracing._OTEL_AVAILABLE


def test_metrics_tracing_requires_human_principal(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    app = FastAPI()
    app.include_router(gateway_observability.router)
    with TestClient(app, raise_server_exceptions=False) as raw:
        response = raw.get("/v1/observability/metrics")
    # 服务端裁定：无人类主体不给读（401/403 均 fail-closed）
    assert response.status_code in (401, 403), response.text
