"""realfix-B 网关接线测试：公司CRUD/自动Space、Bot真归属、隔离、越权、重启。"""
import pytest
from fastapi.testclient import TestClient
from src.workbench.store import _reset_workbench_store
from src.company_space import _reset_company_space_store
from tests.auth_fixture import create_member_response, login_response, register_response

PASSWORD = "test-password-123"

@pytest.fixture
def env(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "realfix-b-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items(): monkeypatch.setenv(k, v)
    import src.kernels.identity as m; monkeypatch.setattr(m, "_global_manager", None)
    _reset_workbench_store(); _reset_company_space_store()
    yield vals
    _reset_workbench_store(); _reset_company_space_store()

@pytest.fixture
def client(env):
    from src.gateway.main import get_app
    with TestClient(get_app()) as c: yield c

def _auth(client):
    r = register_response(principal="boss", password=PASSWORD)
    assert r.status_code == 200, r.text
    r = login_response(principal="boss", secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def _company(client, h, name):
    r = client.post("/v1/companies", json={"name": name}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["company"]

def test_company_crud_auto_space_and_bot_ownership_isolation(client):
    h = _auth(client)
    a = _company(client, h, "公司A"); b = _company(client, h, "公司B")
    assert a["space_id"] and a["space_id"] != b["space_id"]
    # Space 查询
    r = client.get(f"/v1/companies/{a['company_id']}/space", headers=h)
    assert r.status_code == 200 and r.json()["space"]["space_id"] == a["space_id"]
    r = client.get("/v1/company-spaces", headers=h)
    assert r.json()["count"] == 2
    # 改名
    r = client.patch(f"/v1/companies/{a['company_id']}", json={"name": "公司A2"}, headers=h)
    assert r.status_code == 200 and r.json()["company"]["name"] == "公司A2"
    # 建员工归属 A（只传 company_id 自动补 space）
    r = client.post("/v1/workbench/bots", json={"name": "员工甲", "company_id": a["company_id"], "department": "市场部"}, headers=h)
    assert r.status_code == 201, r.text
    bot_a = r.json()["bot"]
    assert bot_a["company_id"] == a["company_id"] and bot_a["space_id"] == a["space_id"]
    # 建员工归属 B（只传 space_id 自动补 company）
    r = client.post("/v1/workbench/bots", json={"name": "员工乙", "space_id": b["space_id"]}, headers=h)
    assert r.status_code == 201, r.text
    bot_b = r.json()["bot"]
    assert bot_b["company_id"] == b["company_id"]
    # 员工列表按 space 隔离
    r = client.get(f"/v1/workbench/bots?space_id={a['space_id']}", headers=h)
    ids = [x["id"] for x in r.json()["bots"]]
    assert bot_a["id"] in ids and bot_b["id"] not in ids
    r = client.get(f"/v1/company-spaces/{b['space_id']}/bots", headers=h)
    assert [x["id"] for x in r.json()["bots"]] == [bot_b["id"]]
    assert r.json()["bindings"][0]["bot_id"] == bot_b["id"]
    # 无归属旧路径不破
    r = client.post("/v1/workbench/bots", json={"name": "散户"}, headers=h)
    assert r.status_code == 201 and r.json()["bot"]["company_id"] == ""
    # 有员工的公司删不掉
    r = client.delete(f"/v1/companies/{a['company_id']}", headers=h)
    assert r.status_code == 409, r.text
    # records 按 space 隔离（chat/task 维度记录）
    r = client.post(f"/v1/company-spaces/{a['space_id']}/records",
                    json={"kind": "task", "payload": "A任务", "bot_id": bot_a["id"]}, headers=h)
    assert r.status_code == 201, r.text
    r = client.get(f"/v1/company-spaces/{b['space_id']}/records", headers=h)
    assert r.json()["count"] == 0

def test_cross_space_tamper_rejected(client):
    h = _auth(client)
    a = _company(client, h, "公司A"); b = _company(client, h, "公司B")
    # 创建时 company=A + space=B 配对不一致 -> 403，且不建半成品
    r = client.post("/v1/workbench/bots", json={"name": "越权", "company_id": a["company_id"], "space_id": b["space_id"]}, headers=h)
    assert r.status_code == 403, r.text
    r = client.get("/v1/workbench/bots", headers=h)
    assert all(x["name"] != "越权" for x in r.json()["bots"])
    # 不存在的公司 -> 404
    r = client.post("/v1/workbench/bots", json={"name": "x", "company_id": "co-nope"}, headers=h)
    assert r.status_code == 404, r.text
    # 编辑时改 ID 越权 -> 403，原归属不动
    r = client.post("/v1/workbench/bots", json={"name": "员工甲", "company_id": a["company_id"]}, headers=h)
    bot = r.json()["bot"]
    r = client.patch(f"/v1/workbench/bots/{bot['id']}",
                     json={"company_id": a["company_id"], "space_id": b["space_id"]}, headers=h)
    assert r.status_code == 403, r.text
    r = client.get(f"/v1/workbench/bots/{bot['id']}", headers=h)
    assert r.json()["bot"]["space_id"] == a["space_id"]
    # 跨 space 查单员工 -> 404；跨 space 写 record 用 A 的 bot -> 403
    r = client.get(f"/v1/workbench/bots/{bot['id']}?space_id={b['space_id']}", headers=h)
    assert r.status_code == 404
    r = client.post(f"/v1/company-spaces/{b['space_id']}/records",
                    json={"kind": "chat", "payload": "偷写", "bot_id": bot["id"]}, headers=h)
    assert r.status_code == 403, r.text
    # 合法迁移 A->B 与解绑
    r = client.patch(f"/v1/workbench/bots/{bot['id']}", json={"company_id": b["company_id"]}, headers=h)
    assert r.status_code == 200 and r.json()["bot"]["space_id"] == b["space_id"]
    r = client.patch(f"/v1/workbench/bots/{bot['id']}", json={"company_id": None, "space_id": None}, headers=h)
    assert r.status_code == 200 and r.json()["bot"]["company_id"] == ""
    # 解绑后可删公司
    r = client.delete(f"/v1/companies/{b['company_id']}", headers=h)
    assert r.status_code == 200, r.text
    r = client.get(f"/v1/companies/{b['company_id']}", headers=h)
    assert r.status_code == 404

def test_restart_persistence(client, env):
    h = _auth(client)
    a = _company(client, h, "公司A")
    r = client.post("/v1/workbench/bots", json={"name": "员工甲", "company_id": a["company_id"]}, headers=h)
    bot_id = r.json()["bot"]["id"]
    # 模拟重启：丢进程单例，按同 DB 文件重建
    _reset_workbench_store(); _reset_company_space_store()
    r = client.get("/v1/companies", headers=h)
    assert [c["name"] for c in r.json()["companies"]] == ["公司A"]
    r = client.get(f"/v1/workbench/bots/{bot_id}", headers=h)
    assert r.json()["bot"]["company_id"] == a["company_id"]
    assert r.json()["bot"]["space_id"] == a["space_id"]
    r = client.get(f"/v1/company-spaces/{a['space_id']}/bots", headers=h)
    assert [x["id"] for x in r.json()["bots"]] == [bot_id]

def test_tasks_and_chat_sessions_space_filter(client):
    h = _auth(client)
    a = _company(client, h, "公司A")
    r = client.get(f"/v1/chat/sessions?space_id={a['space_id']}", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["sessions"] == []
    r = client.get("/v1/chat/sessions?space_id=sp-nope", headers=h)
    assert r.status_code == 404, r.text
    r = client.get(f"/v1/tasks?space_id={a['space_id']}", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["space_id"] == a["space_id"] and r.json()["items"] == []
    r = client.get("/v1/tasks?space_id=sp-nope", headers=h)
    assert r.status_code == 404, r.text

def test_space_members_api_and_cross_space_denied(client):
    h = _auth(client)
    a = _company(client, h, "公司A"); b = _company(client, h, "公司B")
    # 建公司自动 owner membership
    r = client.get(f"/v1/company-spaces/{a['space_id']}/members", headers=h)
    assert r.status_code == 200, r.text
    assert [(m["principal_id"], m["role"]) for m in r.json()["members"]] == [("boss", "owner")]
    assert r.json()["my_role"] == "owner"
    # 增/改/删成员（加成员须 principal 真实存在：先建 alice 账号）
    r = create_member_response(principal="alice")
    assert r.status_code == 200, r.text
    r = client.post(f"/v1/company-spaces/{a['space_id']}/members",
                    json={"principal_id": "alice", "role": "viewer"}, headers=h)
    assert r.status_code == 201, r.text
    r = client.post(f"/v1/company-spaces/{a['space_id']}/members",
                    json={"principal_id": "alice", "role": "admin"}, headers=h)
    assert r.status_code == 409, r.text
    r = client.patch(f"/v1/company-spaces/{a['space_id']}/members/alice",
                     json={"role": "admin"}, headers=h)
    assert r.status_code == 200 and r.json()["member"]["role"] == "admin"
    # alice 只在 A：B 的成员列表与 A 无关；删最后 owner 409
    r = client.get(f"/v1/company-spaces/{b['space_id']}/members", headers=h)
    assert [m["principal_id"] for m in r.json()["members"]] == ["boss"]
    r = client.delete(f"/v1/company-spaces/{a['space_id']}/members/boss", headers=h)
    assert r.status_code == 409, r.text
    r = client.delete(f"/v1/company-spaces/{a['space_id']}/members/alice", headers=h)
    assert r.status_code == 200, r.text
    r = client.get("/v1/company-spaces/sp-nope/members", headers=h)
    assert r.status_code == 404, r.text
