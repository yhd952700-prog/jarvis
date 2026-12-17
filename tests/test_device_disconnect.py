"""设备断连真实生产者（device-disconnect）。

覆盖：设备-员工加法绑定（绑/解绑/幂等/跨 Space 拒绝/未知员工/
已撤销不可绑）、撤销只对绑定员工发 connection.lost、无绑定丢弃
计数、心跳超时机会式评估（改 last_seen 后列设备触发，无定时
器）、verify/auth 换令牌真实信号 restored 且不踩 working/锁定
态、多设备一台在线不标 offline、解绑后断连不归属。
"""
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    get_adapter_stats,
    get_avatar_engine,
    reset_avatar_engine,
)
from src.company_space import _reset_company_space_store
from src.gateway.device_connection import (
    get_device_connection_stats,
    reset_device_connection_stats,
)
from src.workbench.store import _reset_workbench_store

PASSWORD = "device-disconnect-test-pass-1"


@pytest.fixture
def env(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "device-disconnect-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
        "JARVIS_AVATAR_STATE_PERSIST": "0",
    }
    for key, value in vals.items():
        monkeypatch.setenv(key, value)
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_workbench_store()
    _reset_company_space_store()
    reset_avatar_engine()
    reset_device_connection_stats()
    yield vals
    reset_avatar_engine()
    _reset_workbench_store()
    _reset_company_space_store()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app(), client=("127.0.0.1", 50000),
                    base_url="http://localhost") as test_client:
        yield test_client


