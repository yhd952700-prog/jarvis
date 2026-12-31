"""批u线4：ui2 推送订阅登记 + sw push 接通（手表第 1 档前置①）。

后端契约实查 src/gateway/push.py + src/tasks/webpush.py：
总开关默认关（vapid-key 关时 409、登记被拒）、status/vapid-key/
enabled/subscriptions POST+DELETE/test。adapter 单接缝（index 零
后端路径），设置「通知」卡登记入口 requestPermission →
开总开关 → VAPID 公钥 → PushManager.subscribe → 登记后端，
退订/关总开关/测试推送，状态诚实（未接通/已订阅/已被拒绝）。
sw.js push 显示通知、notificationclick 深链回 ui2 对应审批卡。
Node harness mock fetch / mock SW 全局实跑，不连真推送服务、
不冒充真机订阅（真机 PWA 推送仍待 Hughes 真机实证）。
"""
from __future__ import annotations

import collections
import json
import re
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
# 懒加载拆分后渲染标签在 secondary chunk（settings/skills/profile
# island 编译产物），宿主钩子仍在 index：合并面等强断言，chunk
# 本身零后端路径（单接缝不因拆分放宽）。
SECONDARY = (ROOT / "ui2-workbench" / "assets" /
             "secondary-islands.js").read_text(encoding="utf-8")
SURFACE = INDEX + SECONDARY

def _page_code(index):
    """清理版 adapter 内嵌同一文件：剥内嵌 adapter 段与注释后查页面代码。

    单接缝口径不变（页面零后端路径）；唯一例外是 Service Worker
    注册脚本地址（必须给 URL、无法走 adapter fetch），逐字枚举。
    """
    import re
    start = index.index("/* adapter.js 内嵌")
    seg_start = index.rindex("<script>", 0, start)
    seg_end = index.index("</script>", start) + len("</script>")
    adapter_seg = index[seg_start:seg_end]
    assert "/v1/" in adapter_seg  # 剥的确实是 adapter 段，非整页
    rest = index[:seg_start] + index[seg_end:]
    return re.sub(r"/\*.*?\*/", "", rest, flags=re.S)

SW = (ROOT / "ui2-workbench" / "sw.js").read_text(encoding="utf-8")


def test_adapter_exports_push_methods():
    for name in ("pushStatus", "pushVapidKey", "pushSetEnabled",
                 "registerPushSubscription", "unregisterPushSubscription",
                 "sendPushTest"):
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name
    for path in ('"/v1/push/status"', '"/v1/push/vapid-key"',
                 '"/v1/push/enabled"', '"/v1/push/subscriptions"',
                 '"/v1/push/test"'):
        assert path in ADAPTER, path


def test_index_push_ui_wired_single_seam():
    # push 卡槽位随 settings island 迁 secondary chunk（编译后带空格）
    assert '"data-jc-card": "push"' in SECONDARY
    # 懒 chunk 内五岛真接线直调后端（batch15 口径），不再是零
    # /v1/；逐字枚举现行路径集（同 test_draft_ui 登记），新增
    # 后端路径进 chunk 必须同批登记，不许静默扩面。
    assert collections.Counter(re.findall(
        r"/v1/[A-Za-z0-9_./${}?=&-]*", SECONDARY)) == {
        "/v1/channels/": 4, "/v1/memory/entries/": 2,
        "/v1/skills/": 2, "/v1/skills/approvals/": 2,
        "/v1/memory/entries?limit=100&q=": 1,
        "/v1/memory/entries": 1, "/v1/channels": 1,
        "/v1/skills": 1, "/v1/text-tools/catalog": 1,
        "/v1/text-tools/run/": 1}
    for hook in ("pushSubscribe", "pushUnsubscribe",
                 "pushDisableAll", "pushSendTest", "pushLoad",
                 "Notification.requestPermission",
                 "reg.pushManager.subscribe",
                 "userVisibleOnly:true",
                 "applicationServerKey:keyBytes",
                 "pushVapidKey", "pushSetEnabled(true)",
                 "registerPushSubscription", "unregisterPushSubscription",
                 "已被浏览器拒绝", "已订阅", "未接通 · 总开关关",
                 "未接通 · 本机未订阅", "浏览器不支持推送",
                 "开启推送并订阅本机", "退订本机", "发送测试推送",
                 "pushApplyDeepLink", "JARVIS_APPROVAL_LINK",
                 "jarvis-push-navigate", "jarvis-push-resubscribed"):
        assert hook in INDEX, hook
    # 单接缝纪律：页面零后端路径，VAPID 公钥经 adapter 取（剥内嵌 adapter 段，SW 注册除外）
    _code = _page_code(INDEX)
    assert _code.count("/v1/") == _code.count(
        'serviceWorker.register("/v1/push/sw.js"') >= 1
    # 权限被拒不冒充订阅；登记失败单独明示
    assert "已被浏览器拒绝：请在浏览器站点设置里允许通知" in INDEX
    assert "本机已订阅但后端登记未完成" in INDEX
    # 原型模式明示未接通，不摆假状态
    # plain-words honest copy (b41-era): label 未连接 + detail sentence
    assert '["未连接","后端还没连上，推送暂时开不了，连上后点右边开启。"]' in INDEX


