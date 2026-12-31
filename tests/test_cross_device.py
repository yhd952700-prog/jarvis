"""跨设备同数据 + 配对闭环 + PWA 静态接线测试。

双端 = 同一主体的两枚令牌（桌面/手机）；一致性以 snapshot_version
与逐集合 version 为准。配对管理面要求本机回环：TestClient 对端设
127.0.0.1 + Host localhost 走真判定，非回环对端必须 403。
"""
import json

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import _reset_workbench_store
from src.company_space import _reset_company_space_store
from tests.auth_fixture import login_response, register_response

PASSWORD = "test-password-123"


@pytest.fixture
def env(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "cross-device-test-key",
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
    with TestClient(app, client=("127.0.0.1", 50000),
                    base_url="http://localhost") as c:
        yield c


@pytest.fixture
def mobile(app):
    # 手机经 relay 到达网关时对端同样是回环；这里以第二枚令牌模拟手机端。
    with TestClient(app, client=("127.0.0.1", 50001),
                    base_url="http://localhost") as c:
        yield c


def _auth(client):
    r = register_response(principal="boss", password=PASSWORD)
    assert r.status_code in (200, 409), r.text
    r = login_response(principal="boss", secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_snapshot_consistent_across_devices(desktop, mobile):
    hd = _auth(desktop)
    hm = _auth(mobile)
    r = desktop.post("/v1/companies", json={"name": "公司A"}, headers=hd)
    assert r.status_code == 201, r.text
    company = r.json()["company"]
    r = desktop.post("/v1/workbench/bots",
                     json={"name": "员工甲", "company_id": company["company_id"]},
                     headers=hd)
    assert r.status_code == 201, r.text
    bot = r.json()["bot"]
    # 登记一条聊天会话实体（发送路径同款登记；无模型时不走真聊天）
    from src.gateway.chat import get_conversation_store
    get_conversation_store().register_chat_session(
        f"workbench-{bot['id']}", "boss", space_id=company["space_id"])

    sd = desktop.get("/v1/cross-device/snapshot", headers=hd)
    sm = mobile.get("/v1/cross-device/snapshot", headers=hm)
    assert sd.status_code == sm.status_code == 200
    a, b = sd.json(), sm.json()
    assert a["snapshot_version"] == b["snapshot_version"]
    for name in ("employees", "companies", "spaces", "chat_sessions", "tasks"):
        assert a["collections"][name]["version"] == b["collections"][name]["version"], name
        assert a["collections"][name]["count"] == b["collections"][name]["count"], name
    emp = [e for e in a["collections"]["employees"]["items"] if e["id"] == bot["id"]]
    assert emp and emp[0]["space_id"] == company["space_id"] and emp[0]["updated_at"]
    assert a["collections"]["spaces"]["count"] == 1
    assert a["collections"]["chat_sessions"]["count"] >= 1

    # ETag 轮询：未变 304
    etag = sd.headers["ETag"]
    r = mobile.get("/v1/cross-device/snapshot",
                   headers={**hm, "If-None-Match": etag})
    assert r.status_code == 304
    # version 探针与 snapshot 同口径
    v = mobile.get("/v1/cross-device/version", headers=hm).json()
    assert v["snapshot_version"] == a["snapshot_version"]

    # 手机端改名（带正确 expected_updated_at）→ 桌面立刻读到新版本
    r = mobile.patch(f"/v1/workbench/bots/{bot['id']}",
                     json={"name": "员工甲2",
                           "expected_updated_at": emp[0]["updated_at"]},
                     headers=hm)
    assert r.status_code == 200, r.text
    a2 = desktop.get("/v1/cross-device/snapshot", headers=hd).json()
    assert a2["snapshot_version"] != a["snapshot_version"]
    emp2 = [e for e in a2["collections"]["employees"]["items"]
            if e["id"] == bot["id"]][0]
    assert emp2["name"] == "员工甲2"

    # 桌面用旧 updated_at 写 → 409 冲突，不静默覆盖
    r = desktop.patch(f"/v1/workbench/bots/{bot['id']}",
                      json={"name": "覆盖", "expected_updated_at": emp[0]["updated_at"]},
                      headers=hd)
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "version_conflict"
    assert r.json()["detail"]["current_updated_at"] == emp2["updated_at"]


def test_pairing_loop_and_revoke(desktop, mobile, env):
    hd = _auth(desktop)
    r = desktop.post("/v1/cross-device/pairing-codes", headers=hd)
    assert r.status_code == 201, r.text
    code = r.json()["code"]
    assert len(code) == 8 and r.json()["expires_in"] == 300

    # 猜错不烧码（上限内），正确码认领成功
    r = mobile.post("/v1/cross-device/pair",
                    json={"code": "00000000" if code != "00000000" else "11111111",
                          "device_name": "Hughes 的手机"})
    assert r.status_code == 403
    r = mobile.post("/v1/cross-device/pair",
                    json={"code": code, "device_name": "Hughes 的手机"})
    assert r.status_code == 201, r.text
    device = r.json()
    assert device["principal"] == "boss" and device["device_secret"]
    # 一次性：重用同码失败
    r = mobile.post("/v1/cross-device/pair", json={"code": code})
    assert r.status_code == 403

    # 明文码/secret 不落盘
    from pathlib import Path
    raw = (Path(env["JARVIS_DATA_DIR"]) / "mobile_access" / "gateway_devices.json").read_text()
    assert code not in raw and device["device_secret"] not in raw

    # 设备列表（无哈希字段）+ verify
    r = desktop.get("/v1/cross-device/devices", headers=hd)
    assert r.status_code == 200 and r.json()["count"] == 1
    listed = r.json()["devices"][0]
    assert listed["device_id"] == device["device_id"] and not listed["revoked"]
    assert "secret_hash" not in listed
    r = mobile.post("/v1/cross-device/devices/verify",
                    json={"device_id": device["device_id"],
                          "device_secret": device["device_secret"]})
    assert r.status_code == 200 and r.json()["ok"] is True
    r = mobile.post("/v1/cross-device/devices/verify",
                    json={"device_id": device["device_id"],
                          "device_secret": "wrong-secret-value"})
    assert r.status_code == 403

    # 撤销后 verify 立即失败，列表标记 revoked
    r = desktop.delete(f"/v1/cross-device/devices/{device['device_id']}?confirm=true",
                       headers=hd)
    assert r.status_code == 200 and r.json()["device"]["revoked"] is True
    r = mobile.post("/v1/cross-device/devices/verify",
                    json={"device_id": device["device_id"],
                          "device_secret": device["device_secret"]})
    assert r.status_code == 403
    r = desktop.delete("/v1/cross-device/devices/dev-nope", headers=hd)
    assert r.status_code == 404


def test_pairing_admin_requires_loopback(app, desktop):
    hd = _auth(desktop)
    code = desktop.post("/v1/cross-device/pairing-codes",
                        headers=hd).json()["code"]
    with TestClient(app, client=("203.0.113.9", 50002),
                    base_url="http://localhost") as remote:
        # 非回环：即使有令牌也不能生成配对码/列设备；无令牌认领同样拒绝
        assert remote.post("/v1/cross-device/pairing-codes",
                           headers=hd).status_code == 403
        assert remote.get("/v1/cross-device/devices",
                          headers=hd).status_code == 403
        assert remote.post("/v1/cross-device/pair",
                           json={"code": code}).status_code == 403
    # 码未被远程尝试烧掉，本机仍可认领
    r = desktop.post("/v1/cross-device/pair", json={"code": code})
    assert r.status_code == 201, r.text


def test_pwa_assets_served_same_origin(desktop):
    r = desktop.get("/ui2/manifest.webmanifest")
    assert r.status_code == 200, r.text
    assert "application/manifest+json" in r.headers["content-type"]
    manifest = r.json()
    assert manifest["start_url"] == "/ui2/" and manifest["scope"] == "/ui2/"
    assert manifest["display"] == "standalone"
    sizes = {i["sizes"] for i in manifest["icons"]}
    assert {"192x192", "512x512"} <= sizes

    r = desktop.get("/ui2/sw.js")
    assert r.status_code == 200
    assert r.headers.get("service-worker-allowed") == "/ui2/"
    assert "no-cache" in r.headers.get("cache-control", "")
    # SW 永不缓存 API
    assert '"/ui2/"' in r.text and "caches" in r.text

    for icon in ("/ui2/icons/icon-192.png", "/ui2/icons/icon-512.png"):
        r = desktop.get(icon)
        assert r.status_code == 200 and r.headers["content-type"] == "image/png"

    r = desktop.get("/ui2/")
    assert r.status_code == 200
    assert 'rel="manifest"' in r.text and "serviceWorker" in r.text


def _relay_headers(env):
    from pathlib import Path
    secret = (Path(env["JARVIS_DATA_DIR"]) / "mobile_access" / "relay.secret").read_text().strip()
    return {"X-Jarvis-Relay": secret}


def test_relay_mint_registers_and_revoke_kills_token_and_cookie_path(desktop, env):
    """relay 换令牌自动登记；桌面撤销后已发令牌失效、再换被拒、名单可同步。"""
    hd = _auth(desktop)
    # 先触发 relay.secret 生成（relay_authorized 读同一文件）
    from src.gateway.device_sessions import load_relay_secret
    load_relay_secret()
    rh = _relay_headers(env)
    relay_id = "aabbccddeeff0011"
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "Hughes 的手机"})
    assert r.status_code == 200, r.text
    mobile_token = r.json()["access_token"]
    hm = {"Authorization": f"Bearer {mobile_token}"}
    assert desktop.get("/v1/cross-device/snapshot", headers=hm).status_code == 200

    # 设备已自动登记进网关注册表，桌面列表可见（来源 relay）
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    mine = [d for d in devices if d.get("relay_device_id") == relay_id]
    assert len(mine) == 1 and mine[0]["source"] == "relay" and not mine[0]["revoked"]

    # 撤销：已发令牌立即失效
    r = desktop.delete(f"/v1/cross-device/devices/{mine[0]['device_id']}?confirm=true", headers=hd)
    assert r.status_code == 200, r.text
    assert r.json()["revoked_token_jtis"] >= 1
    assert desktop.get("/v1/cross-device/snapshot", headers=hm).status_code == 401

    # relay Cookie 单独不够：再换令牌被拒（tombstone）
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "Hughes 的手机"})
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "device_revoked"

    # relay 同步名单含该设备；无 relay 身份读不到名单
    r = desktop.get("/v1/cross-device/relay-revocations", headers=rh)
    assert r.status_code == 200
    assert relay_id in r.json()["revoked_relay_device_ids"]
    assert desktop.get("/v1/cross-device/relay-revocations", headers=hd).status_code == 403


