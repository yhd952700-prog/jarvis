"""后端六批分片 C：plugins 真 space_id（Space 后加最终负测面）。

审计基线 723eae85：外部插件记录无 space_id、全局一份；内核 builtin
无 space 标注。本套件钉死真绑定：
- 安装 space_id 服务端推导（显式验 membership+admin 级角色；省略时
  唯一 admin 级 membership 推导；root 无 membership=global_legacy；
  其余 fail-closed），manifest 自报 space/ raw 凭证一律拒、只收
  vault_ref 形状；
- list 走 effective_space_scope，get/动词跨 Space 中性 404 零副作用，
  viewer 动词 403，legacy 动词 root-only；
- 同 plugin id 可在不同 Space 并存（存储命名空间隔离、工具冲突只
  同 Space 判），未指明 space 的同 id 访问 fail-closed；
- 内核 builtin 诚实标注 space_id=""（system global），带 space_id
  激活与 global 绑定不一致 fail-closed。
真实 CompanySpaceStore / 真实账号树 / 真实 HTTP / 真实沙箱，无 Mock。
"""
from __future__ import annotations

import json
from pathlib import Path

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
    import src.kernels.plugin as plugin_mod

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "carol"):
        manager.register_self_service_account(name)

    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    _reset_company_space_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    store.add_member(a["space_id"], "carol", "viewer", actor="alice")

    root = tmp_path / "external-plugins"
    monkeypatch.setattr(ext_module, "_plugins_root", lambda: root)
    monkeypatch.setattr(sandbox_module, "_runs_root",
                        lambda: str(tmp_path / "runs"))
    monkeypatch.setattr(ext_module, "_audit_emit", lambda *x, **k: True)

    reg = plugin_mod.PluginRegistry(registry_path=str(tmp_path / "kplugins"))
    reg.initialize()
    monkeypatch.setattr(plugin_mod, "_global_plugin_registry", reg)

    # with 进 lifespan：启动注册 builtin 内核插件（与 surface 测试同法）。
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "root": root, "tmp": tmp_path}
    _reset_company_space_store()


