"""sup-idempotency 扩展批：创建/决定类端点 Idempotency-Key 落库回放。

口径与首批一致（gateway/idempotency.py）：同键同体回放只一份、
同键异体 409 idempotency_key_reuse、并发同键只执行一次、
重启（重置单例/新 store 实例读同一 DB）后仍回放、无键行为不变。
"""
import sqlite3
import threading
import time

import pytest
from fastapi.testclient import TestClient

from src.company_space import _reset_company_space_store
from src.gateway.idempotency import (
    IdempotencyConflict, IdempotencyStore, _reset_idempotency_store,
    redact_secret_fields, request_fingerprint)
from src.workbench.store import _reset_workbench_store
from tests.auth_fixture import create_member_response, login_response, register_response

PASSWORD = "idem-expansion-pass-1"


# ---- store 层：并发 / 跨实例 / 动态状态码 / 密钥脱敏 ----

def test_store_concurrent_same_key_executes_once(tmp_path):
    store = IdempotencyStore(tmp_path / "idem.db")
    fp = request_fingerprint("POST", "/x", {"a": 1})
    calls, results, conflicts = [], [], []

    def fn():
        calls.append(1)
        time.sleep(0.3)
        return {"n": len(calls)}

    def worker():
        try:
            results.append(store.execute("boss", "k", fp, "POST /x", 201, fn))
        except IdempotencyConflict as e:
            conflicts.append(e.code)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(calls) == 1
    assert len(results) == 1 and results[0][2] is False
    assert conflicts == ["idempotency_in_progress"] * 7
    # 完成后同键回放（重启语义：新实例读同一 DB 文件）
    store2 = IdempotencyStore(tmp_path / "idem.db")
    status, body, replayed = store2.execute(
        "boss", "k", fp, "POST /x", 201, fn)
    assert (status, body, replayed) == (201, {"n": 1}, True)
    assert len(calls) == 1


def test_store_two_instances_claim_unique(tmp_path):
    """两进程模拟：两个 store 实例同 DB 并发 claim，唯一约束只放行一个。"""
    db = tmp_path / "idem.db"
    stores = [IdempotencyStore(db), IdempotencyStore(db)]
    fp = request_fingerprint("POST", "/y", {"b": 2})
    calls = []

    def fn():
        calls.append(1)
        time.sleep(0.3)
        return {"ok": True}

    outcomes = []

    def worker(store):
        try:
            outcomes.append(("ok", store.execute(
                "boss", "k2", fp, "POST /y", 200, fn)))
        except IdempotencyConflict as e:
            outcomes.append(("conflict", e.code))

    threads = [threading.Thread(target=worker, args=(s,)) for s in stores]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(calls) == 1
    assert sorted(o[0] for o in outcomes) == ["conflict", "ok"]


def test_store_dynamic_status_and_secret_redaction(tmp_path):
    store = IdempotencyStore(tmp_path / "idem.db")
    body = {"label": "x", "api_key": "super-secret-value",
            "nested": {"token": "tok-123"}}
    redacted = redact_secret_fields(body)
    assert "super-secret-value" not in str(redacted)
    assert "tok-123" not in str(redacted)
    # 异密钥 -> 异指纹（409 语义成立），明文不落库
    fp1 = request_fingerprint("POST", "/z", redacted)
    fp2 = request_fingerprint(
        "POST", "/z", redact_secret_fields({**body, "api_key": "other"}))
    assert fp1 != fp2
    status, payload, _ = store.execute(
        "boss", "dyn", fp1, "POST /z", 201, lambda: (200, {"created": 0}))
    assert (status, payload) == (200, {"created": 0})
    status, payload, replayed = store.execute(
        "boss", "dyn", fp1, "POST /z", 201, lambda: (201, {"created": 9}))
    assert (status, payload, replayed) == (200, {"created": 0}, True)
    raw = sqlite3.connect(tmp_path / "idem.db").execute(
        "SELECT fingerprint, response_body FROM idempotency_keys").fetchall()
    assert "super-secret-value" not in str(raw)


# ---- 网关层 ----


@pytest.fixture(autouse=True)
def _fake_upstream_validators(monkeypatch):
    """假上游验证通过：本文件不测上游校验口径（回归测试锁定），
    避免假 token 碰真网。"""
    import src.integrations.connection_center as _cc
    monkeypatch.setattr(_cc, "_default_slack_validator",
                        lambda token: True)
    monkeypatch.setattr(_cc, "_default_wordpress_validator",
                        lambda u, n, p: True)
    import src.integrations.connect_apps as _ca
    monkeypatch.setattr(_ca, "verify_api_key_upstream",
                        lambda service_id, api_key: True)

