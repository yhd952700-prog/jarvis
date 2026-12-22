"""cross-device-final：跨设备收尾补齐的真实缺口。

1. 设备生命周期审计：配对码生成 / claim 成功与拒绝 / relay 登记
   都写 identity 审计链（此前只有撤销有审计），details 无码/secret。
2. 快照诚实：集合存储异常标 available=false + degraded（异常空集
   ≠ 真空集，版本不同）；tasks total 入版本哈希（截断窗外变化可见）。
3. 冲突接线：adapter 带 expected_updated_at、409 version_conflict
   透传 current_updated_at；index 明示冲突不自动覆盖。
4. 同步/离线重连 UI：配对卡真调版本探针、online 自动重核、
   offline 明示不冒充已同步；index 零 /v1/。
无真机/真账号，不在此假测。
"""
import json
import re
import pathlib
import subprocess

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import _reset_workbench_store
from src.company_space import _reset_company_space_store

PASSWORD = "cross-device-final-test-password"
ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter
from _ui2_adapter import adapter_text as _adapter_text
from tests.auth_fixture import login_response, register_response
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
# ci-i: settings rows render in settings-island.tsx, host actions in
# host-settings.js; hook surface = index + both shipped surfaces.
SURFACE = (INDEX
           + (ROOT / "ui2-clean/assets/host-settings.js")
           .read_text(encoding="utf-8")
           + (ROOT / "frontend/src/workbench/settings-island.tsx")
           .read_text(encoding="utf-8"))


