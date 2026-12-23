"""Secret 归属前端 + Owner 不限域收敛（secret-space-ui）回归。

前端：保险库/连接模型（API Key+OAuth 订阅）/连接中心三面显示与选择
Space 归属，旧无归属明示 global_legacy 未隔离，桌面+手机同源；
adapter 只透传 id 标签，明文不入 localStorage。Node harness mock
fetch 实跑 adapter 契约（space_id 查询/请求体、改绑/解绑、ownership
映射），不连真实后端、不编造成功。
后端收敛：省略 space_id 的内部取用按条目/账号自身归属读 vault/
secret_store，行归属与 sidecar 不一致即不可用（不再不限域）；
integrations helpers 给定 space_id 时跨 Space 不可见不可用。
真网关双 Space 实测在 JOURNAL-secret-space-ui.md。
"""
from __future__ import annotations

import json
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
# ci-i: ownership rows render in connect/settings islands, host
# actions in host-settings asset.
SURFACE = (INDEX
           + (ROOT / "ui2-clean/assets/host-settings.js")
           .read_text(encoding="utf-8")
           + (ROOT / "frontend/src/workbench/settings-island.tsx")
           .read_text(encoding="utf-8")
           + (ROOT / "frontend/src/workbench/connect-island.tsx")
           .read_text(encoding="utf-8"))

def _page_code(index):
    """清理版 adapter 内嵌同一文件：剥内嵌 adapter 段与注释后查页面代码。

    单接缝口径不变（页面零后端路径）；唯一例外是 Service Worker
    注册脚本地址（必须给 URL、无法走 adapter fetch），逐字枚举。
    """
    import re
    start = index.index("/* adapter.js 内嵌")
    seg_start = index.rindex("<script>", 0, start)
    seg_end = index.index("</script>", start) + len("</script>")
    adapter_seg = index[seg_start:seg_end]
    assert "/v1/" in adapter_seg  # 剥的确实是 adapter 段，非整页
    rest = index[:seg_start] + index[seg_end:]
    return re.sub(r"/\*.*?\*/", "", rest, flags=re.S)

CANARY = "canary-ui-secret-9d2"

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



def test_index_ownership_ui_wired_single_seam():
    for hook in (
            "ownNorm", "ownLabel", "ownSpaceId", "jcOwnPickHost",
            "ownFromPick", "curSpaceId",
            "所有空间都能用",  # Hughes 2026-12-17 批准内部术语换人话，scope 值不变
            "vault-f-space", "vault-import-space", "p35f-vault-space",
            "p35f-conn-space", "setAppOwnership", "app-own-",
            "liveSetProviderOwnership",
            "订阅归属空间", "改归属", "保存归属",
            "data-ownership-scope"):
        assert hook in SURFACE, hook
    # 单接缝纪律：页面零后端路径（剥内嵌 adapter 段，SW 注册除外）
    _code = _page_code(INDEX)
    assert _code.count("/v1/") == _code.count(
        'serviceWorker.register("/v1/push/sw.js"') >= 1
    # 明文不入 localStorage：归属只存 id
    assert "spaceId:own.spaceId,companyId:own.companyId" in SURFACE
    # 当前空间视图收敛 + 切空间重读三面
    assert "listVaultEntries({spaceId:curSpaceId()})" in SURFACE
    assert "loadModelHub(curSpaceId())" in SURFACE
    assert "loadConnections(curSpaceId())" in SURFACE


