"""五家前端移植分片 OpenClaw：网关连接韧性移植回归。

移植（MIT，OpenClaw commit 66c4daa，见 NOTICE.md 登记）：
- RetrySupervisor/computeBackoff（packages/retry）+ 重连参数
  800ms×1.7 上限 15s（ui gateway.ts）+ 1.2 抖动带
  （gateway-client protocol-client scheduleReconnect）替换
  living 模块旧固定 5s 重连；
- 入站静默看门狗 = 2×心跳（gateway-heartbeat-policy）；
- 不可恢复鉴权/配置错误暂停重连（reconnect-policy）；
- connect() 单飞（gateway.ts pendingOwner 形态）；
- 统一 SSE 帧解析删 chat/avatar 两份手写解析；重连带
  since_seq（后端既有契约）；living 按 bot_id seq 丢旧。
只学形态未移植：全局 seq 缺口断连（JARVIS seq 为每员工序号，
照搬会误断）、WebSocket 握手/配对/设备鉴权（JARVIS 为
local-session + SSE，无对应协议面）、Lit 组件层（单文件
工作台保外观吉祥物，框架组件需组件层分批，不硬塞）。
Node harness mock fetch 实跑内嵌 adapter，不连真后端。
"""
from __future__ import annotations

import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter
from _ui2_adapter import adapter_text as _adapter_text

ADAPTER = _adapter_text()
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
NOTICE = (ROOT / "NOTICE.md").read_text(encoding="utf-8")


def test_attribution_and_old_code_deleted():
    assert "OpenClaw commit 66c4daa" in ADAPTER
    assert "Copyright (c) 2026 OpenClaw Foundation" in ADAPTER
    assert "OpenClaw" in NOTICE and "MIT" in NOTICE
    # 旧固定 5s 重连已删，新退避在位
    assert "setTimeout(function(){retryTimer=null;start()},5000)" not in INDEX
    assert "gatewayReconnect.createSupervisor()" in INDEX
    assert "gw.shouldPause(e)" in INDEX
    # 两份手写 SSE 解析已删，统一解析器两处使用
    assert INDEX.count("gwCreateSseParser(function") >= 2
    # buf.indexOf("\n\n") 只许出现在统一解析器本体一处，
    # 两份手写解析回潮即多出第二处。
    assert ADAPTER.count('buf.indexOf("\\n\\n")') == 1
    parser_seg = ADAPTER.split("function gwCreateSseParser")[1]
    assert 'buf.indexOf("\\n\\n")' in parser_seg
    # since_seq 与按 bot 去重、看门狗在位
    assert "?since_seq=" in ADAPTER
    assert "sinceSeq:lastSeq" in INDEX
    assert "seenSeq[it.bot_id]" in INDEX
    assert "stream_silence" in ADAPTER


