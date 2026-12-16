"""UI/UX 2.0 第 1 步后端补充专属测试（总纲 + 补充决议）。

1. Bot 增量字段 memory_scope（private 默认 / department / global，
   非法 422）+ provider_id（独立不可变 ID 字符串，可空）：
   store 迁移 / create / patch / list / 同步 / 迁移快照贯通。
2. 身份映射只读 Adapter（src/workbench/identity_mapping.py）：
   workbench bots 权威，employees / team members 只读保留旧 ID，
   匹配键 + 冲突标记，绝不写旧库。
3. ChatSession 持久化实体（conversation_store.chat_sessions）：
   只加表（先备份）+ 从标题/消息表回填不删历史，发送/历史路径
   登记，agent_id 由 workbench-{bot_id} 解析，归档字段。

全部用临时库/桩，不触碰真实用户数据。
"""

from __future__ import annotations

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from src.ai.conversation_store import ConversationStore, agent_id_from_session_key
from src.workbench.identity_mapping import (
    build_identity_mapping,
    collect_identity_mapping,
)
from src.workbench.store import (
    RegistryFieldError,
    WorkbenchStore,
    _reset_workbench_store,
)

PASSWORD = "Ui2-supplement-test-123"
ALICE = ["alice"]


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


# --------------------------------------------------------------------------- #
# 1) memory_scope / provider_id：存储层
# --------------------------------------------------------------------------- #


def test_memory_scope_default_and_provider_roundtrip(store):
    plain = store.create_bot("alice", {"name": "默认 Bot"})
    assert plain["memory_scope"] == "private"
    assert plain["provider_id"] == ""

    bot = store.create_bot(
        "alice",
        {
            "name": "部门 Bot",
            "memory_scope": "department",
            "provider_id": "provider-abc123",
        },
    )
    assert bot["memory_scope"] == "department"
    assert bot["provider_id"] == "provider-abc123"
    fetched = store.get_bot(ALICE, bot["id"])
    assert fetched["memory_scope"] == "department"
    assert fetched["provider_id"] == "provider-abc123"
    listed = {b["id"]: b for b in store.list_bots(ALICE)}
    assert listed[bot["id"]]["memory_scope"] == "department"
    assert listed[bot["id"]]["provider_id"] == "provider-abc123"
    assert listed[plain["id"]]["memory_scope"] == "private"

    # patch 改范围/改绑 provider；显式 null 回 private / 解绑。
    patched = store.update_bot(
        ALICE, bot["id"], {"memory_scope": "global", "provider_id": "prov-2"}
    )
    assert patched["memory_scope"] == "global"
    assert patched["provider_id"] == "prov-2"
    cleared = store.update_bot(
        ALICE, bot["id"], {"memory_scope": None, "provider_id": ""}
    )
    assert cleared["memory_scope"] == "private"
    assert cleared["provider_id"] == ""


@pytest.mark.parametrize("bad_scope", ["public", "team", "all", "部门"])
def test_invalid_memory_scope_rejected(store, bad_scope):
    with pytest.raises(RegistryFieldError) as excinfo:
        store.create_bot("alice", {"name": "坏范围", "memory_scope": bad_scope})
    assert excinfo.value.code == "invalid_memory_scope"
    bot = store.create_bot("alice", {"name": "正常 Bot"})
    with pytest.raises(RegistryFieldError):
        store.update_bot(ALICE, bot["id"], {"memory_scope": bad_scope})
    # 拒绝后原值不动、无半成品。
    assert store.get_bot(ALICE, bot["id"])["memory_scope"] == "private"
    assert len(store.list_bots(ALICE)) == 1


def test_memory_scope_case_and_blank_normalised(store):
    bot = store.create_bot("alice", {"name": "大小写", "memory_scope": " Global "})
    assert bot["memory_scope"] == "global"
    blank = store.create_bot("alice", {"name": "空范围", "memory_scope": ""})
    assert blank["memory_scope"] == "private"


