"""V10 G4：B15 宿主健康端点 + B11 每 Bot 模型。

覆盖：
1. ``GET /v1/system/health``：鉴权、返回字段恰好七个、数值为真实测量
   （磁盘数与 ``shutil.disk_usage`` 交叉核对；psutil 缺失时 /proc 回退
   仍给出真值）。
2. 每 Bot 模型：``GET/PUT /v1/employees/{name}/model``（读/写/清除/
   未知模型 404 / 未知员工 404）、落盘 round-trip、名册摘要带 model、
   复制带 model。
3. 聊天回落：无显式 ``model_id`` 时用目标 Bot 的专用模型，显式指定
   优先于 Bot 模型，无 Bot 模型时回落全局默认（``model_id=None``）。
"""
from __future__ import annotations

import shutil
import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch, tmp_path):
    """隔离身份库 + 员工库 + 模型库后启动真实 app。"""
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE", str(tmp_path / "humans.json"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_MODEL_CONFIG_DB", str(tmp_path / "models.sqlite3"))
    monkeypatch.setenv("JARVIS_MODEL_CONFIG_KEY_FILE", str(tmp_path / "model.key"))
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    import src.ai.model_config as model_config_module

    model_config_module.reset_model_config_store()
    # AIStateManager 是进程单例，_employee_store 只建一次：不重置的话，
    # 后面的测试会复用第一个测试的员工库（g4-bot 已存在 → 409）。
    import src.gateway.ai_management as ai_mgmt

    monkeypatch.setattr(ai_mgmt.AIStateManager, "_instance", None)
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _token(roles=None):
    from src.security import get_jwt_handler

    token, _ = get_jwt_handler().create_token(
        subject="g4-admin", roles=roles or [], metadata={"kind": "human"}
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers():
    return _token(roles=["admin"])


@pytest.fixture
def reader_headers():
    return _token()


def _create_mock_model(client, admin_headers, name="g4-mock"):
    response = client.post(
        "/api/v2/model-hub/catalog",
        json={"name": name, "provider": "mock", "model": "mock-model", "timeout": 10},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]


def _create_employee(client, admin_headers, name="g4-bot"):
    response = client.post(
        "/v1/employees", json={"name": name}, headers=admin_headers
    )
    assert response.status_code == 201, response.text
    return response.json()


# --------------------------------------------------------------------------- #
# B15 — GET /v1/system/health
# --------------------------------------------------------------------------- #


def test_system_health_requires_auth(client):
    """未登录 -> 401（与 /api/v2/model-hub/catalog/local 同口径：控制台面）。"""
    assert client.get("/v1/system/health").status_code == 401


def test_system_health_shape_and_real_values(client, reader_headers):
    """字段恰好七个；磁盘数与真实 disk_usage 交叉核对（非写死常量）。"""
    response = client.get("/v1/system/health", headers=reader_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body.keys()) == {
        "cpu_percent",
        "memory_percent",
        "disk_used_percent",
        "disk_free_gb",
        "gateway_status",
        "gateway_port",
        "uptime_seconds",
        # 双引擎 + suggest-a 真状态快照（后增字段，形状钉死不漂移）
        "sidecar",
        "go_engine",
        "backend_suggest_a",
    }
    for key in ("sidecar", "go_engine", "backend_suggest_a"):
        assert isinstance(body[key], dict), key
    for key in ("cpu_percent", "memory_percent", "disk_used_percent"):
        assert isinstance(body[key], (int, float)), key
        assert -1.0 <= body[key] <= 100.0, key
    assert isinstance(body["disk_free_gb"], (int, float))
    assert body["disk_free_gb"] >= 0, "本机磁盘一定有剩余空间，-1 说明测量失败"
    assert body["gateway_status"] in ("ok", "degraded")
    assert isinstance(body["gateway_port"], int)
    assert 1 <= body["gateway_port"] <= 65535
    assert isinstance(body["uptime_seconds"], (int, float))
    assert body["uptime_seconds"] >= 0

    # 真实性交叉核对：磁盘数必须与同一数据目录的 shutil 测量一致。
    from src.common.engines import data_dir

    usage = shutil.disk_usage(str(data_dir()))
    assert abs(body["disk_free_gb"] - usage.free / (1024 ** 3)) < 0.05
    assert abs(body["disk_used_percent"] - 100.0 * usage.used / usage.total) < 0.2
    # CPU/内存是真测量：本机 psutil 路一定能给出 0–100 内的真值。
    assert 0.0 <= body["cpu_percent"] <= 100.0
    assert 0.0 < body["memory_percent"] <= 100.0


def test_system_health_unavailable_without_psutil(client, reader_headers, monkeypatch):
    """psutil 唯一权威缺失时如实报 -1.0，不回落手写解析编数。"""
    monkeypatch.setitem(sys.modules, "psutil", None)
    import src.gateway.system_health as system_health

    monkeypatch.setattr(system_health, "_readiness_cache", {"at": 0.0, "status": "ok"})
    response = client.get("/v1/system/health", headers=reader_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["cpu_percent"] == -1.0
    assert body["memory_percent"] == -1.0


def test_cpu_memory_helper_returns_real_ranges():
    """底层 psutil 采样本身是真测量（非 mock、非常量）。"""
    from src.gateway.system_health import _cpu_memory

    cpu, memory = _cpu_memory()
    assert 0.0 <= cpu <= 100.0
    assert 0.0 < memory <= 100.0


# --------------------------------------------------------------------------- #
# B11 — 每 Bot 模型端点
# --------------------------------------------------------------------------- #


def test_bot_model_get_put_clear_and_404s(client, admin_headers, reader_headers):
    _create_employee(client, admin_headers)
    model_id = _create_mock_model(client, admin_headers)

    # 未设置：null。
    response = client.get("/v1/employees/g4-bot/model", headers=reader_headers)
    assert response.status_code == 200, response.text
    assert response.json() == {"employee": "g4-bot", "model": None}

    # 未知模型：404；未知员工：404。
    response = client.put(
        "/v1/employees/g4-bot/model",
        json={"model_id": "no-such-model"},
        headers=admin_headers,
    )
    assert response.status_code == 404, response.text
    assert client.get("/v1/employees/no-such-bot/model", headers=reader_headers).status_code == 404
    assert (
        client.put(
            "/v1/employees/no-such-bot/model",
            json={"model_id": model_id},
            headers=admin_headers,
        ).status_code
        == 404
    )

    # 设置后读回一致。
    response = client.put(
        "/v1/employees/g4-bot/model",
        json={"model_id": model_id},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json() == {"employee": "g4-bot", "model": model_id}
    assert client.get("/v1/employees/g4-bot/model", headers=reader_headers).json()[
        "model"
    ] == model_id

    # 清除（null）后回到全局默认。
    response = client.put(
        "/v1/employees/g4-bot/model", json={"model_id": None}, headers=admin_headers
    )
    assert response.status_code == 200, response.text
    assert response.json() == {"employee": "g4-bot", "model": None}


def test_bot_model_persists_and_shows_in_roster(client, admin_headers, reader_headers):
    """落盘 round-trip：PUT 后重读库仍在；名册摘要带 model。"""
    _create_employee(client, admin_headers)
    model_id = _create_mock_model(client, admin_headers)
    client.put(
        "/v1/employees/g4-bot/model",
        json={"model_id": model_id},
        headers=admin_headers,
    )

    from src.ai.employee_store import EmployeeStore

    assert EmployeeStore().get_model("g4-bot") == model_id
    summaries = EmployeeStore().list_summaries()
    row = next(item for item in summaries if item["name"] == "g4-bot")
    assert row["model"] == model_id

    roster = client.get("/v1/employees", headers=reader_headers)
    assert roster.status_code == 200, roster.text
    entry = next(
        item for item in roster.json()["employees"] if item["name"] == "g4-bot"
    )
    assert entry["model"] == model_id


def test_bot_model_copy_carries_model(client, admin_headers):
    """复制带走专用模型 id（配置引用，不含 Key）。"""
    _create_employee(client, admin_headers)
    model_id = _create_mock_model(client, admin_headers)
    client.put(
        "/v1/employees/g4-bot/model",
        json={"model_id": model_id},
        headers=admin_headers,
    )
    response = client.post(
        "/v1/employees/g4-bot/copy", json={}, headers=admin_headers
    )
    assert response.status_code == 201, response.text
    assert response.json()["copied"]["model"] == model_id

    from src.ai.employee_store import EmployeeStore

    assert EmployeeStore().get_model("g4-bot-copy") == model_id


# --------------------------------------------------------------------------- #
# B11 — 聊天回落：显式 > Bot 模型 > 全局默认
# --------------------------------------------------------------------------- #


def _fake_assistant(monkeypatch):
    """截获 get_assistant：记录实际解析出的 model_id，不调真实模型。"""
    import src.gateway.chat as chat_module

    captured: dict = {}

    def _fake(session_id, principal=None, model_id=None, **kwargs):
        captured["session_id"] = session_id
        captured["model_id"] = model_id
        return SimpleNamespace(provider=SimpleNamespace(owner_principal=""))

    monkeypatch.setattr(chat_module, "get_assistant", _fake)
    return captured


def test_chat_falls_back_to_bot_model(client, admin_headers, monkeypatch):
    # B-13/B-17：员工专用模型唯一权威是 bots 表 model_id 的
    # pk:<model_pk> Hub 绑定（旧 EmployeeStore 配置中心 id 不再
    # 驱动工作台聊天）。种一台归属 g4-admin 的工作台 Bot 并绑 pk。
    from src.workbench.store import get_workbench_store

    get_workbench_store().create_bot("g4-admin", {
        "id": "g4-bot", "name": "g4-bot", "model_id": "pk:hub-model-1"})

    import src.gateway.chat as chat_module

    captured = _fake_assistant(monkeypatch)
    # E24/E11: 调用方须是 Bot 归属账号——跨账号回退已删除，
    # 他人 Bot 行不可见，模型回落只对归属/子树内调用方生效。
    assistant = chat_module._assistant_for(
        chat_module.ChatRequest(message="hi", session_id="workbench-g4-bot"),
        "g4-admin",
    )
    assert assistant is not None
    assert captured["model_id"] == "pk:hub-model-1"
    # 他人调用方看不到该 Bot 行，不回落其模型。
    captured2 = _fake_assistant(monkeypatch)
    chat_module._assistant_for(
        chat_module.ChatRequest(message="hi", session_id="workbench-g4-bot"),
        "someone-else",
    )
    assert captured2["model_id"] is None


def test_chat_explicit_model_wins_over_bot_model(client, admin_headers, monkeypatch):
    _create_employee(client, admin_headers)
    model_id = _create_mock_model(client, admin_headers)
    client.put(
        "/v1/employees/g4-bot/model",
        json={"model_id": model_id},
        headers=admin_headers,
    )

    import src.gateway.chat as chat_module

    captured = _fake_assistant(monkeypatch)
    chat_module._assistant_for(
        chat_module.ChatRequest(
            message="hi", session_id="workbench-g4-bot", model_id="explicit-x"
        ),
        "g4-principal",
    )
    assert captured["model_id"] == "explicit-x"


def test_chat_no_bot_model_falls_back_to_global_default(
    client, admin_headers, monkeypatch
):
    _create_employee(client, admin_headers)

    import src.gateway.chat as chat_module

    captured = _fake_assistant(monkeypatch)
    # 工作台会话但 Bot 未设模型 → 全局默认（model_id=None 交给路由层）。
    chat_module._assistant_for(
        chat_module.ChatRequest(message="hi", session_id="workbench-g4-bot"),
        "g4-principal",
    )
    assert captured["model_id"] is None
    # 普通会话没有归属 Bot，同样走全局默认。
    chat_module._assistant_for(
        chat_module.ChatRequest(message="hi", session_id="default"),
        "g4-principal",
    )
    assert captured["model_id"] is None
