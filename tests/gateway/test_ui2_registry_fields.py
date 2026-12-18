"""UI/UX 2.0 Registry 增量字段专属测试（第 1 步后端线）。

bots 表新增四字段，组织图/头像/模型选择以此为后端事实源：

- ``avatar_id``：吉祥物家族 jarvis-family-01..14 或空（未选）；
  00（贾维斯本体不占编号）/ 15 / 乱填一律拒绝（网关 422）；
- ``parent_agent_id``：上级（reportsTo），可空，或 ``jarvis``，
  或同 owner 的既有 Bot；禁自指、禁不存在/跨账号、禁成环；
- ``department``：部门字符串；
- ``fallback_model_id``：备用模型 id 字符串。

覆盖：创建带四字段落库读回（create/get/list）、patch 改与清空、
非法 avatar 拒绝、parent 自指/不存在/跨账号/成环拒绝、老库增量
迁移（旧 schema 建表后打开自动加列、已有行默认空、只加不改）、
``_bot_row`` 老库缺列默认空、同步/迁移整行保留、删上级清子级。

全部用独立临时数据目录 + 真实 FastAPI 应用，不触碰真实用户数据。
"""

from __future__ import annotations

import sqlite3

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import (
    RegistryFieldError,
    WorkbenchStore,
    _bot_row,
    _reset_workbench_store,
)

PASSWORD = "ui2-registry-test-password"
ALICE = ["alice"]
BOB = ["bob"]


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def _bot(store, owner="alice", **fields):
    fields.setdefault("name", "测试 Bot")
    return store.create_bot(owner, fields)


# --------------------------------------------------------------------------- #
# 存储层：创建落库读回 / patch
# --------------------------------------------------------------------------- #


def test_create_with_four_registry_fields_roundtrip(store):
    parent = _bot(store, name="上级 Bot")
    bot = _bot(
        store,
        name="员工 Bot",
        avatar_id="jarvis-family-13",
        parent_agent_id=parent["id"],
        department="研究部",
        fallback_model_id="fallback-model-x",
    )
    assert bot["avatar_id"] == "jarvis-family-13"
    assert bot["parent_agent_id"] == parent["id"]
    assert bot["department"] == "研究部"
    assert bot["fallback_model_id"] == "fallback-model-x"
    # get / list 同样带四字段（前端列表与组织图同源）。
    fetched = store.get_bot(ALICE, bot["id"])
    assert fetched is not None
    for key in ("avatar_id", "parent_agent_id", "department", "fallback_model_id"):
        assert fetched[key] == bot[key]
    listed = {b["id"]: b for b in store.list_bots(ALICE)}
    assert listed[bot["id"]]["avatar_id"] == "jarvis-family-13"
    assert listed[bot["id"]]["parent_agent_id"] == parent["id"]
    # 未给头像的 Bot 创建即分配家族默认款；其余字段默认空串。
    assert listed[parent["id"]]["avatar_id"].startswith("jarvis-family-")
    assert listed[parent["id"]]["parent_agent_id"] == ""
    assert listed[parent["id"]]["department"] == ""
    assert listed[parent["id"]]["fallback_model_id"] == ""


def test_patch_registry_fields_and_clear(store):
    boss = _bot(store, name="主管")
    bot = _bot(store, avatar_id="jarvis-family-01", department="旧部门")
    updated = store.update_bot(
        ALICE,
        bot["id"],
        {
            "avatar_id": "jarvis-family-14",
            "parent_agent_id": boss["id"],
            "department": "产品部",
            "fallback_model_id": "backup-1",
        },
    )
    assert updated is not None
    assert updated["avatar_id"] == "jarvis-family-14"
    assert updated["parent_agent_id"] == boss["id"]
    assert updated["department"] == "产品部"
    assert updated["fallback_model_id"] == "backup-1"
    # 显式 None 清空可空字段；没提到的字段不动。
    cleared = store.update_bot(
        ALICE, bot["id"], {"parent_agent_id": None, "avatar_id": ""}
    )
    assert cleared is not None
    assert cleared["parent_agent_id"] == ""
    assert cleared["avatar_id"].startswith("jarvis-family-")  # 清空回落默认款，不显字母
    assert cleared["department"] == "产品部"
    # 直属贾维斯本人合法。
    under_jarvis = store.update_bot(
        ALICE, bot["id"], {"parent_agent_id": "jarvis"}
    )
    assert under_jarvis is not None
    assert under_jarvis["parent_agent_id"] == "jarvis"


