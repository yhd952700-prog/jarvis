"""保险库后端接线回归：env 类型/payment 别名/锁定门/JSON 导入/
Bot 使用审批（建请求不回明文、批准后一次性消费解析、未批拒绝）/
掩码占位拒绝/PATCH 空密钥不覆盖/明文不回显与加密落盘。"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import vault
from src.gateway.ai_management import GoalViewer
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Wire-Secret-9f3!"


@pytest.fixture()
def store(tmp_path, monkeypatch):
    instance = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: instance)
    return instance


def _client(viewer):
    app = FastAPI()
    app.include_router(vault.build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def root(store):
    return _client(GoalViewer(principal="root1", subtree=("root1",), is_root=True))


@pytest.fixture()
def member(store):
    return _client(GoalViewer(principal="child_a", subtree=("child_a",), is_root=False))


def test_env_and_payment_alias_masked(root, store, tmp_path):
    r = root.post("/v1/vault/entries", json={
        "type": "env", "label": "服务密钥",
        "fields": {"name": "MY_API_KEY", "value": SECRET}})
    assert r.status_code == 201, r.text
    assert r.json()["category"] == "env" and r.json()["secret_present"] is True
    assert SECRET not in r.text
    r2 = root.post("/v1/vault/entries", json={
        "type": "payment", "label": "公司卡",
        "fields": {"cardholder": "KING YE", "number": "4111111111111234"}})
    assert r2.status_code == 201, r2.text
    assert r2.json()["type"] == "card" and r2.json()["category"] == "payment"
    listed = root.get("/v1/vault/entries", params={"type": "payment"})
    assert listed.json()["total"] == 1
    assert SECRET not in root.get("/v1/vault/entries").text
    blob = b"".join(p.read_bytes() for p in (tmp_path / "secrets").rglob("*") if p.is_file())
    assert SECRET.encode() not in blob and b"4111111111111234" not in blob
    status = root.get("/v1/vault/status").json()
    assert status["locked"] is False and status["total"] == 2
    assert set(status["os_keyring"]) == {
        "engine", "available", "backend", "degraded_reason"}
    assert status["os_keyring"]["engine"] == "keyring"


def test_locked_blocks_write_and_read(root):
    eid = root.post("/v1/vault/entries", json={
        "type": "login", "label": "x",
        "fields": {"username": "u", "password": SECRET}}).json()["id"]
    assert root.post("/v1/vault/lock").json() == {"locked": True}
    status = root.get("/v1/vault/status").json()
    assert status["locked"] is True and status["total"] is None
    assert status["os_keyring"]["engine"] == "keyring"
    assert root.get("/v1/vault/entries").status_code == 423
    assert root.post("/v1/vault/entries", json={
        "type": "login", "label": "y",
        "fields": {"username": "u", "password": SECRET}}).status_code == 423
    assert root.patch(f"/v1/vault/entries/{eid}",
                      json={"label": "z"}).status_code == 423
    assert root.delete(f"/v1/vault/entries/{eid}").status_code == 423
    assert root.post("/v1/vault/import", json={"entries": []}).status_code == 423
    assert root.post(f"/v1/vault/entries/{eid}/use-requests",
                     json={"agent_id": "bot1"}).status_code == 423
    assert root.post("/v1/vault/unlock").json() == {"locked": False}
    assert root.get("/v1/vault/entries").json()["total"] == 1


def test_import_flat_and_canonical_partial(root):
    r = root.post("/v1/vault/import", json={"entries": [
        {"cat": "login", "title": "站点A", "account": "kingye", "secret": SECRET},
        {"type": "env", "label": "密钥B",
         "fields": {"name": "B_KEY", "value": SECRET}},
        {"cat": "payment", "title": "卡C", "secret": "4111111111111234"},
        {"cat": "login", "title": "缺密码", "account": "u"},
        {"cat": "login", "title": "掩码冒充", "account": "u", "secret": "••••••••"},
        "not-an-object",
    ]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["imported"] == 3 and len(body["skipped"]) == 3
    assert SECRET not in r.text and "4111111111111234" not in r.text
    assert root.get("/v1/vault/entries").json()["total"] == 3
    too_many = root.post("/v1/vault/import",
                         json={"entries": [{}] * 201})
    assert too_many.status_code == 422


def test_masked_placeholder_and_empty_patch(root):
    bad = root.post("/v1/vault/entries", json={
        "type": "login", "label": "x",
        "fields": {"username": "u", "password": "••••••••"}})
    assert bad.status_code == 422
    eid = root.post("/v1/vault/entries", json={
        "type": "login", "label": "x",
        "fields": {"username": "u", "password": SECRET}}).json()["id"]
    patched = root.patch(f"/v1/vault/entries/{eid}",
                         json={"label": "x2", "fields": {"password": ""}})
    assert patched.status_code == 200 and SECRET not in patched.text
    got = root.get(f"/v1/vault/entries/{eid}")
    assert got.json()["fields"]["password"] == SECRET  # 空密钥未覆盖
    assert got.headers.get("cache-control") == "no-store"


class _FakeApprovalService:
    """permission_center 替身：记录建请求，批准后一次性消费。"""

    def __init__(self):
        self.created = []
        self.approved = False
        self.consumed = False

    def create_approval_request(self, **kw):
        self.created.append(kw)
        return {"request_id": "req-1", "status": "pending",
                "resource": kw.get("resource"),
                "space_id": kw.get("space_id")}

    def list_approval_requests(self, agent_id=None, status=None,
                               session_id=None):
        return []

    def consume_approved_request(self, agent_id, category, action,
                                 operation, resource=None, space_id=None):
        # vault-runtime：消费须绑本条目 resource（批 A 不能取 B）
        if self.approved and not self.consumed and resource:
            self.consumed = True
            self.consumed_resource = resource
            return {"request_id": "req-1", "status": "approved"}
        return None


def test_bot_use_requires_hughes_approval(root, member, monkeypatch):
    fake = _FakeApprovalService()
    monkeypatch.setattr(vault, "_approval_service", lambda: fake)
    eid = root.post("/v1/vault/entries", json={
        "type": "login", "label": "供应商后台",
        "fields": {"username": "u", "password": SECRET}}).json()["id"]
    # 未批：内部解析拒绝
    with pytest.raises(PermissionError):
        vault.resolve_entry_fields_for_approved_use(eid, "bot1")
    # 非 owner 不能建使用请求
    assert member.post(f"/v1/vault/entries/{eid}/use-requests",
                       json={"agent_id": "bot1"}).status_code == 403
    r = root.post(f"/v1/vault/entries/{eid}/use-requests",
                  json={"agent_id": "bot1", "purpose": "查订单"})
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "pending_approval"
    assert r.json()["reserved_boundary"] is True
    assert SECRET not in r.text
    kw = fake.created[0]
    assert kw["operation_type"] == "credential" and kw["agent_id"] == "bot1"
    assert kw["resource"] == f"vault/entry/{eid}"
    assert SECRET not in str(kw)
    # 待批仍拒绝；批准后解析一次，第二次消费失效
    with pytest.raises(PermissionError):
        vault.resolve_entry_fields_for_approved_use(eid, "bot1")
    fake.approved = True
    fields = vault.resolve_entry_fields_for_approved_use(eid, "bot1")
    assert fields["password"] == SECRET
    with pytest.raises(PermissionError):
        vault.resolve_entry_fields_for_approved_use(eid, "bot1")
    assert root.post("/v1/vault/entries/nope/use-requests",
                     json={"agent_id": "bot1"}).status_code == 404


def test_unauthorized_import_and_use(root, member):
    assert member.post("/v1/vault/import", json={"entries": []}).status_code == 403
    assert member.get("/v1/vault/status").status_code == 403