def test_old_db_migration_adds_columns_with_defaults(tmp_path):
    db_path = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(db_path)
    # 补充决议之前的 schema（含 Registry 四字段、无新两字段）。
    conn.execute(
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
        " avatar_id TEXT NOT NULL DEFAULT '',"
        " parent_agent_id TEXT NOT NULL DEFAULT '',"
        " department TEXT NOT NULL DEFAULT '',"
        " fallback_model_id TEXT NOT NULL DEFAULT '',"
        " created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO bots (id, owner, name, created_at, updated_at)"
        " VALUES ('bot-old', 'alice', '旧 Bot',"
        " '2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    reopened = WorkbenchStore(db_path)
    bot = reopened.get_bot(ALICE, "bot-old")
    assert bot["memory_scope"] == "private"
    assert bot["provider_id"] == ""
    # 重复打开幂等，旧行不丢。
    again = WorkbenchStore(db_path).get_bot(ALICE, "bot-old")
    assert again["name"] == "旧 Bot"
    assert again["memory_scope"] == "private"


def test_sync_and_snapshot_preserve_new_fields(store):
    synced = store.upsert_bot_for_sync(
        "alice",
        {
            "id": "bot-sync",
            "name": "同步 Bot",
            "memory_scope": "department",
            "provider_id": "prov-sync",
        },
    )
    assert synced["memory_scope"] == "department"
    assert synced["provider_id"] == "prov-sync"
    # 同步路径非法范围宽容回 private，不拖垮整批同步。
    tolerated = store.upsert_bot_for_sync(
        "alice",
        {"id": "bot-sync-2", "name": "坏范围同步", "memory_scope": "public"},
    )
    assert tolerated["memory_scope"] == "private"

    counts = store.migrate_snapshot(
        "alice",
        {
            "bots": [
                {
                    "id": "bot-snap",
                    "name": "快照 Bot",
                    "memory_scope": "global",
                    "provider_id": "prov-snap",
                    "updated_at": "2999-01-01T00:00:00+00:00",
                }
            ]
        },
    )
    assert counts["bots"] == 1
    snap = store.get_bot(ALICE, "bot-snap")
    assert snap["memory_scope"] == "global"
    assert snap["provider_id"] == "prov-snap"


# --------------------------------------------------------------------------- #
# 1) memory_scope / provider_id：网关层 422
# --------------------------------------------------------------------------- #


@pytest.fixture
def env(tmp_path, monkeypatch):
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "ui2-supplement-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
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


def _register_root(client: TestClient) -> dict:
    response = client.post(
        "/v1/accounts/register",
        json={"principal": "boss", "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    login = client.post(
        "/v1/auth/login", json={"principal": "boss", "secret": PASSWORD}
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_gateway_memory_scope_provider_and_422(client):
    headers = _register_root(client)
    created = client.post(
        "/v1/workbench/bots",
        json={
            "name": "范围 Bot",
            "memory_scope": "department",
            "provider_id": "provider-xyz",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    bot = created.json()["bot"]
    assert bot["memory_scope"] == "department"
    assert bot["provider_id"] == "provider-xyz"

    plain = client.post(
        "/v1/workbench/bots", json={"name": "默认 Bot"}, headers=headers
    )
    assert plain.json()["bot"]["memory_scope"] == "private"
    assert plain.json()["bot"]["provider_id"] == ""

    listed = client.get("/v1/workbench/bots", headers=headers)
    mine = [b for b in listed.json()["bots"] if b["id"] == bot["id"]]
    assert mine[0]["memory_scope"] == "department"
    assert mine[0]["provider_id"] == "provider-xyz"

    patched = client.patch(
        f"/v1/workbench/bots/{bot['id']}",
        json={"memory_scope": "global", "provider_id": None},
        headers=headers,
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["bot"]["memory_scope"] == "global"
    assert patched.json()["bot"]["provider_id"] == ""

    rejected = client.post(
        "/v1/workbench/bots",
        json={"name": "坏范围 Bot", "memory_scope": "public"},
        headers=headers,
    )
    assert rejected.status_code == 422, rejected.text
    assert "invalid_memory_scope" in rejected.text
    rejected_patch = client.patch(
        f"/v1/workbench/bots/{bot['id']}",
        json={"memory_scope": "everyone"},
        headers=headers,
    )
    assert rejected_patch.status_code == 422, rejected_patch.text
    fetched = client.get(f"/v1/workbench/bots/{bot['id']}", headers=headers)
    assert fetched.json()["bot"]["memory_scope"] == "global"


# --------------------------------------------------------------------------- #
# 2) 身份映射只读 Adapter
# --------------------------------------------------------------------------- #


def test_identity_mapping_matched_and_legacy_ids_preserved():
    mapping = build_identity_mapping(
        bots=[{"id": "bot-1", "name": "研究员", "owner": "alice"}],
        employees=[
            {
                "name": "研究员",
                "employee_id": "emp-001",
                "owner_account_id": "alice",
            }
        ],
        team_members=[
            {
                "member_id": "member-9",
                "name": "研究员",
                "owner": "alice",
                "kind": "research",
            }
        ],
    )
    assert mapping["authoritative_source"] == "workbench_bots"
    assert mapping["read_only"] is True
    assert "取消多头写入" in mapping["write_policy"]
    assert mapping["summary"]["matched"] == 1
    entry = mapping["entries"][0]
    assert entry["canonical_id"] == "bot-1"
    assert entry["match_status"] == "matched"
    assert entry["conflict"] is False
    assert entry["match_key"] == "alice|研究员"
    # 旧 ID 原样保留。
    assert entry["legacy_ids"] == {
        "employees": ["emp-001"],
        "team_members": ["member-9"],
    }


def test_identity_mapping_conflicts_and_legacy_only():
    mapping = build_identity_mapping(
        bots=[
            {"id": "bot-1", "name": "同名", "owner": "alice"},
            {"id": "bot-2", "name": "同名", "owner": "alice"},
            {"id": "bot-3", "name": "独行", "owner": "alice"},
        ],
        employees=[
            # 同名对两个 Bot：歧义冲突，不自动挑。
            {"name": "同名", "employee_id": "emp-1", "owner_account_id": "alice"},
            # 同名但 owner 不同：不是同一个人。
            {"name": "独行", "employee_id": "emp-2", "owner_account_id": "bob"},
            # 无任何对应：legacy_only，旧 ID 保留（无 employee_id 退回名字键）。
            {"name": "老员工", "owner_account_id": "alice"},
        ],
        team_members=[],
    )
    by_status = {}
    for entry in mapping["entries"]:
        by_status.setdefault(entry["match_status"], []).append(entry)
    assert mapping["summary"]["conflict"] >= 3
    ambiguous = [
        e for e in mapping["entries"] if "ambiguous_name_match" in e["conflicts"]
    ]
    assert len(ambiguous) == 1
    assert sorted(ambiguous[0]["candidate_canonical_ids"]) == ["bot-1", "bot-2"]
    assert ambiguous[0]["legacy_ids"]["employees"] == ["emp-1"]
    owner_mismatch = [
        e for e in mapping["entries"] if "owner_mismatch" in e["conflicts"]
    ]
    assert any(e["legacy_ids"]["employees"] == ["emp-2"] for e in owner_mismatch)
    legacy_only = [
        e
        for e in mapping["entries"]
        if e["display_name"] == "老员工" and e["match_status"] == "legacy_only"
    ]
    assert len(legacy_only) == 1
    assert legacy_only[0]["legacy_ids"]["employees"] == ["老员工"]
    assert legacy_only[0]["canonical_id"] is None


def test_identity_mapping_id_match_name_mismatch_conflict():
    mapping = build_identity_mapping(
        bots=[{"id": "bot-1", "name": "新名字", "owner": "alice"}],
        employees=[
            {"name": "旧名字", "employee_id": "bot-1", "owner_account_id": "alice"}
        ],
    )
    entry = mapping["entries"][0]
    assert entry["canonical_id"] == "bot-1"
    assert entry["match_status"] == "conflict"
    assert "id_name_mismatch" in entry["conflicts"]


class _ReadOnlyStub:
    """只读桩：任何写方法被调用即炸，证明 Adapter 不写旧库。"""

    def __init__(self, **readers):
        self._readers = readers

    def __getattr__(self, name):
        if name in self._readers:
            return self._readers[name]
        raise AssertionError(f"identity mapping must not call {name}")


def test_collect_identity_mapping_read_only_with_stubs(store, tmp_path):
    bot = store.create_bot("alice", {"name": "研究员"})
    employees_file = tmp_path / "jarvis_employees.json"
    employees_file.write_text(
        json.dumps(
            {
                "version": 1,
                "employees": {
                    "研究员": {
                        "name": "研究员",
                        "employee_id": "emp-001",
                        "owner_account_id": "alice",
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    before = employees_file.read_bytes()

    from src.ai.employee_store import EmployeeStore
    from src.team.store import TeamStore

    team_store = TeamStore(str(tmp_path / "team_tasks.db"))
    member = team_store.create_member("alice", "research", "研究员")
    team_db_before = (tmp_path / "team_tasks.db").read_bytes()

    mapping = collect_identity_mapping(
        ["alice"],
        workbench_store=store,
        employee_store=EmployeeStore(str(employees_file)),
        team_store=_ReadOnlyStub(
            list_members=lambda owner: team_store.list_members(owner)
        ),
    )
    assert mapping["summary"]["matched"] == 1
    entry = [e for e in mapping["entries"] if e["canonical_id"] == bot["id"]][0]
    assert entry["legacy_ids"]["employees"] == ["emp-001"]
    assert entry["legacy_ids"]["team_members"] == [member["member_id"]]
    # 旧库零写入：文件内容逐字节不变。
    assert employees_file.read_bytes() == before
    assert (tmp_path / "team_tasks.db").read_bytes() == team_db_before


# --------------------------------------------------------------------------- #
# 3) ChatSession 持久化实体
# --------------------------------------------------------------------------- #


def _seed_legacy_conversation_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE conversation_turns (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            principal_id TEXT NOT NULL,
            turn INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at REAL NOT NULL,
            owner_principal TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE conversation_session_titles (
            principal_id TEXT PRIMARY KEY,
            title TEXT NOT NULL DEFAULT '',
            updated_at REAL NOT NULL
        );
        """
    )
    conn.executemany(
        "INSERT INTO conversation_turns"
        " (principal_id, turn, role, content, created_at, owner_principal)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("jarvis-alice-workbench-bot-1", 1, "user", "你好", 1000.0, "alice"),
            ("jarvis-alice-workbench-bot-1", 1, "assistant", "在", 1005.0, "alice"),
            ("jarvis-alice-default", 1, "user", "默认会话", 2000.0, "alice"),
            ("jarvis-workbench-bot-2", 1, "user", "旧键会话", 3000.0, ""),
        ],
    )
    conn.executemany(
        "INSERT INTO conversation_session_titles VALUES (?, ?, ?)",
        [
            ("jarvis-alice-workbench-bot-1", "研究对话", 1006.0),
            ("jarvis-alice-title-only", "只有标题", 4000.0),
        ],
    )
    conn.commit()
    conn.close()


def test_chat_sessions_backfill_backup_and_history_preserved(tmp_path):
    db_path = str(tmp_path / "conversation_store.db")
    _seed_legacy_conversation_db(db_path)

    store = ConversationStore(db_path)
    sessions = {s["session_id"]: s for s in store.list_chat_sessions()}
    assert set(sessions) == {
        "jarvis-alice-workbench-bot-1",
        "jarvis-alice-default",
        "jarvis-workbench-bot-2",
        "jarvis-alice-title-only",
    }
    bot_session = sessions["jarvis-alice-workbench-bot-1"]
    assert bot_session["agent_id"] == "bot-1"
    assert bot_session["owner_principal"] == "alice"
    assert bot_session["title"] == "研究对话"
    assert bot_session["archived"] is False
    assert bot_session["created_at"] == 1000.0
    assert bot_session["updated_at"] == 1005.0
    assert bot_session["bare_session_id"] == "workbench-bot-1"
    assert sessions["jarvis-alice-default"]["agent_id"] == "jarvis"
    # 旧键 workbench 会话同样解析出 Bot。
    assert sessions["jarvis-workbench-bot-2"]["agent_id"] == "bot-2"
    assert sessions["jarvis-alice-title-only"]["title"] == "只有标题"

    # 先备份式：老库首次加表留了整库备份，备份里没有 chat_sessions。
    backup = tmp_path / "conversation_store.db.pre-chat-sessions.bak"
    assert backup.is_file()
    conn = sqlite3.connect(str(backup))
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    conn.close()
    assert "chat_sessions" not in tables
    assert "conversation_turns" in tables

    # 历史不删：消息与标题原样还在。
    assert len(store.load("jarvis-alice-workbench-bot-1")) == 2
    assert store.get_session_title("jarvis-alice-workbench-bot-1") == "研究对话"

    # 回填幂等：重开不重复、不覆盖归档状态。
    store.set_chat_session_archived("workbench-bot-1", True, "alice")
    reopened = ConversationStore(db_path)
    assert reopened.backfill_chat_sessions() == 0
    again = reopened.get_chat_session("workbench-bot-1", "alice")
    assert again["archived"] is True
    assert again["title"] == "研究对话"


def test_chat_session_register_send_history_and_archive(tmp_path):
    store = ConversationStore(str(tmp_path / "conversation_store.db"))

    # 登记口：裸 workbench 会话解析 agent，普通会话归 jarvis。
    registered = store.register_chat_session("workbench-bot-9", "alice")
    assert registered["session_id"] == "jarvis-alice-workbench-bot-9"
    assert registered["agent_id"] == "bot-9"
    assert registered["owner_principal"] == "alice"
    assert registered["archived"] is False
    plain = store.register_chat_session("default", "alice")
    assert plain["agent_id"] == "jarvis"

    # 发送路径登记：append / presave 同事务建实体。
    store.append(
        "jarvis-alice-workbench-bot-7", 1, "user", "hi", owner_principal="alice"
    )
    sent = store.get_chat_session("workbench-bot-7", "alice")
    assert sent is not None and sent["agent_id"] == "bot-7"
    store.presave_user_turn(
        "jarvis-alice-workbench-bot-8",
        "预存",
        client_request_id="req-1",
        owner_principal="alice",
    )
    presaved = store.get_chat_session("workbench-bot-8", "alice")
    assert presaved is not None and presaved["agent_id"] == "bot-8"

    # 归档字段：归档后登记/发送不自动取消归档；可取消归档。
    archived = store.set_chat_session_archived("workbench-bot-9", True, "alice")
    assert archived["archived"] is True
    store.register_chat_session("workbench-bot-9", "alice")
    assert store.get_chat_session("workbench-bot-9", "alice")["archived"] is True
    active = store.list_chat_sessions(
        owner_principal="alice", include_archived=False
    )
    assert all(not s["archived"] for s in active)
    assert "jarvis-alice-workbench-bot-9" not in {
        s["session_id"] for s in active
    }
    unarchived = store.set_chat_session_archived("workbench-bot-9", False, "alice")
    assert unarchived["archived"] is False
    assert store.set_chat_session_archived("nope", True, "alice") is None

    # 改名同步实体标题；删会话清实体。
    store.set_session_title("jarvis-alice-workbench-bot-9", "新标题")
    assert store.get_chat_session("workbench-bot-9", "alice")["title"] == "新标题"
    store.clear("jarvis-alice-workbench-bot-9")
    assert store.get_chat_session("workbench-bot-9", "alice") is None


def test_agent_id_from_session_key_variants():
    assert agent_id_from_session_key("workbench-bot-1") == "bot-1"
    assert agent_id_from_session_key("jarvis-alice-workbench-bot-1", "alice") == "bot-1"
    assert agent_id_from_session_key("jarvis-workbench-bot-2") == "bot-2"
    assert agent_id_from_session_key("jarvis-alice-default", "alice") == "jarvis"
    assert agent_id_from_session_key("default") == "jarvis"
    assert agent_id_from_session_key("workbench-") == "jarvis"


def test_gateway_history_path_registers_chat_session(tmp_path, monkeypatch):
    """历史路径（read_history）登记实体，agent 由 workbench 会话解析。"""
    import src.gateway.chat as chat_module

    store = ConversationStore(str(tmp_path / "conversation_store.db"))
    store.append(
        "jarvis-alice-workbench-bot-5", 1, "user", "历史", owner_principal="alice"
    )
    # 先清掉发送路径登记的实体，证明历史路径会补登记。
    conn = sqlite3.connect(store.db_path)
    conn.execute("DELETE FROM chat_sessions")
    conn.commit()
    conn.close()
    assert store.list_chat_sessions() == []

    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: store)
    payload = chat_module.read_history("workbench-bot-5", "alice")
    assert payload["total"] == 1
    session = store.get_chat_session("workbench-bot-5", "alice")
    assert session is not None
    assert session["agent_id"] == "bot-5"
    assert session["owner_principal"] == "alice"
