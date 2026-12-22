"""cross-device-revoke：已配对设备撤销闭环。

撤销 = Owner(Hughes/根)专属 + confirm=true 二次确认 + 审计；
撤销后令牌立即 401、verify/mint 拒绝、旧码不可复用、claim 不
复活 tombstone、重新配对走新码(+新 relay 身份)。普通成员/Bot
不能撤销，跨主体篡改设备 ID 回 404 防枚举。双客户端 = 同一
后端两枚令牌模拟桌面/手机（无真机，不假测真机）。
"""
import json
import pathlib
import re
import subprocess

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import _reset_workbench_store
from src.company_space import _reset_company_space_store

PASSWORD = "cross-device-revoke-test-password"
ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text, write_adapter as _write_adapter
from tests.auth_fixture import login_response, register_response


@pytest.fixture
def env(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "cross-device-revoke-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    _reset_workbench_store(); _reset_company_space_store()
    yield vals
    _reset_workbench_store(); _reset_company_space_store()


@pytest.fixture
def app(env):
    from src.gateway.main import get_app
    return get_app()


@pytest.fixture
def desktop(app):
    with TestClient(app, client=("127.0.0.1", 50010),
                    base_url="http://localhost") as c:
        yield c


@pytest.fixture
def mobile(app):
    with TestClient(app, client=("127.0.0.1", 50011),
                    base_url="http://localhost") as c:
        yield c


def _auth(client, principal="boss"):
    r = register_response(principal=principal, password=PASSWORD)
    assert r.status_code in (200, 409), r.text
    r = login_response(principal=principal, secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _pair_device(desktop, mobile, hd, name="Hughes 的手机"):
    code = desktop.post("/v1/cross-device/pairing-codes",
                        headers=hd).json()["code"]
    r = mobile.post("/v1/cross-device/pair",
                    json={"code": code, "device_name": name})
    assert r.status_code == 201, r.text
    return code, r.json()


def _relay_headers(env, relay_id=None):
    from pathlib import Path
    from src.gateway.device_sessions import load_relay_secret
    load_relay_secret()
    secret = (Path(env["JARVIS_DATA_DIR"]) / "mobile_access"
              / "relay.secret").read_text().strip()
    headers = {"X-Jarvis-Relay": secret}
    if relay_id:
        headers["X-Jarvis-Device"] = relay_id
    return headers


def test_revoke_requires_confirm_then_audits(desktop, mobile):
    hd = _auth(desktop)
    _code, device = _pair_device(desktop, mobile, hd)
    did = device["device_id"]

    listed = desktop.get("/v1/cross-device/devices", headers=hd).json()
    assert listed["can_revoke_devices"] is True
    assert listed["devices"][0]["can_revoke"] is True

    # 无二次确认（缺失 / false）：400 且设备纹丝不动，verify 仍过
    for url in (f"/v1/cross-device/devices/{did}",
                f"/v1/cross-device/devices/{did}?confirm=false"):
        r = desktop.delete(url, headers=hd)
        assert r.status_code == 400, r.text
        assert r.json()["code"] == "confirm_required"
    r = mobile.post("/v1/cross-device/devices/verify",
                    json={"device_id": did,
                          "device_secret": device["device_secret"]})
    assert r.status_code == 200

    # 二次确认后撤销：审计在位、verify 立即失败、列表真刷新
    r = desktop.delete(f"/v1/cross-device/devices/{did}?confirm=true",
                       headers=hd)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["device"]["revoked"] is True
    assert body["already_revoked"] is False
    assert body["audit_recorded"] is True
    r = mobile.post("/v1/cross-device/devices/verify",
                    json={"device_id": did,
                          "device_secret": device["device_secret"]})
    assert r.status_code == 403
    listed = desktop.get("/v1/cross-device/devices", headers=hd).json()
    assert listed["devices"][0]["revoked"] is True
    assert listed["devices"][0]["can_revoke"] is False

    # 重复撤销幂等明示 already_revoked，不冒充首次撤销
    r = desktop.delete(f"/v1/cross-device/devices/{did}?confirm=true",
                       headers=hd)
    assert r.status_code == 200 and r.json()["already_revoked"] is True

    # 审计：撤销成功与 confirm 缺失拒绝都在链上，无 secret 泄漏
    r = desktop.get(
        "/v1/audit/events?action=cross_device.device.revoked&reverse=true",
        headers=hd)
    assert r.status_code == 200, r.text
    events = [e for e in r.json()["events"] if e.get("target") == did]
    assert events and events[0]["principal_id"] == "boss"
    assert device["device_secret"] not in json.dumps(events)
    r = desktop.get(
        "/v1/audit/events?action=cross_device.device.revoke_denied"
        "&reverse=true", headers=hd)
    denied = [e for e in r.json()["events"] if e.get("target") == did]
    assert denied
    assert denied[0]["details"]["error_code"] == "confirm_required"


def test_member_and_bot_cannot_revoke_owner_can(desktop, mobile):
    hd = _auth(desktop)
    from src.kernels.identity import get_identity_manager
    get_identity_manager().create_member_account(
        actor="boss", principal="alice", role="operator")
    from src.security import get_jwt_handler
    alice_token, _ = get_jwt_handler().create_token(
        subject="alice", metadata={"kind": "human", "scope": "L2"})
    ha = {"Authorization": f"Bearer {alice_token}"}

    # 成员配对自己的手机；列表只见自己且 can_revoke=false
    _code, alice_device = _pair_device(desktop, mobile, ha, name="Alice 手机")
    _code, boss_device = _pair_device(desktop, mobile, hd, name="老板手机")
    listed = desktop.get("/v1/cross-device/devices", headers=ha).json()
    assert listed["can_revoke_devices"] is False
    assert [d["device_id"] for d in listed["devices"]] == [
        alice_device["device_id"]]
    assert listed["devices"][0]["can_revoke"] is False

    # 普通成员撤销自己设备（带 confirm）→ 403 owner_only，设备仍活
    r = desktop.delete(
        f"/v1/cross-device/devices/{alice_device['device_id']}?confirm=true",
        headers=ha)
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "device_revoke_owner_only"

    # 跨主体篡改设备 ID → 404，与不存在同码同文案（防枚举）
    r_tamper = desktop.delete(
        f"/v1/cross-device/devices/{boss_device['device_id']}?confirm=true",
        headers=ha)
    r_missing = desktop.delete(
        "/v1/cross-device/devices/dev-nope?confirm=true", headers=ha)
    assert r_tamper.status_code == r_missing.status_code == 404
    assert r_tamper.json() == r_missing.json()

    # Bot 令牌（kind != human）→ 人侧门禁 403，设备仍活
    bot_token, _ = get_jwt_handler().create_token(
        subject="bot-1", metadata={"kind": "bot", "scope": "L0"})
    r = desktop.delete(
        f"/v1/cross-device/devices/{boss_device['device_id']}?confirm=true",
        headers={"Authorization": f"Bearer {bot_token}"})
    assert r.status_code == 403, r.text

    for dev in (alice_device, boss_device):
        r = mobile.post("/v1/cross-device/devices/verify",
                        json={"device_id": dev["device_id"],
                              "device_secret": dev["device_secret"]})
        assert r.status_code == 200

    # Owner 见全部设备且能撤销成员名下设备（成员设备有人能撤）
    listed = desktop.get("/v1/cross-device/devices", headers=hd).json()
    by_id = {d["device_id"]: d for d in listed["devices"]}
    assert by_id[alice_device["device_id"]]["can_revoke"] is True
    assert by_id[alice_device["device_id"]]["principal"] == "alice"
    r = desktop.delete(
        f"/v1/cross-device/devices/{alice_device['device_id']}?confirm=true",
        headers=hd)
    assert r.status_code == 200 and r.json()["device"]["revoked"] is True
    r = mobile.post("/v1/cross-device/devices/verify",
                    json={"device_id": alice_device["device_id"],
                          "device_secret": alice_device["device_secret"]})
    assert r.status_code == 403


def test_revoked_cannot_sync_reuse_claim_repair_new_code(desktop, mobile, env):
    hd = _auth(desktop)
    old_relay = "aabbccddeeff0011"
    rh = _relay_headers(env, old_relay)
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": old_relay, "device_name": "旧手机"})
    assert r.status_code == 200, r.text
    hm = {"Authorization": f"Bearer {r.json()['access_token']}"}
    code1 = desktop.post("/v1/cross-device/pairing-codes",
                         headers=hd).json()["code"]
    r = mobile.post("/v1/cross-device/pair", headers=rh,
                    json={"code": code1, "device_name": "旧手机"})
    assert r.status_code == 201 and r.json()["bound_to_relay"] is True
    device = r.json()
    assert mobile.get("/v1/cross-device/snapshot",
                      headers=hm).status_code == 200

    # 无 confirm 不撤销，同步不受影响
    r = desktop.delete(f"/v1/cross-device/devices/{device['device_id']}",
                       headers=hd)
    assert r.status_code == 400
    assert mobile.get("/v1/cross-device/snapshot",
                      headers=hm).status_code == 200

    # 二次确认撤销：令牌 401 不能再同步、verify 403、再换令牌 403
    r = desktop.delete(
        f"/v1/cross-device/devices/{device['device_id']}?confirm=true",
        headers=hd)
    assert r.status_code == 200 and r.json()["revoked_token_jtis"] >= 1
    assert mobile.get("/v1/cross-device/snapshot",
                      headers=hm).status_code == 401
    r = mobile.post("/v1/cross-device/devices/verify",
                    json={"device_id": device["device_id"],
                          "device_secret": device["device_secret"]})
    assert r.status_code == 403
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": old_relay, "device_name": "旧手机"})
    assert r.status_code == 403 and r.json()["code"] == "device_revoked"

    # 旧配对码不可复用复活
    r = mobile.post("/v1/cross-device/pair", headers=rh,
                    json={"code": code1, "device_name": "旧手机"})
    assert r.status_code == 403

    # 新码 + 旧 relay 身份仍不复活且不烧码；新 relay 身份 + 同新码重配成功
    code2 = desktop.post("/v1/cross-device/pairing-codes",
                         headers=hd).json()["code"]
    r = mobile.post("/v1/cross-device/pair", headers=rh,
                    json={"code": code2, "device_name": "旧手机"})
    assert r.status_code == 403 and r.json()["code"] == "device_revoked"
    new_relay = "1122334455667788"
    rh2 = _relay_headers(env, new_relay)
    r = mobile.post("/v1/cross-device/pair", headers=rh2,
                    json={"code": code2, "device_name": "新手机"})
    assert r.status_code == 201, r.text
    new_device = r.json()
    assert new_device["device_id"] != device["device_id"]
    assert new_device["bound_to_relay"] is True
    r = desktop.post("/v1/auth/device", headers=rh2,
                     json={"device_id": new_relay, "device_name": "新手机"})
    assert r.status_code == 200, r.text
    hm2 = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert mobile.get("/v1/cross-device/snapshot",
                      headers=hm2).status_code == 200
    # 旧设备仍是 tombstone，列表两台状态真实
    listed = desktop.get("/v1/cross-device/devices", headers=hd).json()
    by_id = {d["device_id"]: d for d in listed["devices"]}
    assert by_id[device["device_id"]]["revoked"] is True
    assert by_id[new_device["device_id"]]["revoked"] is False
    assert by_id[new_device["device_id"]]["can_revoke"] is True


def test_revoke_ui_contract():
    adapter = _adapter_text()  # index 内嵌段（F-02）
    index = (ROOT / "ui2-workbench" / "index.html").read_text(
        encoding="utf-8") + (ROOT / "ui2-workbench" / "assets" / "host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "function revokePairedDevice(" in adapter
    assert "?confirm=true" in adapter
    assert "auditRecorded" in adapter
    # 清理版等强重定向：旧「再次确认：真的撤销」弹窗 + pairLoad
    # 已退役，现行 = 设置 ops 区两步确认（revoke-ask 先置确认态、
    # 再显确认撤销/取消，确认前不发请求）+ can_revoke 门控（仅
    # 服务端标 can_revoke 的设备才渲染撤销行）+ 撤销后 opsLoad
    # 真刷新。内嵌 adapter 的 revokePairedDevice 带 confirm=true
    # （fe26 删 opsDeviceRevoke 重复包装，ops 面同走此单通道）。
    assert '"revoke-ask"' in index and "opsSnapshot" in index  # 第四批片A结构化
    assert ('if(act==="revoke-ask"){opsSt.confirm="revoke:"+id;'
            'opsRender();return}') in index
    assert "确认撤销" in index and "opsAction" in index
    assert "撤销后该设备立即失效" in (ROOT / "frontend/src/workbench"
        / "settings-island.tsx").read_text(encoding="utf-8")  # ci-i island row
    assert "devs.filter(function(d){return d.can_revoke})" in index
    assert ('A.revokePairedDevice(id).then(function(){toast("设备已撤销");'
            'opsLoad()})') in index
    assert "opsDeviceRevoke" not in index
    # 单接缝零后端路径：清理版 adapter 内嵌在同一文件，先剥内嵌
    # adapter 段、再剥注释（真源说明不算路径）查页面代码；唯一
    # 残留是推送 SW 脚本 URL（register 必须给脚本地址），逐字
    # 枚举钉死，新增任何 /v1/ 即红。
    start = index.index("/* adapter.js 内嵌")
    end = index.index("</script>",
                      index.index("window.JarvisAdapter = {", start))
    page = index[:start] + index[end:]
    code = re.sub(r"/\*.*?\*/", "", page, flags=re.S)
    assert code.count("/v1/") == 1
    assert 'navigator.serviceWorker.register("/v1/push/sw.js"' in code


def test_adapter_revoke_contract_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
globalThis.fetch = async (url, opts = {}) => {
  const u = String(url);
  calls.push([opts.method || "GET", u]);
  let status = 200, payload = { ok: true };
  if (u.includes("local-session")) {
    payload = { access_token: "tok" };
  } else if (u.includes("/v1/cross-device/devices/dev-9")) {
    payload = { ok: true, device: { device_id: "dev-9", revoked: true },
      already_revoked: false, revoked_token_jtis: 2,
      revoked_relay_tokens: 1, relay_cookie_dropped: true,
      audit_recorded: true };
  } else if (u.includes("/v1/cross-device/devices/dev-x")) {
    status = 403;
    payload = { detail: { code: "device_revoke_owner_only",
      message: "只有 Hughes 能撤销" } };
  }
  return { ok: status < 300, status,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const ok = await A.revokePairedDevice("dev-9");
let denied = "";
try { await A.revokePairedDevice("dev-x"); } catch (e) { denied = e.code; }
const before = calls.length;
let empty = "";
try { await A.revokePairedDevice(""); } catch (e) { empty = e.code; }
console.log(JSON.stringify({ calls, ok, denied, empty,
  emptySentRequest: calls.length !== before }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    deletes = [c for c in data["calls"] if c[0] == "DELETE"]
    assert deletes == [
        ["DELETE", "/v1/cross-device/devices/dev-9?confirm=true"],
        ["DELETE", "/v1/cross-device/devices/dev-x?confirm=true"],
    ] or all(u.endswith("?confirm=true") for _m, u in deletes), deletes
    assert data["ok"]["device"]["revoked"] is True
    assert data["ok"]["auditRecorded"] is True
    assert data["ok"]["revokedTokenJtis"] == 2
    assert data["denied"] == "device_revoke_owner_only"
    assert data["empty"] == "validation_error"
    assert data["emptySentRequest"] is False
