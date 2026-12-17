"""E 线 13 状态 API 同步测试：真实网关应用 + 真实令牌。

桌面与手机订阅同一快照/SSE 流：两次独立请求（模拟两端）须拿到
逐字一致的员工状态（含 waiting 内容/blocked 原因/任务层/表现映射）；
断线重连以快照对齐（since_seq 过期标记 resync）。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.avatar_state_adapters import (
    get_avatar_engine,
    notify_dependency_blocked,
    notify_task_queued,
    notify_user_input_required,
    reset_avatar_engine,
)
from src.workbench.store import _reset_workbench_store

PASSWORD = "Avatar-State-Test-Password-123!"


@pytest.fixture
def client(tmp_path, monkeypatch):
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "avatar-state-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("JARVIS_AVATAR_ASSETS_BUNDLED", raising=False)
    monkeypatch.delenv("JARVIS_AVATAR_TELEMETRY_ENABLED", raising=False)
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_workbench_store()
    reset_avatar_engine()
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client
    _reset_workbench_store()
    reset_avatar_engine()


def _headers_and_bot(client):
    registered = client.post(
        "/v1/accounts/register",
        json={"principal": "boss", "password": PASSWORD},
    )
    assert registered.status_code == 200, registered.text
    login = client.post(
        "/v1/auth/login",
        json={"principal": "boss", "secret": PASSWORD},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    created = client.post(
        "/v1/workbench/bots",
        json={"name": "状态 Bot", "job": "研究", "model_id": "model-x"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    bot = created.json()["bot"]
    put = client.put(
        f"/v1/avatar-state/bots/{bot['id']}/avatar-id",
        json={"avatar_id": "jarvis-family-07"}, headers=headers,
    )
    assert put.status_code == 200, put.text
    return headers, bot


def _employee(client, headers, bot_id):
    body = client.get("/v1/avatar-state/snapshot", headers=headers).json()
    mine = [e for e in body["employees"] if e["bot_id"] == bot_id]
    assert len(mine) == 1
    return body, mine[0]


def test_desktop_mobile_same_snapshot_waiting_and_blocked(client):
    headers, bot = _headers_and_bot(client)
    # 入口级注入（新事件真实生产者未接，见 SOURCE_STATUS partial）。
    assert notify_user_input_required(
        bot["id"], "选 A 还是 B？", task_id="t1", run_id="r1") is True
    _body_desktop, desktop = _employee(client, headers, bot["id"])
    _body_mobile, mobile = _employee(client, headers, bot["id"])
    assert desktop == mobile  # 两端同一数据源，逐字一致
    assert desktop["state"] == "waiting_for_input"
    assert desktop["employee_id"] == bot["id"]
    assert desktop["detail"]["prompt"] == "选 A 还是 B？"
    assert desktop["waiting_tasks"][0]["prompt"] == "选 A 还是 B？"
    assert desktop["presentation"]["waiting_prompt"] == "选 A 还是 B？"
    assert desktop["presentation"]["animation_class"] == (
        "mascot-anim-waiting-input")
    assert desktop["presentation"]["reduced_motion_class"] == "mascot-static"
    assert desktop["avatar_asset_url"] is None  # 素材开关默认关

    # 单任务受阻 + 排队任务：员工不标 Blocked，blocked_tasks 可见。
    get_avatar_engine().emit(bot["id"], "user_input.received", task_id="t1")
    assert notify_task_queued(bot["id"], "t-next") is True
    assert notify_dependency_blocked(
        bot["id"], reason="等接口", waiting_on="emp-data",
        task_id="t1") is True
    _body, item = _employee(client, headers, bot["id"])
    assert item["state"] != "blocked"
    assert item["blocked_tasks"][0]["reason"] == "等接口"
    assert item["blocked_tasks"][0]["waiting_on"] == "emp-data"
    assert item["task_states"]["t1"]["status"] == "blocked"
    assert item["task_states"]["t-next"]["status"] == "queued"


def test_config_states_matrix_and_switches_default_off(client):
    headers, _bot = _headers_and_bot(client)
    body = client.get("/v1/avatar-state/config", headers=headers).json()
    assert body["config"]["assets_bundled"] is False
    assert body["config"]["telemetry_enabled"] is False
    states = [item["state"] for item in body["states"]]
    assert len(states) == 13
    assert "waiting_for_input" in states
    assert "blocked" in states
    assert "collaborating" not in states
    matrix = body["presentation_matrix"]
    assert len(matrix) == 14
    assert all(len(states_map) == 13 for states_map in matrix.values())
    sources = {item["source"]: item for item in body["sources"]}
    # waiting/blocked 真实生产者已接通（jarvis 澄清 / employee 依赖 /
    # a2b 缺材料补齐 / collaboration 没模型解除，见
    # test_mascot13_producers.py），不再标 partial。
    connected = [item for item in body["sources"]
                 if item["status"] == "connected"
                 and "user_input.required" in item["events"]
                 and "dependency.resolved" in item["events"]]
    assert connected, sources.keys()
