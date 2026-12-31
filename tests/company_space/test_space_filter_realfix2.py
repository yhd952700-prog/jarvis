"""realfix2-B：tasks/chat_sessions space_id 真列 + 五项 Space 过滤。"""
import os, shutil, sqlite3
import pytest
from fastapi.testclient import TestClient
from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.workbench.store import _reset_workbench_store
from tests.auth_fixture import login_response, register_response

PASSWORD = "realfix2-b-pass-123"

@pytest.fixture
def company_env(tmp_path, monkeypatch):
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    store = CompanySpaceStore(db)
    a = store.create_company("公司A", "boss"); b = store.create_company("公司B", "boss")
    store.bind_bot("bot-a", a["company_id"]); store.bind_bot("bot-b", b["company_id"])
    yield {"a": a, "b": b, "store": store, "db": db}
    _reset_company_space_store()

def _goal(gid, agent=None):
    e = {"goal_id": gid, "natural_language": gid, "state": "pending",
         "owner_account_id": "boss", "tasks": []}
    if agent: e["assigned_agent"] = agent
    return e

def test_task_space_column_write_filter_and_reassign(tmp_path, company_env):
    from src.gateway.task_ledger import TaskLedger
    led = TaskLedger(str(tmp_path / "ledger.db"))
    led.sync_goal(_goal("g-a", "bot-a")); led.sync_goal(_goal("g-b", "bot-b"))
    led.sync_goal(_goal("g-none"))
    assert led.get_task("g-a")["space_id"] == company_env["a"]["space_id"]
    assert led.get_task("g-none")["space_id"] is None
    items = led.list_tasks(space_id=company_env["a"]["space_id"])["items"]
    assert [t["task_id"] for t in items] == ["g-a"]
    assert led.list_tasks()["total"] == 3  # 无参数旧行为
    # 改派到 B 员工 -> space 跟随；接管保留原归属（主人复核接力③：
    # space_id 是任务所属公司，不是执行者绑定，置 NULL 会从原
    # Space 视图消失且隔离放宽成全局）
    led.set_assignee("g-a", assignee_type="agent", assignee_id="bot-b", assignee_name="")
    assert led.get_task("g-a")["space_id"] == company_env["b"]["space_id"]
    led.takeover("g-a", principal="boss")
    assert led.get_task("g-a")["space_id"] == company_env["b"]["space_id"]
    led.close()

def test_task_migration_backup_backfill_rollback(tmp_path, company_env):
    from src.gateway.task_ledger import TaskLedger
    path = str(tmp_path / "ledger.db")
    led = TaskLedger(path)
    led.sync_goal(_goal("g-a", "bot-a")); led.sync_goal(_goal("g-none"))
    led.close()
    # 模拟老库：去掉 space_id 列与索引
    conn = sqlite3.connect(path)
    conn.execute("DROP INDEX idx_tasks_space")
    conn.execute("ALTER TABLE tasks DROP COLUMN space_id"); conn.commit(); conn.close()
    led = TaskLedger(path)  # 迁移：备份+加列+回填
    assert led.space_migration_backup and os.path.exists(led.space_migration_backup)
    assert led.space_backfill_count == 1
    assert led.get_task("g-a")["space_id"] == company_env["a"]["space_id"]
    assert led.get_task("g-none")["space_id"] is None
    led.close()
    # 回滚实测：备份覆盖原 DB -> 老 schema、数据完整
    shutil.copyfile(led.space_migration_backup, path)
    conn = sqlite3.connect(path)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(tasks)")}
    assert "space_id" not in cols
    assert conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 2
    conn.close()