# --------------------------------------------------------------------------- #
# 存储层：非法 avatar / parent 拒绝
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "bad_avatar",
    [
        "jarvis-family-00",
        "jarvis-family-15",
        "jarvis-family-1",
        "jarvis-family-",
        "nonsense",
    ],
)
def test_invalid_avatar_id_rejected_on_create_and_patch(store, bad_avatar):
    with pytest.raises(RegistryFieldError) as excinfo:
        _bot(store, avatar_id=bad_avatar)
    assert excinfo.value.code == "invalid_avatar_id"
    bot = _bot(store)
    with pytest.raises(RegistryFieldError):
        store.update_bot(ALICE, bot["id"], {"avatar_id": bad_avatar})
    # 拒绝后原值不动，也没有半成品 Bot 落库。
    assert store.get_bot(ALICE, bot["id"])["avatar_id"] == bot["avatar_id"]
    assert len(store.list_bots(ALICE)) == 1


def test_avatar_id_boundaries_accepted(store):
    first = _bot(store, name="一号", avatar_id="jarvis-family-01")
    last = _bot(store, name="十四号", avatar_id="jarvis-family-14")
    assert first["avatar_id"] == "jarvis-family-01"
    assert last["avatar_id"] == "jarvis-family-14"


def test_parent_self_and_missing_rejected(store):
    # 创建时显式 id 自指。
    with pytest.raises(RegistryFieldError) as excinfo:
        _bot(store, id="bot-self", parent_agent_id="bot-self")
    assert excinfo.value.code == "invalid_parent_agent_id"
    # 创建时上级不存在。
    with pytest.raises(RegistryFieldError):
        _bot(store, parent_agent_id="bot-ghost")
    bot = _bot(store)
    # patch 自指 / 不存在同样拒绝，原值不动。
    with pytest.raises(RegistryFieldError):
        store.update_bot(ALICE, bot["id"], {"parent_agent_id": bot["id"]})
    with pytest.raises(RegistryFieldError):
        store.update_bot(ALICE, bot["id"], {"parent_agent_id": "bot-ghost"})
    assert store.get_bot(ALICE, bot["id"])["parent_agent_id"] == ""


def test_parent_cross_owner_and_cycle_rejected(store):
    alice_bot = _bot(store, name="Alice 的 Bot")
    bob_bot = _bot(store, owner="bob", name="Bob 的 Bot")
    # 上级必须是同 owner 的 Bot：跨账号指向拒绝（创建与 patch 都是）。
    with pytest.raises(RegistryFieldError):
        _bot(store, parent_agent_id=bob_bot["id"])
    with pytest.raises(RegistryFieldError):
        store.update_bot(
            ALICE, alice_bot["id"], {"parent_agent_id": bob_bot["id"]}
        )
    # 成环：A 上级 B 后，B 的上级不能再指回 A；三级链同理。
    a = _bot(store, name="A")
    b = _bot(store, name="B", parent_agent_id=a["id"])
    c = _bot(store, name="C", parent_agent_id=b["id"])
    with pytest.raises(RegistryFieldError):
        store.update_bot(ALICE, a["id"], {"parent_agent_id": b["id"]})
    with pytest.raises(RegistryFieldError):
        store.update_bot(ALICE, a["id"], {"parent_agent_id": c["id"]})
    assert store.get_bot(ALICE, a["id"])["parent_agent_id"] == ""
    # 看不见的 Bot patch 返回 None（404 口径），不先报 parent 校验错。
    assert (
        store.update_bot(BOB, a["id"], {"parent_agent_id": "bot-ghost"})
        is None
    )


