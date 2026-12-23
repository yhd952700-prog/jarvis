"""JARVIS 本体进 agent 选择器（batch r 线3）契约/行为回归。

根因（实盘探针）：GET /v1/workbench/bots 只返回预建贾维斯 Bot 行
（jarvis-bot-*、space_id=""、prebuilt=true），无本体行；前端
agentOptionsForSpace 按 space_id 一致 + 非 prebuilt 过滤，本体双重
被排除。后端守卫 assert_ownership_space_exists 只认本体真值 id
"jarvis"（batch n 全部空间语义）配任意真实 Space，预建行 id 绑
归属必 agent_not_found。故缺口在数据源层：后端加法暴露
jarvis_agent 真值，前端按全部空间语义入选；payload 键集不变
（drift subset 不变），条目仍只属写入的 Space，不开后门。
桌面+手机同源同一 AgentPicker/useAgents。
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
CANARY = "canary-r3-secret-9c2"
LEGACY = {"scope": "global_legacy", "space_id": None, "company_id": None,
          "agent_id": None, "isolated": False}


@pytest.fixture(autouse=True)
def _seed(tmp_path, monkeypatch):
    from src.company_space import (
        CompanySpaceStore, _reset_company_space_store)
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    st = CompanySpaceStore(db)
    for cid, sid, owner in (("co-a", "space-a", "alice"),
                            ("co-b", "space-b", "alice"),
                            ("co-c", "space-c", "bob")):
        st._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                         (cid, cid, owner, 0))
        st._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                         (sid, cid, cid, 0))
    st.bind_bot("bot-a", "co-a")
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    wb = str(tmp_path / "workbench.db")
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", wb)
    from src.workbench.store import WorkbenchStore
    store = WorkbenchStore(wb)
    store.create_bot("alice", {"id": "bot-a", "name": "bot-a",
                               "company_id": "co-a", "space_id": "space-a"})
    yield tmp_path
    _reset_company_space_store()


def _override(app, principal="alice"):
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal,
        require_write_account_principal)
    ctx = lambda: AccountContext(  # noqa: E731
        principal=principal, node=_standalone_node(principal),
        subtree=(principal,), standalone=True)
    app.dependency_overrides[require_account_principal] = ctx
    app.dependency_overrides[require_write_account_principal] = ctx


def test_bots_payload_exposes_jarvis_agent_true_id_not_a_bot_row():
    from src.company_space import JARVIS_AGENT_ID
    from src.gateway import workbench as wb
    from src.workbench.store import JARVIS_ID
    # 两处真值常量必须同值，守卫认的 id 即选择器拿到的 id。
    assert JARVIS_ID == JARVIS_AGENT_ID == "jarvis"
    app = FastAPI()
    app.include_router(wb.router)
    _override(app)
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/v1/workbench/bots?include_archived=true")
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["jarvis_agent"] == {
        "id": "jarvis", "name": "JARVIS", "all_spaces": True}
    # 本体不进 bots 数组、不污染计数；Hughes 定版无系统预建 Bot，
    # 数组里只有自建 bot-a，绝无 jarvis-bot-* 预建行。
    ids = [b["id"] for b in data["bots"]]
    assert "jarvis" not in ids
    assert ids == ["bot-a"]
    assert data["count"] == len(data["bots"]) == len(ids) == 1
    prebuilt = [b for b in data["bots"] if b.get("prebuilt")]
    assert prebuilt == []
    assert not any(b["id"].startswith("jarvis-bot-") for b in data["bots"])


def test_jarvis_selector_lib_contract_via_node(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node 不可用，lib 契约未实跑（不冒充通过）")
    harness = tmp_path / "harness.mjs"
    lib_url = (SRC / "lib" / "ownership.ts").as_uri()
    harness.write_text(f"""
import {{ PRESERVE_SELECTION, parseAgents, agentOptionsForSpace,
         staleAgentOption, agentLabel, ownershipFields,
         parseCompanies }} from "{lib_url}";