def _pkg(env, plugin_id, *, tool="greet", extra_manifest=None):
    src = env["tmp"] / f"src-{plugin_id}-{tool}-{len(list(env['tmp'].glob('src-*')))}"
    src.mkdir(parents=True)
    manifest = {"id": plugin_id, "name": plugin_id, "version": "1.0.0",
                "entrypoint": "main.py",
                "tools": [{"name": tool, "description": "greet"}],
                "permissions": ["read_own_files"], "network": False}
    if extra_manifest:
        manifest.update(extra_manifest)
    (src / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (src / "main.py").write_text(GREET_MAIN, encoding="utf-8")
    return str(src)


def _install(env, subject, plugin_id, space_id="__omit__", **kw):
    body = {"source_dir": _pkg(env, plugin_id, **kw)}
    if space_id != "__omit__":
        body["space_id"] = space_id
    return env["client"].post("/v1/external-plugins", json=body,
                              headers=_auth(subject))


def _records(env):
    path = env["root"] / "registry.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["plugins"]


def _activate_flow(env, subject, plugin_id, space_id):
    c = env["client"]
    q = f"?space_id={space_id}" if space_id else ""
    r = c.post(f"/v1/external-plugins/{plugin_id}/register{q}",
               headers=_auth(subject))
    assert r.status_code == 200, r.text
    r = c.post(f"/v1/external-plugins/{plugin_id}/approve{q}",
               json={"network": False}, headers=_auth(subject))
    assert r.status_code == 200, r.text


def test_install_explicit_space_binds_and_lists_scoped(env):
    r = _install(env, "alice", "plug-a", space_id=env["a"])
    assert r.status_code == 201, r.text
    assert r.json()["plugin"]["space_id"] == env["a"]
    assert _records(env)[0]["space_id"] == env["a"]
    c = env["client"]
    r = c.get(f"/v1/external-plugins?space_id={env['a']}", headers=_auth("alice"))
    assert [p["plugin_id"] for p in r.json()["plugins"]] == ["plug-a"]
    # 跨 Space 列表：中性 404；省略只看 global_legacy，不泄漏甲插件。
    r = c.get(f"/v1/external-plugins?space_id={env['a']}", headers=_auth("bob"))
    assert r.status_code == 404, r.text
    r = c.get("/v1/external-plugins", headers=_auth("bob"))
    assert r.json()["plugins"] == []
    r = c.get("/v1/external-plugins", headers=_auth("alice"))
    assert r.json()["plugins"] == []
    # root 管理视图全见。
    r = c.get("/v1/external-plugins", headers=_auth("boss"))
    assert [p["plugin_id"] for p in r.json()["plugins"]] == ["plug-a"]


def test_install_omitted_derives_unique_admin_membership(env):
    r = _install(env, "alice", "plug-derived")
    assert r.status_code == 201, r.text
    assert r.json()["plugin"]["space_id"] == env["a"]


def test_install_omitted_without_admin_membership_fail_closed(env):
    # carol 只是甲 viewer：推导不出 admin 级 Space，拒绝且零副作用。
    r = _install(env, "carol", "plug-carol")
    assert r.status_code == 400, r.text
    assert "space_required" in r.text
    assert _records(env) == []
    assert not list(env["root"].rglob("main.py")) if env["root"].exists() else True


def test_install_explicit_other_space_denied_no_side_effect(env):
    r = _install(env, "alice", "plug-x", space_id=env["b"])
    assert r.status_code == 404, r.text
    assert _records(env) == []
    r = _install(env, "alice", "plug-y", space_id="space-does-not-exist")
    assert r.status_code == 404, r.text
    assert _records(env) == []


def test_manifest_self_reported_space_and_raw_credential_rejected(env):
    r = _install(env, "alice", "plug-self", space_id=env["a"],
                 extra_manifest={"space_id": env["b"]})
    assert r.status_code == 400, r.text
    r = _install(env, "alice", "plug-cred", space_id=env["a"],
                 extra_manifest={"api_key": "sk-live-secret"})
    assert r.status_code == 400, r.text
    assert _records(env) == []
    # vault_ref 形状可收：只存引用，不落任何密文。
    r = _install(env, "alice", "plug-vault", space_id=env["a"],
                 extra_manifest={"vault_ref": {"entry_id": "entry-1",
                                                "field": "password",
                                                "inject_as": "api_key"}})
    assert r.status_code == 201, r.text
    assert r.json()["plugin"]["vault_ref"] == {"entry_id": "entry-1",
                                                "field": "password",
                                                "inject_as": "api_key"}
    assert "sk-live-secret" not in (env["root"] / "registry.json").read_text()


def test_cross_space_verbs_denied_zero_side_effect(env):
    assert _install(env, "alice", "plug-a", space_id=env["a"]).status_code == 201
    c = env["client"]
    for method, path, kwargs in (
        ("get", "/v1/external-plugins/plug-a", {}),
        ("post", "/v1/external-plugins/plug-a/register", {}),
        ("post", "/v1/external-plugins/plug-a/approve",
         {"json": {"network": False}}),
        ("post", "/v1/external-plugins/plug-a/execute",
         {"json": {"tool": "greet", "params": {}}}),
        ("delete", "/v1/external-plugins/plug-a", {}),
    ):
        r = getattr(c, method)(path, headers=_auth("bob"), **kwargs)
        assert r.status_code == 404, (method, path, r.text)
    rec = _records(env)[0]
    assert rec["status"] == "installed" and rec["approved"] is False
    assert Path(rec["install_dir"]).is_dir()


def test_viewer_space_role_cannot_mutate(env):
    assert _install(env, "alice", "plug-a", space_id=env["a"]).status_code == 201
    c = env["client"]
    # carol 有 admin claim 但在甲只是 viewer：动词 403，读可。
    r = c.get("/v1/external-plugins/plug-a", headers=_auth("carol"))
    assert r.status_code == 200, r.text
    r = c.post("/v1/external-plugins/plug-a/register", headers=_auth("carol"))
    assert r.status_code == 403, r.text
    assert _records(env)[0]["status"] == "installed"


def test_same_id_coexists_per_space_and_ambiguity_fail_closed(env):
    assert _install(env, "alice", "plug-same", space_id=env["a"]).status_code == 201
    assert _install(env, "bob", "plug-same", space_id=env["b"]).status_code == 201
    recs = _records(env)
    assert {r["space_id"] for r in recs} == {env["a"], env["b"]}
    assert len({r["install_dir"] for r in recs}) == 2
    # 同名工具跨 Space 注册不冲突（冲突只同 Space 判）。
    _activate_flow(env, "alice", "plug-same", env["a"])
    _activate_flow(env, "bob", "plug-same", env["b"])
    c = env["client"]
    # 未指明 space 的同 id 访问 fail-closed，不猜。
    r = c.get("/v1/external-plugins/plug-same", headers=_auth("boss"))
    assert r.status_code == 400 and "space_required" in r.text
    r = c.get(f"/v1/external-plugins/plug-same?space_id={env['b']}",
              headers=_auth("bob"))
    assert r.status_code == 200 and r.json()["plugin"]["space_id"] == env["b"]
    # claimed 与记录不一致中性 404。
    r = c.get(f"/v1/external-plugins/plug-same?space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 404, r.text


def test_execute_happy_and_raw_credential_param_rejected(env):
    assert _install(env, "alice", "plug-a", space_id=env["a"]).status_code == 201
    _activate_flow(env, "alice", "plug-a", env["a"])
    c = env["client"]
    r = c.post("/v1/external-plugins/plug-a/execute",
               json={"tool": "greet", "params": {"api_key": "sk-x"}},
               headers=_auth("alice"))
    assert r.status_code == 400 and "vault_ref" in r.text
    r = c.post("/v1/external-plugins/plug-a/execute",
               json={"tool": "greet", "params": {"x": 1}},
               headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert r.json()["space_id"] == env["a"]


def test_legacy_root_only_mutations(env):
    # boss root 无 membership：省略推导 global_legacy ""。
    r = _install(env, "boss", "plug-legacy")
    assert r.status_code == 201, r.text
    assert r.json()["plugin"]["space_id"] == ""
    c = env["client"]
    r = c.post("/v1/external-plugins/plug-legacy/register",
               headers=_auth("alice"))
    assert r.status_code == 404, r.text
    _activate_flow(env, "boss", "plug-legacy", "")
    r = c.post("/v1/external-plugins/plug-legacy/execute",
               json={"tool": "greet", "params": {}}, headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.post("/v1/external-plugins/plug-legacy/execute",
               json={"tool": "greet", "params": {}}, headers=_auth("boss"))
    assert r.status_code == 200, r.text


def test_kernel_builtin_honest_global_binding(env):
    c = env["client"]
    r = c.get("/v1/plugins?space_id=space-does-not-exist",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.get(f"/v1/plugins?space_id={env['b']}", headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.get(f"/v1/plugins?space_id={env['a']}", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    for p in r.json()["plugins"]:
        assert p["space_id"] == ""
    # builtin 是 system global：带 space_id 激活与绑定不一致 fail-closed。
    r = c.post(f"/v1/plugins/builtin.example_capability/activate"
               f"?space_id={env['a']}", headers=_auth("alice"))
    assert r.status_code == 409, r.text
    r = c.post("/v1/plugins/builtin.example_capability/activate",
               headers=_auth("boss"))
    assert r.status_code == 200, r.text
    assert r.json()["space_id"] == ""