def test_chat_session_space_column_migration_and_filter(tmp_path, company_env):
    from src.ai.conversation_store import ConversationStore
    path = str(tmp_path / "conv.db")
    st = ConversationStore(path)
    row = st.register_chat_session("workbench-bot-a", "boss")
    assert row["space_id"] == company_env["a"]["space_id"]
    st.register_chat_session("workbench-bot-b", "boss")
    st.register_chat_session("default", "boss")
    assert [r["bare_session_id"] for r in
            st.list_chat_sessions(space_id=company_env["a"]["space_id"])] == ["workbench-bot-a"]
    st._conn.close()
    conn = sqlite3.connect(path)
    conn.execute("DROP INDEX idx_chat_sessions_space")
    conn.execute("ALTER TABLE chat_sessions DROP COLUMN space_id")
    conn.commit(); conn.close()
    st = ConversationStore(path)  # 迁移备份+回填
    assert st.space_migration_backup and os.path.exists(st.space_migration_backup)
    assert st.space_backfill_count == 2
    assert st.get_chat_session("workbench-bot-b", "boss")["space_id"] == company_env["b"]["space_id"]
    assert st.get_chat_session("default", "boss")["space_id"] is None
    st._conn.close()
    shutil.copyfile(st.space_migration_backup, path)  # 回滚
    conn = sqlite3.connect(path)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(chat_sessions)")}
    assert "space_id" not in cols
    assert conn.execute("SELECT COUNT(*) FROM chat_sessions").fetchone()[0] == 3
    conn.close()

