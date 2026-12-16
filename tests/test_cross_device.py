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
    raw = (Path(env["JARVIS_DATA_DIR"]) / "mobile_access" / "devices.json").read_text()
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
