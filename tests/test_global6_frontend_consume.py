"""全球扩展第六批分片C契约测试：设置页消费日志保留面。

后端 ``/v1/settings/logs``（structlog/日志面：占用、保留天数/总量
上限、env_override、立即清理）此前前端零消费（ui2-clean grep
settings/logs、retention_days 零命中），尽管端点 docstring 明示
「让用户在设置页看得见、改得了、能立即清理」。本批在既有
设置>通用>系统 ops 行内真接「日志」一行（不新增一级入口、不改
工作台形态，桌面/手机同一 settings island）：

* adapter ``opsLogs``/``opsLogsSave``/``opsLogsPrune`` 单通道读写
  ``/v1/settings/logs``（服务端 _require_settings_owner 裁定：
  成员可读、写仅根账号，前端不伪造权限）；
* 文案按后端实况如实分档（占用/保留/环境变量锁定/读取失败），
  env_override 时明示改了不生效并禁用对应输入；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import log_settings

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_log_settings_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 设置岛 ops 行：日志 + 机读状态 + 保存/清理动作
    assert "日志" in island
    assert "logsState" in island
    assert "立即清理" in island
    assert "保存保留" in island
    # adapter 单通道读后端日志面
    assert 'request("/v1/settings/logs")' in page
    assert "opsLogs" in page
    assert "opsLogsSave" in page
    assert "opsLogsPrune" in page
    # 如实分档标签齐全，不冒充
    for label in ("环境变量锁定", "读取失败", "不按天清理",
                  "不按总量清理", "改了不生效"):
        assert label in page, label
    # 不新增一级入口：菜单形态未动
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_log_settings_state_shape_no_paths(monkeypatch):
    monkeypatch.delenv("JARVIS_LOG_RETENTION_DAYS", raising=False)
    monkeypatch.delenv("JARVIS_LOG_RETENTION_BYTES", raising=False)
    app = FastAPI()
    app.include_router(log_settings.router)
    with TestClient(app) as client:
        response = client.get("/v1/settings/logs")
    assert response.status_code == 200, response.text
    body = response.json()
    for key in ("total_bytes", "active_bytes", "backup_bytes",
                "active_count", "backup_count", "retention_days",
                "max_total_bytes", "env_override", "note"):
        assert key in body, key
    # 不回传绝对路径
    assert "log_dir" not in body
    assert isinstance(body["retention_days"], int)
    assert isinstance(body["max_total_bytes"], int)
    assert body["env_override"] == {
        "retention_days": False, "max_total_bytes": False}


def test_log_settings_env_override_honest(monkeypatch):
    monkeypatch.setenv("JARVIS_LOG_RETENTION_DAYS", "30")
    app = FastAPI()
    app.include_router(log_settings.router)
    with TestClient(app) as client:
        body = client.get("/v1/settings/logs").json()
    assert body["retention_days"] == 30
    assert body["env_override"]["retention_days"] is True