def test_adapter_ownership_contract_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
globalThis.fetch = async (url, opts = {}) => {
  const u = String(url);
  const body = opts.body ? JSON.parse(opts.body) : null;
  calls.push([opts.method || "GET", u, body]);
  let payload = { ok: true };
  if (u.includes("local-session")) {
    payload = { access_token: "tok-test", principal: "owner" };
  } else if (u.includes("/api/v2/model-hub/providers") && opts.method === "GET") {
    payload = { providers: [
      { provider_id: "p-a", display_name: "A", adapter_type: "openai",
        protocol: "openai_chat", auth_kind: "api_key", status: "connected",
        credential: { present: true },
        accounts: [{ account_id: "a1", label: "",
          credential: { present: true },
          ownership: { scope: "space", space_id: "space-a",
            company_id: "co-a", agent_id: null, isolated: true } }] },
      { provider_id: "p-legacy", display_name: "L",
        adapter_type: "openai", protocol: "openai_chat",
        auth_kind: "api_key", status: "connected",
        credential: { present: true },
        accounts: [{ account_id: "a2", label: "",
          credential: { present: true },
          ownership: { scope: "global_legacy", space_id: null,
            company_id: null, agent_id: null, isolated: false } }] },
    ] };
  } else if (u.endsWith("/v1/connect-apps/catalog")) {
    payload = { services: [
      { service_id: "notion", display_name: "Notion" },
      { service_id: "github", display_name: "GitHub" }] };
  } else if (u.includes("/v1/connect-apps/accounts?service_id=")) {
    const sid = decodeURIComponent(u.split("service_id=")[1].split("&")[0]);
    payload = { accounts: [{ account_id: "acct-" + sid, service_id: sid,
      status: "connected", verified: true,
      space_id: sid === "github" ? "space-a" : "space-b",
      company_id: sid === "github" ? "co-a" : "co-b",
      updated_at: 1 }], count: 1 };
  } else if (u.includes("/v1/connect-apps/accounts")) {
    payload = { accounts: [
      { account_id: "acct-notion", service_id: "notion",
        status: "connected", verified: true, space_id: "space-b",
        company_id: "co-b", updated_at: 1 },
      { account_id: "acct-github", service_id: "github",
        status: "connected", verified: true, space_id: "space-a",
        company_id: "co-a", updated_at: 1 }], count: 2 };
  } else if (u.includes("/oauth/start")) {
    payload = { authorization_url: "https://example.invalid/auth",
      state: "st-1",
      ownership: { scope: "space", space_id: "space-a" } };
  } else if (u.includes("/api/v2/model-hub/providers")) {
    payload = { provider_id: "p-a", display_name: "A",
      adapter_type: "openai", protocol: "openai_chat",
      auth_kind: "api_key", status: "connected",
      credential: { present: true },
      accounts: [{ account_id: "a1", label: "",
        credential: { present: true },
        ownership: { scope: "global_legacy", space_id: null,
          company_id: null, agent_id: null, isolated: false } }] };
  }
  return { ok: true, status: 200,
    text: async () => JSON.stringify(payload),
    headers: { get: () => "application/json" } };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const out = {};
const providers = (await A.loadModelHub("space-a")).providers;
out.providerOwnership = providers[0].ownership;
out.legacyOwnership = providers[1].ownership;
await A.createProvider({ adapterType: "openai", displayName: "A",
  protocol: "openai-compatible", apiKey: "CANARY",
  spaceId: "space-a", companyId: "co-a" });
await A.setProviderOwnership("p-a", { spaceId: "", companyId: "" });
await A.startOAuth({ presetId: "chatgpt", clientId: "c",
  redirectUri: "http://127.0.0.1/cb",
  spaceId: "space-a", companyId: "co-a" });
await A.completeOAuth({ code: "x", state: "st-1",
  redirectUri: "http://127.0.0.1/cb",
  spaceId: "space-a", companyId: "co-a" });
await A.refreshOAuth("p-a", "space-a");
await A.testConnection("p-a", "");
await A.discoverModels("p-a", "space-a");
await A.loadConnections("space-b");
await A.connectionDetail("notion", "space-b");
await A.revokeConnection("notion", "space-b");
await A.setConnectionVisibleBots("notion", ["bot-1"], "space-b");
await A.setConnectionOwnership("notion",
  { spaceId: "space-a", companyId: "co-a" }, "space-b");
await A.startConnectionOAuth("github", "http://127.0.0.1/cb", null,
  { spaceId: "space-a", companyId: "co-a" });
await A.listVaultEntries({ spaceId: "space-a" });
await A.createVaultEntry("login", "x", { username: "u" },
  { spaceId: "space-a", companyId: "co-a" });
await A.updateVaultEntry("e1", { label: "y", space_id: "" }, "space-a");
await A.deleteVaultEntry("e1", "space-a");
await A.importVaultEntries([], { spaceId: "space-a", companyId: "co-a" });
await A.vaultExportMasked("space-a");
out.calls = calls.filter(c => !c[1].includes("local-session"));
console.log(JSON.stringify(out));
""".replace("CANARY", CANARY), encoding="utf-8")
    r = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["providerOwnership"] == {
        "scope": "space", "spaceId": "space-a", "companyId": "co-a",
        "agentId": "", "isolated": True}
    assert out["legacyOwnership"]["scope"] == "global_legacy"
    assert out["legacyOwnership"]["isolated"] is False
    calls = {(m, u): b for m, u, b in out["calls"]}
    urls = [u for _, u, _ in out["calls"]]
    assert any(u.endswith("/api/v2/model-hub/providers?space_id=space-a")
               for u in urls)
    create = next(b for (m, u), b in calls.items()
                  if m == "POST" and u.endswith("/api/v2/model-hub/providers"))
    assert create["space_id"] == "space-a" and create["company_id"] == "co-a"
    unbind = next(b for (m, u), b in calls.items()
                  if m == "PATCH" and "/providers/p-a" in u)
    assert unbind == {"space_id": "", "company_id": ""}
    start = next(b for (m, u), b in calls.items() if "/oauth/start" in u
                 and "model-hub" in u)
    assert start["space_id"] == "space-a"
    complete = next(b for (m, u), b in calls.items()
                    if "/oauth/callback" in u)
    assert complete["space_id"] == "space-a"
    assert any("/oauth/refresh?space_id=space-a" in u for u in urls)
    assert any("/test-connection?space_id=" in u for u in urls)
    assert any("/discover-models?space_id=space-a" in u for u in urls)
    # B28 界面迁片A：列表 catalog+accounts 合并，详情/写操作解析账号
    assert any(u.endswith("/v1/connect-apps/catalog") for u in urls)
    assert any("/v1/connect-apps/accounts?space_id=space-b" in u
               for u in urls)
    assert any("/v1/connect-apps/accounts?service_id=notion" in u
               for u in urls)
    assert not any("/v1/connection-center" in u for u in urls)
    revoke = next(b for (m, u), b in calls.items()
                  if u.endswith("/accounts/acct-notion/revoke"))
    assert revoke == {}
    visible = next(b for (m, u), b in calls.items()
                   if u.endswith("/accounts/acct-notion/visible-bots"))
    assert visible == {"visible_bots": ["bot-1"]}
    own_put = next((u, b) for (m, u), b in calls.items()
                   if m == "PUT" and "/ownership" in u)
    assert own_put[0].endswith("/accounts/acct-notion/ownership")
    assert own_put[1] == {"space_id": "space-a", "company_id": "co-a"}
    conn_oauth = next(b for (m, u), b in calls.items()
                      if u.endswith("/accounts/acct-github/oauth/start"))
    assert conn_oauth["redirect_uri"] == "http://127.0.0.1/cb"
    assert any(u.endswith("/v1/vault/entries?space_id=space-a")
               for u in urls)
    vault_create = next(b for (m, u), b in calls.items()
                        if m == "POST" and u.endswith("/v1/vault/entries"))
    assert vault_create["space_id"] == "space-a"
    assert any("/v1/vault/entries/e1?space_id=space-a" in u for u in urls)
    vault_import = next(b for (m, u), b in calls.items()
                        if u.endswith("/v1/vault/import"))
    assert vault_import["space_id"] == "space-a"
    assert any(u.endswith("/v1/vault/export?space_id=space-a") for u in urls)


# ---------------------------------------------------------- 后端收敛
def test_connection_center_internal_reads_scoped_by_ownership(tmp_path):
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    vault = InMemoryCredentialVault()
    center = ConnectionCenter(path=str(tmp_path / "cc.db"), vault=vault)
    center.connect_notion(
        token=CANARY, validator=lambda t: True,
        space_id="space-a", company_id="co-a")
    # 省略 space_id：按条目归属读，正常可用
    assert center.owner_access_token("notion") == CANARY
    center.set_visible_bots("notion", ["bot-x"], space_id="space-a")
    assert CANARY in (center.credential_for_bot("notion", "bot-x") or "")
    with pytest.raises(Exception):
        center.credential_for_bot("notion", "bot-x", space_id="space-b")
    # B14 单权威：归属只在 DB 行，vault 不双写 sidecar；存量
    # sidecar 被改到他空间不再否决 DB 已授权取用，跨 Space
    # 仍由 DB 归属门拒绝（见下）。
    assert vault.get_ownership("connctr/notion")["scope"] == "global_legacy"
    vault.set_ownership("connctr/notion", {"space_id": "space-b"})
    assert center.owner_access_token("notion") == CANARY
    # 给定他 Space 直接不可见
    with pytest.raises(Exception):
        center.owner_access_token("notion", space_id="space-b")


def test_model_hub_fetch_scoped_by_account_ownership(tmp_path):
    from src.model_hub.service import ModelHubService
    from src.model_hub.store import ModelHubStore
    from src.security.secret_store import InMemorySecretStore
    svc = ModelHubService(store=ModelHubStore(str(tmp_path / "mh.db")),
                          secret_store=InMemorySecretStore(),
                          agent_exists=lambda a: True)
    try:
        provider = svc.create_provider(
            display_name="A", adapter_type="openai_compatible",
            protocol="openai_chat", auth_kind="api_key", api_key=CANARY,
            space_id="space-a", company_id="co-a")
        account = provider["accounts"][0]
        # 省略 space_id：按账号归属读，正常可用
        assert svc.fetch_credential(account["account_id"]) == CANARY
        # sidecar 改到他空间：省略 space_id 也不再不限域
        ref = svc.credential_ref(account["account_id"])
        svc.secret_store.set_ownership(ref, {"space_id": "space-b"})
        assert svc.fetch_credential(account["account_id"]) is None
        with pytest.raises(Exception):
            svc.fetch_credential(account["account_id"], space_id="space-b")
    finally:
        svc.close()


def test_oauth_scoped_get_and_integrations_space_gate(tmp_path):
    from src.integrations import notion_connect
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    from src.model_hub.oauth import _scoped_get
    from src.security.secret_store import InMemorySecretStore
    store = InMemorySecretStore()
    store.set("k", CANARY, ownership={"space_id": "space-a"})
    assert _scoped_get(store, "k", None) == CANARY  # 按自身归属
    assert _scoped_get(store, "k", "space-b") is None
    assert _scoped_get(store, "k", "") is None
    store.set("legacy", CANARY)
    assert _scoped_get(store, "legacy", "") == CANARY
    # integrations helpers：给定他 Space 不可见、不可用
    center = ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())
    center.connect_notion(
        token=CANARY, validator=lambda t: True, space_id="space-a")
    assert notion_connect.is_notion_configured(center, space_id="space-a")
    assert not notion_connect.is_notion_configured(center, space_id="space-b")
    assert notion_connect.is_notion_configured(center)  # Owner 旧路径
