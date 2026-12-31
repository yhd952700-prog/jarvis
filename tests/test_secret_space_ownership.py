"""Secret 空间归属（secret-space）回归。

覆盖：secret_store 归属 sidecar（绑定/过滤/跨 Space 不可见不可用/
旧条目 global_legacy 标注/轮换保留归属/解绑不删值）、Vault 条目
?space_id= 过滤与 Bot 取用门控、Model Hub provider 账号归属过滤与
fetch/resolve 门控、旧 DB 加列迁移备份+幂等。canary 明文绝不出现在
列表/元数据/响应中（单条 Owner reveal 除外，本文件不测 reveal 值）。
"""
from __future__ import annotations

import json
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import vault
from src.gateway.ai_management import GoalViewer
from src.model_hub import BindingInvalidError, ModelHubService, ModelHubStore, NotFoundError
from src.security.secret_store import InMemorySecretStore, LocalEncryptedSecretStore

CANARY = "canary-secret-value-9f3"

@pytest.fixture(autouse=True)
def _seed_real_spaces(tmp_path, monkeypatch):
    """space-write-validate：归属写入校验 Space 真实存在，种真实
    co-a/space-a、co-b/space-b（owner alice）供本文件假 id 用例。"""
    from src.company_space import (
        CompanySpaceStore, _reset_company_space_store)
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    st = CompanySpaceStore(db)
    for cid, sid in (("co-a", "space-a"), ("co-b", "space-b")):
        st._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                         (cid, cid, "alice", 0))
        st._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                         (sid, cid, cid, 0))
    st.bind_bot("bot-a", "co-a")
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    # agent-existence：bot-a 须为真实员工且在 space-a
    wb = str(tmp_path / "workbench.db")
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", wb)
    from src.workbench.store import WorkbenchStore
    WorkbenchStore(wb).create_bot("alice", {
        "id": "bot-a", "name": "A", "company_id": "co-a",
        "space_id": "space-a"})
    yield
    _reset_company_space_store()



# ---------------------------------------------------------------- core
def test_core_space_binding_filter_and_legacy_label(tmp_path):
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    store.set("a/key", CANARY, ownership={"space_id": "space-a",
                                          "company_id": "co-a",
                                          "agent_id": "bot-a"})
    store.set("legacy/key", CANARY)  # 旧式写入：无归属
    # 本 Space 可见可用；跨 Space / 无 Space 上下文不可见不可用
    assert store.get("a/key", space_id="space-a") == CANARY
    assert store.get("a/key", space_id="space-b") is None
    assert store.get("a/key", space_id="") is None
    assert "a/key" in store.list(space_id="space-a")
    assert "a/key" not in store.list(space_id="space-b")
    # 旧条目全局可见但明确标注未隔离
    assert store.get("legacy/key", space_id="space-b") == CANARY
    assert "legacy/key" in store.list(space_id="space-b")
    meta = {m["name"]: m["ownership"] for m in store.list_metadata(space_id="space-b")}
    assert meta["legacy/key"] == {"scope": "global_legacy", "space_id": None,
                                  "company_id": None, "agent_id": None,
                                  "isolated": False}
    assert CANARY not in json.dumps(store.list_metadata())
    own = store.get_ownership("a/key")
    assert own["scope"] == "space" and own["isolated"] is True
    assert own["company_id"] == "co-a" and own["agent_id"] == "bot-a"
    # 重载后归属持久（sidecar），值语义不变
    store2 = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    assert store2.get("a/key", space_id="space-b") is None
    assert store2.get("a/key", space_id="space-a") == CANARY
    # 值轮换（默认 preserve）不丢归属；解绑不删值；删除清 sidecar
    store2.set("a/key", CANARY + "-2")
    assert store2.get("a/key", space_id="space-b") is None
    store2.set_ownership("a/key", None)
    assert store2.get_ownership("a/key")["scope"] == "global_legacy"
    assert store2.get("a/key", space_id="space-b") == CANARY + "-2"
    store2.set_ownership("a/key", {"space_id": "space-a"})
    store2.set_ownership("a/key", {"space_id": "space-a"})  # 幂等
    assert store2.delete("a/key") is True
    assert store2.get_ownership("a/key")["scope"] == "global_legacy"


