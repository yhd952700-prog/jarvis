"""前端幂等闭环：adapter 对创建类提交生成 Idempotency-Key。

定版语义（后端落库回放已就绪，见 src/gateway/idempotency.py）：
同一次提交在途双击只发一请求共享结果；失败保留同键供同内容重试
（首次已落库时后端回放，不建第二份）；成功后换新键；不同提交
不同键；只读类 POST（check/search/...）与 GET 不带键；401 换会话
重试复用同键。覆盖建空间（createCompany）/建 Bot 员工
（createEmployee）/草稿确认（confirmBotDraft）等主要创建路径，
其余 POST 写路径经 request() 统一漏斗自动覆盖。
Node harness mock fetch 实跑 adapter，不连真实后端；真网关双击
只建一份由 scripts/frontend_idempotency_live_verify.py 实测。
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



def test_adapter_idempotency_static_contract():
    for hook in ("function newIdempotencyKey(",
                 "function submissionFingerprint(",
                 "function idempotentSubmit(",
                 "function idempotencyEligible(",
                 'headers["Idempotency-Key"]',
                 "submissionId: opts.submissionId"):
        assert hook in ADAPTER, hook
    # 单接缝纪律：页面不感知幂等头/后端路径（剥内嵌 adapter 段）
    assert "Idempotency-Key" not in _page_code(INDEX)


def test_adapter_idempotency_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
const seen = {};
const bot = (id, name) => ({ id, name, job: "专员", sentence: "做事",
  department: "运营", avatar_id: "jarvis-family-01" });
globalThis.fetch = async (url, opts = {}) => {
  const u = String(url);
  const method = opts.method || "GET";
  const body = opts.body ? JSON.parse(opts.body) : null;
  const key = (opts.headers || {})["Idempotency-Key"] || null;
  calls.push({ method, url: u, body, key });
  await new Promise((r) => setTimeout(r, 5));
  let status = 200, payload = { ok: true };
  const tag = method + " " + u + " " + JSON.stringify(body);
  seen[tag] = (seen[tag] || 0) + 1;
  if (u.includes("local-session")) {
    payload = { access_token: "tok", principal: "owner" };
  } else if (u === "/v1/companies" && method === "POST") {
    if (body.name === "失败空间" && seen[tag] === 1) {
      status = 500; payload = { detail: { code: "boom", message: "炸了" } };
    } else if (body.name === "401空间" && seen[tag] === 1) {
      status = 401; payload = { detail: { code: "expired", message: "过期" } };
    } else {
      payload = { company: { company_id: "co-" + body.name + "-" + seen[tag],
        space_id: "sp-1", name: body.name, owner: "owner" } };
    }
  } else if (u === "/v1/companies" && method === "GET") {
    payload = { companies: [] };
  } else if (u === "/v1/workbench/bots" && method === "POST") {
    if (body.name === "失败员工" && seen[tag] === 1) {
      status = 503; payload = { detail: { code: "busy", message: "忙" } };
    } else {
      payload = { bot: bot("bot-" + body.name + "-" + seen[tag], body.name) };
    }
  } else if (u.includes("/creation-drafts/") && u.endsWith("/confirm")) {
    payload = { bot: bot("bot-draft-1", "草稿员工"),
      draft: { draft_id: "d1", status: "confirmed", name: "草稿员工" } };
  } else if (u.endsWith("/member-email/check")) {
    payload = { company_id: "co-1", email: body.email, suggestion: null,
      email_typo_checked: true, allowed_domains: [],
      invalid_domains: [], organization_domains_checked: false,
      matches_allowed_domains: null };
  }
  return { ok: status < 300, status,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const out = {};
// 建空间双击：只发一请求、两边同结果、带 ui2- 键
const [c1, c2] = await Promise.all([
  A.createCompany("双击空间"), A.createCompany("双击空间")]);
out.double_company = [c1.companyId, c2.companyId];
// 成功后再提交同内容 = 新提交：再发一请求、换新键
const c3 = await A.createCompany("双击空间");
out.after_success_company = c3.companyId;
// 不同提交不同键
await A.createCompany("另一空间");
// 失败留键：同内容重试复用同键并成功；成功后再提交换新键
let failErr = null;
try { await A.createCompany("失败空间"); } catch (e) { failErr = e.code; }
out.fail_code = failErr;
await A.createCompany("失败空间");
await A.createCompany("失败空间");
// 401 换会话重试复用同键
await A.createCompany("401空间");
// 建员工双击只发一请求
const form = { name: "双击员工", desc: "做事", role: "专员" };
const [e1, e2] = await Promise.all([
  A.createEmployee(form), A.createEmployee(form)]);
out.double_employee = [e1.id, e2.id];
// 建员工失败重试同键
const fform = { name: "失败员工", desc: "做事", role: "专员" };
try { await A.createEmployee(fform); } catch (e) { /* 预期 503 */ }
await A.createEmployee(fform);
// 草稿确认双击只发一请求
const [d1, d2] = await Promise.all([
  A.confirmBotDraft("d1"), A.confirmBotDraft("d1")]);
out.double_draft = [d1.id, d2.id];
// 只读类 POST 不带键、不合并；GET 不带键
await Promise.all([A.checkMemberEmail("co-1", "a@b.com", []),
                   A.checkMemberEmail("co-1", "a@b.com", [])]);
await A.listCompanies();
console.log(JSON.stringify({ calls, out }));
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout.strip().splitlines()[-1])
    calls, out = data["calls"], data["out"]

    def posts(url, name=None):
        return [c for c in calls if c["method"] == "POST"
                and c["url"] == url
                and (name is None or (c["body"] or {}).get("name") == name)]

    # 建空间双击：恰好一请求、带键、两边同一公司
    dbl = posts("/v1/companies", "双击空间")
    assert out["double_company"][0] == out["double_company"][1]
    assert len(dbl) == 2  # 双击合并为 1 + 成功后再提交 1
    assert all(c["key"] and c["key"].startswith("ui2-") for c in dbl)
    # 成功后换新键（同内容新提交）
    assert dbl[0]["key"] != dbl[1]["key"]
    assert out["after_success_company"] != out["double_company"][0]
    # 不同提交不同键
    other = posts("/v1/companies", "另一空间")
    assert len(other) == 1 and other[0]["key"] not in {c["key"] for c in dbl}
    # 失败留键：失败+重试同键；成功后再提交换新键
    assert out["fail_code"] == "boom"
    failed = posts("/v1/companies", "失败空间")
    assert len(failed) == 3
    assert failed[0]["key"] == failed[1]["key"]
    assert failed[2]["key"] != failed[0]["key"]
    # 401 换会话重试复用同键
    c401 = posts("/v1/companies", "401空间")
    assert len(c401) == 2 and c401[0]["key"] == c401[1]["key"]
    # 建员工双击恰好一请求、同一员工
    emp = posts("/v1/workbench/bots", "双击员工")
    assert len(emp) == 1 and emp[0]["key"]
    assert out["double_employee"][0] == out["double_employee"][1]
    # 建员工失败重试同键
    femp = posts("/v1/workbench/bots", "失败员工")
    assert len(femp) == 2 and femp[0]["key"] == femp[1]["key"]
    # 草稿确认双击恰好一请求
    draft = [c for c in calls if c["url"].endswith("/confirm")]
    assert len(draft) == 1 and draft[0]["key"]
    assert out["double_draft"][0] == out["double_draft"][1]
    # 只读类 POST 不带键、不合并；GET 不带键；换令牌不带键
    checks = [c for c in calls if c["url"].endswith("/member-email/check")]
    assert len(checks) == 2 and all(c["key"] is None for c in checks)
    gets = [c for c in calls if c["method"] == "GET"]
    assert gets and all(c["key"] is None for c in gets)
    sessions = [c for c in calls if "local-session" in c["url"]]
    assert sessions and all(c["key"] is None for c in sessions)
