"""be-add 分片B契约：设置页消费 Apprise 告警通知状态（计数-only）。

* adapter 单通道：``opsTracing`` 一次读 ``/v1/observability/metrics``
  的 tracing+notify 两块（该端点 request 在页面中恰好 1 处），不新增
  第二请求面；服务端 require_human_principal 裁定。
* 状态面只报渠道计数/类型/投递分档，绝不摊渠道 URL/主机/凭证。
* 双入口 ui2-clean/ui2-workbench md5 一致；不新增一级入口。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import observability as gateway_observability
from src.gateway.policy import require_human_principal
from src.observability.alerts import notify_channels as nc

ROOT = Path(__file__).resolve().parent.parent
SECRET = "tgram://123456:SECRETTOKEN-xyz@-100123456"


def test_frontend_consumes_notify_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "告警通知" in island
    assert "notifyState" in island
    # adapter 单通道 count 恰好 1
    assert page.count('request("/v1/observability/metrics")') == 1
    assert "opsNotifyView" in page
    for label in ("未配置", "个渠道", "最近投递成功", "最近投递失败",
                  "不摊渠道地址与凭证"):
        assert label in page, label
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
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", SECRET)
    monkeypatch.delenv("JARVIS_ALERT_WEBHOOK", raising=False)
    nc.reset_delivery_state()
    app = FastAPI()
    app.include_router(gateway_observability.router)
    app.dependency_overrides[require_human_principal] = lambda: object()
    with TestClient(app) as test_client:
        yield test_client
    nc.reset_delivery_state()


def test_metrics_notify_block_counts_only(client):
    response = client.get("/v1/observability/metrics")
    assert response.status_code == 200, response.text
    notify = response.json()["notify"]
    assert notify["configured"] is True
    assert notify["channel_count"] == 1
    assert notify["channel_types"] == ["tgram"]
    assert notify["last_delivery_status"] == "never"
    blob = response.text
    for secret in ("SECRETTOKEN", "-100123456", SECRET):
        assert secret not in blob


def test_metrics_notify_unconfigured_honest(client, monkeypatch):
    monkeypatch.delenv("JARVIS_NOTIFY_URLS", raising=False)
    response = client.get("/v1/observability/metrics")
    notify = response.json()["notify"]
    assert notify["configured"] is False
    assert notify["channel_count"] == 0
