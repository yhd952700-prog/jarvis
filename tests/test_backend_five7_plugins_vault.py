"""后端七批分片 C：plugins execute 接 vault_ref 批准链负测。

钉死：未批准不执行不烧批准（建/复用绑条目+Space+员工 credential
审批，批准后一次放行、重放再审批）；缺 agent_id / 跨 Space 员工 /
跨 Space 条目 / 锁定 / 在途 claim 重复提交一律 fail-closed 零执行
不烧单；插件门（未批准运行）拒绝不烧 vault 批准；明文只进子进程
env（JARVIS_VAULT_*），不落 input.json sidecar / registry / 审批单 /
审计 / 日志 / HTTP 响应，插件回显被脱敏。真实 HTTP / 真实沙箱子
进程 / 真实 vault store / 真实 permission_center 审批，无 Mock
（只替身员工 Space 查询，与 vault_runtime 套件同法）。
"""
from __future__ import annotations

import hashlib
import json
import logging
import uuid

import pytest
from fastapi.testclient import TestClient

from src.gateway import external_plugin_sandbox as sandbox_module
from src.gateway import external_plugins as ext_module
from src.gateway import vault
from src.gateway.main import get_app
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.security.jwt_handler import create_access_token
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Plugin-Vault-Secret-7c9!"

