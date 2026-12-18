"""E 线工人2：avatar 状态 API / SSE 推送 / avatar_id 绑定 / 事件适配测试。

覆盖：鉴权拒绝（无令牌/假令牌）、全员工与单员工快照、SSE 先快照后
变化（含 ?token= 兜底）、avatar_id 校验（01..14/custom/空，00 拒绝）、
老库迁移与回滚、改头像不动其它数据、内核/PushHub 事件映射与无归属
丢弃、D4/D5 开关默认关。全部用独立临时数据目录 + 真实网关应用。
"""

from __future__ import annotations

import json
import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    VALID_AVATAR_IDS,
    apply_kernel_event,
    apply_push_event,
    avatar_asset_url,
    ensure_avatar_id_column,
    get_adapter_stats,
    get_avatar_engine,
    get_feature_config,
    map_employee_status,
    record_avatar_telemetry,
    reset_avatar_engine,
    rollback_avatar_id_column,
    validate_avatar_id,
)
from src.workbench.store import WorkbenchStore, _reset_workbench_store

PASSWORD = "Avatar-State-Test-Password-123!"


# ---------------------------------------------------------------------------
# 纯适配层：校验 / 开关 / 映射
# ---------------------------------------------------------------------------


def test_validate_avatar_id_family_custom_empty_and_rejects():
    assert VALID_AVATAR_IDS[0] == "jarvis-family-01"
    assert VALID_AVATAR_IDS[-1] == "jarvis-family-14"
    assert len(VALID_AVATAR_IDS) == 14
    for avatar_id in VALID_AVATAR_IDS:
        assert validate_avatar_id(avatar_id) == avatar_id
    assert validate_avatar_id("custom") == "custom"
    assert validate_avatar_id("") == ""
    assert validate_avatar_id(None) == ""
    for bad in ("jarvis-family-00", "jarvis-family-15", "jarvis-family-1",
                "family-01", "../etc/passwd", 123):
        with pytest.raises(ValueError):
            validate_avatar_id(bad)


def test_d4_d5_switches_default_off(monkeypatch):
    monkeypatch.delenv("JARVIS_AVATAR_ASSETS_BUNDLED", raising=False)
    monkeypatch.delenv("JARVIS_AVATAR_TELEMETRY_ENABLED", raising=False)
    config = get_feature_config()
    assert config.assets_bundled is False
    assert config.telemetry_enabled is False
    # 默认不随包分发素材、零埋点。
    assert avatar_asset_url("jarvis-family-01") is None
    assert record_avatar_telemetry("avatar.viewed") is False
    # Hughes 2026-12-16 定版永久关闭：env 也不能打开。
    monkeypatch.setenv("JARVIS_AVATAR_ASSETS_BUNDLED", "1")
    monkeypatch.setenv("JARVIS_AVATAR_TELEMETRY_ENABLED", "true")
    assert get_feature_config().assets_bundled is False
    assert get_feature_config().telemetry_enabled is False
    assert get_feature_config().to_dict()["pending_hughes_decision"] == []
    assert avatar_asset_url("jarvis-family-01") is None
    assert avatar_asset_url("custom") is None
    assert record_avatar_telemetry("avatar.viewed") is False


def test_kernel_event_mapping_with_and_without_agent():
    engine = reset_avatar_engine()
    # 带 agent_id 的真实内核事件形态：映射生效。
    assert apply_kernel_event(engine, {
        "type": "task_started",
        "data": {"task_id": "t1", "agent_id": "bot-a"},
    }) is True
    assert engine.snapshot("bot-a").state is AvatarState.THINKING
    assert apply_kernel_event(engine, {
        "type": "task_failed",
        "data": {"task_id": "t1", "bot_id": "bot-a", "error": "boom"},
    }) is True
    snap = engine.snapshot("bot-a")
    assert snap.state is AvatarState.ERROR and snap.locked is True
    # 现有发出点形态（无 agent_id）：丢弃计数，绝不猜员工。
    assert apply_kernel_event(engine, {
        "type": "execution_started", "data": {"goal_id": "g1"},
    }) is False
    assert apply_kernel_event(engine, {
        "type": "action_replayed", "data": {"agent_id": "bot-a"},
    }) is False
    stats = get_adapter_stats()
    assert stats["dropped_unattributed"] == 1
    assert stats["dropped_unmapped"] == 1
    assert stats["applied"] == 2