def test_sw_push_handlers_present():
    # sw.js is the Workbox build artifact (frontend/src/sw.ts); push
    # handler source of truth is frontend/src/sw-push.ts. The bundle
    # is minified, so only string-literal hooks are checked there.
    src = (ROOT / "frontend" / "src" / "sw-push.ts").read_text(
        encoding="utf-8")
    for hook in ('addEventListener("push"',
                 'addEventListener("notificationclick"',
                 'addEventListener("pushsubscriptionchange"',
                 "showNotification", "pushTargetUrl",
                 "/ui2/icons/icon-192.png", "jarvis-push-navigate",
                 "jarvis-push-resubscribed"):
        assert hook in src, hook
    for hook in ('addEventListener("push"',
                 'addEventListener("notificationclick"',
                 'addEventListener("pushsubscriptionchange"',
                 "showNotification",
                 "/ui2/icons/icon-192.png", "jarvis-push-navigate",
                 "jarvis-push-resubscribed"):
        assert hook in SW, hook


def test_adapter_push_contract_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
let enabled = false;
globalThis.fetch = async (url, opts = {}) => {
  const u = String(url);
  const body = opts.body ? JSON.parse(opts.body) : null;
  calls.push([opts.method || "GET", u, body]);
  let status = 200, payload = { ok: true };
  if (u.includes("local-session")) {
    payload = { access_token: "tok", principal: "owner" };
  } else if (u.endsWith("/v1/push/status")) {
    payload = { enabled, subscriptions_here: enabled ? 1 : 0,
      subscriptions_total: enabled ? 2 : 0,
      vapid_public_key: enabled ? "BPublicKey" : "", note: "n" };
  } else if (u.endsWith("/v1/push/vapid-key")) {
    if (!enabled) { status = 409; payload = { detail: "推送总开关还没开。" }; }
    else payload = { public_key: "BPublicKey" };
  } else if (u.endsWith("/v1/push/enabled")) {
    enabled = !!body.enabled;
    payload = { enabled, subscriptions: 2 };
  } else if (u.endsWith("/v1/push/subscriptions")
             && (opts.method || "GET") === "POST") {
    if (!enabled) { status = 400;
      payload = { detail: "推送总开关还没开：先开启推送，再登记订阅。" }; }
    else payload = { subscriptions: 3 };
  } else if (u.endsWith("/v1/push/subscriptions")
             && opts.method === "DELETE") {
    payload = { removed: 1 };
  } else if (u.endsWith("/v1/push/test")) {
    payload = enabled ? { sent: 2, failed: 1, expired_removed: 1 }
                      : { sent: 0, failed: 0, reason: "disabled" };
  }
  return { ok: status < 300, status,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const st0 = await A.pushStatus();
let vapid409 = "";
try { await A.pushVapidKey(); } catch (e) { vapid409 = e.status + ":" + e.message; }
const en = await A.pushSetEnabled(true);
const vk = await A.pushVapidKey();
const reg = await A.registerPushSubscription({
  endpoint: "https://push.example.com/sub/abc",
  expirationTime: null,
  keys: { p256dh: "P256", auth: "AUTH", extra: "drop-me" } });
const before = calls.length;
let badCode = "";
try { await A.registerPushSubscription(
  { endpoint: "http://insecure.example.com/x", keys: { p256dh: "p", auth: "a" } });
} catch (e) { badCode = e.code; }
const badSent = calls.length !== before;
const un = await A.unregisterPushSubscription("https://push.example.com/sub/abc");
const tst = await A.sendPushTest();
console.log(JSON.stringify({ calls, st0, vapid409, en, vk, reg,
  badCode, badSent, un, tst }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    # 默认关诚实映射；关时取公钥 409 透传不冒充
    assert data["st0"] == {"enabled": False, "subscriptionsHere": 0,
                           "subscriptionsTotal": 0, "vapidPublicKey": "",
                           "note": "n"}
    assert data["vapid409"].startswith("409:")
    assert data["en"] == {"enabled": True, "subscriptions": 2}
    assert data["vk"] == {"publicKey": "BPublicKey"}
    assert data["reg"] == {"subscriptions": 3}
    # 登记 body 只含 endpoint + keys.p256dh/auth（多余字段不发）
    post = [c for c in data["calls"]
            if c[1].endswith("/v1/push/subscriptions") and c[0] == "POST"]
    assert len(post) == 1
    assert post[0][2] == {"endpoint": "https://push.example.com/sub/abc",
                          "keys": {"p256dh": "P256", "auth": "AUTH"}}
    # 坏订阅本地校验、不发请求
    assert data["badCode"] == "validation_error"
    assert data["badSent"] is False
    # 退订 DELETE 带 endpoint body；测试推送结果映射
    dele = [c for c in data["calls"] if c[0] == "DELETE"]
    assert dele == [["DELETE", "/v1/push/subscriptions",
                     {"endpoint": "https://push.example.com/sub/abc"}]]
    assert data["un"] == {"removed": 1}
    assert data["tst"] == {"sent": 2, "failed": 1, "reason": "",
                           "expiredRemoved": 1}


def test_sw_push_and_click_via_node_harness(tmp_path):
    harness = tmp_path / "sw-harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const handlers = {};
const shown = [], opened = [], focused = [], navigated = [], posted = [];
let windowClients = [];
globalThis.self = globalThis;
globalThis.location = { origin: "http://127.0.0.1:8765",
  href: "http://127.0.0.1:8765/ui2/sw.js" };
globalThis.skipWaiting = async () => {};
globalThis.registration = {
  scope: "http://127.0.0.1:8765/ui2/",
  showNotification: async (title, opts) => { shown.push([title, opts]); },
  pushManager: { subscribe: async (opts) => ({ endpoint: "https://push.example.com/new" }) },
};
globalThis.clients = {
  matchAll: async () => windowClients,
  openWindow: async (url) => { opened.push(url); return {}; },
  claim: async () => {},
};
globalThis.caches = { open: async () => ({ addAll: async () => {}, put: async () => {} }),
  keys: async () => [], delete: async () => true,
  match: async () => undefined };
globalThis.addEventListener = (name, fn) => { handlers[name] = fn; };
eval(fs.readFileSync(process.argv[2], "utf8"));
const wait = async (fn, event) => { let p; event.waitUntil = (x) => { p = x; };
  fn(event); await p; };
// push：审批负载（approval_push 深链形状）
await wait(handlers.push, { data: { json: () => ({
  title: "待批：删除文件", body: "点开即可批准或驳回。",
  url: "/?approval=appr-123", tag: "jarvis-approval-appr-123" }) } });
// push：无负载兜底
await wait(handlers.push, { data: null });
// click：无现存窗口 → openWindow 深链回 ui2 审批
await wait(handlers.notificationclick, { notification: {
  close: () => {}, data: { url: shown[0][1].data.url } } });
// click：跨源目标回工作台首页，不开放重定向
await wait(handlers.notificationclick, { notification: {
  close: () => {}, data: { url: "https://evil.example.com/phish" } } });
// click：已有 ui2 窗口 → focus + navigate
windowClients = [{ url: "http://127.0.0.1:8765/ui2/?live=1",
  focus: async function () { focused.push(1); return this; },
  navigate: async (url) => { navigated.push(url); },
  postMessage: (m) => posted.push(m) }];
await wait(handlers.notificationclick, { notification: {
  close: () => {}, data: { url: "/?approval=appr-9" } } });
// pushsubscriptionchange：重订后通知页面重新登记
await wait(handlers.pushsubscriptionchange, {
  oldSubscription: { options: { userVisibleOnly: true } } });
console.log(JSON.stringify({ shown, opened, focused, navigated, posted }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(ROOT / "ui2-workbench" / "sw.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    title, opts = data["shown"][0]
    assert title == "待批：删除文件"
    assert opts["body"] == "点开即可批准或驳回。"
    assert opts["tag"] == "jarvis-approval-appr-123"
    assert opts["icon"] == "/ui2/icons/icon-192.png"
    # 深链映射：/?approval=<id> → ui2 对应审批卡
    assert opts["data"]["url"] == \
        "http://127.0.0.1:8765/ui2/?live=1&approval=appr-123"
    assert data["shown"][1][0] == "JARVIS 提醒"
    assert data["opened"] == [
        "http://127.0.0.1:8765/ui2/?live=1&approval=appr-123",
        "http://127.0.0.1:8765/ui2/?live=1",
    ]
    assert data["focused"] == [1]
    assert data["navigated"] == [
        "http://127.0.0.1:8765/ui2/?live=1&approval=appr-9"]
    assert data["posted"] == [{"type": "jarvis-push-resubscribed"}]
