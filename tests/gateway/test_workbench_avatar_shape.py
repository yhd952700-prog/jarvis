"""工作台 Bot 头像形状（shape）专属测试（操作台阶段）。

Grok New Bot 对话框只给名字 + 头像（颜色 + 13 种形状），Jarvis 的 bots 表
此前只有 color/accessory，没有 shape。本文件覆盖：

1. 存储层：建 Bot 时 shape 往返；不给 shape 默认空串；PATCH 改 shape；
2. 老库升级：没有 shape 列的旧库打开后自动补列，已有行读出 shape 为空串；
3. 同步/迁移路径：upsert_bot_for_sync 与 migrate_snapshot 保留 shape；
4. 网关层：POST/PATCH 接受 13 种形状里的值，非法形状 422；列表带 shape。

全部用独立临时数据目录 + 真实 FastAPI 应用，不触碰真实用户数据。
"""

from __future__ import annotations

import sqlite3

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import WorkbenchStore, _reset_workbench_store

PASSWORD = "shape-test-password"
ALICE = ["alice"]


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def _bot(store, owner="alice", **fields):
    fields.setdefault("name", "测试 Bot")
    return store.create_bot(owner, fields)


# --------------------------------------------------------------------------- #
# 存储层
# --------------------------------------------------------------------------- #


def test_create_bot_shape_roundtrip_and_default(store):
    shaped = _bot(store, shape="heart")
    assert shaped["shape"] == "heart"
    assert shaped["color"] == ""
    plain = _bot(store, name="无形状 Bot")
    assert plain["shape"] == ""
    listed = {b["id"]: b for b in store.list_bots(ALICE)}
    assert listed[shaped["id"]]["shape"] == "heart"
    assert listed[plain["id"]]["shape"] == ""


def test_update_bot_shape(store):
    bot = _bot(store, shape="blob")
    updated = store.update_bot(ALICE, bot["id"], {"shape": "star"})
    assert updated is not None
    assert updated["shape"] == "star"
    cleared = store.update_bot(ALICE, bot["id"], {"shape": ""})
    assert cleared is not None
    assert cleared["shape"] == ""


def test_legacy_db_without_shape_column_migrates_real(tmp_path):
    """没有 shape 列的旧库：打开后自动补列，已有行读出 shape 为空串。"""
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
        "INSERT INTO bots (id, owner, name, created_at, updated_at)"
        " VALUES ('bot-old', 'alice', '旧库 Bot', '2026-01-01T00:00:00+00:00',"
        " '2026-01-01T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()
    store = WorkbenchStore(db_path)
    columns = [row[1] for row in sqlite3.connect(db_path).execute("PRAGMA table_info(bots)")]
    assert "shape" in columns
    bot = store.get_bot(ALICE, "bot-old")
    assert bot is not None
    assert bot["shape"] == ""


def test_upsert_and_migrate_snapshot_keep_shape(store):
    upserted = store.upsert_bot_for_sync(
        "alice",
        {"id": "bot-sync", "name": "同步 Bot", "shape": "flower"},
    )
    assert upserted["shape"] == "flower"
    counts = store.migrate_snapshot(
        "alice",
        {"bots": [{"id": "bot-mig", "name": "迁移 Bot", "shape": "hex"}]},
    )
    assert counts["bots"] == 1
    migrated = store.get_bot(ALICE, "bot-mig")
    assert migrated is not None
    assert migrated["shape"] == "hex"


# --------------------------------------------------------------------------- #
# 网关层
# --------------------------------------------------------------------------- #


@pytest.fixture
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "workbench-shape-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(base / "workbench.db"),
        "JARVIS_DATA_DIR": str(base / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)

    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_workbench_store()
    yield values
    _reset_workbench_store()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(client: TestClient, principal: str) -> dict[str, str]:
    response = client.post(
        "/v1/auth/login", json={"principal": principal, "secret": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return _bearer(response.json()["access_token"])


def _register_root(client: TestClient, principal: str = "boss") -> dict[str, str]:
    response = client.post(
        "/v1/accounts/register",
        json={"principal": principal, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return _login(client, principal)


def test_gateway_create_bot_with_valid_shape(client):
    headers = _register_root(client)
    created = client.post(
        "/v1/workbench/bots",
        json={"name": "形状 Bot", "color": "orange", "shape": "flower"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    assert created.json()["bot"]["shape"] == "flower"
    listed = client.get("/v1/workbench/bots", headers=headers)
    assert listed.status_code == 200
    # 无账号墙预建贾维斯 Bot 也在列表里，按 id 选刚建的这只。
    mine = [b for b in listed.json()["bots"] if b["id"] == created.json()["bot"]["id"]]
    assert len(mine) == 1 and mine[0]["shape"] == "flower"


def test_gateway_create_bot_with_invalid_shape_422(client):
    headers = _register_root(client)
    created = client.post(
        "/v1/workbench/bots",
        json={"name": "坏形状 Bot", "shape": "nonsense"},
        headers=headers,
    )
    assert created.status_code == 422, created.text
    assert "invalid_avatar_shape" in created.text


def test_gateway_patch_shape(client):
    headers = _register_root(client)
    created = client.post(
        "/v1/workbench/bots", json={"name": "改形状 Bot"}, headers=headers
    )
    assert created.status_code == 201, created.text
    bot_id = created.json()["bot"]["id"]
    patched = client.patch(
        f"/v1/workbench/bots/{bot_id}",
        json={"shape": "star"},
        headers=headers,
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["bot"]["shape"] == "star"
    bad = client.patch(
        f"/v1/workbench/bots/{bot_id}",
        json={"shape": "nonsense"},
        headers=headers,
    )
    assert bad.status_code == 422, bad.text