@pytest.fixture
def gw(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "realfix2-b-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_TASK_LEDGER_DB": str(tmp_path / "ledger.db"),
        "JARVIS_ACCOUNT_MEMORY_DB": str(tmp_path / "memory.db"),
        "JARVIS_MODEL_HUB_DB": str(tmp_path / "model_hub.db"),
        "JARVIS_PERMISSION_CENTER_DB": str(tmp_path / "perm.db"),
        "JARVIS_ACCOUNT_USAGE_DB": str(tmp_path / "usage.db"),
        "CONVERSATION_DB_PATH": str(tmp_path / "conv.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items(): monkeypatch.setenv(k, v)
    import src.kernels.identity as m; monkeypatch.setattr(m, "_global_manager", None)
    from src.gateway.task_ledger import reset_task_ledger_instances
    _reset_workbench_store(); _reset_company_space_store(); reset_task_ledger_instances()
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c, vals
    _reset_workbench_store(); _reset_company_space_store(); reset_task_ledger_instances()

def _auth(c):
    r = register_response(principal="boss", password=PASSWORD)
    assert r.status_code == 200, r.text
    r = login_response(principal="boss", secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def test_gateway_space_isolation_all_surfaces(gw):
    c, vals = gw
    h = _auth(c)
    def company(name):
        r = c.post("/v1/companies", json={"name": name}, headers=h)
        assert r.status_code == 201, r.text
        return r.json()["company"]
    a, b = company("公司A"), company("公司B")
    def bot(name, comp):
        r = c.post("/v1/workbench/bots", json={"name": name, "company_id": comp["company_id"]}, headers=h)
        assert r.status_code == 201, r.text
        return r.json()["bot"]
    bot_a, bot_b = bot("员工甲", a), bot("员工乙", b)
    # 任务播种（台账同步写入口）+ 会话登记（历史路径登记）
    from src.gateway.task_ledger import get_task_ledger
    led = get_task_ledger()
    for gid, bid in (("g-a", bot_a["id"]), ("g-b", bot_b["id"])):
        e = _goal(gid, bid); led.sync_goal(e)
    led.sync_goal(_goal("g-none"))
    from src.gateway.chat import get_conversation_store
    conv = get_conversation_store()
    for bid in (bot_a["id"], bot_b["id"]):
        conv.append_turn(f"jarvis-boss-workbench-{bid}", 1, "你好", "您好",
                         owner_principal="boss")
    # 任务列表真过滤 + 跨 Space 单查 404
    r = c.get(f"/v1/tasks?space_id={a['space_id']}", headers=h)
    assert [t["task_id"] for t in r.json()["items"]] == ["g-a"], r.text
    assert c.get(f"/v1/tasks/g-b?space_id={a['space_id']}", headers=h).status_code == 404
    assert c.get(f"/v1/tasks/g-a?space_id={a['space_id']}", headers=h).status_code == 200
    # 会话列表真过滤 + 跨 Space 历史 404
    r = c.get(f"/v1/chat/sessions?space_id={a['space_id']}", headers=h)
    assert r.json()["sessions"] == [f"workbench-{bot_a['id']}"], r.text
    r = c.get(f"/v1/chat/history?session_id=workbench-{bot_b['id']}&space_id={a['space_id']}", headers=h)
    assert r.status_code == 404, r.text
    # Memory：bot tag 条目 + decisions bot_id 列
    from src.gateway.account_memory import record_entry_for_owner, record_decision
    record_entry_for_owner("boss", "甲的记忆", source="bot", tags=[f"bot:{bot_a['id']}"])
    record_entry_for_owner("boss", "乙的记忆", source="bot", tags=[f"bot:{bot_b['id']}"])
    record_entry_for_owner("boss", "账号级记忆", source="user", tags=[])
    r = c.get(f"/v1/memory/entries?space_id={a['space_id']}", headers=h)
    assert [e["text"] for e in r.json()["entries"]] == ["甲的记忆"], r.text
    record_decision("boss", "触发甲", "动作甲", bot_id=bot_a["id"])
    record_decision("boss", "触发乙", "动作乙", bot_id=bot_b["id"])
    record_decision("boss", "全局触发", "全局动作", bot_id="")
    r = c.get(f"/v1/memory/decisions?space_id={a['space_id']}", headers=h)
    assert [d["trigger"] for d in r.json()["decisions"]] == ["触发甲"], r.text
    assert c.get("/v1/memory/entries?space_id=sp-nope", headers=h).status_code == 404
    # 模型绑定列表
    for bid in (bot_a["id"], bot_b["id"]):
        r = c.put(f"/api/v2/agents/{bid}/model-binding", json={"mode": "inherit_global"}, headers=h)
        assert r.status_code == 200, r.text
    r = c.get(f"/api/v2/model-bindings?space_id={a['space_id']}", headers=h)
    assert [x["agent_id"] for x in r.json()["bindings"]] == [bot_a["id"]], r.text
    assert c.get("/api/v2/model-bindings?space_id=sp-nope", headers=h).status_code == 404
    # 权限列表
    for bid in (bot_a["id"], bot_b["id"]):
        r = c.put(f"/api/v2/agents/{bid}/permission-profile",
                  json={"mode": "inherit_global"}, headers=h)
        assert r.status_code == 200, r.text
    r = c.get(f"/api/v2/permissions/agent-permissions?space_id={a['space_id']}", headers=h)
    assert [x["agent_id"] for x in r.json()["agent_permissions"]] == [bot_a["id"]], r.text
    assert c.get("/api/v2/permissions/agent-permissions?space_id=sp-nope", headers=h).status_code == 404
    # 用量聚合
    from src.gateway.account_usage import record_usage
    assert record_usage(actor="boss", key_owner="boss", model="m1", tokens_in=10,
                        tokens_out=5, session_id=f"workbench-{bot_a['id']}",
                        correlation_id="u-a")
    assert record_usage(actor="boss", key_owner="boss", model="m1", tokens_in=100,
                        tokens_out=50, session_id=f"workbench-{bot_b['id']}",
                        correlation_id="u-b")
    r = c.get(f"/v1/usage/summary?space_id={a['space_id']}", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["calls"] == 1 and body["total_tokens"] == 15, body
    assert [x["bot_id"] for x in body["by_bot"]] == [bot_a["id"]]
    assert c.get("/v1/usage/summary?space_id=sp-nope", headers=h).status_code == 404
    r = c.get(f"/v1/usage/by-task?space_id={b['space_id']}", headers=h)
    assert [t["task_id"] for t in r.json()["tasks"]] == [f"workbench-{bot_b['id']}"], r.text
