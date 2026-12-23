"""旧控制台归属选择器（p1）契约/行为回归。

旧控制台 = console-src（ConnectionsPage + VaultSection）。o 批诚实
剩余「旧控制台无归属选择器新条目落 global_legacy」：本文件锁定
选择器真值来源（GET /v1/companies）、三态 payload（保持=省略、
全局=显式 "" 明示 global_legacy、空间=space_id/company_id 真值
配对）、桌面+手机同源（同一 OwnershipPicker 组件），以及这些
payload 在真网关 vault / 连接中心的行为（绑空间、显式全局、
编辑未改归属保持、改绑/解绑）。canary 明文零回显。
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "console-src" / "src"
CANARY = "canary-p1-secret-3d7"
LEGACY = {"scope": "global_legacy", "space_id": None, "company_id": None,
          "agent_id": None, "isolated": False}


@pytest.fixture(autouse=True)
def _seed_real_spaces(tmp_path, monkeypatch):
    """归属写入校验 Space 真实存在：种 co-a/space-a、co-b/space-b。"""
    from src.company_space import (
        CompanySpaceStore, _reset_company_space_store)
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    st = CompanySpaceStore(db)
    for cid, sid, name in (("co-a", "space-a", "甲公司"),
                           ("co-b", "space-b", "乙公司")):
        st._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                         (cid, cid, "alice", 0))
        st._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                         (sid, cid, name, 0))
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    yield
    _reset_company_space_store()


def test_picker_wired_single_source_both_pages():
    picker = (SRC / "components" / "OwnershipPicker.tsx").read_text(
        encoding="utf-8")
    lib = (SRC / "lib" / "ownership.ts").read_text(encoding="utf-8")
    conn = (SRC / "pages" / "ConnectionsPage.tsx").read_text(encoding="utf-8")
    vault_page = (SRC / "pages" / "VaultSection.tsx").read_text(
        encoding="utf-8")
    # 真值来源唯一：GET /v1/companies；不落 localStorage、不造假归属。
    assert 'api("/v1/companies")' in picker
    assert "localStorage" not in picker and "localStorage" not in lib
    # 无归属诚实明示，绝不静默。
    for text in (picker, lib):
        assert "全局旧条目 · 未隔离（global_legacy）" in text
    assert "暂无空间可选：新条目将落 global_legacy 未隔离" in picker
    assert "空间列表暂时读不到" in picker
    # 两页共用同一组件（桌面+手机同源，无分叉实现）。
    for page in (conn, vault_page):
        assert "OwnershipPicker" in page and "useCompanies" in page
        assert "ownershipFields" in page and "ownershipLabel" in page
    # 连接面：oauth + 三 connect + 详情改绑；vault 面：新建/编辑表单。
    for label in ("授权连接归属空间", "Notion 连接归属空间",
                  "网站连接归属空间", "Slack 连接归属空间", "连接归属空间"):
        assert label in conn
    assert "/ownership`" in conn  # PUT 改绑端点已接线
    assert "条目归属空间" in vault_page
    # payload 带真值键（漂移门 subset 登记同步守卫键集）。
    # B28 账号面迁移后连接面收敛为 3 处 payload 构造（建账号 +
    # 两处 ownership PUT 改绑），不再是旧五通道各一份。
    assert conn.count("space_id: own.space_id") == 3
    assert conn.count("company_id: own.company_id") == 3
    assert vault_page.count("space_id: own.space_id") == 2
    assert vault_page.count("company_id: own.company_id") == 2
    # q 批 agent_id 三态只剩 vault 面；连接面 B28 账号面无 agent
    # 归属字段，员工选择落 visible-bots 名单（两处 PUT：连接成功
    # 写所选员工 + 详情可用名单编辑）。
    assert conn.count("agent_id: own.agent_id") == 0
    assert vault_page.count("agent_id: own.agent_id") == 2
    assert conn.count("/visible-bots`") == 2
    assert "{ visible_bots: [agentId] }" in conn


def test_ownership_lib_contract_via_node(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node 不可用，lib 契约未实跑（不冒充通过）")
    harness = tmp_path / "harness.mjs"
    lib_url = (SRC / "lib" / "ownership.ts").as_uri()
    harness.write_text(f"""
import {{ PRESERVE_SELECTION, parseCompanies, ownershipFields,
         ownershipLabel, selectionOf }} from "{lib_url}";
