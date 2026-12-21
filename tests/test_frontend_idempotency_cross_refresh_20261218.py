"""前端幂等键跨刷新持久化：未确认提交指纹->键落 localStorage。

语义：写前落盘（在途刷新/崩溃也留键）、成功清除、失败保留；
刷新后同内容重试复用同键（后端回放，不建第二份）；不同内容
不同键；TTL 24h 过期清理；上限 50 条最旧淘汰；损坏自愈（整表
删键、单条丢弃）；只存哈希指纹+键+时间戳，绝不存正文/密钥；
原型模式（live=false）零触碰存储；存储不可用降级纯内存。
Node vm 多上下文模拟刷新（新上下文=新页面，共享 localStorage
与 mock 后端落库回放）；真网关刷新实测见
scripts/idem_cross_refresh_live_verify.py。
"""
from __future__ import annotations

import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def test_cross_refresh_static_contract():
    for hook in ("jarvis-idem-pending-v1",
                 "function idemPersistedLoad(",
                 "function idemPersist(",
                 "function idemClearPersisted(",
                 "function idemPersistedLookup(",
                 "IDEM_TTL_MS",
                 "IDEM_PERSIST_MAX"):
        assert hook in ADAPTER, hook
    # 单接缝纪律：页面不感知幂等持久化（adapter 内嵌同一文件，
    # 剥内嵌段后查页面代码，等强口径与其它单接缝测试一致）
    start = INDEX.index("/* adapter.js 内嵌")
    seg_start = INDEX.rindex("<script>", 0, start)
    seg_end = INDEX.index("</script>", start) + len("</script>")
    page_code = INDEX[:seg_start] + INDEX[seg_end:]
    assert "jarvis-idem-pending" not in page_code


