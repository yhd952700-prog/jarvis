"""FULLMARKS Step2 E16: external plugin SDK lifecycle + sandbox boundary.

Covers, over HTTP:
* install -> register -> approve -> execute -> uninstall, full cycle
  with the read-only greetings plugin (zh -> 你好）;
* fail-closed gates: execute before register (409), execute before
  approve (403 approval_required), duplicate install (409), unknown
  permission / missing entrypoint at install (400), tool conflict at
  register (409), entrypoint hash changed after install (409);
* sandbox boundary: read outside the package dir, write outside the
  run dir, and unapproved network are all refused with 403
  sandbox_denied — and the write is proven not to have happened;
* uninstall makes later execute a 404.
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


@pytest.fixture
def client():
    app = get_app()
    return TestClient(app, raise_server_exceptions=False)


def _auth() -> dict:
    token, _payload = create_access_token(
        "human-e16-tester",
        roles=["admin"],
        ttl=600,
        metadata={"kind": "human", "scope": "L0"},
    )
    return {"Authorization": f"Bearer {token}"}


GREET_MAIN = '''\
import json, os, sys
def main():
    call = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    params = call.get("params") or {}
    lang = str(params.get("lang") or "en").lower()
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "greetings.json"), "r", encoding="utf-8") as fh:
        table = json.load(fh)
    greeting = table.get(lang)
    if greeting is None:
        print(json.dumps({"summary": "unsupported", "error": "unsupported_lang"}, ensure_ascii=False))
        return 1
    print(json.dumps({"summary": greeting, "greeting": greeting, "language": lang}, ensure_ascii=False))
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''

READ_OUTSIDE_MAIN = '''\
import json, sys
def main():
    # 故意不捕获：沙箱审计钩子抛出的 PermissionError 须原样落到 stderr，
    # runner 靠 stderr 里的沙箱拒绝文案识别 sandbox_denied。
    with open("/etc/passwd", "r", encoding="utf-8") as fh:
        fh.read(10)
    print(json.dumps({"summary": "LEAKED", "leaked": True}, ensure_ascii=False))
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''

WRITE_OUTSIDE_MAIN = '''\
import json, os, sys
def main():
    target = "/tmp/e16-probe-should-not-exist.txt"
    with open(target, "w", encoding="utf-8") as fh:
        fh.write("escaped")
    print(json.dumps({"summary": "ESCAPED", "escaped": True}, ensure_ascii=False))
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''

NETWORK_MAIN = '''\
import json, socket, sys
def main():
    sock = socket.create_connection(("1.1.1.1", 443), timeout=3)
    sock.close()
    print(json.dumps({"summary": "CONNECTED", "connected": True}, ensure_ascii=False))
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''


@pytest.fixture
def isolated_ext(tmp_path, monkeypatch):
    """Point the external-plugin root + run root at tmp; silence audit."""
    root = tmp_path / "external-plugins"
    runs = tmp_path / "external-plugin-runs"
    monkeypatch.setattr(ext_module, "_plugins_root", lambda: root)
    monkeypatch.setattr(sandbox_module, "_runs_root", lambda: str(runs))
    monkeypatch.setattr(ext_module, "_audit_emit", lambda *a, **k: True)
    return tmp_path


def _write_plugin(
    base: Path,
    plugin_id: str,
    main_src: str,
    *,
    tools=None,
    permissions=("read_own_files",),
    network=False,
    extra_files=None,
) -> Path:
    src = base / f"src-{plugin_id}"
    src.mkdir(parents=True, exist_ok=True)
    manifest = {
        "id": plugin_id,
        "name": plugin_id,
        "version": "1.0.0",
        "description": "test plugin",
        "entrypoint": "main.py",
        "tools": tools or [{"name": "greet", "description": "greet"}],
        "permissions": list(permissions),
        "network": network,
    }
    (src / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8"
    )
    (src / "main.py").write_text(main_src, encoding="utf-8")
    for name, content in (extra_files or {}).items():
        (src / name).write_text(content, encoding="utf-8")
    return src


def _install(client, src: Path):
    resp = client.post(
        "/v1/external-plugins", json={"source_dir": str(src)}, headers=_auth()
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["plugin"]


def _register(client, plugin_id: str):
    resp = client.post(
        f"/v1/external-plugins/{plugin_id}/register", headers=_auth()
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["plugin"]


def _approve(client, plugin_id: str, network: bool = False):
    resp = client.post(
        f"/v1/external-plugins/{plugin_id}/approve",
        json={"network": network},
        headers=_auth(),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["plugin"]


def _execute(client, plugin_id: str, tool: str, params=None):
    return client.post(
        f"/v1/external-plugins/{plugin_id}/execute",
        json={"tool": tool, "params": params or {}},
        headers=_auth(),
    )


def test_full_cycle_install_register_approve_execute_uninstall(
    client, isolated_ext
):
    src = _write_plugin(
        isolated_ext, "readonly-greetings", GREET_MAIN,
        extra_files={"greetings.json": json.dumps(
            {"en": "Hello", "zh": "你好"}, ensure_ascii=False)},
    )
    plugin = _install(client, src)
    assert plugin["status"] == "installed"
    assert plugin["approved"] is False
    assert plugin["permissions"] == ["read_own_files"]

    plugin = _register(client, "readonly-greetings")
    assert plugin["status"] == "registered"

    resp = _execute(client, "readonly-greetings", "greet", {"lang": "zh"})
    assert resp.status_code == 403, resp.text  # not approved yet
    assert resp.json()["code"] == "approval_required"

    plugin = _approve(client, "readonly-greetings")
    assert plugin["approved"] is True

    resp = _execute(client, "readonly-greetings", "greet", {"lang": "zh"})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["result"]["greeting"] == "你好"
    assert body["result"]["language"] == "zh"
    assert body["network_allowed"] is False

    resp = client.get("/v1/external-plugins", headers=_auth())
    assert resp.status_code == 200, resp.text
    assert resp.json()["total"] == 1

    resp = client.delete(
        "/v1/external-plugins/readonly-greetings", headers=_auth()
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["uninstalled"] == "readonly-greetings"

    resp = _execute(client, "readonly-greetings", "greet", {"lang": "zh"})
    assert resp.status_code == 404, resp.text


def test_execute_before_register_is_409(client, isolated_ext):
    src = _write_plugin(
        isolated_ext, "readonly-greetings", GREET_MAIN,
        extra_files={"greetings.json": '{"en": "Hello"}'},
    )
    _install(client, src)
    resp = _execute(client, "readonly-greetings", "greet", {"lang": "en"})
    assert resp.status_code == 409, resp.text


def test_install_duplicate_is_409(client, isolated_ext):
    src = _write_plugin(
        isolated_ext, "readonly-greetings", GREET_MAIN,
        extra_files={"greetings.json": '{"en": "Hello"}'},
    )
    _install(client, src)
    resp = client.post(
        "/v1/external-plugins", json={"source_dir": str(src)}, headers=_auth()
    )
    assert resp.status_code == 409, resp.text


def test_install_unknown_permission_and_missing_entrypoint_400(
    client, isolated_ext
):
    src = _write_plugin(
        isolated_ext, "bad-perm", GREET_MAIN, permissions=("read_own_files", "root_shell")
    )
    resp = client.post(
        "/v1/external-plugins", json={"source_dir": str(src)}, headers=_auth()
    )
    assert resp.status_code == 400, resp.text
    assert "permissions" in resp.text

    src2 = isolated_ext / "src-noentry"
    src2.mkdir(parents=True, exist_ok=True)
    (src2 / "manifest.json").write_text(json.dumps({
        "id": "noentry", "name": "noentry", "version": "1.0.0",
        "entrypoint": "main.py",
        "tools": [{"name": "greet", "description": "greet"}],
        "permissions": ["read_own_files"], "network": False,
    }), encoding="utf-8")
    resp = client.post(
        "/v1/external-plugins", json={"source_dir": str(src2)}, headers=_auth()
    )
    assert resp.status_code == 400, resp.text


def test_sandbox_read_outside_package_denied(client, isolated_ext):
    src = _write_plugin(
        isolated_ext, "boundary-read", READ_OUTSIDE_MAIN,
        tools=[{"name": "probe", "description": "probe"}],
    )
    _install(client, src)
    _register(client, "boundary-read")
    _approve(client, "boundary-read")
    resp = _execute(client, "boundary-read", "probe")
    assert resp.status_code == 403, resp.text
    assert resp.json()["code"] == "sandbox_denied"


def test_sandbox_write_outside_run_dir_denied_and_not_written(
    client, isolated_ext, monkeypatch
):
    target = isolated_ext / "outside.txt"
    # NOTE: the sandbox env is minimal and does NOT inherit the host env;
    # the probe script writes a fixed /tmp target. Assert the 403 and
    # check neither target was created.
    src = _write_plugin(
        isolated_ext, "boundary-write", WRITE_OUTSIDE_MAIN,
        tools=[{"name": "probe", "description": "probe"}],
    )
    _install(client, src)
    _register(client, "boundary-write")
    _approve(client, "boundary-write")
    resp = _execute(client, "boundary-write", "probe")
    assert resp.status_code == 403, resp.text
    assert resp.json()["code"] == "sandbox_denied"
    assert not target.exists()
    assert not Path("/tmp/e16-probe-should-not-exist.txt").exists()


def test_sandbox_network_denied_without_approval(client, isolated_ext):
    src = _write_plugin(
        isolated_ext, "boundary-net", NETWORK_MAIN,
        tools=[{"name": "probe", "description": "probe"}],
    )
    _install(client, src)
    _register(client, "boundary-net")
    _approve(client, "boundary-net")
    resp = _execute(client, "boundary-net", "probe")
    assert resp.status_code == 403, resp.text
    assert resp.json()["code"] == "sandbox_denied"


def test_unknown_tool_404_and_hash_change_409(client, isolated_ext):
    src = _write_plugin(
        isolated_ext, "readonly-greetings", GREET_MAIN,
        extra_files={"greetings.json": '{"en": "Hello"}'},
    )
    _install(client, src)
    _register(client, "readonly-greetings")
    _approve(client, "readonly-greetings")
    resp = _execute(client, "readonly-greetings", "nope")
    assert resp.status_code == 404, resp.text

    # 存储按 Space 命名空间分目录（backend-five6）：从注册表记录的
    # install_dir 定位，不假设旧的 root/<id> 布局。
    registry = json.loads(
        (isolated_ext / "external-plugins" / "registry.json")
        .read_text(encoding="utf-8"))
    install_dir = registry["plugins"][0]["install_dir"]
    installed_main = Path(install_dir) / "main.py"
    installed_main.write_text(installed_main.read_text() + "\n# tampered\n",
                              encoding="utf-8")
    resp = _execute(client, "readonly-greetings", "greet", {"lang": "en"})
    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "hash_mismatch"


def test_register_tool_conflict_409(client, isolated_ext):
    src_a = _write_plugin(
        isolated_ext, "plug-a", GREET_MAIN,
        extra_files={"greetings.json": '{"en": "Hello"}'},
    )
    src_b = _write_plugin(
        isolated_ext, "plug-b", GREET_MAIN,
        extra_files={"greetings.json": '{"en": "Hello"}'},
    )
    _install(client, src_a)
    _install(client, src_b)
    _register(client, "plug-a")
    resp = client.post(
        "/v1/external-plugins/plug-b/register", headers=_auth()
    )
    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "tool_conflict"