def _auth(client):
    r = client.post("/v1/accounts/register",
                    json={"principal": "boss", "password": PASSWORD})
    assert r.status_code in (200, 409), r.text
    r = client.post("/v1/auth/login",
                    json={"principal": "boss", "secret": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def _employee(client, headers, name="员工甲"):
    r = client.post("/v1/companies", json={"name": "公司" + name},
                    headers=headers)
    assert r.status_code == 201, r.text
    company = r.json()["company"]
    r = client.post(
        "/v1/workbench/bots",
        json={"name": name, "company_id": company["company_id"]},
        headers=headers)
    assert r.status_code == 201, r.text
    bot = r.json()["bot"]
    assert bot["space_id"] == company["space_id"]
    return bot


def _pair_device(client, headers, name="手机"):
    r = client.post("/v1/cross-device/pairing-codes", headers=headers)
    assert r.status_code == 201, r.text
    r = client.post("/v1/cross-device/pair",
                    json={"code": r.json()["code"], "device_name": name})
    assert r.status_code == 201, r.text
    return r.json()


def _bind(client, headers, device_id, agent_id, **extra):
    return client.put(
        f"/v1/cross-device/devices/{device_id}"
        f"/employee-bindings/{agent_id}",
        json=extra, headers=headers)


def _state(agent_id):
    return get_avatar_engine().snapshot(agent_id).state


def _age_device(env, device_id, seconds=3600):
    path = (Path(env["JARVIS_DATA_DIR"]) / "mobile_access"
            / "gateway_devices.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    for device in data["devices"]:
        if device["device_id"] == device_id:
            device["last_seen_at"] = time.time() - seconds
    path.write_text(json.dumps(data), encoding="utf-8")


def test_bind_validation_and_revoke_offline(client):
    headers = _auth(client)
    bot = _employee(client, headers)
    other = _employee(client, headers, "员工乙")
    device = _pair_device(client, headers)
    device_id = device["device_id"]

    # 跨 Space 拒绝、未知员工 404、正确绑定幂等
    r = _bind(client, headers, device_id, bot["id"],
              space_id=other["space_id"])
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "device_binding_space_mismatch"
    r = _bind(client, headers, device_id, "bot-does-not-exist")
    assert r.status_code == 404, r.text
    r = _bind(client, headers, device_id, bot["id"],
              space_id=bot["space_id"])
    assert r.status_code == 200, r.text
    assert r.json()["binding"] == {
        "agent_id": bot["id"], "space_id": bot["space_id"]}
    assert r.json()["already_bound"] is False
    r = _bind(client, headers, device_id, bot["id"])
    assert r.status_code == 200 and r.json()["already_bound"] is True
    listed = client.get("/v1/cross-device/devices",
                        headers=headers).json()["devices"][0]
    assert listed["employee_bindings"][0]["agent_id"] == bot["id"]
    assert listed["connection_state"] == "connected"
    assert "secret_hash" not in listed

    # 绑定本身不发状态；撤销是真实断连，只对绑定员工 offline
    get_avatar_engine().emit(bot["id"], "connection.restored")
    get_avatar_engine().emit(other["id"], "connection.restored")
    assert _state(bot["id"]) is AvatarState.IDLE
    r = client.delete(
        f"/v1/cross-device/devices/{device_id}?confirm=true",
        headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["notified_agent_ids"] == [bot["id"]]
    assert _state(bot["id"]) is AvatarState.OFFLINE
    assert _state(other["id"]) is AvatarState.IDLE
    assert get_device_connection_stats()["lost_emitted"] == 1

    # 已撤销不可新绑；重复撤销不重复通知/计数
    r = _bind(client, headers, device_id, other["id"])
    assert r.status_code == 409, r.text
    r = client.delete(
        f"/v1/cross-device/devices/{device_id}?confirm=true",
        headers=headers)
    assert r.status_code == 200 and r.json()["already_revoked"] is True
    assert r.json()["notified_agent_ids"] == []
    assert get_device_connection_stats()["lost_emitted"] == 1


def test_unbound_disconnect_dropped_and_counted(client):
    headers = _auth(client)
    bot = _employee(client, headers)
    device = _pair_device(client, headers)
    get_avatar_engine().emit(bot["id"], "connection.restored")
    before_adapter = get_adapter_stats()["dropped_unattributed"]
    r = client.delete(
        f"/v1/cross-device/devices/{device['device_id']}?confirm=true",
        headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["notified_agent_ids"] == []
    # 无绑定不发、不冒充任何员工 offline，丢弃计数双可见
    assert _state(bot["id"]) is AvatarState.IDLE
    stats = get_device_connection_stats()
    assert stats["dropped_unbound"] == 1 and stats["lost_emitted"] == 0
    assert get_adapter_stats()["dropped_unattributed"] == (
        before_adapter + 1)


def test_heartbeat_timeout_and_verify_restored(client, env):
    headers = _auth(client)
    bot = _employee(client, headers)
    device = _pair_device(client, headers)
    assert _bind(client, headers, device["device_id"],
                 bot["id"]).status_code == 200
    get_avatar_engine().emit(bot["id"], "connection.restored")

    # 新鲜 last_seen 列设备不误报；改旧后列设备机会式评估超时
    client.get("/v1/cross-device/devices", headers=headers)
    assert _state(bot["id"]) is AvatarState.IDLE
    _age_device(env, device["device_id"])
    listed = client.get("/v1/cross-device/devices",
                        headers=headers).json()["devices"][0]
    assert listed["connection_state"] == "disconnected"
    assert listed["disconnect_reason"] == "heartbeat_timeout"
    assert _state(bot["id"]) is AvatarState.OFFLINE

    # 错误 secret 不是恢复信号；verify 成功才是，restored 回 idle
    r = client.post("/v1/cross-device/devices/verify", json={
        "device_id": device["device_id"], "device_secret": "wrong-secret-value"})
    assert r.status_code == 403
    assert _state(bot["id"]) is AvatarState.OFFLINE
    r = client.post("/v1/cross-device/devices/verify", json={
        "device_id": device["device_id"],
        "device_secret": device["device_secret"]})
    assert r.status_code == 200, r.text
    assert r.json()["device"]["connection_state"] == "connected"
    assert _state(bot["id"]) is AvatarState.IDLE
    assert get_device_connection_stats()["restored_emitted"] == 1


def test_restored_does_not_stomp_working_or_locked(client, env):
    headers = _auth(client)
    bot = _employee(client, headers)
    device = _pair_device(client, headers)
    assert _bind(client, headers, device["device_id"],
                 bot["id"]).status_code == 200
    engine = get_avatar_engine()
    engine.emit(bot["id"], "connection.restored")
    engine.emit(bot["id"], "plan.done", task_id="task-1")
    assert _state(bot["id"]) is AvatarState.WORKING

    # 断连 offline 覆盖聚合（模型断连同语义），恢复后任务作用域
    # 的 working 仍在，不被打回 idle
    _age_device(env, device["device_id"])
    client.get("/v1/cross-device/devices", headers=headers)
    assert _state(bot["id"]) is AvatarState.OFFLINE
    r = client.post("/v1/cross-device/devices/verify", json={
        "device_id": device["device_id"],
        "device_secret": device["device_secret"]})
    assert r.status_code == 200, r.text
    assert _state(bot["id"]) is AvatarState.WORKING

    # 锁定态 awaiting 不被断连覆盖，恢复信号也不解除锁定
    engine.emit(bot["id"], "approval.requested", task_id="task-2")
    assert _state(bot["id"]) is AvatarState.AWAITING_APPROVAL
    _age_device(env, device["device_id"])
    client.get("/v1/cross-device/devices", headers=headers)
    assert _state(bot["id"]) is AvatarState.AWAITING_APPROVAL
    r = client.post("/v1/cross-device/devices/verify", json={
        "device_id": device["device_id"],
        "device_secret": device["device_secret"]})
    assert r.status_code == 200, r.text
    # 恢复只清员工作用域潜伏的 offline，awaiting 锁定不解除；
    # 审批批准后直接 working，不冒出过期 offline
    assert _state(bot["id"]) is AvatarState.AWAITING_APPROVAL
    engine.emit(bot["id"], "approval.granted", task_id="task-2")
    assert _state(bot["id"]) is AvatarState.WORKING


def test_multi_device_and_unbind(client):
    headers = _auth(client)
    bot = _employee(client, headers)
    first = _pair_device(client, headers, "手机一")
    second = _pair_device(client, headers, "手机二")
    for device in (first, second):
        assert _bind(client, headers, device["device_id"],
                     bot["id"]).status_code == 200
    get_avatar_engine().emit(bot["id"], "connection.restored")

    # 一台撤销、另一台仍在线：不标 offline
    r = client.delete(
        f"/v1/cross-device/devices/{first['device_id']}?confirm=true",
        headers=headers)
    assert r.status_code == 200 and r.json()["notified_agent_ids"] == []
    assert _state(bot["id"]) is AvatarState.IDLE
    assert get_device_connection_stats()[
        "suppressed_other_device_online"] == 1

    # 解绑第二台后撤销：无绑定丢弃计数，员工不 offline
    r = client.delete(
        f"/v1/cross-device/devices/{second['device_id']}"
        f"/employee-bindings/{bot['id']}", headers=headers)
    assert r.status_code == 200 and r.json()["removed"] is True
    r = client.delete(
        f"/v1/cross-device/devices/{second['device_id']}"
        f"/employee-bindings/{bot['id']}", headers=headers)
    assert r.status_code == 200 and r.json()["removed"] is False
    r = client.delete(
        f"/v1/cross-device/devices/{second['device_id']}?confirm=true",
        headers=headers)
    assert r.status_code == 200 and r.json()["notified_agent_ids"] == []
    assert _state(bot["id"]) is AvatarState.IDLE
    assert get_device_connection_stats()["dropped_unbound"] == 1


def test_auth_device_mint_restored(client, env):
    headers = _auth(client)
    bot = _employee(client, headers)
    # relay 登记一台设备并绑定，心跳超时后经 auth 换令牌恢复
    from src.gateway.device_sessions import load_relay_secret

    relay_headers = {"X-Jarvis-Relay": load_relay_secret()}
    r = client.post("/v1/cross-device/relay-devices", json={
        "relay_device_id": "relay-phone-1", "device_name": "手机"},
        headers=relay_headers)
    assert r.status_code == 201, r.text
    device_id = r.json()["device"]["device_id"]
    assert _bind(client, headers, device_id, bot["id"]).status_code == 200
    get_avatar_engine().emit(bot["id"], "connection.restored")
    _age_device(env, device_id)
    client.get("/v1/cross-device/devices", headers=headers)
    assert _state(bot["id"]) is AvatarState.OFFLINE

    r = client.post("/v1/auth/device", json={
        "device_id": "relay-phone-1", "device_name": "手机"},
        headers=relay_headers)
    assert r.status_code == 200, r.text
    assert _state(bot["id"]) is AvatarState.IDLE
    assert get_device_connection_stats()["restored_emitted"] == 1

    # 撤销后 auth 换令牌被拒，不恢复、员工保持 offline
    r = client.delete(
        f"/v1/cross-device/devices/{device_id}?confirm=true",
        headers=headers)
    assert r.status_code == 200, r.text
    assert _state(bot["id"]) is AvatarState.OFFLINE
    r = client.post("/v1/auth/device", json={
        "device_id": "relay-phone-1", "device_name": "手机"},
        headers=relay_headers)
    assert r.status_code == 403, r.text
    assert _state(bot["id"]) is AvatarState.OFFLINE