def test_relay_register_and_revoke_sync_endpoints(desktop, env):
    hd = _auth(desktop)
    from src.gateway.device_sessions import load_relay_secret
    load_relay_secret()
    rh = _relay_headers(env)
    relay_id = "1122334455667788"
    # 无 relay 身份不能登记/同步撤销
    assert desktop.post("/v1/cross-device/relay-devices", headers=hd,
                        json={"relay_device_id": relay_id}).status_code == 403
    r = desktop.post("/v1/cross-device/relay-devices", headers=rh,
                     json={"relay_device_id": relay_id, "device_name": "iPhone"})
    assert r.status_code == 201, r.text
    assert r.json()["device"]["name"] == "iPhone"
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    assert any(d.get("relay_device_id") == relay_id for d in devices)
    # relay 管理面撤销同步网关：列表标记 revoked，名单含该 id
    r = desktop.post(f"/v1/cross-device/relay-devices/{relay_id}/revoke", headers=rh)
    assert r.status_code == 200 and r.json()["device"]["revoked"] is True
    r = desktop.get("/v1/cross-device/relay-revocations", headers=rh)
    assert relay_id in r.json()["revoked_relay_device_ids"]
    # 已撤销设备重新登记不复活
    r = desktop.post("/v1/cross-device/relay-devices", headers=rh,
                     json={"relay_device_id": relay_id, "device_name": "iPhone"})
    assert r.json()["device"]["revoked"] is True


