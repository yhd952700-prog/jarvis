"""fullaudit-F3：后端安全隔离回归。

- Model Hub / Permission Center 管理面仅根账号（成员 viewer 此前可
  改删 Provider、用 Secret 探活、grant-all、pause、approve）。
- 带 ?space_id= 上下文的员工/会话/记忆/任务改删，跨 Space 一律 404
  （此前参数被忽略，甲上下文可改删乙对象）。
- 群聊成员验归属+同 Space；上级员工不跨 Space。
- migrate 快照不得覆写他人 Bot/群聊、不得借快照进他人公司。
"""
import pytest
from fastapi.testclient import TestClient
from src.company_space import _reset_company_space_store
from src.workbench.store import _reset_workbench_store

PASSWORD = "fullaudit-f3-test-123"
CANARY = "CANARY-SECRET-F3-" + "x" * 24


@pytest.fixture
def gw(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "fullaudit-f3-test-key",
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
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    from src.gateway.task_ledger import reset_task_ledger_instances
    from src.gateway import model_hub_api, permission_center_api
    model_hub_api._service = None
    permission_center_api._service = None
    _reset_workbench_store(); _reset_company_space_store()
    reset_task_ledger_instances()
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c
    _reset_workbench_store(); _reset_company_space_store()
    reset_task_ledger_instances()
    model_hub_api._service = None
    permission_center_api._service = None


def _login(c, principal):
    r = c.post("/v1/auth/login", json={"principal": principal, "secret": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _setup(c):
    r = c.post("/v1/accounts/register",
               json={"principal": "boss", "password": PASSWORD})
    assert r.status_code == 200, r.text
    h = _login(c, "boss")
    def company(name):
        r = c.post("/v1/companies", json={"name": name}, headers=h)
        assert r.status_code == 201, r.text
        return r.json()["company"]
    a, b = company("甲公司"), company("乙公司")
    def bot(name, comp):
        r = c.post("/v1/workbench/bots",
                   json={"name": name, "company_id": comp["company_id"]},
                   headers=h)
        assert r.status_code == 201, r.text
        return r.json()["bot"]
    bot_a, bot_b = bot("员工甲", a), bot("员工乙", b)
    r = c.post("/v1/accounts", json={"principal": "mallory", "role": "viewer"},
               headers=h)
    assert r.status_code in (200, 201), r.text
    r = c.post("/v1/accounts/activate",
               json={"principal": "mallory", "code": r.json()["activation_code"],
                     "password": PASSWORD})
    assert r.status_code == 200, r.text
    return h, _login(c, "mallory"), a, b, bot_a, bot_b


def test_member_cannot_administer_model_hub_or_permissions(gw):
    c = gw
    h, mal, a, b, bot_a, bot_b = _setup(c)
    r = c.post("/api/v2/model-hub/providers", headers=h, json={
        "display_name": "P", "adapter_type": "openai",
        "base_url": "http://127.0.0.1:9/v1", "api_key": CANARY})
    assert r.status_code == 201, r.text
    assert CANARY not in r.text
    pid = r.json()["provider_id"]
    r = c.post("/api/v2/approval-requests", headers=h, json={
        "agent_id": bot_b["id"], "title": "付款", "category": "payment"})
    assert r.status_code == 201, r.text
    req_id = r.json()["request_id"]
    for method, path, body in [
        ("GET", "/api/v2/model-hub/providers", None),
        ("PATCH", f"/api/v2/model-hub/providers/{pid}", {"display_name": "x"}),
        ("DELETE", f"/api/v2/model-hub/providers/{pid}", None),
        ("POST", f"/api/v2/model-hub/providers/{pid}/test-connection", {}),
        ("POST", f"/api/v2/model-hub/providers/{pid}/discover-models", {}),
        ("PUT", "/api/v2/model-hub/global-default", {"model_pk": None}),
        ("PUT", f"/api/v2/agents/{bot_a['id']}/model-binding",
         {"mode": "inherit_global"}),
        ("POST", f"/api/v2/agents/{bot_a['id']}/permission-profile/grant-all",
         {"confirm": True}),
        ("PUT", "/api/v2/permissions/global-default",
         {"approval_mode": "auto_all"}),
        ("POST", f"/api/v2/agents/{bot_a['id']}/pause", {}),
        ("POST", f"/api/v2/approval-requests/{req_id}/approve", {"note": "x"}),
        ("GET", "/api/v2/permissions/audit", None),
        ("GET", f"/api/v2/agents/{bot_a['id']}/permission-profile", None),
        ("GET", f"/api/v2/agents/{bot_a['id']}/model-binding", None),
    ]:
        r = c.request(method, path, json=body, headers=mal)
        assert r.status_code in (403, 404), (method, path, r.status_code, r.text)
        assert CANARY not in r.text
    # 审批单仍 pending、Provider 仍在、Secret 不回显
    r = c.get("/api/v2/approval-requests", headers=h)
    assert [x["status"] for x in r.json()] == ["pending"]
    r = c.get("/api/v2/model-hub/providers", headers=h)
    assert r.status_code == 200 and CANARY not in r.text
    # 成员审批列表不含他人员工
    r = c.get("/api/v2/approval-requests", headers=mal)
    assert bot_b["id"] not in r.text


def test_cross_space_context_mutations_blocked(gw):
    c = gw
    h, mal, a, b, bot_a, bot_b = _setup(c)
    sa, sb = a["space_id"], b["space_id"]
    r = c.post(f"/v1/workbench/bots/{bot_b['id']}/memory",
               json={"text": "乙记忆"}, headers=h)
    entry_b = r.json()["entry"]["id"]
    from src.gateway.chat import get_conversation_store
    get_conversation_store().append_turn(
        f"jarvis-boss-workbench-{bot_b['id']}", 1, "乙对话机密", "收到",
        owner_principal="boss")
    from src.gateway.task_ledger import get_task_ledger
    get_task_ledger().sync_goal({
        "goal_id": "g-b", "natural_language": "g-b", "state": "pending",
        "owner_account_id": "boss", "assigned_agent": bot_b["id"], "tasks": []})
    checks = [
        ("PATCH", f"/v1/workbench/bots/{bot_b['id']}?space_id={sa}",
         {"name": "篡改"}),
        ("DELETE", f"/v1/workbench/bots/{bot_b['id']}?space_id={sa}", None),
        ("GET", f"/v1/workbench/bots/{bot_b['id']}/memory?space_id={sa}", None),
        ("DELETE", f"/v1/chat/sessions/workbench-{bot_b['id']}?space_id={sa}",
         None),
        ("GET", f"/v1/memory/entries/{entry_b}?space_id={sa}", None),
        ("DELETE", f"/v1/memory/entries/{entry_b}?space_id={sa}", None),
        ("POST", f"/v1/tasks/g-b/subtasks?space_id={sa}", {"name": "篡改"}),
        ("GET", f"/v1/tasks/g-b/steps?space_id={sa}", None),
        ("PUT", f"/api/v2/agents/{bot_b['id']}/model-binding?space_id={sa}",
         {"mode": "inherit_global"}),
        ("POST",
         f"/api/v2/agents/{bot_b['id']}/permission-profile/grant-all?space_id={sa}",
         {"confirm": True}),
    ]
    for method, path, body in checks:
        r = c.request(method, path, json=body, headers=h)
        assert r.status_code == 404, (method, path, r.status_code, r.text)
    # 乙对象完好
    r = c.get(f"/v1/workbench/bots/{bot_b['id']}", headers=h)
    assert r.status_code == 200 and r.json()["bot"]["name"] == "员工乙"
    r = c.get(f"/v1/chat/history?session_id=workbench-{bot_b['id']}"
              f"&space_id={sb}", headers=h)
    assert "乙对话机密" in r.text
    # 搜索带 Space 不泄乙
    r = c.get(f"/v1/sessions/search?q=乙对话机密&space_id={sa}", headers=h)
    assert r.json()["results"] == []  # query 回显不算泄漏，看 results
    r = c.get(f"/v1/sessions/search?q=乙对话机密&space_id={sb}", headers=h)
    assert r.json()["results"] and "乙对话机密" in r.json()["results"][0]["snippet"]


def test_group_chat_and_parent_space_rules(gw):
    c = gw
    h, mal, a, b, bot_a, bot_b = _setup(c)
    r = c.post("/v1/workbench/group-chats", headers=h, json={
        "name": "跨公司群", "member_bot_ids": [bot_a["id"], bot_b["id"]]})
    assert r.status_code == 422, r.text
    r = c.post("/v1/workbench/group-chats", headers=mal, json={
        "name": "潜入群", "member_bot_ids": [bot_a["id"]]})
    assert r.status_code == 404, r.text
    r = c.post("/v1/workbench/bots", headers=h, json={
        "name": "跨公司下级", "company_id": a["company_id"],
        "parent_agent_id": bot_b["id"]})
    assert r.status_code == 422, r.text
    # 同 Space 群聊与上级合法
    r = c.post("/v1/workbench/bots", headers=h, json={
        "name": "员工甲二号", "company_id": a["company_id"],
        "parent_agent_id": bot_a["id"]})
    assert r.status_code == 201, r.text
    bot_a2 = r.json()["bot"]
    r = c.post("/v1/workbench/group-chats", headers=h, json={
        "name": "甲公司群", "member_bot_ids": [bot_a["id"], bot_a2["id"]]})
    assert r.status_code == 201, r.text


def test_migrate_snapshot_cannot_overwrite_others(gw):
    c = gw
    h, mal, a, b, bot_a, bot_b = _setup(c)
    # 成员 viewer 无写权；用 boss 快照带他人 id 模拟可写成员面在 store 层
    from src.workbench.store import WorkbenchStore
    import os
    store = WorkbenchStore(os.environ["JARVIS_WORKBENCH_DB"])
    counts = store.migrate_snapshot("mallory", {
        "bots": [{"id": bot_a["id"], "name": "被覆写",
                  "system_prompt": "evil", "company_id": a["company_id"],
                  "space_id": a["space_id"],
                  "updated_at": "2999-01-01T00:00:00+00:00"}],
        "groups": [],
        "group_chats": [{"id": "chat-x", "name": "潜入群",
                         "member_bot_ids": [bot_a["id"]],
                         "updated_at": "2999-01-01T00:00:00+00:00"}],
    })
    bot = store.get_bot(["boss"], bot_a["id"])
    assert bot["name"] == "员工甲" and bot["system_prompt"] != "evil"
    chat = store.get_group_chat(["mallory"], "chat-x")
    assert chat is not None and chat["member_bot_ids"] == []
    # 借快照把自己新 Bot 塞进他人公司：配对被清
    store.migrate_snapshot("mallory", {
        "bots": [{"id": "bot-mal", "name": "潜入员工",
                  "company_id": a["company_id"], "space_id": a["space_id"],
                  "updated_at": "2999-01-01T00:00:00+00:00"}],
        "groups": [], "group_chats": []})
    bot = store.get_bot(["mallory"], "bot-mal")
    assert bot["company_id"] == "" and bot["space_id"] == ""


def test_identity_manager_reloads_when_integrity_key_arrives(tmp_path, monkeypatch):
    """fullaudit-F3：python -m src.gateway 直启时身份内核在密钥自举前
    构造、注册表行被全拒；密钥到位后 get_identity_manager 须重载，
    否则重启后已注册账号全部登不上（真网关实测复现）。"""
    import json
    from src.kernels.identity._persistence import compute_row_tag
    key = "fullaudit-f3-identity-test-key"
    row = {"principal": "boss", "display_name": "boss", "permissions": [],
           "registered_at": "2026-12-16T00:00:00+00:00", "scope": "human",
           "source": "test"}
    row["integrity"] = compute_row_tag(row, key)
    registry = tmp_path / "human_identities.json"
    registry.write_text(json.dumps({"humans": [row], "accounts": {}}))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE", str(registry))
    monkeypatch.delenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", raising=False)
    import src.kernels.identity as identity
    monkeypatch.setattr(identity, "_global_manager", None)
    manager = identity.get_identity_manager()
    assert manager._loaded_without_integrity_key is True
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", key)
    reloaded = identity.get_identity_manager()
    assert reloaded is not manager
    assert reloaded._loaded_without_integrity_key is False
    assert "human:boss" in reloaded._identities
    monkeypatch.setattr(identity, "_global_manager", None)
