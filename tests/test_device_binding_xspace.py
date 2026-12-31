"""device-binding-xspace：绑定下拉员工源改全部空间。

pairLoad 拉 adapter.listEmployees()（无 space 过滤）作全部空间
源；下拉候选按不可变 ID 去重、选项标所属空间名、重名追加 ID
短码（绝不按名猜）；已绑定员工按 ID 在全部空间（含归档）解析
名字，查不到只显 ID；不再因员工不在当前空间先行拒绝，发送员
工所属 space_id 为预期值，服务端 422
device_binding_space_mismatch 仍明示跨空间拒绝并刷新源；
「绑定本身不是在线信号」文案保留。Node harness 抽 index.html
pair* 段实跑逻辑（mock adapter），不连真实后端；真网关 live
证据在 JOURNAL-device-binding-xspace.md。
"""
from __future__ import annotations

import json
import re
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def test_xspace_hooks_and_single_seam():
    for hook in ("device-binding-xspace", "pairAllEmps", "pairEmpById",
                 "allEmps", "A.listEmployees()",
                 "全部空间员工可选，选项标所属空间",
                 "全部空间均查不到，未按名猜测",
                 "跨空间拒绝", "device_binding_space_mismatch",
                 "绑定本身不是在线信号"):
        assert hook in INDEX, hook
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
    # 旧的当前空间先行拒绝已去掉（不再要求切空间再绑）
    assert "切到该员工所属空间再绑" not in INDEX
    assert "不在当前员工列表" not in INDEX


def test_pair_logic_via_node(tmp_path):
    # fix27 B：状态声明前移后旧锚点 "let pairState=" 会抓入整页初始化
    # （EGG/document 等）且段内混 push 顶层 serviceWorker 块。改为状态
    # 声明行单独抽 + pairErr/pair* 逻辑段锚定，不改断言。
    decl = next(line for line in INDEX.splitlines()
                if line.startswith("let pairState="))
    # ci55: marker comments stripped by gzip trim; anchor on the
    # next function instead, assertions unchanged.
    pair_err = INDEX[INDEX.index("function pairErr"):
                     INDEX.index("function fileErrZh")]
    start = INDEX.index("async function pairLoad")
    # pairSnapshot/pairSyncText 在 cross-device-final 段之后（结构化
    # 快照段），旧抽段止于该标记会漏掉它们，harness 里 pairSnapshot
    # 未定义。补抽 pairSyncText..pairAction（不含 pairSyncStart 的
    # 定时器/document 依赖），断言不变。
    snapshot = INDEX[INDEX.index("function pairSyncText"):
                     INDEX.index("function pairAction")]
    segment = decl + "\n" + pair_err + INDEX[
        start:INDEX.index("function pairSyncStart", start)] + snapshot
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
const out = {};
globalThis.window = globalThis;
globalThis.LIVE = true;
globalThis.JARVIS_ID = "jarvis";
globalThis.state = {
  employees: [{ id: "bot-a1", name: "小衡", spaceId: "sp-a" }],
  archived: [],
  companies: [
    { companyId: "co-a", spaceId: "sp-a", name: "甲空间" },
    { companyId: "co-b", spaceId: "sp-b", name: "乙空间" },
  ],
  curCompanyId: "co-a",
};
globalThis.esc = (s) => String(s || "");
globalThis.renderSettings = () => {};
globalThis.toast = () => {};
// 确认框已全换页内 inlineConfirm（原生 confirm 退役）
globalThis.inlineConfirm = async () => true;
const calls = [];
let bindMode = "ok";
globalThis.JarvisAdapter = {
  errorText: (e) => (e && e.code) || String(e),
  listPairedDevices: async () => [{
    device_id: "dev-1", name: "手机甲", connection_state: "connected",
    employee_bindings: [{ agent_id: "bot-b1", space_id: "sp-b" },
                        { agent_id: "bot-gone", space_id: "sp-b" }],
  }],
  listEmployees: async (...args) => {
    calls.push(["listEmployees", args]);
    return {
      employees: [
        { id: "bot-a1", name: "小衡", spaceId: "sp-a" },
        { id: "bot-b1", name: "小衡", spaceId: "sp-b" },
        { id: "bot-b2", name: "小澈", spaceId: "sp-b" },
        { id: "bot-b3", name: "小衡", spaceId: "sp-b" },
      ],
      archived: [{ id: "bot-old", name: "旧员工", spaceId: "sp-b" }],
    };
  },
  bindDeviceEmployee: async (dev, agent, space) => {
    calls.push(["bind", dev, agent, space]);
    if (bindMode === "mismatch") {
      const e = new Error("mismatch");
      e.code = "device_binding_space_mismatch";
      throw e;
    }
    return { alreadyBound: false, auditRecorded: true };
  },
  unbindDeviceEmployee: async (dev, agent) => {
    calls.push(["unbind", dev, agent]);
    return { removed: true, auditRecorded: true };
  },
};
"""
        + segment
        + """
