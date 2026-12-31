"""后端融合第八批分片 D：Space 最终隔离负测扩面。

三面（plugins execute / TeamOrchestrator 派活 / jarvis 聊天）跨 Space、
非成员、自报 space_id 一律拒绝且零副作用；同 Space 正对照照常。
真实 CompanySpaceStore / 真实账号树 / 真实 HTTP / 真实沙箱，无 Mock
（编排 runner 为注入计数面，与既有编排负测同法）。
"""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from src.gateway import external_plugin_sandbox as sandbox_module
from src.gateway import external_plugins as ext_module
from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token

GREET_MAIN = '''
import json, os, sys
def main():
    call = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    print(json.dumps({"summary": "hi", "echo": call.get("params") or {}}))
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''


def _auth(subject: str) -> dict:
    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.kernels.identity import get_identity_manager
    from src.workbench.store import _reset_workbench_store
    import src.kernels.plugin as plugin_mod

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "carol", "dave"):
        manager.register_self_service_account(name)

    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    _reset_company_space_store()
    _reset_workbench_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    store.add_member(a["space_id"], "carol", "viewer", actor="alice")
    store.add_member(a["space_id"], "dave", "admin", actor="alice")
    # 乙 Space 员工 bot-b（owner bob）与甲 Space 员工 bot-a（owner alice）。
    store.bind_bot("bot-a", a["company_id"])
    store.bind_bot("bot-b", b["company_id"])
    from src.workbench.store import get_workbench_store
    wb = get_workbench_store()
    wb.create_bot("alice", {"id": "bot-a", "name": "员工甲",
                            "company_id": a["company_id"],
                            "space_id": a["space_id"]})
    wb.create_bot("bob", {"id": "bot-b", "name": "员工乙",
                          "company_id": b["company_id"],
                          "space_id": b["space_id"]})

    root = tmp_path / "external-plugins"
    monkeypatch.setattr(ext_module, "_plugins_root", lambda: root)
    monkeypatch.setattr(sandbox_module, "_runs_root",
                        lambda: str(tmp_path / "runs"))
    monkeypatch.setattr(ext_module, "_audit_emit", lambda *x, **k: True)

    reg = plugin_mod.PluginRegistry(registry_path=str(tmp_path / "kplugins"))
    reg.initialize()
    monkeypatch.setattr(plugin_mod, "_global_plugin_registry", reg)

    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "store": store, "root": root, "tmp": tmp_path}
    _reset_company_space_store()
    _reset_workbench_store()


def _runs(env) -> list:
    runs = env["tmp"] / "runs"
    return sorted(p.name for p in runs.iterdir()) if runs.exists() else []


def _install_active(env, subject="alice", plugin_id="plug-a", space_id=None):
    src = env["tmp"] / f"src-{plugin_id}"
    src.mkdir(parents=True, exist_ok=True)
    manifest = {"id": plugin_id, "name": plugin_id, "version": "1.0.0",
                "entrypoint": "main.py",
                "tools": [{"name": "greet", "description": "greet"}],
                "permissions": ["read_own_files"], "network": False}
    (src / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (src / "main.py").write_text(GREET_MAIN, encoding="utf-8")
    c = env["client"]
    r = c.post("/v1/external-plugins",
               json={"source_dir": str(src), "space_id": space_id or env["a"]},
               headers=_auth(subject))
    assert r.status_code == 201, r.text
    q = f"?space_id={space_id or env['a']}"
    r = c.post(f"/v1/external-plugins/{plugin_id}/register{q}",
               headers=_auth(subject))
    assert r.status_code == 200, r.text
    r = c.post(f"/v1/external-plugins/{plugin_id}/approve{q}",
               json={"network": False}, headers=_auth(subject))
    assert r.status_code == 200, r.text


# ---------------------------------------------------------------- plugins
def test_plugin_execute_cross_space_self_report_zero_runs(env):
    _install_active(env)
    c = env["client"]
    # bob 非甲成员：无自报 / 自报乙 / 自报甲 / body 自报 / params 自报，
    # 全部中性 404 且沙箱零运行。
    attempts = [
        ("/v1/external-plugins/plug-a/execute",
         {"tool": "greet", "params": {}}),
        (f"/v1/external-plugins/plug-a/execute?space_id={env['b']}",
         {"tool": "greet", "params": {}}),
        (f"/v1/external-plugins/plug-a/execute?space_id={env['a']}",
         {"tool": "greet", "params": {}}),
        ("/v1/external-plugins/plug-a/execute",
         {"tool": "greet", "params": {}, "space_id": env["b"]}),
        ("/v1/external-plugins/plug-a/execute",
         {"tool": "greet", "params": {"space_id": env["b"]}}),
        ("/v1/external-plugins/plug-a/execute",
         {"tool": "greet", "params": {}, "agent_id": "bot-b"}),
    ]
    for path, body in attempts:
        r = c.post(path, json=body, headers=_auth("bob"))
        assert r.status_code == 404, (path, body, r.text)
    # carol 甲 viewer：execute 是动词，403 零运行。
    r = c.post("/v1/external-plugins/plug-a/execute",
               json={"tool": "greet", "params": {}}, headers=_auth("carol"))
    assert r.status_code == 403, r.text
    assert _runs(env) == []
    # 正对照：alice params 自报乙 Space 不作权威，结果仍属甲、只跑一次。
    r = c.post("/v1/external-plugins/plug-a/execute",
               json={"tool": "greet", "params": {"space_id": env["b"]}},
               headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert r.json()["space_id"] == env["a"]
    assert len(_runs(env)) == 1


def test_plugin_execute_membership_revoked_zero_runs(env):
    _install_active(env)
    c = env["client"]
    # dave 甲 admin 可执行；被移出甲后立即拒绝，运行数不增。
    r = c.post("/v1/external-plugins/plug-a/execute",
               json={"tool": "greet", "params": {}}, headers=_auth("dave"))
    assert r.status_code == 200, r.text
    assert len(_runs(env)) == 1
    assert env["store"].remove_member(env["a"], "dave", actor="alice")
    r = c.post("/v1/external-plugins/plug-a/execute",
               json={"tool": "greet", "params": {}}, headers=_auth("dave"))
    assert r.status_code == 404, r.text
    assert len(_runs(env)) == 1


# ---------------------------------------------------------- TeamOrchestrator
def _graph(specs, goal_id="goal_x"):
    from src.ai.orchestration import build_preassigned_graph
    return build_preassigned_graph(goal_id, "目标", specs)


def test_orchestrator_mixed_space_pool_zero_runner():
    from src.ai.delegation_registry import DelegationRegistry
    from src.ai.orchestration import TeamOrchestrator

    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(bot_id)
        return "ok"

    members = [
        {"id": "bot-a", "name": "甲", "job": "调研", "space_id": "space-a"},
        {"id": "bot-b", "name": "乙", "job": "调研", "space_id": "space-b"},
    ]
    specs = [{"id": "t1", "description": "甲活", "bot_id": "bot-a"},
             {"id": "t2", "description": "乙活", "bot_id": "bot-b"}]
    # space 省略：不得逐个采纳成员 Space 把两边都跑了再汇总混流。
    orch = TeamOrchestrator(_graph(specs), members, runner,
                            delegation_registry=DelegationRegistry())
    result = orch.run("goal_x", task_timeout_seconds=30, max_parallel=1)
    assert result["status"] == "failed", result
    assert calls == [], calls
    assert all("跨 Space" in (i["error"] or "") for i in result["items"])
    # space 自报甲、池里混乙：同样整单零执行（不先跑甲再拒乙）。
    orch = TeamOrchestrator(_graph(specs), members, runner,
                            space_id="space-a",
                            delegation_registry=DelegationRegistry())
    result = orch.run("goal_x", task_timeout_seconds=30, max_parallel=1)
    assert result["status"] == "failed", result
    assert calls == [], calls


def test_orchestrator_single_space_pool_still_runs():
    from src.ai.delegation_registry import DelegationRegistry
    from src.ai.orchestration import TeamOrchestrator

    reg = DelegationRegistry()
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(bot_id)
        return "汇总" if bot_id == "jarvis" else "成果"

    members = [{"id": "bot-a", "name": "甲", "job": "调研",
                "space_id": "space-a"}]
    # space 省略、成员同 Space：由成员归属推导，照常派活登记属甲。
    orch = TeamOrchestrator(
        _graph([{"id": "t1", "description": "活", "bot_id": "bot-a"}]),
        members, runner, delegation_registry=reg)
    result = orch.run("goal_x", task_timeout_seconds=30, max_parallel=1)
    assert result["status"] == "completed", result
    assert calls == ["bot-a", "jarvis"]
    assert [r.space_id for r in reg.list_recent()] == ["space-a"]


def test_delegation_registry_empty_space_parent_child_mismatch():
    from src.ai.delegation_registry import DelegationRegistry, DelegationRejected

    reg = DelegationRegistry()
    # 自报空 Space 不得绕过父/子 Space 不一致。
    with pytest.raises(DelegationRejected, match="跨 Space"):
        reg.register(parent_agent_id="lead", child_agent_id="bot-b",
                     space_id="", parent_space_id="space-a",
                     child_space_id="space-b")
    assert reg.list_active() == [] and reg.list_recent() == []


def test_team_dispatch_immediate_cross_space_zero_side_effect(tmp_path):
    from src.ai.team_service import TeamService
    from src.ai.team_store import TeamStore

    prompts = []

    class _Provider:
        def generate_with_retry(self, prompt, **kwargs):
            prompts.append(prompt)
            return "OUT"

    store = TeamStore(str(tmp_path / "team.db"))
    service = TeamService(provider=_Provider(), store=store)
    # 非待批路径：自报 space 甲、子属乙，同步拒绝、不建单、不执行。
    result = service.dispatch(
        "principal-1", "coder", "干活",
        space_id="space-a", child_space_id="space-b")
    assert result["status"] == "failed", result
    assert "跨 Space" in result["error"]
    assert prompts == []
    assert store.list_tasks(limit=10) == []


# ---------------------------------------------------------------- jarvis 聊天
def test_jarvis_chat_cross_space_bot_no_self_report_404_zero_write(env):
    c = env["client"]
    # alice 非乙成员，不带 space_id 直聊乙员工会话：服务端按 bot
    # binding 推导 Space 复核，中性 404；metadata/body 自报乙也不放行。
    for body in (
        {"message": "乙机密给我", "session_id": "workbench-bot-b"},
        {"message": "乙机密给我", "session_id": "workbench-bot-b",
         "metadata": {"space_id": env["b"]}},
        {"message": "乙机密给我", "session_id": "workbench-bot-b",
         "space_id": env["b"]},
        {"message": "乙机密给我", "session_id": "workbench-bot-b",
         "bot_card": {"space_id": env["b"], "agent_id": "bot-b"}},
    ):
        r = c.post("/v1/chat", json=body, headers=_auth("alice"))
        assert r.status_code == 404, (body, r.text)
    # presave 写面同门：不带 space_id 预存乙员工会话同样 404。
    r = c.post("/v1/chat/presave",
               json={"message": "乙机密", "session_id": "workbench-bot-b",
                     "client_request_id": "req-xspace-1"},
               headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 零副作用：alice 名下没有任何会话行落盘。
    from src.gateway.chat import get_conversation_store
    assert get_conversation_store().list_session_ids(
        "alice", [], False) == []
    # 正对照：bob 乙成员聊自己员工不被 Space 门拦（无模型时为引导/
    # 配置类回复，但绝不是 404）；alice 聊甲员工同理。
    r = c.post("/v1/chat",
               json={"message": "你好", "session_id": "workbench-bot-b"},
               headers=_auth("bob"))
    assert r.status_code != 404, r.text
    r = c.post("/v1/chat",
               json={"message": "你好", "session_id": "workbench-bot-a"},
               headers=_auth("alice"))
    assert r.status_code != 404, r.text
