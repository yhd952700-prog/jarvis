"""mascot-jarvis00：Jarvis 本体 00 真实后端状态事件。

覆盖：快照本体项（无事件 offline 诚实态/00 不可选/不混入员工
计数）、jarvis 归属真事件驱动、chief 员工事件驱动且锁定态优先、
普通员工不驱动本体、SSE 本体与 chief 变化推送、00 绑定仍 422、
重启持久（锁定态不丢/瞬时态过期）、前端 adapter/index 接线。
独立临时数据目录 + 真实网关应用（与 test_avatar_state_api 同口径）。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.avatar_state_adapters import (
    apply_push_event,
    get_avatar_engine,
    notify_listening_ended,
    notify_listening_started,
    reset_avatar_engine,
)
from src.workbench.store import _reset_workbench_store

PASSWORD = "jarvis00-test-password-1"
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def env(tmp_path, monkeypatch):
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "jarvis00-test-key",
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
    yield values
    _reset_workbench_store()
    reset_avatar_engine()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _register_root(client, principal="boss"):
    response = client.post(
        "/v1/accounts/register",
        json={"principal": principal, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    login = client.post(
        "/v1/auth/login",
        json={"principal": principal, "secret": PASSWORD},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return token, {"Authorization": f"Bearer {token}"}


def _create_bot(client, headers, name):
    created = client.post(
        "/v1/workbench/bots",
        json={"name": name, "job": "研究", "model_id": "model-x"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    return created.json()["bot"]


def _snapshot(client, headers):
    resp = client.get("/v1/avatar-state/snapshot", headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_jarvis_item_offline_honest_and_not_an_employee(client):
    _token, headers = _register_root(client)
    body = _snapshot(client, headers)
    jarvis = body["jarvis"]
    assert jarvis["bot_id"] == "jarvis"
    assert jarvis["avatar_id"] == "jarvis-family-00"
    assert jarvis["is_jarvis_master"] is True
    assert jarvis["jarvis_master_selectable"] is False
    # 无真实事件不冒充待命：与员工同口径 offline。
    assert jarvis["state"] == "offline"
    assert jarvis["detail"]["source"] == "no_runtime_event_yet"
    assert jarvis["chief_bot_id"] is None
    # 本体不混入员工名单/计数；素材分发/埋点开关保持默认关。
    assert all(e["bot_id"] != "jarvis" for e in body["employees"])
    assert body["count"] == len(body["employees"])
    assert body["config"]["assets_bundled"] is False
    assert body["config"]["telemetry_enabled"] is False
    one = client.get("/v1/avatar-state/snapshot/jarvis", headers=headers)
    assert one.status_code == 200, one.text
    assert one.json()["employee"]["bot_id"] == "jarvis"


def test_jarvis_runtime_events_drive_body(client):
    _token, headers = _register_root(client)
    assert notify_listening_started("jarvis") is True
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["state"] == "listening"
    assert jarvis["source_agent_id"] == "jarvis"
    assert jarvis["seq"] >= 1
    assert notify_listening_ended("jarvis") is True
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["state"] == "idle"
    assert jarvis["detail"].get("source") != "no_runtime_event_yet"


def test_chief_events_drive_body_and_locked_wins(client):
    _token, headers = _register_root(client)
    chief = _create_bot(client, headers, "总负责人")
    cfg = chief.get("advanced_config") or {}
    assert (cfg.get("identity") or {}).get(
        "collaboration_role") == "chief", chief
    # chief 创建生命周期事件即本体待命（不再恒 idle 是因为真事件）。
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["chief_bot_id"] == chief["id"]
    assert jarvis["state"] == "idle"
    assert jarvis["source_agent_id"] == chief["id"]

    assert apply_push_event(get_avatar_engine(), {
        "type": "bot.status",
        "data": {"bot_id": chief["id"], "status": "working"},
    }) is True
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["state"] == "working"
    assert jarvis["source_agent_id"] == chief["id"]

    # chief 等待输入（锁定）优先于本体源的聆听，不被盖掉。
    engine = get_avatar_engine()
    engine.emit(chief["id"], "user_input.required",
                task_id="chat:s:turn:1",
                payload={"prompt": "几点开会？"})
    assert notify_listening_started("jarvis") is True
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["state"] == "waiting_for_input"
    assert jarvis["locked"] is True
    assert jarvis["waiting_tasks"][0]["prompt"] == "几点开会？"
    # 回复逐作用域解除后 chief 员工级 working 仍在（优先级高于
    # 本体聆听）；chief 回待命后才回落到本体源聆听。
    engine.emit(chief["id"], "user_input.received",
                task_id="chat:s:turn:1")
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["state"] == "working"
    assert jarvis["source_agent_id"] == chief["id"]
    engine.emit(chief["id"], "task.done", task_id="chat:s:turn:1")
    engine.emit(chief["id"], "idle.timeout")
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["state"] == "listening"
    assert jarvis["source_agent_id"] == "jarvis"


def test_plain_employee_does_not_drive_body(client):
    _token, headers = _register_root(client)
    chief = _create_bot(client, headers, "总负责人")
    member = _create_bot(client, headers, "普通员工")
    cfg = member.get("advanced_config") or {}
    assert (cfg.get("identity") or {}).get(
        "collaboration_role") != "chief", member
    assert apply_push_event(get_avatar_engine(), {
        "type": "bot.status",
        "data": {"bot_id": member["id"], "status": "working"},
    }) is True
    jarvis = _snapshot(client, headers)["jarvis"]
    assert jarvis["state"] == "idle"
    assert jarvis["source_agent_id"] == chief["id"]


def _read_sse_event(lines):
    event_name, data = None, None
    for line in lines:
        if line == "":
            if data is not None:
                return event_name, json.loads(data)
            continue
        if line.startswith("event:"):
            event_name = line.split(":", 1)[1].strip()
        elif line.startswith("data:"):
            data = line.split(":", 1)[1].strip()
    raise AssertionError("SSE stream ended before an event")


def test_sse_pushes_jarvis_and_chief_changes(client):
    _token, headers = _register_root(client)
    chief = _create_bot(client, headers, "总负责人")
    with client.stream("GET", "/v1/avatar-state/stream",
                       headers=headers) as response:
        assert response.status_code == 200, response
        lines = response.iter_lines()
        name, payload = _read_sse_event(lines)
        assert name == "snapshot"
        assert payload["jarvis"]["bot_id"] == "jarvis"
        assert payload["jarvis"]["state"] == "idle"

        # 本体源事件 -> jarvis changed。
        assert notify_listening_started("jarvis") is True
        name, payload = _read_sse_event(lines)
        assert name == "avatar_state.changed"
        assert payload["employee"]["bot_id"] == "jarvis"
        assert payload["employee"]["state"] == "listening"

        # chief 事件 -> 员工 changed + 本体 changed 同源推送。
        assert apply_push_event(get_avatar_engine(), {
            "type": "bot.status",
            "data": {"bot_id": chief["id"], "status": "error"},
        }) is True
        seen = {}
        for _ in range(2):
            name, payload = _read_sse_event(lines)
            assert name == "avatar_state.changed"
            seen[payload["employee"]["bot_id"]] = (
                payload["employee"]["state"])
        assert seen[chief["id"]] == "error"
        assert seen["jarvis"] == "error"


def test_body_avatar_still_not_selectable(client):
    _token, headers = _register_root(client)
    chief = _create_bot(client, headers, "总负责人")
    for bot_id, avatar_id, expected in (
            (chief["id"], "jarvis-family-00", 422),
            ("jarvis", "jarvis-family-00", 422),
            ("jarvis", "jarvis-family-01", 404),
            ("jarvis", "", 404)):
        resp = client.put(
            f"/v1/avatar-state/bots/{bot_id}/avatar-id",
            json={"avatar_id": avatar_id}, headers=headers)
        assert resp.status_code == expected, (bot_id, avatar_id, resp.text)


def test_restart_persistence_locked_kept_transient_expires(
        tmp_path, monkeypatch):
    """重启回归：本体/chief 锁定态落盘恢复，瞬时执行态过期。"""
    from src.api import avatar_state_api
    from src.avatar_state import AvatarState, AvatarStateEngine
    from src.avatar_state.persistence import attach_persistence

    db_path = str(tmp_path / "avatar_state.db")
    engine = AvatarStateEngine()
    store = attach_persistence(engine, db_path)
    engine.emit("jarvis", "approval.requested", task_id="t1")
    engine.emit("chief-1", "tool.start", task_id="t2")
    store.close()

    engine2 = AvatarStateEngine()
    store2 = attach_persistence(engine2, db_path)
    try:
        assert engine2.snapshot("jarvis").state is (
            AvatarState.AWAITING_APPROVAL)
        assert engine2.snapshot("chief-1").state is AvatarState.IDLE
        monkeypatch.setattr(
            avatar_state_api, "get_avatar_engine", lambda: engine2)

        class _Ctx:
            principal = "boss"
            subtree = ["boss"]

        bots = [{
            "id": "chief-1", "name": "总负责人", "archived": False,
            "advanced_config": {"identity": {
                "collaboration_role": "chief", "is_chief": True}},
        }]
        item = avatar_state_api._jarvis_item(_Ctx(), bots)
        assert item["state"] == "awaiting_approval"
        assert item["locked"] is True
        assert item["source_agent_id"] == "jarvis"
        assert item["chief_bot_id"] == "chief-1"
        # seq 不回退：重启后新事件 seq 大于恢复前最大值。
        before = item["seq"]
        result = engine2.emit("jarvis", "approval.granted", task_id="t1")
        assert result.event.seq > before
    finally:
        store2.close()


def test_frontend_wiring_static():
    # 清理版现行锚点（等强退役）：内嵌 adapter 快照带 jarvis 项、
    # SSE changed 同路下发；页面 lsApplyState 本体专路 +
    # lsStateOf/lsActivityOf/badgeOf 同源渲染舞台与成员徽标。
    index = (ROOT / "ui2-workbench" / "index.html").read_text(
        encoding="utf-8")
    start = index.index("/* adapter.js 内嵌")
    adapter = index[index.rindex("<script>", 0, start):
                    index.index("</script>", start)]
    # adapter：快照（含 SSE 首帧）本体项与员工同批映射；
    # changed 帧 employee（含本体）同路 onChanged。
    assert adapter.count("jarvis: mapAvatarItem(d && d.jarvis)") == 1
    assert "opts.onSnapshot(mapAvatarSnapshot(payload))" in adapter
    assert "var item = mapAvatarItem(payload.employee);" in adapter
    assert "if (item && opts.onChanged) opts.onChanged(item);" in adapter
    # 页面：快照与增量都进 lsApplyState，本体 id 专路写 jarvisLive*。
    assert "if(snap.jarvis)lsApplyState(snap.jarvis,true);" in index
    assert ("onChanged:function(it){lastSeq=Math.max(lastSeq,it.seq||0);"
            "lsApplyState(it)}") in index
    assert 'if(id==="jarvis"){jarvisLiveState=st;' in index
    # 本体状态/活动只读 jarvisLive*，舞台与徽标同源（不借员工 status）。
    assert ('if(id==="jarvis")return LS_STATES.indexOf(jarvisLiveState)'
            '>=0?jarvisLiveState:"idle";') in index
    assert 'var a=id==="jarvis"?jarvisLiveActivity:(emp(id)||{}).activity;' in index
    assert "var st=lsStateOf(id),act=lsActivityOf(id),b=badgeOf(id);" in index
    assert ('if(id==="jarvis"){var js=typeof lsStateOf==="function"'
            '?lsStateOf(id):"idle";') in index