def test_legacy_relay_device_listed_and_revocable(desktop, env):
    """存量 relay 设备（未登记）也列出；撤销建 tombstone 并吊销 relay 存的令牌。"""
    from pathlib import Path
    hd = _auth(desktop)
    from src.gateway.device_sessions import load_relay_secret
    load_relay_secret()
    rh = _relay_headers(env)
    relay_id = "99aabbccddeeff00"
    # 先换一枚令牌拿到真令牌，再把注册表抹掉模拟存量状态：
    # relay 设备表里有设备+令牌，网关注册表里没有。
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "旧手机"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    mobile_dir = Path(env["JARVIS_DATA_DIR"]) / "mobile_access"
    (mobile_dir / "gateway_devices.json").unlink()
    (mobile_dir / "devices.json").write_text(json.dumps({
        relay_id: {"id": relay_id, "secret": "relay-secret-value",
                   "name": "旧手机", "ip": "192.168.1.9",
                   "paired_at": 1, "last_seen_at": 2, "tokens": [token]},
    }))
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    legacy = [d for d in devices if d["device_id"] == relay_id]
    assert len(legacy) == 1 and legacy[0]["registered"] is False
    assert "secret" not in json.dumps(legacy)
    # 撤销存量设备：relay 存的令牌失效，再换令牌被 tombstone 挡
    r = desktop.delete(f"/v1/cross-device/devices/{relay_id}?confirm=true", headers=hd)
    assert r.status_code == 200, r.text
    assert r.json()["revoked_relay_tokens"] >= 1
    hm = {"Authorization": f"Bearer {token}"}
    assert desktop.get("/v1/cross-device/snapshot", headers=hm).status_code == 401
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "旧手机"})
    assert r.status_code == 403 and r.json()["code"] == "device_revoked"


