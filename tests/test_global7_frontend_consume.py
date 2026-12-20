"""全球扩展第七批分片C契约测试：设置页消费子系统就绪面。

后端 ``/v1/ready/subsystems``（14 内核逐条就绪：healthy/degraded/
unavailable + 中文 display_name/status_label/user_message，服务端
require_human_principal 裁定；有 unavailable 时 HTTP 503 且报告体
即实况）此前前端零消费（ui2-clean grep ready/subsystems 零命中），
子系统降级/不可用对用户不可见。本批在既有设置>通用>系统 ops 行内
真接「子系统」一行（不新增一级入口、不改工作台形态，桌面/手机
同一 settings island）：

* adapter ``opsSubsystems`` 单通道读 ``/v1/ready/subsystems``，
  503 带 subsystems 报告时把报告当实况返回（不是读取失败），
  其余错误照常抛、宿主如实标读取失败；
* 文案按后端 counts 如实分档（全部正常/有降级/有不可用/读取
  失败），需关注项只列后端 display_name+status_label，不呈现
  technical_detail/原始 error，不伪造 Space 字段（全局基础设施）；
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
from src.observability.production import SubsystemReport, SubsystemStatus

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_subsystems_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 设置岛 ops 行：子系统 + 机读状态
    assert "子系统" in island
    assert "subsystemsState" in island
    # adapter 单通道读后端就绪面，503 报告当实况
    assert 'request("/v1/ready/subsystems")' in page
    assert "opsSubsystems" in page
    assert "e.body.subsystems" in page
    # 如实分档标签齐全，不冒充全正常
    for label in ("全部正常", "有降级", "有不可用", "读取失败",
                  "降级不阻断运行", "需关注"):
        assert label in page, label
    # 只呈现后端中文名/状态，不摊技术细节
    assert "display_name" in page
    assert "status_label" in page
    # 不新增一级入口：菜单形态未动
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def _app(monkeypatch, report):
    monkeypatch.setattr(
        gateway_observability, "check_subsystems", lambda: report)
    app = FastAPI()
    app.include_router(gateway_observability.router)
    app.dependency_overrides[require_human_principal] = lambda: object()
    return app


def test_subsystems_ready_shape(monkeypatch):
    report = SubsystemReport([
        SubsystemStatus("memory", "healthy", {}),
        SubsystemStatus("workflow", "degraded", {"stats": "error"}),
    ])
    with TestClient(_app(monkeypatch, report)) as client:
        response = client.get("/v1/ready/subsystems")
    # degraded 不阻断：200，counts 如实
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ready"
    assert body["total"] == 2
    assert body["counts"] == {
        "healthy": 1, "degraded": 1, "unavailable": 0}
    for sub in body["subsystems"]:
        assert sub["display_name"]
        assert sub["status_label"]
        assert sub["user_message"]


def test_subsystems_unavailable_503_carries_report(monkeypatch):
    report = SubsystemReport([
        SubsystemStatus("memory", "healthy", {}),
        SubsystemStatus("workflow", "unavailable",
                        {"stage": "import", "error": "boom"}),
    ])
    with TestClient(_app(monkeypatch, report)) as client:
        response = client.get("/v1/ready/subsystems")
    # 前端 opsSubsystems 依赖此契约：503 体即完整报告
    assert response.status_code == 503, response.text
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["counts"]["unavailable"] == 1
    assert isinstance(body["subsystems"], list)


def test_subsystems_requires_human_principal(monkeypatch):
    report = SubsystemReport([SubsystemStatus("memory", "healthy", {})])
    monkeypatch.setattr(
        gateway_observability, "check_subsystems", lambda: report)
    app = FastAPI()
    app.include_router(gateway_observability.router)
    with TestClient(app, raise_server_exceptions=False) as raw:
        response = raw.get("/v1/ready/subsystems")
    # 服务端裁定：无人类主体不给读（401/403 均 fail-closed）
    assert response.status_code in (401, 403), response.text
