"""device-binding-ui：设备-员工绑定前端入口契约。

adapter bindDeviceEmployee/unbindDeviceEmployee 走既有
PUT/DELETE /v1/cross-device/devices/{id}/employee-bindings/{agent_id}，
agent 一律不可变 ID、预期 space_id 随请求发送供服务端跨 Space
校验，422 device_binding_space_mismatch 原样透传；index 零
/v1/ 路径（单接缝），配对卡桌面/手机共用同一绑定区，连接状态
三态诚实（unknown 不冒充在线），已绑定员工按 ID 解析、查不到
只显 ID 未按名猜测，原型模式禁用明示未连接。Node harness mock
fetch 实跑 adapter，不连真实后端、不编造成功；真网关 live 与
断连/恢复实测在 JOURNAL-device-binding-ui.md。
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


def test_adapter_exports_binding():
    assert "function bindDeviceEmployee(" in ADAPTER
    assert "function unbindDeviceEmployee(" in ADAPTER
    assert "bindDeviceEmployee: bindDeviceEmployee" in ADAPTER
    assert "unbindDeviceEmployee: unbindDeviceEmployee" in ADAPTER
    assert '"/employee-bindings/"' in ADAPTER


def test_index_binding_ui_wired_single_seam():
    for hook in ("pairBind", "pairUnbind", "pairSnapshot", "pairConnText",
                 "bindDeviceEmployee", "unbindDeviceEmployee",
                 "绑定员工到这台设备", "已绑定员工：", "解绑",
                 "device_binding_space_mismatch", "跨空间拒绝",
                 "未按名猜测", "绑定本身不是在线信号",
                 "连接状态未确证", "不代表在线"):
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
    # 原型明示未连接 + 绑定控件禁用，不冒充可绑定
    assert "原型模式未连接，绑定选择与按钮已禁用" in SURFACE
    # 下拉 value 是不可变 ID，不是员工名
    # 第四批片A：候选结构化快照，value 仍不可变 ID（island 渲染）
    assert "candidates:cands.map" in SURFACE and "bindSel" in SURFACE
    # 失败明示错误（含错误码），不冒充成功
    assert "绑定失败：" in SURFACE and "解绑失败：" in SURFACE


def test_adapter_binding_contract_via_mock_fetch(tmp_path):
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
    payload = { access_token: "tok", principal: "owner" };
  } else if (u.includes("/employee-bindings/")) {
    if (opts.method === "PUT" && body && body.space_id === "sp-wrong") {
      status = 422;
      payload = { detail: { code: "device_binding_space_mismatch",
        message: "员工不在所选空间里，跨空间不绑定。" } };
    } else if (opts.method === "PUT") {
      payload = { ok: true, device: { device_id: "dev-1" },
        binding: { agent_id: "bot-abc", space_id: "sp-1" },
        already_bound: false, audit_recorded: true,
        device_secret: "s3cret" };
    } else if (opts.method === "DELETE" && u.endsWith("/bot-abc")) {
      payload = { ok: true, device: { device_id: "dev-1" },
        removed: true, audit_recorded: true };
    } else if (opts.method === "DELETE") {
      payload = { ok: true, device: { device_id: "dev-1" },
        removed: false, audit_recorded: false };
    }
  }
  return { ok: status < 300, status,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const bound = await A.bindDeviceEmployee("dev-1", "bot-abc", "sp-1");
let mismatch = "";
try { await A.bindDeviceEmployee("dev-1", "bot-abc", "sp-wrong"); }
catch (e) { mismatch = e.code; }
const unbound = await A.unbindDeviceEmployee("dev-1", "bot-abc");
const unboundAgain = await A.unbindDeviceEmployee("dev-1", "bot-xyz");
const before = calls.length;
let empty = "";
try { await A.bindDeviceEmployee("", "bot-abc", "sp-1"); }
catch (e) { empty = e.code; }
try { await A.unbindDeviceEmployee("dev-1", ""); }
catch (e) { empty += "/" + e.code; }
console.log(JSON.stringify({ calls, bound, mismatch, unbound,
  unboundAgain, empty, emptySentRequest: calls.length !== before }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    bind_calls = [c for c in data["calls"]
                  if "/employee-bindings/" in c[1]]
    assert len(bind_calls) == 4, data["calls"]
    # PUT 带预期 space_id 供服务端跨 Space 校验；路径含不可变 ID
    assert bind_calls[0][0] == "PUT"
    assert bind_calls[0][1].endswith(
        "/v1/cross-device/devices/dev-1/employee-bindings/bot-abc")
    assert bind_calls[0][2] == {"space_id": "sp-1"}
    assert data["bound"]["binding"] == {"agentId": "bot-abc",
                                         "spaceId": "sp-1"}
    assert data["bound"]["alreadyBound"] is False
    assert data["bound"]["auditRecorded"] is True
    assert "s3cret" not in json.dumps(data["bound"])
    # 跨 Space 422 错误码透传，不冒充成功
    assert data["mismatch"] == "device_binding_space_mismatch"
    # 解绑真删与幂等 removed=false 两态如实
    assert bind_calls[2][0] == "DELETE"
    assert data["unbound"]["removed"] is True
    assert data["unboundAgain"]["removed"] is False
    # 缺 ID 本地校验不发请求
    assert data["empty"] == "validation_error/validation_error"
    assert data["emptySentRequest"] is False