def test_core_rejects_company_without_space():
    store = InMemorySecretStore()
    with pytest.raises(ValueError):
        store.set("k", CANARY, ownership={"company_id": "co-a"})
    with pytest.raises(ValueError):
        store.set_ownership("k", {"space_id": "has space"})


# ---------------------------------------------------------------- vault
@pytest.fixture()
def vault_client(tmp_path, monkeypatch):
    instance = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: instance)
    app = FastAPI()
    viewer = GoalViewer(principal="root1", subtree=("root1",), is_root=True)
    app.include_router(vault.build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False), instance


def _login(label, **kw):
    body = {"type": "login", "label": label,
            "fields": {"username": "u", "password": CANARY}}
    body.update(kw)
    return body


def test_vault_space_filter_and_legacy_label(vault_client):
    client, store = vault_client
    a = client.post("/v1/vault/entries",
                    json=_login("A", space_id="space-a", company_id="co-a"))
    assert a.status_code == 201, a.text
    assert a.json()["ownership"]["scope"] == "space"
    assert CANARY not in a.text
    legacy = client.post("/v1/vault/entries", json=_login("Legacy"))
    assert legacy.json()["ownership"] == {
        "scope": "global_legacy", "space_id": None, "company_id": None,
        "agent_id": None, "isolated": False}
    a_id, legacy_id = a.json()["id"], legacy.json()["id"]
    # secret_store sidecar 同步
    assert store.get_ownership(f"vault/entry/{a_id}")["space_id"] == "space-a"
    assert store.get(f"vault/entry/{a_id}", space_id="space-b") is None
    # 列表按 Space 过滤：B 只见 legacy（带标注），不见 A
    listed_b = client.get("/v1/vault/entries", params={"space_id": "space-b"})
    labels = {e["label"] for e in listed_b.json()["entries"]}
    assert labels == {"Legacy"} and CANARY not in listed_b.text
    listed_a = client.get("/v1/vault/entries", params={"space_id": "space-a"})
    assert {e["label"] for e in listed_a.json()["entries"]} == {"A", "Legacy"}
    # 单查/改/删跨 Space 中性 404
    assert client.get(f"/v1/vault/entries/{a_id}",
                      params={"space_id": "space-b"}).status_code == 404
    assert client.patch(f"/v1/vault/entries/{a_id}",
                        params={"space_id": "space-b"},
                        json={"label": "x"}).status_code == 404
    assert client.delete(f"/v1/vault/entries/{a_id}",
                         params={"space_id": "space-b"}).status_code == 404
    # 改绑到 B 后 A 不可见；显式解绑回 global_legacy
    patched = client.patch(f"/v1/vault/entries/{a_id}",
                           json={"space_id": "space-b"})
    assert patched.json()["ownership"]["space_id"] == "space-b"
    assert client.get(f"/v1/vault/entries/{a_id}",
                      params={"space_id": "space-a"}).status_code == 404
    unbound = client.patch(f"/v1/vault/entries/{a_id}", json={"space_id": ""})
    assert unbound.json()["ownership"]["scope"] == "global_legacy"
    assert legacy_id  # silence unused


def test_vault_bot_use_cross_space_denied(vault_client, monkeypatch):
    client, _store = vault_client
    created = client.post("/v1/vault/entries",
                          json=_login("A", space_id="space-a"))
    entry_id = created.json()["id"]
    monkeypatch.setattr(vault, "_agent_space_id", lambda agent_id: "space-b")
    # 预检与申请都在审批消费前拒绝，不回明文
    assert vault.preflight_bot_use(entry_id, "bot-b") == "vault_entry_other_space"
    with pytest.raises(PermissionError, match="vault_entry_other_space"):
        vault.request_entry_use_internal(entry_id, "bot-b")
    with pytest.raises(PermissionError, match="vault_entry_other_space"):
        vault.resolve_entry_fields_for_approved_use(entry_id, "bot-b")