@pytest.fixture
def env(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "idem-exp-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_IDEMPOTENCY_DB": str(tmp_path / "idempotency.db"),
        "JARVIS_SPACES_DB": str(tmp_path / "spaces.db"),
        "JARVIS_WORKFLOW_DB": str(tmp_path / "workflow.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
        "JARVIS_WORKSPACE_ROOT": str(tmp_path / "workspace"),
        "JARVIS_SECRET_DEV_EPHEMERAL": "1",
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    from src.workflow.engine import reset_workflow_runtime
    from src.workflow.store import reset_workflow_stores
    from src.gateway import connect_apps as _ca
    from src.gateway import model_hub_api as _mh
    from src.gateway.task_ledger import reset_task_ledger_instances
    from src.gateway.ai_management import AIStateManager
    def _reset_all():
        _reset_workbench_store(); _reset_company_space_store()
        _reset_idempotency_store()
        reset_workflow_stores(); reset_workflow_runtime()
        _ca.set_service(None); _ca.set_center(None)
        _mh._service = None
        reset_task_ledger_instances()
        AIStateManager._instance = None
    _reset_all()
    yield vals
    _reset_all()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c


def _auth(client):
    r = register_response(principal="boss", password=PASSWORD)
    assert r.status_code == 200, r.text
    r = login_response(principal="boss", secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _replay(client, url, payload, headers, key):
    hk = {**headers, "Idempotency-Key": key}
    r1 = client.post(url, json=payload, headers=hk)
    r2 = client.post(url, json=payload, headers=hk)
    assert r1.status_code == r2.status_code, (r1.text, r2.text)
    assert r1.json() == r2.json(), (r1.text, r2.text)
    assert r2.headers.get("idempotency-replayed") == "true", (url, r1.status_code, r1.text, r2.headers)
    return r1, hk


def test_space_member_taskwall_replay(client):
    h = _auth(client)
    r, hk = _replay(client, "/v1/spaces", {"name": "幂等空间"}, h, "sp-1")
    assert r.status_code == 201, r.text
    space = r.json()["space"]
    sid = space["space_id"] if "space_id" in space else space["id"]
    assert client.get("/v1/spaces", headers=h).json()["count"] == 1
    # 同键异体 409
    r = client.post("/v1/spaces", json={"name": "别的空间"}, headers=hk)
    assert r.status_code == 409
    assert r.json()["code"] == "idempotency_key_reuse"
    # 任务墙同键只加一条
    r, _ = _replay(client, f"/v1/spaces/{sid}/tasks",
                   {"title": "任务甲"}, h, "task-1")
    assert r.status_code == 201, r.text
    detail = client.get(f"/v1/spaces/{sid}", headers=h).json()["space"]
    titles = [t["title"] for t in detail.get("tasks") or []]
    assert titles.count("任务甲") == 1


def test_company_member_and_workbench_creations_replay(client):
    h = _auth(client)
    comp = client.post("/v1/companies", json={"name": "成员公司"},
                       headers=h).json()["company"]
    sid = comp["space_id"]
    # 建第二个账号作被加成员（加成员验 principal 存在，P1 收敛；
    # register 在已有根时 409 不建号，须走成员创建入口）
    r = create_member_response(principal="member1")
    assert r.status_code == 200, r.text
    r, _ = _replay(client, f"/v1/company-spaces/{sid}/members",
                   {"principal_id": "member1", "role": "member"},
                   h, "mem-1")
    assert r.status_code == 201, r.text
    members = client.get(f"/v1/company-spaces/{sid}/members",
                         headers=h).json()["members"]
    assert [m["principal_id"] for m in members].count("member1") == 1
    # 无键重复加仍 409 membership_exists（语义不变）
    r = client.post(f"/v1/company-spaces/{sid}/members",
                    json={"principal_id": "member1", "role": "member"},
                    headers=h)
    assert r.status_code == 409, r.text

    # 分组 / 群聊 / 草稿建+确认
    r, _ = _replay(client, "/v1/workbench/groups", {"name": "组甲"}, h, "grp-1")
    assert r.status_code == 201, r.text
    groups = client.get("/v1/workbench/groups", headers=h).json()["groups"]
    assert [g["name"] for g in groups].count("组甲") == 1

    bot = client.post("/v1/workbench/bots", json={"name": "群聊员工"},
                      headers=h).json()["bot"]
    r, _ = _replay(client, "/v1/workbench/group-chats",
                   {"name": "群甲", "member_bot_ids": [bot["id"]]},
                   h, "gc-1")
    assert r.status_code == 201, r.text
    chats = client.get("/v1/workbench/group-chats",
                       headers=h).json()["group_chats"]
    assert [c["name"] for c in chats].count("群甲") == 1

    r, _ = _replay(client, "/v1/workbench/bots/creation-drafts",
                   {"sentence": "负责整理日报", "name": "草稿员工"},
                   h, "draft-1")
    assert r.status_code == 201, r.text
    draft_id = r.json()["draft"]["draft_id"]
    r, _ = _replay(
        client, f"/v1/workbench/bots/creation-drafts/{draft_id}/confirm",
        {}, h, "draft-confirm-1")
    assert r.status_code == 201, r.text
    bots = client.get("/v1/workbench/bots?include_archived=true",
                      headers=h).json()["bots"]
    assert [b["name"] for b in bots].count("草稿员工") == 1
    # 无键重复确认仍 409（草稿至多确认一次语义不变）
    r = client.post(
        f"/v1/workbench/bots/creation-drafts/{draft_id}/confirm",
        json={}, headers=h)
    assert r.status_code == 409, r.text

    # Bot 记忆同键只写一条
    r, _ = _replay(client, f"/v1/workbench/bots/{bot['id']}/memory",
                   {"text": "记住这件事"}, h, "botmem-1")
    assert r.status_code == 201, r.text
    entries = client.get(f"/v1/workbench/bots/{bot['id']}/memory",
                         headers=h).json()["entries"]
    assert [e["text"] for e in entries].count("记住这件事") == 1


def test_files_upload_mkdir_replay(client, env):
    h = _auth(client)
    hk = {**h, "Idempotency-Key": "up-1"}
    files = {"file": ("note.txt", b"hello-idem", "text/plain")}
    r1 = client.post("/v1/files/upload", files=files, headers=hk)
    assert r1.status_code == 201, r1.text
    time.sleep(1.1)
    files = {"file": ("note.txt", b"hello-idem", "text/plain")}
    r2 = client.post("/v1/files/upload", files=files, headers=hk)
    assert r2.status_code == 201, r2.text
    assert r2.json() == r1.json()  # mtime 不变 = 未重写
    assert r2.headers.get("idempotency-replayed") == "true", ("/v1/files/upload", r1.status_code, r1.text, r2.headers)
    # 同键异内容 409
    files = {"file": ("note.txt", b"different", "text/plain")}
    r3 = client.post("/v1/files/upload", files=files, headers=hk)
    assert r3.status_code == 409, r3.text
    # mkdir 回放保留 created 原值；无键重复 created=false
    r, _ = _replay(client, "/v1/files/mkdir", {"path": "dir-a"}, h, "mk-1")
    assert r.json()["created"] is True
    r = client.post("/v1/files/mkdir", json={"path": "dir-a"}, headers=h)
    assert r.json()["created"] is False


def test_approval_card_and_decision_replay(client):
    h = _auth(client)
    payload = {"title": "删文件", "action_text": "删除 a.txt",
               "targets": ["a.txt"], "source": "user_said"}
    r, _ = _replay(client, "/v1/approvals/cards", payload, h, "card-1")
    assert r.status_code == 201, r.text
    approval_id = r.json()["approval"]["approval_id"]
    r, _ = _replay(client, f"/v1/approvals/{approval_id}/approve",
                   {"comment": "同意"}, h, "decide-1")
    assert r.status_code == 200, r.text
    # 无键重复决定仍 409 终态
    r = client.post(f"/v1/approvals/{approval_id}/approve",
                    json={"comment": "同意"}, headers=h)
    assert r.status_code == 409, r.text
    # 同键改决定（reject 路径不同指纹）409 reuse，不翻案
    r = client.post(f"/v1/approvals/{approval_id}/reject",
                    json={"comment": "同意"},
                    headers={**h, "Idempotency-Key": "decide-1"})
    assert r.status_code == 409, r.text


def test_goal_client_request_id_persistent_and_fingerprint(client):
    h = _auth(client)
    payload = {"natural_language": "写一个 hello.txt 文件", "scope": "L1",
               "plan_mode": "auto", "background": True,
               "client_request_id": "goal-exp-1"}
    r1 = client.post("/v1/goals", json=payload, headers=h)
    assert r1.status_code == 200, r1.text
    # 重启（重置幂等单例）后仍回放，旧内存缓存做不到
    _reset_idempotency_store()
    r2 = client.post("/v1/goals", json=payload, headers=h)
    assert r2.status_code == 200, r2.text
    assert r2.json()["goal_id"] == r1.json()["goal_id"]
    assert r2.json().get("deduplicated") is True
    # 同 id 异载荷 409（旧内存缓存会回旧结果）
    r3 = client.post("/v1/goals",
                     json={**payload, "natural_language": "另一件事"},
                     headers=h)
    assert r3.status_code == 409, r3.text
    assert r3.json()["code"] == "idempotency_key_reuse"


def test_employee_hire_and_batch_replay(client):
    h = _auth(client)
    r, _ = _replay(client, "/v1/employees",
                   {"name": "幂等员工甲", "agent_count": 1}, h, "hire-1")
    assert r.status_code == 201, r.text
    # 无键同名仍 409
    r = client.post("/v1/employees",
                    json={"name": "幂等员工甲", "agent_count": 1}, headers=h)
    assert r.status_code == 409, r.text
    batch = {"employees": [{"name": "批量员工甲", "agent_count": 1}]}
    r, _ = _replay(client, "/v1/employees/batch", batch, h, "hire-batch-1")
    assert r.status_code == 201, r.text
    assert r.json()["created_count"] == 1


def test_restart_replay_space(client):
    h = _auth(client)
    r, hk = _replay(client, "/v1/spaces", {"name": "重启空间"}, h, "sp-restart")
    sid = r.json()["space"].get("space_id") or r.json()["space"].get("id")
    _reset_idempotency_store(); _reset_company_space_store()
    r2 = client.post("/v1/spaces", json={"name": "重启空间"}, headers=hk)
    assert r2.status_code == 201, r2.text
    assert (r2.json()["space"].get("space_id")
            or r2.json()["space"].get("id")) == sid
    assert client.get("/v1/spaces", headers=h).json()["count"] == 1


def test_connect_apps_and_model_hub_replay(client, env):
    h = _auth(client)
    comp = client.post("/v1/companies", json={"name": "连接公司"},
                       headers=h).json()["company"]
    r, _ = _replay(client, "/v1/connect-apps/accounts",
                   {"service_id": "notion", "label": "账号甲",
                    "space_id": comp["space_id"],
                    "company_id": comp["company_id"]}, h, "conn-acct-1")
    assert r.status_code == 200, r.text
    aid = r.json()["account_id"]
    accounts = client.get("/v1/connect-apps/accounts", headers=h).json()
    assert [a["account_id"] for a in accounts["accounts"]].count(aid) == 1
    secret = "conn-secret-value-1"
    r, hk = _replay(client, f"/v1/connect-apps/accounts/{aid}/connect-api-key",
                    {"api_key": secret}, h, "conn-key-1")
    assert r.status_code == 200, r.text
    assert secret not in r.text
    # 同键异密钥 409；幂等库无明文
    r = client.post(f"/v1/connect-apps/accounts/{aid}/connect-api-key",
                    json={"api_key": "other-secret"}, headers=hk)
    assert r.status_code == 409, r.text
    raw = sqlite3.connect(env["JARVIS_IDEMPOTENCY_DB"]).execute(
        "SELECT fingerprint, endpoint, response_body "
        "FROM idempotency_keys").fetchall()
    assert secret not in str(raw)

    r, _ = _replay(client, "/api/v2/model-hub/providers",
                   {"display_name": "幂等供应商", "adapter_type": "openai",
                    "is_mock": True}, h, "mh-prov-1")
    assert r.status_code == 201, r.text
    prov = r.json()
    pid = prov["provider_id"]
    providers = client.get("/api/v2/model-hub/providers",
                           headers=h).json()["providers"]
    assert [p["provider_id"] for p in providers].count(pid) == 1
    r, _ = _replay(client, f"/api/v2/model-hub/providers/{pid}/accounts",
                   {"label": "账号甲", "api_key": "mh-secret-1"},
                   h, "mh-acct-1")
    assert r.status_code == 201, r.text
    r, _ = _replay(client, f"/api/v2/model-hub/providers/{pid}/models",
                   {"upstream_model_id": "model-x"}, h, "mh-model-1")
    assert r.status_code == 201, r.text
    models = client.get(f"/api/v2/model-hub/providers/{pid}/models",
                        headers=h).json()["models"]
    assert [m["upstream_model_id"] for m in models].count("model-x") == 1
    raw = sqlite3.connect(env["JARVIS_IDEMPOTENCY_DB"]).execute(
        "SELECT fingerprint, response_body FROM idempotency_keys").fetchall()
    assert "mh-secret-1" not in str(raw)


def test_approvals_center_allow_always_replay(client):
    h = _auth(client)
    payload = {"title": "删文件2", "action_text": "删除 b.txt",
               "targets": ["b.txt"], "source": "user_said"}
    card = client.post("/v1/approvals/cards", json=payload,
                       headers=h).json()["approval"]
    aid = card["approval_id"]
    r, _ = _replay(client, f"/v1/approvals-center/{aid}/allow-always",
                   {"comment": "常驻"}, h, "center-always-1")
    assert r.status_code == 200, r.text
    rules = client.get("/v1/approvals-center/rules", headers=h).json()
    rule_list = rules.get("rules") or []
    assert len([x for x in rule_list
                if x.get("source_approval_id") == aid]) == 1


def test_wordpress_connect_and_subtask_replay(client, env):
    h = _auth(client)
    created = client.post("/v1/connect-apps/accounts", headers=h, json={
        "service_id": "wordpress", "label": "wp"})
    assert created.status_code == 200, created.text
    aid = created.json()["account_id"]
    payload = {"site_url": "https://example.com", "username": "admin",
               "app_password": "wp-secret-1"}
    r, hk = _replay(
        client, f"/v1/connect-apps/accounts/{aid}/connect-wordpress",
        payload, h, "wp-conn-1")
    assert r.status_code == 200, r.text
    assert "wp-secret-1" not in r.text
    r = client.post(
        f"/v1/connect-apps/accounts/{aid}/connect-wordpress",
        json={**payload, "app_password": "wp-secret-2"},
        headers=hk)
    assert r.status_code == 409, r.text
    raw = sqlite3.connect(env["JARVIS_IDEMPOTENCY_DB"]).execute(
        "SELECT fingerprint, response_body FROM idempotency_keys").fetchall()
    assert "wp-secret-1" not in str(raw)

    goal = client.post("/v1/goals", headers=h, json={
        "natural_language": "整理一份清单", "scope": "L1",
        "plan_mode": "auto", "background": True})
    assert goal.status_code == 200, goal.text
    items = []
    for _ in range(50):  # background goal 异步投影进台账，轮询等它出现
        tasks = client.get("/v1/tasks", headers=h).json()
        items = tasks.get("tasks") or tasks.get("items") or []
        if items:
            break
        time.sleep(0.2)
    assert items, tasks
    task_id = items[0]["task_id"]
    r, _ = _replay(client, f"/v1/tasks/{task_id}/subtasks",
                   {"name": "子任务甲"}, h, "subtask-1")
    assert r.status_code == 201, r.text
    steps = client.get(f"/v1/tasks/{task_id}/steps", headers=h).json()
    step_items = steps.get("steps") or steps.get("items") or []
    assert [s["name"] for s in step_items].count("子任务甲") == 1


def test_project_reminder_routine_vault_replay(client, env):
    h = _auth(client)
    r, _ = _replay(client, "/v1/projects",
                   {"name": "幂等项目甲", "description": "d"}, h, "proj-1")
    assert r.status_code == 200, r.text
    r = client.post("/v1/projects", headers=h,
                    json={"name": "幂等项目甲", "description": "d"})
    assert r.status_code == 409, r.text  # 无键同名语义不变

    r, _ = _replay(client, "/v1/reminders",
                   {"title": "开会", "run_at_local": "2030-01-01T09:00:00"},
                   h, "rem-1")
    assert r.status_code == 201, r.text
    reminders = client.get("/v1/reminders", headers=h).json()["reminders"]
    assert [x["title"] for x in reminders].count("开会") == 1

    routine = {"name": "幂等例程甲", "trigger_type": "schedule",
               "schedule": "0 9 * * *", "timezone": "Asia/Shanghai",
               "action_kind": "chat_message", "action_text": "早上好"}
    r, _ = _replay(client, "/v1/routines", routine, h, "routine-1")
    assert r.status_code == 201, r.text
    routines = client.get("/v1/routines", headers=h).json()["routines"]
    assert [x["name"] for x in routines].count("幂等例程甲") == 1

    entry = {"type": "login", "label": "幂等条目甲",
             "fields": {"username": "u", "password": "vault-secret-1"}}
    r, hk = _replay(client, "/v1/vault/entries", entry, h, "vault-1")
    assert r.status_code == 201, r.text
    assert "vault-secret-1" not in r.text
    total = client.get("/v1/vault/entries", headers=h).json()["total"]
    assert total == 1
    r = client.post("/v1/vault/entries", headers=hk, json={
        **entry, "fields": {"username": "u", "password": "vault-secret-2"}})
    assert r.status_code == 409, r.text
    raw = sqlite3.connect(env["JARVIS_IDEMPOTENCY_DB"]).execute(
        "SELECT fingerprint, response_body FROM idempotency_keys").fetchall()
    assert "vault-secret-1" not in str(raw)
