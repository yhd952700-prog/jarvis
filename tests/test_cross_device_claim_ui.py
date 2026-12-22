"""cross-device4：手机/桌面配对区 claim 输入界面契约。

adapter claimPairingCode 走既有 POST /v1/cross-device/pair，
body 只发 code/device_name（绝不带 relay id，绑定由网关按 relay
可信头判定）；成功明示 bound_to_relay 两态，失败错误码透传，
device_secret 不回页面。index 零 /v1/ 路径（单接缝），原型模式
输入禁用并明示未连接。Node harness mock fetch 实跑 adapter，
不连真实后端、不编造成功；真机 PWA/WebPush 不在此假测。
"""
from __future__ import annotations

import json
import re
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
# ci-i: settings rows render in settings-island.tsx, host actions in
# host-settings.js; hook surface = index + both shipped surfaces.
SURFACE = (INDEX
           + (ROOT / "ui2-clean/assets/host-settings.js")
           .read_text(encoding="utf-8")
           + (ROOT / "frontend/src/workbench/settings-island.tsx")
           .read_text(encoding="utf-8"))


def test_adapter_exports_claim():
    assert "function claimPairingCode(" in ADAPTER
    assert "claimPairingCode: claimPairingCode" in ADAPTER
    assert '"/v1/cross-device/pair"' in ADAPTER


def test_index_claim_ui_wired_single_seam():
    for hook in ("pairClaim", "pairClaimInput", "claimPairingCode",
                 "输入配对码", "bound_to_relay=true", "bound_to_relay=false",
                 "claimResult", "claimError"):
        assert hook in SURFACE, hook
    # 单接缝纪律：页面零后端路径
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
    # 原型明示未连接 + 输入禁用，不冒充可配对
    assert "原型模式未连接，输入与配对按钮已禁用" in SURFACE
    # 失败明示错误（含错误码），不冒充成功
    assert "配对失败：" in SURFACE and "pairErr(e)" in SURFACE


def test_adapter_claim_contract_via_mock_fetch(tmp_path):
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
  } else if (u.endsWith("/v1/cross-device/pair")) {
    if (body.code === "11111111") {
      status = 201;
      payload = { device_id: "dev-1", device_secret: "s3cret",
        principal: "owner", name: "手机", source: "pairing-code+relay",
        relay_device_id: "relay-1", bound_to_relay: true };
    } else if (body.code === "22222222") {
      status = 201;
      payload = { device_id: "dev-2", device_secret: "s3cret2",
        principal: "owner", name: "手机", source: "pairing-code",
        relay_device_id: null, bound_to_relay: false };
    } else if (body.code === "33333333") {
      status = 403;
      payload = { detail: { code: "device_revoked",
        message: "这台设备已被撤销" } };
    } else {
      status = 403;
      payload = { detail: { code: "pairing_code_invalid",
        message: "配对码不正确或已失效" } };
    }
  }
  return { ok: status < 300, status,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const bound = await A.claimPairingCode(" 11111111 ");
const unbound = await A.claimPairingCode("22222222", "老板手机");
let revoked = "", invalid = "", short = "";
try { await A.claimPairingCode("33333333"); } catch (e) { revoked = e.code; }
try { await A.claimPairingCode("99999999"); } catch (e) { invalid = e.code; }
const before = calls.length;
try { await A.claimPairingCode("12"); } catch (e) { short = e.code; }
console.log(JSON.stringify({ calls, bound, unbound, revoked, invalid,
  short, shortSentRequest: calls.length !== before }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    pair_calls = [c for c in data["calls"] if c[1].endswith("/v1/cross-device/pair")]
    assert len(pair_calls) == 4, data["calls"]
    for method, _url, body in pair_calls:
        assert method == "POST"
        # body 只含 code/device_name，绝不带 relay id
        assert set(body) == {"code", "device_name"}, body
    assert pair_calls[0][2] == {"code": "11111111", "device_name": "手机"}
    assert pair_calls[1][2] == {"code": "22222222", "device_name": "老板手机"}
    # 成功明示绑定结果两态；device_secret 不回页面
    assert data["bound"]["boundToRelay"] is True
    assert data["bound"]["relayDeviceId"] == "relay-1"
    assert data["bound"]["source"] == "pairing-code+relay"
    assert "s3cret" not in json.dumps(data["bound"])
    assert data["unbound"]["boundToRelay"] is False
    assert data["unbound"]["relayDeviceId"] is None
    # 失败错误码透传，不冒充成功；短码本地校验不发请求
    assert data["revoked"] == "device_revoked"
    assert data["invalid"] == "pairing_code_invalid"
    assert data["short"] == "validation_error"
    assert data["shortSentRequest"] is False