# ---------------------------------------------------------------- model hub
@pytest.fixture()
def svc(tmp_path):
    service = ModelHubService(
        store=ModelHubStore(str(tmp_path / "model_hub.db")),
        secret_store=InMemorySecretStore(),
        agent_exists=lambda agent_id: True)
    yield service
    service.close()


def test_model_hub_credential_space_isolation(svc):
    prov_a = svc.create_provider(display_name="A", adapter_type="openai",
                                 api_key=CANARY, space_id="space-a",
                                 company_id="co-a", agent_id="bot-a")
    acct_a = prov_a["accounts"][0]
    assert acct_a["ownership"]["scope"] == "space"
    assert CANARY not in json.dumps(prov_a)
    prov_legacy = svc.create_provider(display_name="Legacy",
                                      adapter_type="openai", api_key=CANARY)
    assert prov_legacy["accounts"][0]["ownership"]["scope"] == "global_legacy"
    # 列表过滤：B 不见 A 的 provider，legacy 仍在且标注
    names_b = {p["display_name"] for p in svc.list_providers(space_id="space-b")}
    assert names_b == {"Legacy"}
    with pytest.raises(NotFoundError):
        svc.get_provider(prov_a["provider_id"], space_id="space-b")
    assert svc.list_accounts(prov_a["provider_id"], space_id="space-b") == []
    # 取用门控
    assert svc.fetch_credential(acct_a["account_id"], space_id="space-a") == CANARY
    with pytest.raises(NotFoundError):
        svc.fetch_credential(acct_a["account_id"], space_id="space-b")
    legacy_acct = prov_legacy["accounts"][0]["account_id"]
    assert svc.fetch_credential(legacy_acct, space_id="space-b") == CANARY
    # secret_store sidecar 同步
    ref = svc.credential_ref(acct_a["account_id"])
    assert svc.secret_store.get(ref, space_id="space-b") is None
    # resolve：模型绑 A 账号，B 员工解析明确报错不静默用 A 凭证
    model = svc.create_model(prov_a["provider_id"], upstream_model_id="m1",
                             account_id=acct_a["account_id"])
    svc.set_global_default(model["model_pk"])
    resolved = svc.resolve("bot-a", space_id="space-a")
    assert resolved["credential_ownership"]["scope"] == "space"
    with pytest.raises(BindingInvalidError) as exc:
        svc.resolve("bot-b", space_id="space-b")
    assert exc.value.code == "bound_account_other_space"
    # 改绑/解绑不触碰值
    svc.set_account_ownership(acct_a["account_id"], space_id=None)
    assert svc.fetch_credential(acct_a["account_id"], space_id="space-b") == CANARY


def test_model_hub_old_db_migration_backup_idempotent(tmp_path):
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.execute("""CREATE TABLE provider_accounts (
        account_id TEXT PRIMARY KEY, provider_id TEXT NOT NULL,
        label TEXT NOT NULL, credential_ref TEXT NOT NULL,
        credential_present INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
    conn.execute("INSERT INTO provider_accounts VALUES "
                 "('a1','p1','old','model_hub:account:a1',1,'t','t')")
    conn.commit(); conn.close()
    store = ModelHubStore(str(db))
    acct = store.get_account("a1")
    assert acct["space_id"] is None  # 旧行 global_legacy，不伪造归属
    backup = tmp_path / "old.db.pre-secret-space.bak"
    assert backup.exists()
    store.close()
    # 幂等：重开不重复迁移、不覆盖备份、数据仍在
    before = backup.read_bytes()
    store2 = ModelHubStore(str(db))
    assert store2.get_account("a1")["label"] == "old"
    assert backup.read_bytes() == before
    store2.close()