def test_delete_parent_clears_child_parent(store):
    parent = _bot(store, name="将被删的上级")
    child = _bot(store, name="子级", parent_agent_id=parent["id"])
    assert store.delete_bot(ALICE, parent["id"]) is True
    assert store.get_bot(ALICE, child["id"])["parent_agent_id"] == ""


def test_sync_and_migrate_keep_registry_fields(store):
    upserted = store.upsert_bot_for_sync(
        "alice",
        {
            "id": "bot-sync",
            "name": "同步 Bot",
            "avatar_id": "jarvis-family-07",
            "parent_agent_id": "jarvis",
            "department": "运营部",
            "fallback_model_id": "sync-backup",
        },
    )
    assert upserted["avatar_id"] == "jarvis-family-07"
    assert upserted["parent_agent_id"] == "jarvis"
    assert upserted["department"] == "运营部"
    assert upserted["fallback_model_id"] == "sync-backup"
    counts = store.migrate_snapshot(
        "alice",
        {
            "bots": [
                {
                    "id": "bot-mig",
                    "name": "迁移 Bot",
                    "avatar_id": "jarvis-family-02",
                    "department": "财务部",
                }
            ]
        },
    )
    assert counts["bots"] == 1
    migrated = store.get_bot(ALICE, "bot-mig")
    assert migrated is not None
    assert migrated["avatar_id"] == "jarvis-family-02"
    assert migrated["department"] == "财务部"
    assert migrated["parent_agent_id"] == ""


# --------------------------------------------------------------------------- #
# 老库增量迁移
# --------------------------------------------------------------------------- #

# UI2 之前的 bots 表结构（已有 shape/system_prompt/tools/probation，
# 独缺本轮四列），模拟存量用户库。
_LEGACY_BOTS_DDL = (
    "CREATE TABLE bots ("
    " id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL,"
    " job TEXT NOT NULL DEFAULT '', personality TEXT NOT NULL DEFAULT '',"
    " idea TEXT NOT NULL DEFAULT '', direction TEXT NOT NULL DEFAULT '',"
    " mood TEXT NOT NULL DEFAULT '', gender TEXT NOT NULL DEFAULT '',"
    " color TEXT NOT NULL DEFAULT '', accessory TEXT NOT NULL DEFAULT '',"
    " shape TEXT NOT NULL DEFAULT '', model_id TEXT NOT NULL DEFAULT '',"
    " system_prompt TEXT NOT NULL DEFAULT '', tools TEXT,"
    " pinned INTEGER NOT NULL DEFAULT 0, hidden INTEGER NOT NULL DEFAULT 0,"
    " group_id TEXT NOT NULL DEFAULT '', routines TEXT NOT NULL DEFAULT '[]',"
    " order_index INTEGER NOT NULL DEFAULT 0,"
    " avatar_url TEXT NOT NULL DEFAULT '', probation TEXT NOT NULL DEFAULT '',"
    " created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
)