def test_registry_file_separate_from_relay_store(desktop, env):
    """网关注册表与 relay 设备表分家：relay 保存不再抹掉网关配对码/设备。"""
    from pathlib import Path
    hd = _auth(desktop)
    code = desktop.post("/v1/cross-device/pairing-codes", headers=hd).json()["code"]
    mobile_dir = Path(env["JARVIS_DATA_DIR"]) / "mobile_access"
    # 模拟 relay 保存自己的设备表（旧版会把网关数据整表抹掉）
    (mobile_dir / "devices.json").write_text(json.dumps({
        "deadbeefdeadbeef": {"id": "deadbeefdeadbeef", "secret": "x",
                             "name": "手机", "tokens": []},
    }))
    r = desktop.post("/v1/cross-device/pair", json={"code": code})
    assert r.status_code == 201, r.text
    assert (mobile_dir / "gateway_devices.json").is_file()


def test_legacy_merged_file_migrates(desktop, env):
    """旧版合并文件（devices.json 含网关两键）首次加载迁移到新文件。"""
    from pathlib import Path
    hd = _auth(desktop)
    mobile_dir = Path(env["JARVIS_DATA_DIR"]) / "mobile_access"
    mobile_dir.mkdir(parents=True, exist_ok=True)
    gw = mobile_dir / "gateway_devices.json"
    if gw.exists():
        gw.unlink()
    import hashlib, time
    code = "87654321"
    (mobile_dir / "devices.json").write_text(json.dumps({
        "pairing_codes": [{
            "code_hash": hashlib.sha256(code.encode()).hexdigest(),
            "principal": "boss", "created_at": time.time(),
            "expires_at": time.time() + 300, "attempts": 0, "used_at": None,
        }],
        "devices": [],
        "cafebabecafebabe": {"id": "cafebabecafebabe", "secret": "y",
                             "name": "手机", "tokens": []},
    }))
    r = desktop.post("/v1/cross-device/pair", json={"code": code})
    assert r.status_code == 201, r.text
    assert gw.is_file()
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    assert any(d["source"] == "pairing-code" for d in devices)


def test_pairing_management_ui_wired(desktop):
    # 清理版等强重定向：旧 pairCardHTML/pairGen/pairRevoke/pairLoad
    # 已退役，配对管理现行面 = 设置·通用 ops 区「设备」行：设备
    # 列表真加载（listPairedDevices）、生成配对码（createPairingCode，只显示
    # 一次）、可撤销设备逐台撤销行。仍经 /ui2/ 真服务页断言。
    r = desktop.get("/ui2/")
    assert r.status_code == 200
    # host-modular: 设置宿主模块为懒 chunk，配对行真身在该 chunk，
    # 经同源 /ui2/assets/ 真服务取回与 index 合并断言。
    chunk = desktop.get("/ui2/assets/host-settings.js")
    assert chunk.status_code == 200
    # 配对渲染随 settings island 迁 secondary chunk，数据仍在
    # host-settings：两 chunk 都经真服务取回合并断言。
    secondary = desktop.get("/ui2/assets/secondary-islands.js")
    assert secondary.status_code == 200
    r_text = r.text + chunk.text + secondary.text
    for hook in ('"设备"', "暂无已配对设备",
                 '"生成配对码"', "opsSnapshot",
                 "A.createPairingCode()", "配对码已生成，只显示这一次",
                 'A.listPairedDevices()',
                 "devs.filter(function(d){return d.can_revoke})"):
        assert hook in r_text, hook
    # 设备名不进 onclick 字符串（名字含反斜杠/引号时防破串注入）：
    # 第四批片A：设备名/ID 进结构化快照，React 文本渲染
    # 设备名只作转义后的文本渲染
    assert "revokes:devs.filter" in r_text  # 第四批片A结构化快照
    assert "d.name||d.device_id" in r_text
    assert "pairRevoke('${id}')" not in r_text


