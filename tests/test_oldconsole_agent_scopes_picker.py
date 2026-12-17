"""旧控制台 agent_id/scopes 选择器（q 批线2）契约/行为回归。

p 批诚实剩余「agent_id/scopes 无选择器」：员工真源 GET
/v1/workbench/bots（不可变 id、按所选 Space 过滤、重名带短码、
不按名猜、无归属诚实明示），scopes 枚举真源后端条目
default_scopes（PROVIDERS 原样暴露，前端不发明；全选省略/
子集真值/全不选拦截——后端空 scopes 回落默认，不假装零授权）。
三态 payload 与 p 批一致：保持三键全省略、全局三键显式 ""、
空间真值 + agent 真值或显式 ""。桌面+手机同源同一组件。
canary 明文零回显。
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
CANARY = "canary-q-secret-7a1"
LEGACY = {"scope": "global_legacy", "space_id": None, "company_id": None,
          "agent_id": None, "isolated": False}


@pytest.fixture(autouse=True)
def _seed(tmp_path, monkeypatch):
    """种 co-a/space-a、co-b/space-b 与员工 bot-a/bot-b。"""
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
        st.bind_bot("bot-" + cid[-1], cid)
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    wb = str(tmp_path / "workbench.db")
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", wb)
    from src.workbench.store import WorkbenchStore
    store = WorkbenchStore(wb)
    for bot, cid, sid in (("bot-a", "co-a", "space-a"),
                          ("bot-b", "co-b", "space-b")):
        store.create_bot("alice", {"id": bot, "name": bot,
                                   "company_id": cid, "space_id": sid})
    yield tmp_path
    _reset_company_space_store()


def test_picker_wired_single_source_both_pages():
    picker = (SRC / "components" / "OwnershipPicker.tsx").read_text(
        encoding="utf-8")
    lib = (SRC / "lib" / "ownership.ts").read_text(encoding="utf-8")
    conn = (SRC / "pages" / "ConnectionsPage.tsx").read_text(
        encoding="utf-8")
    vault_page = (SRC / "pages" / "VaultSection.tsx").read_text(
        encoding="utf-8")
    # 员工真源唯一：GET /v1/workbench/bots；不落 localStorage。
    assert 'api("/v1/workbench/bots?include_archived=true")' in picker
    assert "localStorage" not in picker and "localStorage" not in lib
    # 两页共用同一 AgentPicker（桌面+手机同源，无分叉实现）。
    for page in (conn, vault_page):
        assert "AgentPicker" in page and "useAgents" in page
        assert "agentLabel" in page
    for label in ("授权连接归属员工", "Notion 连接归属员工",
                  "网站连接归属员工", "Slack 连接归属员工",
                  "连接归属员工"):
        assert label in conn
    assert "条目归属员工" in vault_page
    # 无归属/不可选诚实明示，绝不静默。
    assert "不绑员工（仅绑空间）" in picker
    assert "全局旧条目未隔离（global_legacy），不能绑员工" in picker
    assert "员工列表暂时读不到" in picker
    assert "未绑员工" in lib
    # scopes：枚举只来自后端 default_scopes；非 OAuth 面明示固定。
    assert "ScopesPicker" in conn and "parseDefaultScopes" in conn
    assert "default_scopes" in lib
    assert "授权范围由后端固定" in conn
    assert "后端未给出可选授权范围，将按后端默认范围申请" in picker
    # payload 键真值（漂移门 subset 登记同步守卫键集）。
    assert conn.count("agent_id: own.agent_id") == 5
    assert vault_page.count("agent_id: own.agent_id") == 2
    assert "scopes: scopeSel.scopes" in conn


def test_agent_scopes_lib_contract_via_node(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node 不可用，lib 契约未实跑（不冒充通过）")
    harness = tmp_path / "harness.mjs"
    lib_url = (SRC / "lib" / "ownership.ts").as_uri()
    harness.write_text(f"""
import {{ PRESERVE_SELECTION, parseAgents, agentOptionsForSpace,
         staleAgentOption, agentLabel, agentSelectionOf,
         ownershipFields, parseCompanies, parseDefaultScopes,
         scopesPayload }} from "{lib_url}";