@pytest.fixture
def env(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "cross-device-final-key",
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
    with TestClient(app, client=("127.0.0.1", 50020),
                    base_url="http://localhost") as c:
        yield c


@pytest.fixture
def mobile(app):
    with TestClient(app, client=("127.0.0.1", 50021),
                    base_url="http://localhost") as c:
        yield c


def _auth(client):
    r = register_response(principal="boss", password=PASSWORD)
    assert r.status_code in (200, 409), r.text
    r = login_response(principal="boss", secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _audit(client, hd, action):
    r = client.get(f"/v1/audit/events?action={action}&reverse=true",
                   headers=hd)
    assert r.status_code == 200, r.text
    return r.json()["events"]


def test_pairing_lifecycle_fully_audited(desktop, mobile, env):
    hd = _auth(desktop)

    # 生成配对码：审计在位、响应如实 audit_recorded、码明文不入审计
    r = desktop.post("/v1/cross-device/pairing-codes", headers=hd)
    assert r.status_code == 201, r.text
    code = r.json()["code"]
    assert r.json()["audit_recorded"] is True
    events = _audit(desktop, hd, "cross_device.pairing_code.created")
    assert events and events[0]["principal_id"] == "boss"
    assert code not in json.dumps(events)

    # claim 猜错：拒绝审计在位（错误码可追溯），码不烧
    wrong = "00000000" if code != "00000000" else "11111111"
    r = mobile.post("/v1/cross-device/pair",
                    json={"code": wrong, "device_name": "手机"})
    assert r.status_code == 403
    denied = _audit(desktop, hd, "cross_device.device.claim_denied")
    assert denied and denied[0]["details"]["error_code"] == \
        "pairing_code_invalid"
    assert wrong not in json.dumps(denied)

    # claim 成功：审计在位、secret 不入审计、响应如实
    r = mobile.post("/v1/cross-device/pair",
                    json={"code": code, "device_name": "Hughes 的手机"})
    assert r.status_code == 201, r.text
    device = r.json()
    assert device["audit_recorded"] is True
    claimed = [e for e in _audit(desktop, hd, "cross_device.device.claimed")
               if e.get("target") == device["device_id"]]
    assert claimed and claimed[0]["principal_id"] == "boss"
    assert device["device_secret"] not in json.dumps(claimed)
    assert code not in json.dumps(claimed)

    # relay 登记：新建记审计；幂等复登记不刷审计链
    from pathlib import Path
    from src.gateway.device_sessions import load_relay_secret
    load_relay_secret()
    secret = (Path(env["JARVIS_DATA_DIR"]) / "mobile_access"
              / "relay.secret").read_text().strip()
    rh = {"X-Jarvis-Relay": secret}
    r = mobile.post("/v1/cross-device/relay-devices",
                    json={"relay_device_id": "relay-final-1",
                          "device_name": "手机"}, headers=rh)
    assert r.status_code == 201, r.text
    assert r.json()["audit_recorded"] is True
    reg = _audit(desktop, hd, "cross_device.relay_device.registered")
    assert len(reg) == 1
    r = mobile.post("/v1/cross-device/relay-devices",
                    json={"relay_device_id": "relay-final-1",
                          "device_name": "手机"}, headers=rh)
    assert r.status_code == 201 and r.json()["audit_recorded"] is False
    assert len(_audit(desktop, hd,
                      "cross_device.relay_device.registered")) == 1


def test_snapshot_degraded_not_fake_empty(desktop, monkeypatch):
    hd = _auth(desktop)
    ok = desktop.get("/v1/cross-device/snapshot", headers=hd).json()
    assert ok["degraded"] == []
    assert ok["collections"]["chat_sessions"]["available"] is True
    assert ok["collections"]["tasks"]["available"] is True

    # 会话库异常：标 degraded + available=false，版本与真空集不同，
    # 双端不能凭相同版本宣称数据完整。
    import src.gateway.chat as chat_mod

    def _boom():
        raise RuntimeError("store down")

    monkeypatch.setattr(chat_mod, "get_conversation_store", _boom)
    bad = desktop.get("/v1/cross-device/snapshot", headers=hd).json()
    assert bad["degraded"] == ["chat_sessions"]
    assert bad["collections"]["chat_sessions"]["available"] is False
    assert bad["collections"]["chat_sessions"]["count"] == 0
    assert bad["snapshot_version"] != ok["snapshot_version"]
    v = desktop.get("/v1/cross-device/version", headers=hd).json()
    assert v["degraded"] == ["chat_sessions"]
    assert v["collections"]["chat_sessions"]["available"] is False
    assert v["snapshot_version"] == bad["snapshot_version"]


def test_tasks_total_enters_version():
    from src.gateway.cross_device import _collection
    items = [{"task_id": "t1"}]
    a = _collection(items, total=200)
    b = _collection(items, total=201)  # 截断窗外多一条
    assert a["version"] != b["version"]
    assert a["truncated"] is True and a["total"] == 200
    empty_ok = _collection([])
    empty_bad = _collection([], available=False)
    assert empty_ok["version"] != empty_bad["version"]


def test_index_sync_offline_conflict_wired_single_seam():
    for hook in ("pairSyncCheck", "pairSyncText", "pairSyncStart",  # ci-i RowHTML->snapshot text
                 "crossDeviceVersion", "跨设备同步核对", "核对同步",
                 "当前离线", "degraded", "version_conflict",
                 "另一台设备修改过", "不会自动覆盖",
                 "expectedUpdatedAt", 'JarvisClean.on(window,"online"',
                 'JarvisClean.on(window,"offline"'):
        assert hook in SURFACE, hook
    # 单接缝零后端路径（清理版等强口径，同第一批 revoke 先例）：
    # adapter 内嵌同一文件，先剥内嵌 adapter 段与注释再查页面代码；
    # 唯一残留是推送 SW 脚本 URL，逐字枚举钉死，新增任何 /v1/ 即红。
    _start = INDEX.index("/* adapter.js 内嵌")
    _end = INDEX.index("</script>",
                       INDEX.index("window.JarvisAdapter = {", _start))
    _code = re.sub(r"/\*.*?\*/", "", INDEX[:_start] + INDEX[_end:],
                   flags=re.S)
    assert _code.count("/v1/") == 1
    assert 'navigator.serviceWorker.register("/v1/push/sw.js"' in _code
    # adapter 冲突/版本接缝
    assert "expected_updated_at" in ADAPTER
    assert "currentUpdatedAt" in ADAPTER
    assert "updatedAt: bot.updated_at" in ADAPTER


def test_adapter_conflict_and_version_contract_via_mock(tmp_path):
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
  let status = 200, payload = { ok: true };
  if (u.includes("local-session")) {
    payload = { access_token: "t", principal: "owner" };
  } else if (u.includes("/v1/workbench/bots?")) {
    payload = { bots: [{ id: "bot-1", name: "甲", job: "专员",
      updated_at: "2026-12-16T00:00:00Z" }], count: 1 };
  } else if (u.endsWith("/v1/workbench/bots/bot-1")) {
    if (body.expected_updated_at === "stale") {
      status = 409;
      payload = { detail: { code: "version_conflict",
        message: "这名员工刚被另一台设备修改过，请刷新后再改。",
        current_updated_at: "2026-12-16T01:00:00Z" } };
    } else {
      payload = { bot: { id: "bot-1", name: body.name, job: body.job,
        updated_at: "2026-12-16T02:00:00Z" } };
    }
  } else if (u.endsWith("/v1/cross-device/version")) {
    payload = { principal: "owner", generated_at: 123,
      snapshot_version: "abc123", degraded: ["tasks"],
      collections: { employees: { count: 2, version: "e1",
          available: true },
        tasks: { count: 0, version: "t1", available: false,
          total: 0, truncated: false } } };
  }
  return { ok: status < 300, status,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const listed = await A.listEmployees();
const saved = await A.updateEmployee("bot-1",
  { name: "甲2", role: "专员", desc: "d",
    expectedUpdatedAt: listed.employees[0].updatedAt });
let conflict = null;
try {
  await A.updateEmployee("bot-1",
    { name: "覆盖", role: "专员", desc: "d", expectedUpdatedAt: "stale" });
} catch (e) {
  conflict = { code: e.code, status: e.status,
               currentUpdatedAt: e.currentUpdatedAt || "" };
}
const ver = await A.crossDeviceVersion();
console.log(JSON.stringify({ calls, listed: listed.employees,
  saved, conflict, ver }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    # mapBot 带 updatedAt；保存回传 expected_updated_at
    assert data["listed"][0]["updatedAt"] == "2026-12-16T00:00:00Z"
    patch_calls = [c for c in data["calls"]
                   if c[1].endswith("/v1/workbench/bots/bot-1")]
    assert patch_calls[0][2]["expected_updated_at"] == \
        "2026-12-16T00:00:00Z"
    assert data["saved"]["updatedAt"] == "2026-12-16T02:00:00Z"
    # 409 冲突透传（含 current_updated_at），不冒充保存成功
    assert data["conflict"] == {
        "code": "version_conflict", "status": 409,
        "currentUpdatedAt": "2026-12-16T01:00:00Z"}
    # 版本探针归一化：degraded/available 如实
    assert data["ver"]["snapshotVersion"] == "abc123"
    assert data["ver"]["degraded"] == ["tasks"]
    assert data["ver"]["collections"]["tasks"]["available"] is False
    assert data["ver"]["collections"]["employees"]["count"] == 2