def test_relay_device_not_visible_or_revocable_by_other_principal(env, monkeypatch):
    """别人的 relay 设备：其它本地主体看不到未登记存量设备，
    也不能按 relay id 跨主体撤销已登记设备。"""
    from pathlib import Path
    from types import SimpleNamespace

    from fastapi import HTTPException

    from src.gateway import cross_device, device_registry

    monkeypatch.setattr(cross_device, "_require_local_or_relay", lambda req: None)
    monkeypatch.setattr(cross_device, "device_principal", lambda: "boss")
    relay_id = "1122334455667788"
    legacy_id = "8877665544332211"
    device_registry.mutate(
        lambda data: device_registry.register_relay_device(
            data, relay_device_id=relay_id, name="老板手机", principal="boss"))
    mobile_dir = Path(env["JARVIS_DATA_DIR"]) / "mobile_access"
    mobile_dir.mkdir(parents=True, exist_ok=True)
    (mobile_dir / "devices.json").write_text(json.dumps({
        legacy_id: {"id": legacy_id, "secret": "s", "name": "旧手机",
                    "paired_at": 1, "last_seen_at": 2, "tokens": []},
    }))
    other = SimpleNamespace(principal="other")
    boss = SimpleNamespace(principal="boss")
    # 未登记存量设备只对设备主体（boss）列出
    assert cross_device.list_devices(None, ctx=other)["devices"] == []
    boss_ids = [d["device_id"] for d in
                cross_device.list_devices(None, ctx=boss)["devices"]]
    assert legacy_id in boss_ids
    # 跨主体按 relay id 撤销已登记设备 → 404 且设备未被撤销
    with pytest.raises(HTTPException) as exc:
        cross_device.revoke_device(relay_id, None, ctx=other)
    assert exc.value.status_code == 404
    with pytest.raises(HTTPException) as exc:
        cross_device.revoke_device(legacy_id, None, ctx=other)
    assert exc.value.status_code == 404
    data = device_registry.load()
    device = device_registry.find_by_relay_id(data, relay_id)
    assert device is not None and not device.get("revoked_at")
    assert device_registry.find_by_relay_id(data, legacy_id) is None


def _claim_headers(env, relay_id):
    from src.gateway.device_sessions import load_relay_secret
    load_relay_secret()
    return {**_relay_headers(env), "X-Jarvis-Device": relay_id}


def test_claim_binds_existing_relay_device_into_one_record(desktop, env):
    """relay 先行：claim 合并进 relay 那一条；桌面撤销踢 Cookie 路径+令牌+verify。"""
    hd = _auth(desktop)
    relay_id = "a1b2c3d4e5f60001"
    rh = _claim_headers(env, relay_id)
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "Hughes 的手机"})
    assert r.status_code == 200, r.text
    mobile_token = r.json()["access_token"]
    hm = {"Authorization": f"Bearer {mobile_token}"}
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    assert len(devices) == 1 and devices[0]["source"] == "relay"
    registry_id = devices[0]["device_id"]

    code = desktop.post("/v1/cross-device/pairing-codes", headers=hd).json()["code"]
    r = desktop.post("/v1/cross-device/pair", headers=rh,
                     json={"code": code, "device_name": "Hughes 的手机"})
    assert r.status_code == 201, r.text
    claimed = r.json()
    # 同一条记录：device_id 不变，绑定 relay，来源双入口
    assert claimed["device_id"] == registry_id
    assert claimed["bound_to_relay"] is True
    assert claimed["relay_device_id"] == relay_id
    assert claimed["source"] == "pairing-code+relay"
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    assert len(devices) == 1 and devices[0]["source"] == "pairing-code+relay"
    r = desktop.post("/v1/cross-device/devices/verify",
                     json={"device_id": registry_id,
                           "device_secret": claimed["device_secret"]})
    assert r.status_code == 200 and r.json()["ok"] is True

    # 桌面撤销统一记录：已发令牌失效、verify 失败、relay 名单含该 id、
    # Cookie 单独再换令牌被拒（独立 relay 靠名单 pop，内嵌当场掐）。
    r = desktop.delete(f"/v1/cross-device/devices/{registry_id}?confirm=true", headers=hd)
    assert r.status_code == 200 and r.json()["revoked_token_jtis"] >= 1
    assert desktop.get("/v1/cross-device/snapshot", headers=hm).status_code == 401
    r = desktop.post("/v1/cross-device/devices/verify",
                     json={"device_id": registry_id,
                           "device_secret": claimed["device_secret"]})
    assert r.status_code == 403
    r = desktop.get("/v1/cross-device/relay-revocations", headers=rh)
    assert relay_id in r.json()["revoked_relay_device_ids"]
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "Hughes 的手机"})
    assert r.status_code == 403 and r.json()["code"] == "device_revoked"