def test_push_bot_status_lock_unlock_and_approval_attribution():
    engine = reset_avatar_engine()
    assert apply_push_event(engine, {
        "type": "bot.status",
        "data": {"bot_id": "bot-b", "status": "waiting_confirmation"},
    }) is True
    snap = engine.snapshot("bot-b")
    assert snap.state is AvatarState.AWAITING_APPROVAL and snap.locked
    # bot.status 是权威状态：变到 done 说明审批已决，先解锁再完成。
    assert apply_push_event(engine, {
        "type": "bot.status", "data": {"bot_id": "bot-b", "status": "done"},
    }) is True
    assert engine.snapshot("bot-b").state is AvatarState.COMPLETED
    # approval.changed 现有发出点不带 bot_id：丢弃，不假装归属。
    assert apply_push_event(engine, {
        "type": "approval.changed",
        "data": {"approval_id": "ap1", "status": "pending"},
    }) is False
    assert apply_push_event(engine, {
        "type": "approval.changed",
        "data": {"approval_id": "ap1", "status": "pending",
                 "bot_id": "bot-c"},
    }) is True
    assert engine.snapshot("bot-c").state is AvatarState.AWAITING_APPROVAL
    # task.lifecycle 带 bot_id 可归属；不带则丢弃。
    assert apply_push_event(engine, {
        "type": "task.lifecycle",
        "data": {"task_id": "t9", "event": "taken_over", "bot_id": "bot-d"},
    }) is True
    assert engine.snapshot("bot-d").state is AvatarState.WORKING
    assert get_adapter_stats()["dropped_unattributed"] == 1


def test_employee_status_pure_mapping():
    assert map_employee_status("idle") is AvatarState.IDLE
    assert map_employee_status("running") is AvatarState.WORKING
    assert map_employee_status("error") is AvatarState.ERROR
    assert map_employee_status("disabled") is AvatarState.PAUSED
    assert map_employee_status("nonsense") is None


# ---------------------------------------------------------------------------
# 存储层：迁移 / 回滚 / 改头像不动其它数据
# ---------------------------------------------------------------------------


