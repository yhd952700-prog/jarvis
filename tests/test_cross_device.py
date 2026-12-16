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
    r = client.post("/v1/accounts/register",
                    json={"principal": "boss", "password": PASSWORD})
    assert r.status_code in (200, 409), r.text
    r = client.post("/v1/auth/login",
                    json={"principal": "boss", "secret": PASSWORD})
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
    r = desktop.delete(f"/v1/cross-device/devices/{device['device_id']}",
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
    r = desktop.delete(f"/v1/cross-device/devices/{mine[0]['device_id']}", headers=hd)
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
    r = desktop.delete(f"/v1/cross-device/devices/{relay_id}", headers=hd)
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
    r = desktop.get("/ui2/")
    assert r.status_code == 200
    for hook in ("pairCardHTML", "pairGen", "pairRevoke", "pairLoad",
                 "手机与设备配对", "生成配对码"):
        assert hook in r.text, hook
    # 设备名不进 onclick 字符串（名字含反斜杠/引号时防破串注入），只传 id
    assert "pairRevoke('${id}')" in r.text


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