def test_cross_refresh_via_mock(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(HARNESS, encoding="utf-8")
    proc = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    d = json.loads(proc.stdout.strip().splitlines()[-1])

    # 落库响应丢失 + 刷新同内容重试：同键、回放同 ID、只建一份
    assert d["first_error"] == "network_unreachable"
    assert d["keys_cross_refresh"][0] == d["keys_cross_refresh"][1]
    assert d["keys_cross_refresh"][0].startswith("ui2-")
    assert d["retry_id"] == d["landed_id"]
    assert d["created_after_retry"] == 1
    # 持久化内容：只有指纹+键+时间戳，无正文/秘密标记/员工名
    assert d["storage_has_secret"] is False
    assert d["storage_has_name"] is False
    assert d["storage_entry_keys"] == ["k", "t"]
    # 成功清除；成功后再提交同内容 = 新键建第二份
    assert d["storage_after_success"] is None
    assert d["key_after_success"] != d["keys_cross_refresh"][0]
    assert d["created_after_new_submission"] == 2
    # 不同内容不同键，且不影响已有未确认条目
    assert d["diff_key"] != d["pending_key"]
    assert d["pending_survives_diff"] is True
    # TTL 过期：旧条目清理，刷新重试换新键
    assert d["ttl_key_differs"] is True
    # 损坏自愈：整表垃圾不阻断提交且被清；单条非法丢弃、合法保留
    assert d["corrupt_whole_ok"] is True
    assert d["corrupt_whole_healed"] is True
    assert d["corrupt_mixed_same_key"] is True
    assert d["corrupt_mixed_bad_gone"] is True
    # 上限淘汰：预填 60 条 + 新失败条目，存量 <=50 且最旧被淘汰
    assert d["cap_count"] <= 50
    assert d["cap_oldest_gone"] is True
    assert d["cap_new_present"] is True
    # 原型模式零触碰存储（不读不写不删）
    assert d["proto_live"] is False
    assert d["gateway_live0_stays_live"] is True
    assert d["proto_storage_untouched"] is True
    # 存储抛错降级纯内存：同页失败重试仍同键成功
    assert d["throwing_storage_ok"] is True
    assert d["throwing_storage_same_key"] is True
    # 显式外来键不落盘
    assert d["explicit_key_not_persisted"] is True


HARNESS = r"""
import fs from "node:fs";
import vm from "node:vm";
const code = fs.readFileSync(process.argv[2], "utf8");
const STORE_KEY = "jarvis-idem-pending-v1";

function makeStorage() {
  const map = new Map();
  return {
    map, writes: 0,
    getItem(k) { return map.has(k) ? map.get(k) : null; },
    setItem(k, v) { this.writes++; map.set(k, String(v)); },
    removeItem(k) { this.writes++; map.delete(k); },
  };
}
// mock 后端：按 Idempotency-Key 落库回放（同键同结果，不二次创建）
function makeServer() {
  const byKey = new Map(); const calls = [];
  let seq = 0; const created = [];
  const state = { dropNextEmployee: false };
  const fetchFn = async (url, opts = {}) => {
    const u = String(url); const method = opts.method || "GET";
    const body = opts.body ? JSON.parse(opts.body) : null;
    const key = (opts.headers || {})["Idempotency-Key"] || null;
    calls.push({ method, url: u, name: body && body.name, key });
    const reply = (payload) => ({ ok: true, status: 200,
      text: async () => JSON.stringify(payload) });
    if (u.includes("local-session")) {
      return reply({ access_token: "tok", principal: "owner" });
    }
    if (key && byKey.has(key)) return reply(byKey.get(key));  // 回放
    seq++;
    let payload;
    if (u === "/v1/workbench/bots") {
      const bot = { id: "bot-" + seq, name: body.name, job: "专员",
        sentence: "做事", department: "运营",
        avatar_id: "jarvis-family-01" };
      payload = { bot }; created.push(bot.id);
      if (key) byKey.set(key, payload);
      if (state.dropNextEmployee) {
        state.dropNextEmployee = false;
        throw new TypeError("fetch failed");  // 已落库，响应丢失
      }
      return reply(payload);
    }
    if (u === "/v1/companies") {
      payload = { company: { company_id: "co-" + seq, space_id: "sp-1",
        name: body.name, owner: "owner" } };
      created.push("co-" + seq);
      if (key) byKey.set(key, payload);
      return reply(payload);
    }
    return reply({ ok: true });
  };
  return { fetchFn, calls, created, state, byKey };
}
function makePage(storage, server, search, standalone) {
  const sandbox = {
    window: standalone ? { __JARVIS_STANDALONE__: true } : {}, console, URLSearchParams, setTimeout, clearTimeout,
    AbortController, crypto: globalThis.crypto,
    location: { search: search || "?live=1", origin: "http://127.0.0.1",
      pathname: "/ui2/", protocol: "http:", hostname: "127.0.0.1" },
    localStorage: storage, fetch: server.fetchFn,
  };
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox);
  return sandbox.window.JarvisAdapter;
}
const out = {};
const empKeys = (srv, name) => srv.calls
  .filter((c) => c.url === "/v1/workbench/bots" && c.name === name)
  .map((c) => c.key);

// 1) 落库响应丢失 -> 刷新 -> 同内容重试同键回放，只一份
{
  const storage = makeStorage(); const srv = makeServer();
  const form = { name: "跨刷新员工甲", desc: "SECRET-BODY-MARKER",
                 role: "专员" };
  srv.state.dropNextEmployee = true;
  const page1 = makePage(storage, srv);
  try { await page1.createEmployee(form); out.first_error = null; }
  catch (e) { out.first_error = e.code; }
  const raw = storage.getItem(STORE_KEY) || "";
  out.storage_has_secret = raw.includes("SECRET-BODY-MARKER");
  out.storage_has_name = raw.includes("跨刷新员工甲");
  const entries = JSON.parse(raw).entries;
  out.storage_entry_keys = Object.keys(
    entries[Object.keys(entries)[0]]).sort();
  out.landed_id = srv.created[0];
  const page2 = makePage(storage, srv);   // 刷新：新页面同存储
  const retried = await page2.createEmployee(form);
  out.retry_id = retried.id;
  out.keys_cross_refresh = empKeys(srv, "跨刷新员工甲");
  out.created_after_retry = srv.created.length;
  out.storage_after_success = storage.getItem(STORE_KEY);
  const again = await page2.createEmployee(form);  // 成功后新提交
  out.key_after_success = empKeys(srv, "跨刷新员工甲")[2];
  out.created_after_new_submission = srv.created.length;
}
// 2) 不同内容不同键，未确认条目不受影响
{
  const storage = makeStorage(); const srv = makeServer();
  srv.state.dropNextEmployee = true;
  const page1 = makePage(storage, srv);
  const formA = { name: "待确认员工", desc: "做事", role: "专员" };
  try { await page1.createEmployee(formA); } catch (e) {}
  out.pending_key = empKeys(srv, "待确认员工")[0];
  const page2 = makePage(storage, srv);
  await page2.createEmployee(
    { name: "另一员工", desc: "做事", role: "专员" });
  out.diff_key = empKeys(srv, "另一员工")[0];
  const raw = JSON.parse(storage.getItem(STORE_KEY) || "{}");
  out.pending_survives_diff = Object.values(raw.entries || {})
    .some((e) => e.k === out.pending_key);
}
// 3) TTL 过期清理：条目改旧 25h，刷新重试换新键
{
  const storage = makeStorage(); const srv = makeServer();
  srv.state.dropNextEmployee = true;
  const form = { name: "过期员工", desc: "做事", role: "专员" };
  const page1 = makePage(storage, srv);
  try { await page1.createEmployee(form); } catch (e) {}
  const data = JSON.parse(storage.getItem(STORE_KEY));
  for (const fp of Object.keys(data.entries)) {
    data.entries[fp].t = Date.now() - 25 * 60 * 60 * 1000;
  }
  storage.setItem(STORE_KEY, JSON.stringify(data));
  const page2 = makePage(storage, srv);
  await page2.createEmployee(form);
  const keys = empKeys(srv, "过期员工");
  out.ttl_key_differs = keys.length === 2 && keys[0] !== keys[1];
}
// 4) 损坏自愈：整表垃圾；单条非法混入
{
  const storage = makeStorage(); const srv = makeServer();
  storage.setItem(STORE_KEY, "not-json{{{");
  const page = makePage(storage, srv);
  const r = await page.createEmployee(
    { name: "自愈员工", desc: "做事", role: "专员" });
  out.corrupt_whole_ok = !!r.id;
  out.corrupt_whole_healed = storage.getItem(STORE_KEY) === null;
}
{
  const storage = makeStorage(); const srv = makeServer();
  srv.state.dropNextEmployee = true;
  const form = { name: "混杂员工", desc: "做事", role: "专员" };
  const page1 = makePage(storage, srv);
  try { await page1.createEmployee(form); } catch (e) {}
  const data = JSON.parse(storage.getItem(STORE_KEY));
  data.entries["__proto__"] = { k: "ui2-evil-evil-evil", t: Date.now() };
  data.entries["bad.fp.1"] = { k: "not-a-key", t: "x" };
  data.entries["aa.bb.3"] = { k: "ui2-future-future", t: Date.now() + 9e9 };
  storage.setItem(STORE_KEY, JSON.stringify(data));
  const page2 = makePage(storage, srv);
  await page2.createEmployee(form);
  const keys = empKeys(srv, "混杂员工");
  out.corrupt_mixed_same_key = keys.length === 2 && keys[0] === keys[1];
  out.corrupt_mixed_bad_gone = storage.getItem(STORE_KEY) === null;
}
// 5) 上限淘汰：预填 60 条合法旧条目 + 新失败条目
{
  const storage = makeStorage(); const srv = makeServer();
  const entries = {}; const now = Date.now();
  for (let i = 0; i < 60; i++) {
    entries["fp" + i + ".x" + i + ".10"] =
      { k: "ui2-old-" + i + "-abcdefgh", t: now - (60 - i) * 1000 };
  }
  storage.setItem(STORE_KEY, JSON.stringify({ v: 1, entries }));
  srv.state.dropNextEmployee = true;
  const page = makePage(storage, srv);
  try {
    await page.createEmployee(
      { name: "淘汰员工", desc: "做事", role: "专员" });
  } catch (e) {}
  const after = JSON.parse(storage.getItem(STORE_KEY)).entries;
  const newKey = empKeys(srv, "淘汰员工")[0];
  out.cap_count = Object.keys(after).length;
  out.cap_oldest_gone = !("fp0.x0.10" in after);
  out.cap_new_present = Object.values(after).some((e) => e.k === newKey);
}
// 6) 原型模式零触碰存储（P0 调试残留门控后原型只存在于 standalone
// 单文件预览；网关同源 ?live=0 不再关回原型，正式版恒 live）
{
  const storage = makeStorage(); const srv = makeServer();
  storage.setItem(STORE_KEY, "sentinel-corrupt");
  const writesBefore = storage.writes;
  const page = makePage(storage, srv, "?live=0", true);
  out.gateway_live0_stays_live =
    makePage(makeStorage(), makeServer(), "?live=0").live;
  out.proto_live = page.live;
  out.proto_storage_untouched =
    storage.getItem(STORE_KEY) === "sentinel-corrupt" &&
    storage.writes === writesBefore;
}
// 7) 存储抛错降级纯内存
{
  const throwing = {
    getItem() { throw new Error("denied"); },
    setItem() { throw new Error("denied"); },
    removeItem() { throw new Error("denied"); },
  };
  const srv = makeServer(); srv.state.dropNextEmployee = true;
  const page = makePage(throwing, srv);
  const form = { name: "降级员工", desc: "做事", role: "专员" };
  try { await page.createEmployee(form); } catch (e) {}
  const r = await page.createEmployee(form);
  const keys = empKeys(srv, "降级员工");
  out.throwing_storage_ok = !!r.id && srv.created.length === 1;
  out.throwing_storage_same_key = keys[0] === keys[1];
}
// 8) 显式外来键不落盘
{
  const storage = makeStorage(); const srv = makeServer();
  const page = makePage(storage, srv);
  await page.createCompany("显式键空间",
    { idempotencyKey: "caller-foreign-key" });
  out.explicit_key_not_persisted =
    !(storage.getItem(STORE_KEY) || "").includes("caller-foreign-key");
}
console.log(JSON.stringify(out));
"""