def test_legacy_db_migrates_adds_columns_only(tmp_path):
    db_path = str(tmp_path / "workbench.db")
    conn = sqlite3.connect(db_path)
    conn.execute(_LEGACY_BOTS_DDL)
    conn.execute(
        "INSERT INTO bots (id, owner, name, job, created_at, updated_at)"
        " VALUES ('bot-old', 'alice', '旧库 Bot', '会计',"
        " '2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    store = WorkbenchStore(db_path)
    columns = [
        row[1]
        for row in sqlite3.connect(db_path).execute("PRAGMA table_info(bots)")
    ]
    for column in (
        "avatar_id",
        "parent_agent_id",
        "department",
        "fallback_model_id",
    ):
        assert column in columns
    # 已有行数据原样保留，四字段默认空。
    bot = store.get_bot(ALICE, "bot-old")
    assert bot is not None
    assert bot["name"] == "旧库 Bot"
    assert bot["job"] == "会计"
    assert bot["avatar_id"].startswith("jarvis-family-")  # 旧行补默认头像，数据保留
    assert bot["parent_agent_id"] == ""
    assert bot["department"] == ""
    assert bot["fallback_model_id"] == ""
    # 迁移后可写四字段；重开库（迁移幂等）读回不丢。
    updated = store.update_bot(
        ALICE,
        "bot-old",
        {"avatar_id": "jarvis-family-05", "department": "行政部"},
    )
    assert updated is not None
    reopened = WorkbenchStore(db_path).get_bot(ALICE, "bot-old")
    assert reopened is not None
    assert reopened["avatar_id"] == "jarvis-family-05"
    assert reopened["department"] == "行政部"


def test_bot_row_missing_registry_columns_defaults_empty(tmp_path):
    """_bot_row 面对缺四列的老行（迁移前读到的行）默认空串，不 KeyError。"""
    db_path = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(_LEGACY_BOTS_DDL)
    conn.execute(
        "INSERT INTO bots (id, owner, name, created_at, updated_at)"
        " VALUES ('bot-old', 'alice', '旧库 Bot',"
        " '2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"
    )
    row = conn.execute("SELECT * FROM bots WHERE id = 'bot-old'").fetchone()
    conn.close()
    data = _bot_row(row)
    assert data["avatar_id"] == ""
    assert data["parent_agent_id"] == ""
    assert data["department"] == ""
    assert data["fallback_model_id"] == ""


# --------------------------------------------------------------------------- #
# 网关层
# --------------------------------------------------------------------------- #


@pytest.fixture
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "ui2-registry-test-key",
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


def test_gateway_create_get_list_patch_registry_fields(client):
    headers = _register_root(client)
    boss = client.post(
        "/v1/workbench/bots", json={"name": "主管 Bot"}, headers=headers
    )
    assert boss.status_code == 201, boss.text
    boss_id = boss.json()["bot"]["id"]
    assert boss.json()["bot"]["avatar_id"].startswith("jarvis-family-")
    assert boss.json()["bot"]["parent_agent_id"] == ""

    created = client.post(
        "/v1/workbench/bots",
        json={
            "name": "员工 Bot",
            "avatar_id": "jarvis-family-03",
            "parent_agent_id": boss_id,
            "department": "客服部",
            "fallback_model_id": "backup-model",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    bot = created.json()["bot"]
    assert bot["avatar_id"] == "jarvis-family-03"
    assert bot["parent_agent_id"] == boss_id
    assert bot["department"] == "客服部"
    assert bot["fallback_model_id"] == "backup-model"

    fetched = client.get(f"/v1/workbench/bots/{bot['id']}", headers=headers)
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["bot"]["department"] == "客服部"
    listed = client.get("/v1/workbench/bots", headers=headers)
    assert listed.status_code == 200, listed.text
    mine = [b for b in listed.json()["bots"] if b["id"] == bot["id"]]
    assert len(mine) == 1
    assert mine[0]["avatar_id"] == "jarvis-family-03"
    assert mine[0]["parent_agent_id"] == boss_id

    patched = client.patch(
        f"/v1/workbench/bots/{bot['id']}",
        json={
            "avatar_id": "jarvis-family-09",
            "parent_agent_id": "jarvis",
            "department": "销售部",
            "fallback_model_id": "backup-2",
        },
        headers=headers,
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["bot"]["avatar_id"] == "jarvis-family-09"
    assert patched.json()["bot"]["parent_agent_id"] == "jarvis"
    assert patched.json()["bot"]["department"] == "销售部"
    assert patched.json()["bot"]["fallback_model_id"] == "backup-2"

    # 显式 null 清空上级（可空字段语义），其余字段不动。
    cleared = client.patch(
        f"/v1/workbench/bots/{bot['id']}",
        json={"parent_agent_id": None},
        headers=headers,
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["bot"]["parent_agent_id"] == ""
    assert cleared.json()["bot"]["avatar_id"] == "jarvis-family-09"


def test_gateway_invalid_avatar_and_parent_422(client):
    headers = _register_root(client)
    # 00 / 非法 avatar 创建拒绝 422，code 定位字段。
    for bad_avatar in ("jarvis-family-00", "jarvis-family-15", "nonsense"):
        rejected = client.post(
            "/v1/workbench/bots",
            json={"name": "坏头像 Bot", "avatar_id": bad_avatar},
            headers=headers,
        )
        assert rejected.status_code == 422, rejected.text
        assert "invalid_avatar_id" in rejected.text
    # 上级不存在创建拒绝 422。
    rejected = client.post(
        "/v1/workbench/bots",
        json={"name": "无上级 Bot", "parent_agent_id": "bot-ghost"},
        headers=headers,
    )
    assert rejected.status_code == 422, rejected.text
    assert "invalid_parent_agent_id" in rejected.text

    created = client.post(
        "/v1/workbench/bots", json={"name": "正常 Bot"}, headers=headers
    )
    assert created.status_code == 201, created.text
    bot_id = created.json()["bot"]["id"]
    child = client.post(
        "/v1/workbench/bots",
        json={"name": "子 Bot", "parent_agent_id": bot_id},
        headers=headers,
    )
    assert child.status_code == 201, child.text
    child_id = child.json()["bot"]["id"]

    # patch 自指 / 不存在 / 成环一律 422。首位 Bot 是总负责人
    # （chief），本体头像 00 对它合法；成员子 Bot patch 00 仍 422。
    rejected = client.patch(
        f"/v1/workbench/bots/{child_id}",
        json={"avatar_id": "jarvis-family-00"},
        headers=headers,
    )
    assert rejected.status_code == 422, rejected.text
    for payload in (
        {"parent_agent_id": bot_id},
        {"parent_agent_id": "bot-ghost"},
        {"parent_agent_id": child_id},
    ):
        rejected = client.patch(
            f"/v1/workbench/bots/{bot_id}", json=payload, headers=headers
        )
        assert rejected.status_code == 422, rejected.text
    # 全部拒绝后原值不动。
    fetched = client.get(f"/v1/workbench/bots/{bot_id}", headers=headers)
    assert fetched.json()["bot"]["avatar_id"].startswith("jarvis-family-")
    assert fetched.json()["bot"]["parent_agent_id"] == ""


def test_chief_avatar_00_allowed_only_for_chief(store):
    """首位 JARVIS（chief）本体头像 jarvis-family-00 必须能落库；
    普通员工选 00 仍拒绝（Hughes 第二个 Bot 创建不了根因之一）。"""
    chief_cfg = {"identity": {"collaboration_role": "chief", "is_chief": True}}
    chief = _bot(
        store, name="JARVIS", avatar_id="jarvis-family-00",
        advanced_config=chief_cfg,
    )
    assert chief["avatar_id"] == "jarvis-family-00"
    # chief patch 保留 00 合法。
    updated = store.update_bot(ALICE, chief["id"], {"avatar_id": "jarvis-family-00"})
    assert updated["avatar_id"] == "jarvis-family-00"
    # 普通员工创建/patch 用 00 仍拒绝。
    with pytest.raises(RegistryFieldError):
        _bot(store, name="成员", avatar_id="jarvis-family-00")
    member = _bot(store, name="成员二")
    with pytest.raises(RegistryFieldError):
        store.update_bot(ALICE, member["id"], {"avatar_id": "jarvis-family-00"})