const companies = parseCompanies({{ companies: [
  {{ company_id: "co-a", space_id: "space-a", name: "甲公司" }},
  {{ company_id: "co-b", space_id: "space-b", name: "乙公司" }},
  {{ company_id: "", space_id: "space-x", name: "假" }},
  {{ space_id: "space-y" }}, null, "junk",
]}});
const out = {{
  companies,
  preserve: ownershipFields(companies, PRESERVE_SELECTION),
  global: ownershipFields(companies, ""),
  space: ownershipFields(companies, "space-b"),
  stale: ownershipFields(companies, "space-gone"),
  labelLegacy: ownershipLabel(null, companies),
  labelSpace: ownershipLabel({{ space_id: "space-a" }}, companies),
  labelUnknown: ownershipLabel({{ space_id: "space-gone" }}, companies),
  selLegacy: selectionOf({{ scope: "global_legacy", space_id: null }}),
  selSpace: selectionOf({{ space_id: "space-a" }}),
  // 保持态 undefined 不序列化 = 后端省略语义；全局态显式 "" 在 wire 上。
  wirePreserve: JSON.stringify({{ a: 1,
    ...ownershipFields(companies, PRESERVE_SELECTION) }}),
  wireGlobal: JSON.stringify({{ a: 1, ...ownershipFields(companies, "") }}),
}};
console.log(JSON.stringify(out));
""", encoding="utf-8")
    proc = subprocess.run([node, str(harness)], capture_output=True,
                          text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert [c["space_id"] for c in out["companies"]] == ["space-a", "space-b"]
    assert out["preserve"] == {}
    # q 批三键口径：全局/空间态 agent_id 显式 "" 清空员工绑定，
    # 保持态仍全省略（上方 preserve == {} 不变）。
    assert out["global"] == {
        "space_id": "", "company_id": "", "agent_id": ""}
    assert out["space"] == {
        "space_id": "space-b", "company_id": "co-b", "agent_id": ""}
    # 失效空间只带 space_id 真值，不编造 company 配对（后端校验存在性）。
    assert out["stale"] == {"space_id": "space-gone", "agent_id": ""}
    assert out["labelLegacy"] == "全局旧条目 · 未隔离（global_legacy）"
    assert out["labelSpace"] == "空间「甲公司」"
    assert out["labelUnknown"] == "空间 space-gone"
    assert out["selLegacy"] == "" and out["selSpace"] == "space-a"
    assert json.loads(out["wirePreserve"]) == {"a": 1}
    assert json.loads(out["wireGlobal"]) == {
        "a": 1, "space_id": "", "company_id": "", "agent_id": ""}


def _override(app):
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal,
        require_write_account_principal)
    ctx = lambda: AccountContext(  # noqa: E731
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    app.dependency_overrides[require_account_principal] = ctx
    app.dependency_overrides[require_write_account_principal] = ctx


def test_vault_picker_payloads_bind_global_and_preserve(tmp_path,
                                                         monkeypatch):
    from src.gateway import vault
    from src.gateway.ai_management import GoalViewer
    from src.security.secret_store import LocalEncryptedSecretStore
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: store)
    app = FastAPI()
    viewer = GoalViewer(principal="root1", subtree=("root1",), is_root=True)
    app.include_router(vault.build_router(viewer_dependency=lambda: viewer))
    client = TestClient(app, raise_server_exceptions=False)

    def login(label, **kw):
        body = {"type": "login", "label": label,
                "fields": {"username": "u", "password": CANARY}}
        body.update(kw)
        return body

    # 选空间：picker 真值配对落绑空间。
    bound = client.post("/v1/vault/entries", json=login(
        "Bound", space_id="space-a", company_id="co-a"))
    assert bound.status_code == 201, bound.text
    assert bound.json()["ownership"]["space_id"] == "space-a"
    assert CANARY not in bound.text
    bound_id = bound.json()["id"]
    # 选全局：显式 "" 落 global_legacy 标注，不冒充隔离。
    glob = client.post("/v1/vault/entries", json=login(
        "Global", space_id="", company_id=""))
    assert glob.status_code == 201, glob.text
    assert glob.json()["ownership"] == LEGACY
    # 编辑未改归属（省略两键）：保持原归属，不解绑。
    kept = client.patch(f"/v1/vault/entries/{bound_id}",
                        json={"label": "Bound2", "fields": {}})
    assert kept.json()["ownership"]["space_id"] == "space-a"
    # 编辑改选全局：显式 "" 解绑回 global_legacy，值不删。
    unbound = client.patch(
        f"/v1/vault/entries/{bound_id}",
        json={"label": "Bound2", "fields": {},
              "space_id": "", "company_id": ""})
    assert unbound.json()["ownership"] == LEGACY
    assert CANARY not in unbound.text
    # 假空间拒绝零落库（picker 只给真值，此为后端兜底契约）。
    fake = client.post("/v1/vault/entries", json=login(
        "Fake", space_id="space-gone", company_id="co-a"))
    assert fake.status_code == 404, fake.text


def test_connection_picker_payloads_preserve_bind_unbind(tmp_path):
    # 账号面等价（旧单条目面已删）：改绑/解绑/visible-bots。
    from src.gateway import connect_apps as gcc
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    svc = ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)
    account = svc.create_account(
        "notion", label="n", owner_principal="alice",
        space_id="space-a", company_id="co-a")
    svc.connect_api_key(account["account_id"],
                        api_key="ntn_" + CANARY, actor="alice")
    aid = account["account_id"]
    gcc.set_center(center)
    gcc.set_service(svc)
    try:
        app = FastAPI()
        app.include_router(gcc.router)
        _override(app)
        client = TestClient(app, raise_server_exceptions=False)
        # 详情改绑 picker payload：绑乙空间真值配对。
        moved = client.put(f"/v1/connect-apps/accounts/{aid}/ownership",
                           json={"space_id": "space-b",
                                 "company_id": "co-b"})
        assert moved.status_code == 200, moved.text
        assert moved.json()["space_id"] == "space-b"
        assert CANARY not in moved.text
        # visible-bots 保存成功。
        bots = client.put(f"/v1/connect-apps/accounts/{aid}/visible-bots",
                          json={"visible_bots": ["bot-a"]})
        assert bots.status_code == 200, bots.text
        # 改选全局：解绑回无 Space，连接值保留。
        unbound = client.put(f"/v1/connect-apps/accounts/{aid}/ownership",
                             json={"space_id": None, "company_id": None})
        assert unbound.status_code == 200, unbound.text
        assert unbound.json()["space_id"] is None
        assert center.vault.get(
            unbound.json()["credential_ref"]) is not None
        assert unbound.json()["status"] == "connected"
    finally:
        gcc.set_center(None)
        gcc.set_service(None)