def test_legacy_db_migration_and_rollback(tmp_path):
    db_path = str(tmp_path / "workbench.db")
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE bots ("
        " id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL,"
        " job TEXT NOT NULL DEFAULT '', personality TEXT NOT NULL DEFAULT '',"
        " idea TEXT NOT NULL DEFAULT '', direction TEXT NOT NULL DEFAULT '',"
        " mood TEXT NOT NULL DEFAULT '', gender TEXT NOT NULL DEFAULT '',"
        " color TEXT NOT NULL DEFAULT '', accessory TEXT NOT NULL DEFAULT '',"
        " model_id TEXT NOT NULL DEFAULT '', pinned INTEGER NOT NULL DEFAULT 0,"
        " hidden INTEGER NOT NULL DEFAULT 0, group_id TEXT NOT NULL DEFAULT '',"
        " routines TEXT NOT NULL DEFAULT '[]', order_index INTEGER NOT NULL DEFAULT 0,"
        " avatar_url TEXT NOT NULL DEFAULT '', probation TEXT NOT NULL DEFAULT '',"
        " created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO bots (id, owner, name, job, created_at, updated_at)"
        " VALUES ('bot-old', 'alice', '旧库 Bot', '研究',"
        " '2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    store = WorkbenchStore(db_path)  # 打开即兼容迁移补列
    columns = [r[1] for r in sqlite3.connect(db_path).execute(
        "PRAGMA table_info(bots)")]
    assert "avatar_id" in columns
    bot = store.get_bot(["alice"], "bot-old")
    assert bot["avatar_id"].startswith("jarvis-family-") and bot["job"] == "研究"  # 旧行补头像

    bound = store.set_bot_avatar_id(["alice"], "bot-old", "jarvis-family-13")
    assert bound["avatar_id"] == "jarvis-family-13"
    assert bound["name"] == "旧库 Bot" and bound["job"] == "研究"

    # 回滚只删 avatar_id 一列，其它数据完好；再打开自动加回空列。
    raw = sqlite3.connect(db_path)
    assert rollback_avatar_id_column(raw) is True
    assert rollback_avatar_id_column(raw) is False
    assert ensure_avatar_id_column(raw) is True
    assert ensure_avatar_id_column(raw) is False
    raw.close()
    reopened = WorkbenchStore(db_path).get_bot(["alice"], "bot-old")
    assert reopened["avatar_id"].startswith("jarvis-family-") and reopened["name"] == "旧库 Bot"


# ---------------------------------------------------------------------------
# 网关层：真实应用 + 真实令牌
# ---------------------------------------------------------------------------


@pytest.fixture
def env(tmp_path, monkeypatch):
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
    yield values
    _reset_workbench_store()
    reset_avatar_engine()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _login_token(client, principal):
    response = client.post(
        "/v1/auth/login", json={"principal": principal, "secret": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _register_root(client, principal="boss"):
    response = client.post(
        "/v1/accounts/register",
        json={"principal": principal, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    token = _login_token(client, principal)
    return token, {"Authorization": "Bearer %s" % token}


def _create_bot(client, headers, name="状态 Bot"):
    created = client.post(
        "/v1/workbench/bots",
        json={"name": name, "job": "研究", "model_id": "model-x"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    return created.json()["bot"]


def test_auth_rejected_without_or_bad_token(client):
    for path in ("/v1/avatar-state/snapshot", "/v1/avatar-state/config",
                 "/v1/avatar-state/stream"):
        assert client.get(path).status_code == 401, path
        bad = client.get(
            path, headers={"Authorization": "Bearer not-a-real-token"})
        assert bad.status_code == 401, path
    put = client.put("/v1/avatar-state/bots/x/avatar-id",
                     json={"avatar_id": "jarvis-family-01"})
    assert put.status_code == 401


def test_snapshot_all_and_one_and_avatar_binding(client):
    _token, headers = _register_root(client)
    bot = _create_bot(client, headers)

    snapshot = client.get("/v1/avatar-state/snapshot", headers=headers)
    assert snapshot.status_code == 200, snapshot.text
    body = snapshot.json()
    mine = [e for e in body["employees"] if e["bot_id"] == bot["id"]]
    assert len(mine) == 1
    item = mine[0]
    assert item["avatar_id"].startswith("jarvis-family-")  # 创建即有家族头像
    # 创建即真实生命周期事件（connection.restored，mascot-producers）：
    # 新员工待命 idle；无事件存量员工仍呈 offline/no_runtime_event_yet。
    assert item["state"] == "idle"
    assert item["detail"].get("source") != "no_runtime_event_yet"
    assert item["label_zh"]  # 中文标签来自引擎
    assert item["locked"] is False
    assert isinstance(item["seq"], int)
    assert body["config"]["assets_bundled"] is False
    assert body["config"]["telemetry_enabled"] is False

    # 绑定家族头像；其它数据不动。
    put = client.put(
        "/v1/avatar-state/bots/%s/avatar-id" % bot["id"],
        json={"avatar_id": "jarvis-family-02"}, headers=headers)
    assert put.status_code == 200, put.text
    assert put.json()["employee"]["avatar_id"] == "jarvis-family-02"
    # D4 默认关：不下发随包素材 URL。
    assert put.json()["employee"]["avatar_asset_url"] is None
    after = client.get("/v1/workbench/bots/%s" % bot["id"], headers=headers)
    assert after.status_code == 200, after.text
    row = after.json().get("bot") or after.json()
    assert row["avatar_id"] == "jarvis-family-02"
    assert row["name"] == "状态 Bot" and row["job"] == "研究"
    assert row["model_id"] == "model-x"

    # 非法值 422；custom 与解绑可用；不可见 Bot 404。
    # 本体 00 只许 chief：首位 Bot 经网关默认为 chief（00 合法），
    # 故 00 拒绝须在第二位普通 Bot 上验。
    member = _create_bot(client, headers, name="普通 Bot")
    resp = client.put(
        "/v1/avatar-state/bots/%s/avatar-id" % member["id"],
        json={"avatar_id": "jarvis-family-00"}, headers=headers)
    assert resp.status_code == 422, resp.text
    for bad in ("jarvis-family-15", "nope"):
        resp = client.put(
            "/v1/avatar-state/bots/%s/avatar-id" % bot["id"],
            json={"avatar_id": bad}, headers=headers)
        assert resp.status_code == 422, (bad, resp.text)
    custom = client.put(
        "/v1/avatar-state/bots/%s/avatar-id" % bot["id"],
        json={"avatar_id": "custom"}, headers=headers)
    assert custom.status_code == 200
    cleared = client.put(
        "/v1/avatar-state/bots/%s/avatar-id" % bot["id"],
        json={"avatar_id": ""}, headers=headers)
    assert cleared.status_code == 200
    assert cleared.json()["employee"]["avatar_id"].startswith("jarvis-family-")  # 清空回落默认款
    missing = client.put(
        "/v1/avatar-state/bots/no-such-bot/avatar-id",
        json={"avatar_id": "jarvis-family-01"}, headers=headers)
    assert missing.status_code == 404

    # 真实状态事件进引擎后，单员工快照反映锁定态与 seq 推进。
    assert apply_push_event(get_avatar_engine(), {
        "type": "bot.status",
        "data": {"bot_id": bot["id"], "status": "error"},
    }) is True
    one = client.get("/v1/avatar-state/snapshot/%s" % bot["id"],
                     headers=headers)
    assert one.status_code == 200, one.text
    employee = one.json()["employee"]
    assert employee["state"] == "error"
    assert employee["locked"] is True
    assert employee["seq"] >= 1
    assert client.get("/v1/avatar-state/snapshot/no-such",
                      headers=headers).status_code == 404


def test_config_lists_sources_honestly(client):
    _token, headers = _register_root(client)
    resp = client.get("/v1/avatar-state/config", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["valid_avatar_ids"] == list(VALID_AVATAR_IDS)
    assert body["jarvis_master_selectable"] is False
    statuses = {s["source"]: s["status"] for s in body["sources"]}
    assert any(v == "connected" for v in statuses.values())
    assert any(v == "not_connected" for v in statuses.values())
    assert body["config"]["assets_bundled"] is False
    assert body["config"]["telemetry_enabled"] is False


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


def test_sse_snapshot_then_change_and_query_token(client):
    token, headers = _register_root(client)
    bot = _create_bot(client, headers, name="推送 Bot")

    # 请求头鉴权：先快照对齐，再收到状态变化。
    with client.stream("GET", "/v1/avatar-state/stream",
                       headers=headers) as response:
        assert response.status_code == 200, response
        assert "text/event-stream" in response.headers["content-type"]
        lines = response.iter_lines()
        name, payload = _read_sse_event(lines)
        assert name == "snapshot"
        assert any(e["bot_id"] == bot["id"] for e in payload["employees"])
        assert apply_push_event(get_avatar_engine(), {
            "type": "bot.status",
            "data": {"bot_id": bot["id"], "status": "working"},
        }) is True
        name, payload = _read_sse_event(lines)
        assert name == "avatar_state.changed"
        assert payload["employee"]["bot_id"] == bot["id"]
        assert payload["employee"]["state"] == "working"
        assert payload["seq"] >= 1

    # EventSource 兜底：?token= 同样先发快照（重连对齐，带 resync）。
    with client.stream(
            "GET", "/v1/avatar-state/stream?token=%s&since_seq=0" % token
    ) as response:
        assert response.status_code == 200
        name, payload = _read_sse_event(response.iter_lines())
        assert name == "snapshot"
        assert payload["requested_since_seq"] == 0
        mine = [e for e in payload["employees"] if e["bot_id"] == bot["id"]]
        assert mine and mine[0]["state"] == "working"


def test_push_hub_real_wiring_reaches_snapshot(client):
    """a2a PushHub 真实发布 -> 适配线程 -> 快照（接线不是摆设）。"""
    _token, headers = _register_root(client)
    bot = _create_bot(client, headers, name="总线 Bot")
    from src.gateway.a2a import publish_push

    publish_push("bot.status", data={
        "bot_id": bot["id"], "status": "thinking", "progress": None,
        "label": "思考",
    })
    deadline = time.time() + 10
    state = None
    while time.time() < deadline:
        resp = client.get("/v1/avatar-state/snapshot/%s" % bot["id"],
                          headers=headers)
        assert resp.status_code == 200, resp.text
        state = resp.json()["employee"]["state"]
        if state == "thinking":
            break
        time.sleep(0.1)
    assert state == "thinking"