def test_gateway_resilience_via_node_harness(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
function streamResp(chunks) {
  let i = 0;
  const enc = new TextEncoder();
  return { ok: true, status: 200,
    body: { getReader: () => ({ read: async () =>
      i < chunks.length
        ? { done: false, value: enc.encode(chunks[i++]) }
        : { done: true } }) },
    text: async () => "" };
}
globalThis.fetch = async (url, opts = {}) => {
  const u = String(url);
  calls.push(u);
  if (u.includes("local-session")) {
    await new Promise(r => setTimeout(r, 20));
    return { ok: true, status: 200, text: async () => JSON.stringify(
      { access_token: "tok", principal: {}, model_configured: true }) };
  }
  if (u.includes("/v1/avatar-state/stream")) {
    return streamResp([
      ": heartbeat\\r\\n\\r\\n",
      "event: snapshot\\r\\ndata: {\\"type\\":\\"avatar_state.snapshot\\",\\"seq\\":7," +
        "\\"employees\\":[{\\"bot_id\\":\\"b1\\",\\"state\\":\\"working\\",\\"seq\\":7}]," +
        "\\"jarvis\\":null}\\r\\n\\r\\n",
      "event: avatar_state.changed\\ndata: {\\"type\\":\\"avatar_state.changed\\"," +
        "\\"seq\\":8,\\"employee\\":{\\"bot_id\\":\\"b1\\",\\"state\\":\\"idle\\",\\"seq\\":8}}\\n\\n",
    ]);
  }
  if (u.includes("/v1/chat/stream")) {
    return streamResp([
      "data: {\\"type\\":\\"token\\",\\n" +
      "data: \\"content\\":\\"hi\\"}\\n\\n",
      "data: {\\"type\\":\\"done\\",\\"status\\":\\"completed\\"}\\n\\n",
    ]);
  }
  return { ok: true, status: 200, text: async () => "{}" };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const gw = A.gatewayReconnect;

// 退避：800 起、×1.7 增长、1.2 抖动带内、封顶 15000、reset 归零
const sup = gw.createSupervisor();
const delays = [];
for (let i = 0; i < 12; i++) delays.push(gw.schedule(sup).delayMs);
const bases = delays.map((_, i) =>
  Math.min(15000, 800 * Math.pow(1.7, i)));
const inBand = delays.every((d, i) =>
  d >= Math.floor(Math.min(bases[i], 15000 / 1.2)) - 1 && d <= 15000);
sup.reset();
const afterReset = gw.schedule(sup);
const override = gw.schedule(sup, 42000);

// 暂停矩阵：鉴权终局暂停，瞬时错误重试
const pause = [401, 403, 404].map(s => gw.shouldPause({ status: s }));
const retry = [0, 429, 500, 502].map(s => gw.shouldPause({ status: s }));
const pauseCode = gw.shouldPause({ code: "LOCAL_SESSION_LOCAL_ONLY" });

// 静默上限 = 2×心跳，下限钳制，缺省 30s 心跳
const silence = [gw.maxInboundSilenceMs(15000),
                 gw.maxInboundSilenceMs(undefined),
                 gw.maxInboundSilenceMs(100)];

// SSE 解析：CRLF、注释帧、多行 data、跨 chunk 切分、id
const frames = [];
const parser = gw.createSseParser(f => frames.push(f));
parser.push(": heartbeat\\r\\n\\r\\nid: 9\\r\\nevent: x\\r\\ndata: {\\"a\\":");
parser.push("\\r\\ndata: 1}\\r\\n\\r\\n");
parser.flush();

// connect 单飞：5 并发只发 1 次 local-session
await Promise.all([A.connect(), A.connect(), A.connect(),
                   A.connect(), A.connect()]);
const sessionCalls = calls.filter(u => u.includes("local-session")).length;

// avatarStream：since_seq 上 URL、快照/增量帧、心跳不回调
const seen = [];
const handle = A.avatarStream({ sinceSeq: 42,
  onSnapshot: s => seen.push(["snap", s.seq, s.employees.length]),
  onChanged: it => seen.push(["chg", it.bot_id, it.state, it.seq]) });
await handle.done;
const streamUrl = calls.find(u => u.includes("avatar-state/stream"));

// chatStream：多行 data 拼接成完整 JSON token
const tokens = [];
const done = await A.chatStream({ botId: "b1", message: "hi",
  onToken: t => tokens.push(t) });

console.log(JSON.stringify({ delays, inBand, afterReset,
  overrideMs: override.delayMs, pause, retry, pauseCode, silence,
  frames, sessionCalls, seen, streamUrl, tokens, doneStatus: done.status }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    d = json.loads(out.stdout.strip().splitlines()[-1])
    assert d["inBand"] is True, d["delays"]
    assert d["delays"][0] <= 960  # 800×1.2 抖动带上限
    assert max(d["delays"]) <= 15000
    assert d["afterReset"]["attempt"] == 1
    assert d["afterReset"]["delayMs"] <= 960
    assert d["overrideMs"] == 42000  # 服务端 override 不套抖动/封顶
    assert d["pause"] == [True, True, True]
    assert d["retry"] == [False, False, False, False]
    assert d["pauseCode"] is True
    assert d["silence"] == [30000, 60000, 2000]
    assert d["frames"] == [{"event": "x", "data": '{"a":\n1}', "id": "9"}]
    assert d["sessionCalls"] == 1
    assert d["seen"] == [["snap", 7, 1], ["chg", "b1", "idle", 8]]
    assert d["streamUrl"].endswith("/v1/avatar-state/stream?since_seq=42")
    assert d["tokens"] == ["hi"]
    assert d["doneStatus"] == "completed"