await pairLoad(true);
out.listArgs = calls.filter(c => c[0] === "listEmployees").map(c => c[1]);
out.allIds = pairAllEmps().map(e => e.id).sort();
out.labelOtherSpace = pairEmpLabel("bot-b1");
out.labelArchived = pairEmpLabel("bot-old");
out.labelUnknown = pairEmpLabel("bot-gone");
const html = JSON.stringify(pairSnapshot().devices[0]);
out.html = html;
// 当前在甲空间，绑乙空间员工：不再先行拒绝，发送其所属 sp-b
pairState.bindSel["dev-1"] = "bot-b2";
await pairBind("dev-1");
out.bindCalls = calls.filter(c => c[0] === "bind");
out.bindMsg = pairState.bindMsg["dev-1"];
// 服务端跨 Space 拒绝：明示错误码并刷新全部空间源
bindMode = "mismatch";
pairState.bindSel["dev-1"] = "bot-b2";
const before = calls.filter(c => c[0] === "listEmployees").length;
await pairBind("dev-1");
out.mismatchError = pairState.bindError["dev-1"];
out.refreshedAfterMismatch =
  calls.filter(c => c[0] === "listEmployees").length > before;
await pairUnbind("dev-1", "bot-b1");
out.unbindCalls = calls.filter(c => c[0] === "unbind");
out.unbindMsg = pairState.bindMsg["dev-1"];
console.log(JSON.stringify(out));
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["node", str(harness)], capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout.strip().splitlines()[-1])
    # 全部空间源：listEmployees 无 space 参数
    assert data["listArgs"] and all(a == [] for a in data["listArgs"])
    assert data["allIds"] == ["bot-a1", "bot-b1", "bot-b2", "bot-b3"]
    # 已绑定不在当前列表：按 ID 解析名字（含归档）；查不到只显 ID
    assert data["labelOtherSpace"] == "小衡"
    assert data["labelArchived"] == "旧员工"
    assert "bot-gone" in data["labelUnknown"]
    assert "未按名猜测" in data["labelUnknown"]
    html = data["html"]
    # 已绑定行显示解析后的名字与所属空间名，不显裸 ID 猜测
    assert "小衡" in html and "乙空间" in html
    # 下拉含全部空间、value=不可变 ID、选项标空间、重名带 ID 短码
    assert '"id":"bot-b2"' in html and "小澈 · 乙空间" in html
    assert "小衡 · 甲空间" in html and "ID …bot-a1" in html
    assert "全部空间员工可选，选项标所属空间" in html
    assert "绑定本身不是在线信号" in html
    # 跨当前空间绑定真发送，预期 space_id=员工所属空间
    assert data["bindCalls"][0] == ["bind", "dev-1", "bot-b2", "sp-b"]
    assert "绑定本身不是在线信号" in data["bindMsg"]
    # 服务端 422 明示跨空间拒绝 + 刷新源，不冒充成功
    assert "跨空间拒绝" in data["mismatchError"]
    assert "device_binding_space_mismatch" in data["mismatchError"]
    assert data["refreshedAfterMismatch"] is True
    assert data["unbindCalls"] == [["unbind", "dev-1", "bot-b1"]]
    assert "已解除" in data["unbindMsg"] and "小衡" in data["unbindMsg"]
