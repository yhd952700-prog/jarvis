"""Hermes 前端移植（governance/fe-hermes-20261219）守卫。

来源 NousResearch/hermes-agent f475d8c（MIT，NOTICE.md 署名）：
fuzzy 搜索 / 重连退避 / markdown 纯函数逐字移植（TS 类型剥除），
IME Enter 守卫与 markdown 安全子集为形态移植。旧实现必须已删：
roster/全局搜索子串过滤、Living 固定 5s 重连、裸 Enter 发送、
Bot 气泡纯文本转义。模块源 ui2-clean/hermes.inline.js 逐字内联，
双入口同步后一致。
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLEAN = ROOT / "ui2-clean"
SRC = (CLEAN / "index.html").read_text(encoding="utf-8")
HERMES = (CLEAN / "hermes.inline.js").read_text(encoding="utf-8")


def test_hermes_module_inlined_verbatim_and_attributed():
    assert HERMES in SRC
    assert SRC.count('JarvisClean.register("hermes"') == 1
    assert "f475d8c" in HERMES and "MIT" in HERMES
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "Copyright (c) 2025 Nous Research" in notice
    assert "apps/shared/src/fuzzy.ts" in notice


def test_old_immature_implementations_deleted():
    # roster 子串过滤 / 全局搜索子串过滤
    assert "(e.name+e.role+e.dept).includes(q)" not in SRC
    assert "hay.indexOf(q)>=0" not in SRC
    assert "JarvisClean.hermes.fuzzyRank(_base,q" in SRC
    assert "H.fuzzyScoreMulti(hay,q)" in SRC
    # Living 固定 5 秒重连
    assert "setTimeout(function(){retryTimer=null;start()},5000)" not in SRC
    # 五家合并后模块6 Living 重连唯一权威=OpenClaw supervisor（暂停/seq），
    # Hermes 退避只用于 EventSource 路径，避免双重连实现重叠
    assert "reconnectBackoffDelayMs(lsSSEAttempt++)" in SRC
    assert "gatewayReconnect.createSupervisor" in SRC
    assert SRC.count("function scheduleRetry") == 1
    # 裸 Enter 发送（IME 组字误发）
    assert 'addEventListener("keydown",e=>{if(e.key==="Enter"' not in SRC
    assert 'JarvisClean.hermes.imeEnter($("#input")' in SRC
    assert 'JarvisClean.hermes.imeEnter($("#phInput")' in SRC
    # Bot 气泡纯文本 -> markdown 子集；用户气泡仍纯文本
    assert 'class="bub md" dir="${JarvisClean.textDirection.majority(m.text)}">${JarvisClean.hermes.mdHTML(m.text)}' in SRC
    assert 'class="bub" dir="${JarvisClean.textDirection.majority(m.text)}">${esc(m.text)}</div>${time}</div></div>`' in SRC


def test_hermes_pure_logic_via_node():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    harness = r"""
global.window = global;
global.JarvisClean = { register: (n, o) => { global.JarvisClean[n] = o; } };
require(process.argv[1]);
const H = JarvisClean.hermes;
const assert = require("node:assert");
// fuzzy: subsequence + ranking (Hermes fuzzy.test.ts 语义)
assert.strictEqual(H.fuzzyScore("gpt-4o", "g4o") !== null, true);
assert.strictEqual(H.fuzzyScore("gpt-4o", "xyz"), null);
assert.strictEqual(H.fuzzyRank(
  ["claude-3-opus", "claude-sonnet-4"], "son4", x => x)[0].item,
  "claude-sonnet-4");
assert.strictEqual(H.fuzzyScoreMulti("Bot 设置", "bot 设置") !== null, true);
assert.strictEqual(H.searchFold("GPT-4o"), "gpt 4o");
// reconnect backoff: deterministic ladder + cap + stable-open
assert.strictEqual(H.reconnectBackoffDelayMs(0, { jitter: false }), 300);
assert.strictEqual(H.reconnectBackoffDelayMs(1, { jitter: false }), 600);
assert.strictEqual(H.reconnectBackoffDelayMs(99, { jitter: false }), 15000);
const j = H.reconnectBackoffDelayMs(3);
assert.ok(j >= 0 && j < 2400);
assert.strictEqual(H.isStableOpen(1000, 7000), true);
assert.strictEqual(H.isStableOpen(1000, 2000), false);
assert.strictEqual(H.isStableOpen(null, 99999), false);
// markdown helpers
assert.deepStrictEqual(H.tableCells("| a\\|b | c |"), ["a|b", "c"]);
assert.strictEqual(H.sanitizeLanguageTag("TypeScript extra"), "typescript");
assert.strictEqual(H.sanitizeLanguageTag("bad;rm"), "");
// markdown subset: renders, never passes raw HTML / javascript: links
const html = H.mdHTML("# T\n\n**b** `c<x>` [ok](https://e.com) " +
  "[bad](javascript:alert(1))\n\n- a\n- b\n\n```js\nif(a<b){}\n```\n\n" +
  "|n|v|\n|---|---|\n|x|1|\n\n<script>alert(1)</" + "script>");
assert.ok(html.includes("<h3"), html);
assert.ok(html.includes("<strong>b</strong>"), html);
assert.ok(html.includes("<code>c&lt;x&gt;</code>"), html);
assert.ok(html.includes('href="https://e.com"'), html);
assert.ok(!html.includes('href="javascript:'), html);
assert.ok(html.includes("<li>a</li>"), html);
assert.ok(html.includes('data-lang="js"'), html);
assert.ok(html.includes("if(a&lt;b){}"), html);
assert.ok(html.includes("<th>n</th>"), html);
assert.ok(!html.includes("<script>"), html);
// unclosed fence (streaming) still renders as code
assert.ok(H.mdHTML("```py\nprint(1)").includes("print(1)"));
// IME guard: composing Enter swallowed, stale flag self-heals, blur clears
function fakeEl() {
  const h = {};
  return { h, addEventListener(t, f) { (h[t] = h[t] || []).push(f); },
           fire(t, e) { (h[t] || []).forEach(f => f(e || {})); } };
}
let sent = 0;
const el = fakeEl();
H.imeEnter(el, () => sent++);
el.fire("compositionstart");
el.fire("keydown", { key: "Enter", isComposing: true, keyCode: 229 });
assert.strictEqual(sent, 0);
el.fire("compositionend");
el.fire("keydown", { key: "Enter", isComposing: false, keyCode: 13 });
assert.strictEqual(sent, 1);
// wedged flag (missed compositionend): next real Enter self-heals
el.fire("compositionstart");
el.fire("keydown", { key: "Enter", isComposing: false, keyCode: 13 });
assert.strictEqual(sent, 2);
// Shift+Enter never sends
el.fire("keydown", { key: "Enter", shiftKey: true, isComposing: false });
assert.strictEqual(sent, 2);
console.log("HERMES_OK");
"""
    out = subprocess.run(
        [node, "-e", harness, str(CLEAN / "hermes.inline.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stdout + out.stderr
    assert "HERMES_OK" in out.stdout