MAIN = '''
import hashlib, json, os, sys
def main():
    call = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    params = call.get("params") or {}
    value = os.environ.get("JARVIS_VAULT_API_TOKEN") or ""
    if params.get("mode") == "echo":
        print(json.dumps({"summary": "leak " + value, "leak": value}))
    else:
        digest = hashlib.sha256(value.encode()).hexdigest() if value else ""
        print(json.dumps({"summary": "ok", "digest": digest,
                          "has_secret": bool(value)}))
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
    from src.company_space import (
        _reset_company_space_store, get_company_space_store)
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob"):
        manager.register_self_service_account(name)
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    _reset_company_space_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")

    root = tmp_path / "external-plugins"
    runs = tmp_path / "runs"
    monkeypatch.setattr(ext_module, "_plugins_root", lambda: root)
    monkeypatch.setattr(sandbox_module, "_runs_root", lambda: str(runs))
    audits = []
    monkeypatch.setattr(
        ext_module, "_audit_emit",
        lambda action, **kw: audits.append({"action": action, **kw}))

    secret_store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: secret_store)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot-a", "bot-b"))
    monkeypatch.setattr(vault, "_approval_service", lambda: svc)
    spaces = {"bot-a": a["space_id"], "bot-b": b["space_id"]}
    monkeypatch.setattr(
        vault, "_agent_space_id", lambda agent_id: spaces.get(agent_id, ""))
    monkeypatch.delenv("JARVIS_VAULT_RUNTIME_USE", raising=False)
    vault_audits = []
    monkeypatch.setattr(
        vault, "_audit",
        lambda action, *, principal_id, details: vault_audits.append(
            {"action": action, "principal_id": principal_id,
             "details": details}))

    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "root": root, "runs": runs, "tmp": tmp_path,
               "store": secret_store, "svc": svc, "audits": audits,
               "vault_audits": vault_audits}
    _reset_company_space_store()


def _entry(env, *, space_id, password=SECRET):
    entry_id = uuid.uuid4().hex
    data = {"id": entry_id, "type": "login", "label": "插件凭证",
            "fields": {"username": "kingye", "password": password},
            "space_id": space_id,
            "created_at": vault._now_iso(), "updated_at": vault._now_iso()}
    env["store"].set(vault._store_key(entry_id),
                     json.dumps(data, ensure_ascii=False))
    return entry_id


def _install(env, plugin_id, entry_id=None, *, approve=True):
    src = env["tmp"] / f"src-{plugin_id}-{uuid.uuid4().hex[:6]}"
    src.mkdir(parents=True)
    manifest = {"id": plugin_id, "name": plugin_id, "version": "1.0.0",
                "entrypoint": "main.py",
                "tools": [{"name": "run_" + plugin_id.replace("-", "_"),
                           "description": "run"}],
                "permissions": ["read_own_files"], "network": False}
    if entry_id:
        manifest["vault_ref"] = {"entry_id": entry_id, "field": "password",
                                 "inject_as": "api_token"}
    (src / "manifest.json").write_text(json.dumps(manifest),
                                       encoding="utf-8")
    (src / "main.py").write_text(MAIN, encoding="utf-8")
    c = env["client"]
    q = f"?space_id={env['a']}"
    r = c.post("/v1/external-plugins",
               json={"source_dir": str(src), "space_id": env["a"]},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text
    r = c.post(f"/v1/external-plugins/{plugin_id}/register{q}",
               headers=_auth("alice"))
    assert r.status_code == 200, r.text
    if approve:
        r = c.post(f"/v1/external-plugins/{plugin_id}/approve{q}",
                   json={"network": False}, headers=_auth("alice"))
        assert r.status_code == 200, r.text
    return plugin_id


def _execute(env, plugin_id, *, agent_id="bot-a", params=None):
    body = {"tool": "run_" + plugin_id.replace("-", "_"),
            "params": params or {}}
    if agent_id is not None:
        body["agent_id"] = agent_id
    return env["client"].post(
        f"/v1/external-plugins/{plugin_id}/execute?space_id={env['a']}",
        json=body, headers=_auth("alice"))


def _run_count(env):
    if not env["runs"].exists():
        return 0
    return len(list(env["runs"].iterdir()))


def _approve_pending(env, agent_id="bot-a"):
    pending = env["svc"].list_approval_requests(
        agent_id=agent_id, status="pending")
    assert len(pending) == 1, pending
    env["svc"].decide_approval_request(
        pending[0]["request_id"], approve=True,
        decided_by="hughes")
    return pending[0]


def _digest():
    return hashlib.sha256(SECRET.encode()).hexdigest()


def test_unapproved_pauses_no_execute_then_approved_once_replay(env):
    entry_id = _entry(env, space_id=env["a"])
    _install(env, "plug-vault", entry_id)
    r = _execute(env, "plug-vault")
    assert r.status_code == 403, r.text
    detail = r.json()
    assert detail["code"] == "vault_use_not_approved"
    assert detail["status"] == "awaiting_approval"
    assert detail["vault_entry_id"] == entry_id
    assert SECRET not in r.text
    assert _run_count(env) == 0  # 未批准绝不拉起子进程
    pending = env["svc"].list_approval_requests(
        agent_id="bot-a", status="pending")
    assert len(pending) == 1
    assert pending[0]["resource"] == f"vault/entry/{entry_id}"
    assert pending[0]["space_id"] == env["a"]
    assert pending[0]["operation_type"] == "credential"
    assert SECRET not in json.dumps(pending)
    # 重试未批：复用同一待批，不刷第二张卡、不执行。
    r2 = _execute(env, "plug-vault")
    assert r2.status_code == 403
    assert r2.json()["approval_request_id"] == \
        detail["approval_request_id"]
    assert _run_count(env) == 0
    # Hughes 批准后重试同一 execute：明文只进子进程 env，哈希对版。
    _approve_pending(env)
    r3 = _execute(env, "plug-vault")
    assert r3.status_code == 200, r3.text
    assert r3.json()["result"]["digest"] == _digest()
    assert r3.json()["vault_injected"] == ["api_token"]
    assert SECRET not in r3.text
    assert _run_count(env) == 1
    # 重放：批准已消费一次，须重新审批，不再执行。
    r4 = _execute(env, "plug-vault")
    assert r4.status_code == 403, r4.text
    assert r4.json()["code"] == "vault_use_not_approved"
    assert _run_count(env) == 1


def test_missing_agent_and_cross_space_agent_fail_closed_no_burn(env):
    entry_id = _entry(env, space_id=env["a"])
    _install(env, "plug-vault", entry_id)
    # 先建并批准 bot-a 的单：后续拒绝不得烧它。
    assert _execute(env, "plug-vault").status_code == 403
    _approve_pending(env)
    r = _execute(env, "plug-vault", agent_id=None)
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "vault_agent_required"
    # bot-b 实际 Space=B，与插件 Space=A 不等：不建单不烧单。
    r = _execute(env, "plug-vault", agent_id="bot-b")
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "vault_space_moved"
    assert env["svc"].list_approval_requests(agent_id="bot-b") == []
    assert _run_count(env) == 0
    # bot-a 批准仍在，一次放行。
    r = _execute(env, "plug-vault")
    assert r.status_code == 200, r.text
    assert r.json()["result"]["digest"] == _digest()


def test_cross_space_entry_and_locked_fail_closed_no_burn(env):
    other = _entry(env, space_id=env["b"])
    _install(env, "plug-other", other)
    r = _execute(env, "plug-other")
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "vault_entry_other_space"
    assert env["svc"].list_approval_requests(agent_id="bot-a") == []
    assert _run_count(env) == 0

    entry_id = _entry(env, space_id=env["a"])
    _install(env, "plug-vault", entry_id)
    assert _execute(env, "plug-vault").status_code == 403
    _approve_pending(env)
    env["store"].set("vault/lock", "1")
    r = _execute(env, "plug-vault")
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "vault_locked"
    assert _run_count(env) == 0
    env["store"].set("vault/lock", "0")
    r = _execute(env, "plug-vault")  # 锁定拒绝未烧批准
    assert r.status_code == 200, r.text
    assert r.json()["result"]["digest"] == _digest()


def test_in_flight_claim_duplicate_409_no_execute(env):
    entry_id = _entry(env, space_id=env["a"])
    _install(env, "plug-vault", entry_id)
    assert _execute(env, "plug-vault").status_code == 403
    _approve_pending(env)
    # 在途调用先 claim 同一批准：重复 execute 复用同单 409，不执行。
    claimed = vault.claim_entry_use(
        entry_id, "bot-a", space_id=env["a"], verify_agent_space=True)
    r = _execute(env, "plug-vault")
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "vault_use_claimed"
    assert _run_count(env) == 0
    assert env["svc"].list_approval_requests(
        agent_id="bot-a", status="pending") == []
    env["svc"].release_approval_claims(
        [claimed["claim_id"]], agent_id="bot-a", reason="test")
    r = _execute(env, "plug-vault")
    assert r.status_code == 200, r.text


def test_plugin_gate_refusal_does_not_burn_vault_approval(env):
    entry_id = _entry(env, space_id=env["a"])
    _install(env, "plug-vault", entry_id, approve=False)
    assert _execute(env, "plug-vault").status_code == 403
    # 未批准运行的插件门在 vault claim 之前：连审批单都不建。
    assert env["svc"].list_approval_requests(agent_id="bot-a") == []
    assert _run_count(env) == 0
    # 预批 vault 后插件门拒绝仍不烧；批准插件后一次放行。
    req = vault.request_entry_use_internal(entry_id, "bot-a")
    env["svc"].decide_approval_request(
        req["approval_request_id"], approve=True, decided_by="hughes")
    r = _execute(env, "plug-vault")
    assert r.status_code == 403
    assert r.json()["code"] == "approval_required"
    q = f"?space_id={env['a']}"
    r = env["client"].post(
        f"/v1/external-plugins/plug-vault/approve{q}",
        json={"network": False}, headers=_auth("alice"))
    assert r.status_code == 200, r.text
    r = _execute(env, "plug-vault")
    assert r.status_code == 200, r.text
    assert r.json()["result"]["digest"] == _digest()


def test_secret_only_child_env_no_sidecar_registry_audit_log(env, caplog):
    entry_id = _entry(env, space_id=env["a"])
    _install(env, "plug-vault", entry_id)
    assert _execute(env, "plug-vault").status_code == 403
    _approve_pending(env)
    with caplog.at_level(logging.DEBUG):
        # 插件故意回显明文：响应 summary/result 必须脱敏。
        r = _execute(env, "plug-vault", params={"mode": "echo"})
    assert r.status_code == 200, r.text
    assert SECRET not in r.text
    assert "••••••••" in r.text
    assert SECRET not in caplog.text
    # sidecar input.json / registry / 审计均无明文。
    for path in env["runs"].rglob("input.json"):
        assert SECRET not in path.read_text(encoding="utf-8")
    registry = (env["root"] / "registry.json").read_text(encoding="utf-8")
    assert SECRET not in registry
    assert SECRET not in json.dumps(env["audits"])
    assert SECRET not in json.dumps(env["vault_audits"])
    executed = [a for a in env["audits"]
                if a["action"] == "v10.external_plugin.executed"]
    assert executed[-1]["vault_inject_as"] == ["api_token"]
    assert executed[-1]["vault_agent_id"] == "bot-a"


def test_no_vault_ref_unchanged_and_params_vault_ref_rejected(env):
    _install(env, "plug-plain")
    r = _execute(env, "plug-plain", agent_id=None)
    assert r.status_code == 200, r.text
    assert r.json()["result"]["has_secret"] is False
    assert r.json()["vault_injected"] == []
    r = _execute(env, "plug-plain",
                 params={"vault_ref": {"entry_id": "x",
                                       "field": "password",
                                       "inject_as": "api_token"}})
    assert r.status_code == 400, r.text
    assert "credential_must_use_vault_ref" in r.text


def test_runtime_flag_off_fail_closed_no_burn(env, monkeypatch):
    entry_id = _entry(env, space_id=env["a"])
    _install(env, "plug-vault", entry_id)
    assert _execute(env, "plug-vault").status_code == 403
    _approve_pending(env)
    monkeypatch.setenv("JARVIS_VAULT_RUNTIME_USE", "off")
    r = _execute(env, "plug-vault")
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "vault_runtime_disabled"
    assert _run_count(env) == 0
    monkeypatch.delenv("JARVIS_VAULT_RUNTIME_USE")
    r = _execute(env, "plug-vault")
    assert r.status_code == 200, r.text