const payload = {{ bots: [
  {{ id: "bot-aaaaaa1", name: "小明", space_id: "space-a" }},
  {{ id: "bot-dddddd4", name: "小刚", space_id: "space-b" }},
  {{ id: "jarvis-bot-x", name: "贾维斯", space_id: "",
     prebuilt: true }},
], jarvis_agent: {{ id: "jarvis", name: "JARVIS", all_spaces: true }} }};
const agents = parseAgents(payload);
const noJarvis = parseAgents({{ bots: payload.bots }});
const junkJarvis = parseAgents({{ bots: [], jarvis_agent:
  {{ id: "jarvis", all_spaces: false }} }});
const companies = parseCompanies({{ companies: [
  {{ company_id: "co-a", space_id: "space-a", name: "甲" }},
  {{ company_id: "co-b", space_id: "space-b", name: "乙" }},
]}});
const out = {{
  optsA: agentOptionsForSpace(agents, "space-a"),
  optsB: agentOptionsForSpace(agents, "space-b"),
  optsPreserve: agentOptionsForSpace(agents, PRESERVE_SELECTION),
  optsGlobal: agentOptionsForSpace(agents, ""),
  optsNoJarvisA: agentOptionsForSpace(noJarvis, "space-a"),
  junkJarvis,
  staleJarvis: staleAgentOption(agents, "space-a", "jarvis"),
  labelJarvis: agentLabel({{ agent_id: "jarvis" }}, agents),
  labelJarvisUnknown: agentLabel({{ agent_id: "jarvis" }}, noJarvis),
  fieldsA: ownershipFields(companies, "space-a", "jarvis"),
  fieldsB: ownershipFields(companies, "space-b", "jarvis"),
  fieldsGlobal: ownershipFields(companies, "", "jarvis"),
}};
console.log(JSON.stringify(out));
""", encoding="utf-8")
    proc = subprocess.run([node, str(harness)], capture_output=True,
                          text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    jarvis_opt = {"agent_id": "jarvis",
                  "label": "JARVIS（总负责人 · 全部空间）"}
    # 任意所选空间本体恒可选且在首位；空间员工照旧过滤，预建行永不入选。
    assert out["optsA"] == [jarvis_opt,
                            {"agent_id": "bot-aaaaaa1", "label": "小明"}]
    assert out["optsB"] == [jarvis_opt,
                            {"agent_id": "bot-dddddd4", "label": "小刚"}]
    # 保持/全局态本体亦不可选（无 space 不绑 agent，本体不例外）。
    assert out["optsPreserve"] == [] and out["optsGlobal"] == []
    # 后端未给 jarvis_agent 时前端不发明本体；畸形标记不入选。
    assert out["optsNoJarvisA"] == [
        {"agent_id": "bot-aaaaaa1", "label": "小明"}]
    assert out["junkJarvis"] == []
    # 当前绑定本体不再是 stale；标签明示总负责人全部空间。
    assert out["staleJarvis"] is None
    assert out["labelJarvis"] == "JARVIS（总负责人 · 全部空间）"
    assert "不在员工列表" in out["labelJarvisUnknown"]
    # payload 键集不变：space/company/agent 三键真值。
    assert out["fieldsA"] == {"space_id": "space-a", "company_id": "co-a",
                              "agent_id": "jarvis"}
    assert out["fieldsB"] == {"space_id": "space-b", "company_id": "co-b",
                              "agent_id": "jarvis"}
    assert out["fieldsGlobal"] == {
        "space_id": "", "company_id": "", "agent_id": ""}


def test_picker_single_source_desktop_mobile():
    picker = (SRC / "components" / "OwnershipPicker.tsx").read_text(
        encoding="utf-8")
    lib = (SRC / "lib" / "ownership.ts").read_text(encoding="utf-8")
    conn = (SRC / "pages" / "ConnectionsPage.tsx").read_text(
        encoding="utf-8")
    vault_page = (SRC / "pages" / "VaultSection.tsx").read_text(
        encoding="utf-8")
    # 同一组件/同一数据源（桌面+手机同源，无分叉、无本地硬编码本体 id）。
    assert 'api("/v1/workbench/bots?include_archived=true")' in picker
    assert "jarvis_agent" in lib
    assert '"jarvis"' not in lib and '"jarvis"' not in picker
    assert "全部空间" in picker and "全部空间" in lib
    for page in (conn, vault_page):
        assert "AgentPicker" in page and "useAgents" in page


def test_vault_bind_jarvis_any_space_no_backdoor(tmp_path):
    from src.gateway import vault
    from src.gateway.ai_management import GoalViewer
    from src.security.secret_store import LocalEncryptedSecretStore
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    import unittest.mock as mock
    with mock.patch.object(vault, "_get_store", lambda: store):
        app = FastAPI()
        viewer = GoalViewer(principal="alice", subtree=("alice",),
                            is_root=True)
        app.include_router(
            vault.build_router(viewer_dependency=lambda: viewer))
        client = TestClient(app, raise_server_exceptions=False)

        def login(label, **kw):
            body = {"type": "login", "label": label,
                    "fields": {"username": "u", "password": CANARY}}
            body.update(kw)
            return body

        # 本体可绑任意真实 Space（双 Space 均可），条目只属写入 Space。
        for sid, cid in (("space-a", "co-a"), ("space-b", "co-b")):
            bound = client.post("/v1/vault/entries", json=login(
                "J-" + sid, space_id=sid, company_id=cid,
                agent_id="jarvis"))
            assert bound.status_code == 201, bound.text
            assert bound.json()["ownership"]["agent_id"] == "jarvis"
            assert bound.json()["ownership"]["space_id"] == sid
            assert CANARY not in bound.text
        # 不开后门：假 Space 本体不豁免；预建行 id 不是本体，仍 404；
        # 大小写异体非本体。
        fake_space = client.post("/v1/vault/entries", json=login(
            "Fake", space_id="space-nope", company_id="co-a",
            agent_id="jarvis"))
        assert fake_space.status_code == 404, fake_space.text
        prebuilt = client.post("/v1/vault/entries", json=login(
            "Pre", space_id="space-a", company_id="co-a",
            agent_id="jarvis-bot-522b276a356b"))
        assert prebuilt.status_code == 404, prebuilt.text
        assert prebuilt.json()["detail"]["code"] == "agent_not_found"
        case = client.post("/v1/vault/entries", json=login(
            "Case", space_id="space-a", company_id="co-a",
            agent_id="Jarvis"))
        assert case.status_code == 404, case.text
        # 全局态绑本体仍是假绑定（无 space 的 agent 拒绝）。
        global_fake = client.post("/v1/vault/entries", json=login(
            "GF", space_id="", company_id="", agent_id="jarvis"))
        assert global_fake.status_code == 422, global_fake.text


def test_connection_ownership_bind_jarvis(tmp_path):
    # 账号面等价（旧单条目面已删）：改绑 Space + 本体员工授权。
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
        # 改绑到另一真实 Space + 本体员工授权判定放行。
        rebound = client.put(
            f"/v1/connect-apps/accounts/{aid}/ownership",
            json={"space_id": "space-b", "company_id": "co-b"})
        assert rebound.status_code == 200, rebound.text
        assert rebound.json()["space_id"] == "space-b"
        assert CANARY not in rebound.text
        r = client.put(f"/v1/connect-apps/accounts/{aid}/visible-bots",
                       json={"visible_bots": ["jarvis"]})
        assert r.status_code == 200, r.text
        r = client.post(f"/v1/connect-apps/accounts/{aid}/authorize",
                        json={"agent_id": "jarvis", "tool_id": "*",
                              "operation": "read",
                              "space_id": "space-b"})
        assert r.json()["allowed"] is True, r.text
        # 配错 company 配对仍拒绝，原归属不动。
        mismatch = client.put(
            f"/v1/connect-apps/accounts/{aid}/ownership",
            json={"space_id": "space-b", "company_id": "co-a"})
        assert mismatch.status_code in (400, 403, 404), mismatch.text
        assert svc.get_account(aid, is_root=True)["space_id"] == "space-b"
    finally:
        gcc.set_center(None)
        gcc.set_service(None)
