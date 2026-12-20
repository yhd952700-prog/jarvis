"""全球扩展第八批分片C契约测试：设置页消费排程队列面。

全球候选 APScheduler 维持暂不采用（LocalScheduler DB 租约 +
croniter 为唯一调度权威），但该权威的运行面——本地排程器
running/by_status/dead_letters 与队列深度——此前前端零消费
（ui2-clean grep /v1/status、死信均零命中），作业重试耗尽进
死信对用户不可见。后端 ``/v1/status`` runners+queue 节已备
（require_human_principal 服务端裁定，未托管如实 unknown）。
本批在既有设置>通用>系统 ops 行内真接「排程队列」一行
（不新增一级入口、不改工作台形态，桌面/手机同一 island）：

* adapter ``opsScheduler`` 单通道读 ``/v1/status`` 的
  runners+queue 节，不另开第二通道、不呈现 pid/db_path 等
  技术字段；
* 文案按后端实况如实分档（运行中/有死信/已停止/未托管/
  读取失败），未托管不以 0 冒充队列为空；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.policy import require_human_principal
from src.gateway.status import collect_status, status_router

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_scheduler_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "排程队列" in island
    assert "schedulerState" in island
    assert 'request("/v1/status")' in page
    assert "opsScheduler" in page
    for label in ("运行中", "有死信", "已停止", "未托管", "读取失败",
                  "死信为重试耗尽的作业", "不以 0 冒充"):
        assert label in page, label
    # 只呈现计数，不摊注册作业名单/技术字段
    assert "registered_jobs.length" in page
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def _fake_app(scheduler):
    host = SimpleNamespace(scheduler=scheduler)
    return SimpleNamespace(state=SimpleNamespace(
        local_scheduler_host=host))


def test_status_runners_queue_shape_with_dead_letters():
    class _Scheduler:
        running = True

        def registered_jobs(self):
            return ["reminders", "digest"]

        def stats(self):
            return {"pending": 3, "retry_wait": 1, "running": 2,
                    "completed": 5, "dead": 1}

        def dead_letter_count(self):
            return 1

    payload = collect_status(_fake_app(_Scheduler()))
    runners = payload["runners"]
    assert runners["status"] == "alive"
    assert runners["running"] is True
    assert runners["dead_letters"] == 1
    assert payload["queue"]["depth"] == 4
    assert payload["queue"]["by_status"]["pending"] == 3


def test_status_unhosted_is_unknown_not_zero():
    payload = collect_status(_fake_app(None))
    assert payload["runners"]["status"] == "unknown"
    assert payload["queue"]["status"] == "unknown"
    assert "depth" not in payload["queue"]


def test_status_requires_human_principal():
    app = FastAPI()
    app.include_router(status_router)
    with TestClient(app, raise_server_exceptions=False) as raw:
        response = raw.get("/v1/status")
    assert response.status_code in (401, 403), response.text
    app.dependency_overrides[require_human_principal] = lambda: object()
    with TestClient(app) as client:
        response = client.get("/v1/status")
    assert response.status_code == 200, response.text
    assert "runners" in response.json()
    assert "queue" in response.json()