const agents = parseAgents({{ bots: [
  {{ id: "bot-aaaaaa1", name: "小明", space_id: "space-a" }},
  {{ id: "bot-bbbbbb2", name: "小明", space_id: "space-a" }},
  {{ id: "bot-cccccc3", name: "小红", space_id: "space-a",
     archived: true }},
  {{ id: "bot-dddddd4", name: "小刚", space_id: "space-b" }},
  {{ id: "jarvis-bot-x", name: "贾维斯", space_id: "space-a",
     prebuilt: true }},
  {{ name: "无id" }}, null, "junk",
]}});
const companies = parseCompanies({{ companies: [
  {{ company_id: "co-a", space_id: "space-a", name: "甲" }},
]}});
const out = {{
  agents: agents.map((a) => a.agent_id),
  optsA: agentOptionsForSpace(agents, "space-a"),
  optsPreserve: agentOptionsForSpace(agents, PRESERVE_SELECTION),
  optsGlobal: agentOptionsForSpace(agents, ""),
  staleArchived: staleAgentOption(agents, "space-a", "bot-cccccc3"),
  staleCross: staleAgentOption(agents, "space-a", "bot-dddddd4"),
  staleUnknown: staleAgentOption(agents, "space-a", "ghost-123456"),
  staleOk: staleAgentOption(agents, "space-a", "bot-aaaaaa1"),
  staleNone: staleAgentOption(agents, "space-a", ""),
  labelNone: agentLabel(null, agents),
  labelDup: agentLabel({{ agent_id: "bot-bbbbbb2" }}, agents),
  labelUnknown: agentLabel({{ agent_id: "ghost-123456" }}, agents),
  selAgent: agentSelectionOf({{ agent_id: "bot-aaaaaa1" }}),
  selNone: agentSelectionOf({{ agent_id: null }}),
  withAgent: ownershipFields(companies, "space-a", "bot-aaaaaa1"),
  preserveIgnoresAgent: JSON.stringify(ownershipFields(
    companies, PRESERVE_SELECTION, "bot-aaaaaa1")),
  globalClearsAgent: ownershipFields(companies, "", "bot-aaaaaa1"),
  defScopes: parseDefaultScopes(
    {{ default_scopes: ["repo", "read:org", "", 7, null] }}),
  defScopesJunk: parseDefaultScopes({{}}),
  scopesNull: scopesPayload(["repo", "read:org"], null),
  scopesFull: scopesPayload(["repo", "read:org"], ["read:org", "repo"]),
  scopesSubset: scopesPayload(
    ["repo", "read:org", "gist"], ["gist", "repo", "invented"]),
  scopesEmpty: scopesPayload(["repo"], []),
}};
console.log(JSON.stringify(out));
""", encoding="utf-8")
    proc = subprocess.run([node, str(harness)], capture_output=True,
                          text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["agents"] == ["bot-aaaaaa1", "bot-bbbbbb2", "bot-cccccc3",
                             "bot-dddddd4", "jarvis-bot-x"]
    # 只列所选空间未归档非预建员工；重名带 id 短码，value 为真 id。
    assert out["optsA"] == [
        {"agent_id": "bot-aaaaaa1", "label": "小明（#aaaaa1）"},
        {"agent_id": "bot-bbbbbb2", "label": "小明（#bbbbb2）"},
    ]
    assert out["optsPreserve"] == [] and out["optsGlobal"] == []
    assert "已归档" in out["staleArchived"]["label"]
    assert "不在所选空间" in out["staleCross"]["label"]
    assert "不在员工列表" in out["staleUnknown"]["label"]
    assert out["staleOk"] is None and out["staleNone"] is None
    assert out["labelNone"] == "未绑员工"
    assert out["labelDup"] == "员工「小明（#bbbbb2）」"
    assert out["labelUnknown"] == "员工 #123456（不在员工列表）"
    assert out["selAgent"] == "bot-aaaaaa1" and out["selNone"] == ""
    assert out["withAgent"] == {"space_id": "space-a",
                                "company_id": "co-a",
                                "agent_id": "bot-aaaaaa1"}
    # 保持态三键全省略（员工一并保持）；全局态显式清空员工。
    assert json.loads(out["preserveIgnoresAgent"]) == {}
    assert out["globalClearsAgent"] == {
        "space_id": "", "company_id": "", "agent_id": ""}
    assert out["defScopes"] == ["repo", "read:org"]
    assert out["defScopesJunk"] == []
    # scopes 三态：未改/全选省略，子集按枚举顺序真值（发明值丢弃），
    # 全不选拦截报错。
    assert out["scopesNull"] == {}
    assert out["scopesFull"] == {}
    assert out["scopesSubset"] == {"scopes": ["repo", "gist"]}
    assert "不能全不选" in out["scopesEmpty"]["error"]


def _override(app):
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal,
        require_write_account_principal)
    ctx = lambda: AccountContext(  # noqa: E731
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    app.dependency_overrides[require_account_principal] = ctx
    app.dependency_overrides[require_write_account_principal] = ctx


def test_vault_agent_payloads_bind_clear_and_reject(tmp_path, monkeypatch):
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

    # 空间+员工真值配对落绑。
    bound = client.post("/v1/vault/entries", json=login(
        "Bound", space_id="space-a", company_id="co-a",
        agent_id="bot-a"))
    assert bound.status_code == 201, bound.text
    assert bound.json()["ownership"]["agent_id"] == "bot-a"
    assert CANARY not in bound.text
    bound_id = bound.json()["id"]
    # 跨 Space 员工中性 404，拒绝零落库。
    cross = client.post("/v1/vault/entries", json=login(
        "Cross", space_id="space-a", company_id="co-a",
        agent_id="bot-b"))
    assert cross.status_code == 404, cross.text
    assert cross.json()["detail"]["code"] == "agent_not_found"
    # 无 space 的 agent 假绑定拒绝。
    fake = client.post("/v1/vault/entries", json=login(
        "Fake", space_id="", company_id="", agent_id="bot-a"))
    assert fake.status_code == 422, fake.text
    # 编辑未改归属（省略三键）：空间+员工保持。
    kept = client.patch(f"/v1/vault/entries/{bound_id}",
                        json={"label": "Bound2", "fields": {}})
    assert kept.json()["ownership"]["agent_id"] == "bot-a"
    # 只改员工（空间不变、agent 显式 ""）：清员工、保空间。
    cleared = client.patch(
        f"/v1/vault/entries/{bound_id}",
        json={"label": "Bound2", "fields": {}, "space_id": "space-a",
              "company_id": "co-a", "agent_id": ""})
    assert cleared.json()["ownership"]["space_id"] == "space-a"
    assert cleared.json()["ownership"]["agent_id"] is None
    # 改选全局三键显式 ""：解绑回 global_legacy。
    unbound = client.patch(
        f"/v1/vault/entries/{bound_id}",
        json={"label": "Bound2", "fields": {}, "space_id": "",
              "company_id": "", "agent_id": ""})
    assert unbound.json()["ownership"] == LEGACY
    assert CANARY not in unbound.text


def test_connection_agent_and_scopes_payloads(tmp_path):
    from src.gateway import connection_center as gcc
    from src.integrations.connection_center import (
        PROVIDERS, ConnectionCenter, InMemoryCredentialVault)
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    center.connect_notion(token="ntn_" + CANARY, validator=lambda t: True,
                          space_id="space-a", company_id="co-a",
                          agent_id="bot-a")
    gcc.set_center(center)
    try:
        app = FastAPI()
        app.include_router(gcc.router)
        _override(app)
        client = TestClient(app, raise_server_exceptions=False)
        # 条目暴露后端真实 scopes 枚举（与 PROVIDERS 逐字一致），
        # 已授权 scopes 与默认枚举不混。
        detail = client.get("/v1/connection-center/notion")
        assert detail.status_code == 200, detail.text
        assert detail.json()["default_scopes"] == \
            PROVIDERS["notion"]["default_scopes"]
        assert detail.json()["ownership"]["agent_id"] == "bot-a"
        assert CANARY not in detail.text
        # 首次连接尚无中心行：聚合 legacy 条目同样带枚举真源。
        listing = client.get("/v1/connection-center")
        github = [c for c in listing.json()["connections"]
                  if c["service_id"] == "github"]
        assert github and github[0]["default_scopes"] == \
            PROVIDERS["github"]["default_scopes"]
        # 改绑同空间清员工：agent 显式 ""、空间保留。
        cleared = client.put(
            "/v1/connection-center/notion/ownership",
            json={"space_id": "space-a", "company_id": "co-a",
                  "agent_id": ""})
        assert cleared.json()["ownership"]["space_id"] == "space-a"
        assert cleared.json()["ownership"]["agent_id"] is None
        # 跨 Space 员工改绑中性 404，原归属不动。
        cross = client.put(
            "/v1/connection-center/notion/ownership",
            json={"space_id": "space-a", "company_id": "co-a",
                  "agent_id": "bot-b"})
        assert cross.status_code == 404, cross.text
        assert center.get("notion")["ownership"]["agent_id"] is None
        # 全局三键显式 "" 解绑。
        unbound = client.put(
            "/v1/connection-center/notion/ownership",
            json={"space_id": "", "company_id": "", "agent_id": ""})
        assert unbound.json()["ownership"] == LEGACY
        # connect 保持态（省略三键）重连保留员工绑定。
        center.set_ownership("notion", space_id="space-a",
                             company_id="co-a", agent_id="bot-a")
        again = center.connect_notion(
            token="ntn_" + CANARY, validator=lambda t: True)
        assert again["ownership"]["agent_id"] == "bot-a"
    finally:
        gcc.set_center(None)


def test_oauth_scopes_subset_default_and_empty_semantics(tmp_path,
                                                         monkeypatch):
    from src.integrations.connection_center import (
        PROVIDERS, ConnectionCenter, InMemoryCredentialVault)
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    default = PROVIDERS["github"]["default_scopes"]
    assert len(default) >= 2
    # 子集真值：只申请勾选范围，归属员工随发起绑定。
    sub = center.begin_oauth(
        "github", redirect_uri="http://127.0.0.1/cb",
        client_id="test-client", scopes=[default[0]],
        space_id="space-a", company_id="co-a", agent_id="bot-a")
    assert sub["scopes"] == [default[0]]
    # 省略 scopes：后端默认全集（前端全选省略口径）。
    full = center.begin_oauth(
        "github", redirect_uri="http://127.0.0.1/cb",
        client_id="test-client")
    assert full["scopes"] == default
    # 空 scopes 后端回落默认——前端全不选拦截的依据（不假装零授权）。
    empty = center.begin_oauth(
        "github", redirect_uri="http://127.0.0.1/cb",
        client_id="test-client", scopes=[])
    assert empty["scopes"] == default
