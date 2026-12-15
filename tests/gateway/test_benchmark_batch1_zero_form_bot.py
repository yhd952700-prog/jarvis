"""四家核心落地批1：零表单一句话建 Bot + 吉祥物启动窗 + 前端入口。

对照 OpenMausBot（New bot 点了立即建成、自动起名、用默认 AI）与
DS Bot（默认值静默应用、吉祥物第一秒在场）：
- 空 body 建 Bot：自动起名「新 Bot」、岗位「通用助手」、默认颜色/形状；
- 一句话 sentence 建 Bot：岗位=一句话、简报进记忆路径不报错；
- 连建两个空 Bot 名字不撞（新 Bot / 新 Bot 2），头像轮换；
- 显式名字/岗位仍按原样（旧表单路径不回归）；
- splash 启动窗含蛋形吉祥物 data URI；Tk 窗口图标 helper 可用；
- 前端源码：点按即建、活动日志入口、侧栏常驻用量、空聊天起步任务。
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import WorkbenchStore

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


@pytest.fixture
def http_env(monkeypatch, store):
    monkeypatch.setattr("src.gateway.workbench.get_workbench_store", lambda: store)
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, store


def test_empty_body_creates_default_bot(http_env, auth_headers):
    client, _ = http_env
    resp = client.post("/v1/workbench/bots", json={}, headers=auth_headers)
    assert resp.status_code == 201, resp.text
    bot = resp.json()["bot"]
    assert bot["name"] == "新 Bot"
    assert bot["job"] == "通用助手"
    assert bot["color"] and bot["shape"]


def test_second_empty_bot_gets_unique_name_and_rotated_avatar(http_env, auth_headers):
    client, _ = http_env
    first = client.post("/v1/workbench/bots", json={}, headers=auth_headers).json()["bot"]
    second = client.post("/v1/workbench/bots", json={}, headers=auth_headers).json()["bot"]
    assert first["name"] == "新 Bot"
    assert second["name"] == "新 Bot 2"
    assert (first["color"], first["shape"]) != (second["color"], second["shape"])


def test_one_sentence_sets_job(http_env, auth_headers):
    client, _ = http_env
    resp = client.post(
        "/v1/workbench/bots",
        json={"sentence": "帮我管账，记每天的开支"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    bot = resp.json()["bot"]
    assert bot["name"] == "新 Bot"
    assert bot["job"] == "帮我管账，记每天的开支"


def test_explicit_name_and_job_unchanged(http_env, auth_headers):
    client, _ = http_env
    resp = client.post(
        "/v1/workbench/bots",
        json={"name": "红茶管家", "job": "泡茶顾问", "color": "#123456", "shape": "star"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    bot = resp.json()["bot"]
    assert bot["name"] == "红茶管家"
    assert bot["job"] == "泡茶顾问"
    assert bot["color"] == "#123456"
    assert bot["shape"] == "star"


def test_splash_page_shows_mascot():
    from src.desktop.native_window import splash_page
    from src.desktop.window_icon import mascot_icon_path

    assert mascot_icon_path() is not None
    html = splash_page()
    assert 'class="mascot"' in html
    assert "data:image/png;base64," in html


def test_apply_window_icon_sets_mascot_ico():
    from src.desktop.window_icon import apply_window_icon

    class FakeRoot:
        icon = None

        def iconbitmap(self, default=None):
            self.icon = default

    root = FakeRoot()
    assert apply_window_icon(root) is True
    assert root.icon and root.icon.endswith("jarvis.ico")


def test_frontend_zero_form_and_visibility_entries():
    workbench = (ROOT / "console-src/src/pages/Workbench.tsx").read_text(encoding="utf-8")
    # 点按即建 + 一句话弹窗 + 详细表单折叠
    assert "instantCreateBot" in workbench
    assert "一句话建 Bot" in workbench
    assert "详细设置（可选）" in workbench
    assert "名称与角色必填" not in workbench
    # 活动日志入口 + 侧栏常驻用量 + 空聊天起步任务
    assert 'href="#/p/TasksAudit">活动日志</a>' in workbench
    assert 'className="wb-rail-usage"><UsageFigure/>' in workbench
    assert 'aria-label="起步任务"' in workbench
    routines = (ROOT / "console-src/src/pages/Routines.tsx").read_text(encoding="utf-8")
    assert "Intl.DateTimeFormat().resolvedOptions().timeZone" in routines