def test_claim_first_then_relay_reuses_and_relay_revoke_kills_all(desktop, env):
    """claim 先行（带 relay 头）：后续登记/换令牌复用同一条；
    relay 入口撤销使 verify 与已发令牌一并失效。"""
    hd = _auth(desktop)
    relay_id = "a1b2c3d4e5f60002"
    rh = _claim_headers(env, relay_id)
    code = desktop.post("/v1/cross-device/pairing-codes", headers=hd).json()["code"]
    r = desktop.post("/v1/cross-device/pair", headers=rh,
                     json={"code": code, "device_name": "iPhone"})
    assert r.status_code == 201, r.text
    claimed = r.json()
    assert claimed["bound_to_relay"] is True
    assert claimed["source"] == "pairing-code+relay"

    # relay 配对登记复用同一条，不新建第二条
    r = desktop.post("/v1/cross-device/relay-devices", headers=rh,
                     json={"relay_device_id": relay_id, "device_name": "iPhone"})
    assert r.status_code == 201, r.text
    assert r.json()["device"]["device_id"] == claimed["device_id"]
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    assert len(devices) == 1

    # 换令牌记在同一条名下
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "iPhone"})
    assert r.status_code == 200, r.text
    assert r.json()["registry_device_id"] == claimed["device_id"]
    hm = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert desktop.get("/v1/cross-device/snapshot", headers=hm).status_code == 200

    # relay 管理面入口撤销：统一记录被撤销，verify/令牌/再换全失效
    r = desktop.post(f"/v1/cross-device/relay-devices/{relay_id}/revoke", headers=rh)
    assert r.status_code == 200 and r.json()["device"]["revoked"] is True
    assert r.json()["revoked_token_jtis"] >= 1
    assert desktop.get("/v1/cross-device/snapshot", headers=hm).status_code == 401
    r = desktop.post("/v1/cross-device/devices/verify",
                     json={"device_id": claimed["device_id"],
                           "device_secret": claimed["device_secret"]})
    assert r.status_code == 403
    r = desktop.post("/v1/auth/device", headers=rh,
                     json={"device_id": relay_id, "device_name": "iPhone"})
    assert r.status_code == 403 and r.json()["code"] == "device_revoked"
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    assert len(devices) == 1 and devices[0]["revoked"] is True


def test_claim_without_relay_identity_does_not_bind(desktop, env):
    """无 relay 身份时伪造 X-Jarvis-Device 头/请求体 relay id 都不绑定。"""
    hd = _auth(desktop)
    code = desktop.post("/v1/cross-device/pairing-codes", headers=hd).json()["code"]
    r = desktop.post(
        "/v1/cross-device/pair",
        headers={"X-Jarvis-Device": "a1b2c3d4e5f60003"},
        json={"code": code, "device_name": "手机",
              "relay_device_id": "a1b2c3d4e5f60003"})
    # xff-check: a relay identity header without relay authorization
    # is not a local session either -- fail closed, and the pairing
    # code must not be burned by the refused claim.
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "cross_device_local_only"
    r = desktop.post(
        "/v1/cross-device/pair",
        json={"code": code, "device_name": "手机",
              "relay_device_id": "a1b2c3d4e5f60003"})
    assert r.status_code == 201, r.text
    assert r.json()["bound_to_relay"] is False
    assert r.json()["relay_device_id"] is None
    assert r.json()["source"] == "pairing-code"


def test_claim_revoked_relay_device_not_resurrected_code_not_burned(desktop, env):
    """已撤销 relay 设备 claim 被拒、不复活，配对码不烧（可另行认领）。"""
    hd = _auth(desktop)
    relay_id = "a1b2c3d4e5f60004"
    rh = _claim_headers(env, relay_id)
    r = desktop.post("/v1/cross-device/relay-devices", headers=rh,
                     json={"relay_device_id": relay_id, "device_name": "旧手机"})
    assert r.status_code == 201, r.text
    registry_id = r.json()["device"]["device_id"]
    assert desktop.delete(f"/v1/cross-device/devices/{registry_id}?confirm=true",
                          headers=hd).status_code == 200
    code = desktop.post("/v1/cross-device/pairing-codes", headers=hd).json()["code"]
    r = desktop.post("/v1/cross-device/pair", headers=rh,
                     json={"code": code, "device_name": "旧手机"})
    assert r.status_code == 403 and r.json()["code"] == "device_revoked"
    devices = desktop.get("/v1/cross-device/devices", headers=hd).json()["devices"]
    assert len(devices) == 1 and devices[0]["revoked"] is True
    # 码未烧：无 relay 绑定的本机认领仍成功（新设备记录）
    r = desktop.post("/v1/cross-device/pair", json={"code": code})
    assert r.status_code == 201, r.text
    assert r.json()["bound_to_relay"] is False


def test_claim_cross_principal_does_not_merge(env):
    """跨主体 claim 不合并、不改对方记录（bind 层口径）。"""
    from src.gateway import device_registry

    relay_id = "a1b2c3d4e5f60005"
    device_registry.mutate(
        lambda data: device_registry.register_relay_device(
            data, relay_device_id=relay_id, name="老板手机", principal="boss"))

    def _bind(data):
        return device_registry.bind_pairing_claim(
            data, relay_device_id=relay_id, principal="other",
            name="别人的手机", secret_hash="x" * 64,
            device_principal_value="boss")

    device, error = device_registry.mutate(_bind)
    assert device is None and error == "pairing_principal_mismatch"
    data = device_registry.load()
    assert len(data["devices"]) == 1
    kept = data["devices"][0]
    assert kept["principal"] == "boss" and not kept.get("secret_hash")
    assert kept["source"] == "relay" and not kept.get("revoked_at")
    # 无已有记录时配对码主体≠设备主体同样不建统一记录
    def _bind_new(data):
        return device_registry.bind_pairing_claim(
            data, relay_device_id="a1b2c3d4e5f60006", principal="other",
            name="手机", secret_hash="y" * 64, device_principal_value="boss")

    device, error = device_registry.mutate(_bind_new)
    assert device is None and error == "pairing_principal_mismatch"
    assert len(device_registry.load()["devices"]) == 1


def test_bind_merges_duplicate_relay_records(env):
    """同 relay id 历史重复记录在 claim 绑定时吸收为一条，JTI 并入。"""
    from src.gateway import device_registry

    relay_id = "a1b2c3d4e5f60007"

    def _seed(data):
        data["devices"].extend([
            {"device_id": "dev-first", "name": "手机", "principal": "boss",
             "source": "relay", "relay_device_id": relay_id, "secret_hash": "",
             "created_at": 1, "last_seen_at": 1, "revoked_at": None,
             "token_jtis": [{"access_jti": "a1", "refresh_jti": "r1",
                             "issued_at": 1}]},
            {"device_id": "dev-dup", "name": "手机", "principal": "boss",
             "source": "relay", "relay_device_id": relay_id, "secret_hash": "",
             "created_at": 2, "last_seen_at": 2, "revoked_at": None,
             "token_jtis": [{"access_jti": "a2", "refresh_jti": "r2",
                             "issued_at": 2}]},
        ])

    device_registry.mutate(_seed)

    def _bind(data):
        return device_registry.bind_pairing_claim(
            data, relay_device_id=relay_id, principal="boss", name="手机",
            secret_hash="z" * 64, device_principal_value="boss")

    device, error = device_registry.mutate(_bind)
    assert error is None and device["device_id"] == "dev-first"
    data = device_registry.load()
    assert len(data["devices"]) == 1
    kept = data["devices"][0]
    assert kept["source"] == "pairing-code+relay"
    assert {e["access_jti"] for e in kept["token_jtis"]} == {"a1", "a2"}
