"""pages35 核销补接契约：adapter 五组接线 + 设置小卡 + 35 页计数对账。

后端路由均为既有 /v1 面（routines/reminders/inbox/a2a/governance/
verification），本轮只补 2.0 adapter 接线，不删旧 API。
Node harness 用 mock fetch 实跑 adapter，断言路径/方法/校验，
不连真实后端、不编造成功。
"""
from __future__ import annotations

import collections
import json
import pathlib
import re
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
# console 退役步6（第三十一批）：旧 registry present-only——整面
# 缺席不在收集期 FileNotFound 全红（ui2 用例照跑），在位残缺照报。
_REGISTRY_PATH = ROOT / "console-src" / "src" / "pages" / "registry.ts"
LEGACY_PRESENT = (ROOT / "console-src").is_dir()
REGISTRY = _REGISTRY_PATH.read_text(encoding="utf-8") if LEGACY_PRESENT else ""


def _page_code():
    # 等强重定向（清理版入口）：adapter 内嵌在同一文件（零外置脚本，
    # 第一批已锁），单接缝纪律查页面代码——剥内嵌 adapter 段与注释
    # 后零后端路径，唯一残留是推送 SW 脚本 URL（register 必须给
    # 脚本地址、无法走 adapter fetch），逐字枚举钉死。
    start = INDEX.index("/* adapter.js 内嵌")
    end = INDEX.index("</script>",
                      INDEX.index("window.JarvisAdapter = {", start))
    page = INDEX[:start] + INDEX[end:]
    return re.sub(r"/\*.*?\*/", "", page, flags=re.S)


PAGE = _page_code()


def _decl_line(name):
    """抽 INDEX 中某状态容器的声明行（状态声明已前移脚本最前，TDZ 修复）。"""
    for line in INDEX.splitlines():
        if line.startswith(f"let {name}"):
            return line
    raise AssertionError(f"decl not found: {name}")


def _segment(start_marker, end_marker):
    start = INDEX.index(start_marker)
    return INDEX[start:INDEX.index(end_marker, start)]


def _p35_snippet(include_f):
    # fix27 B：旧锚点 INDEX.index("let p35eState") 在状态前移后会抓入整页
    # 初始化（EGG/document、KEY/lsLoadJSON、sanitize/migrate），node 桩
    # 环境必崩。改为状态声明行单独抽 + 逻辑函数段锚定（p35eForm 起），
    # 附带逻辑真依赖的 curCompany/curSpaceId/ownFromPick 段，不改断言。
    parts = [_decl_line("p35eState")]
    if include_f:
        parts += [_decl_line("p35fHealthTimer")]
    parts.append(next(
        line for line in INDEX.splitlines()
        if line.startswith("function curCompany")))
    parts.append(_segment("function curSpaceId", "function p35eForm"))
    parts.append(_segment("function p35eForm", "function p35fSecret"))
    if include_f:
        parts.append(_segment("function p35fSecret", "\n</script>"))
    return "\n".join(parts)

NEW_EXPORTS = [
    "listRoutines", "routinesSummary", "createRoutine", "updateRoutine",
    "setRoutineEnabled", "runRoutine", "skipNextRoutine", "deleteRoutine",
    "routineRuns", "setRoutinesPauseAll",
    "listReminders", "pendingReminders", "createReminder", "updateReminder",
    "deleteReminder",
    "listInbox", "inboxSummary", "markInboxRead", "listNotifications",
    "ackNotification", "ackAllNotifications", "deleteNotification",
    "governanceStatus", "governancePause", "governanceResume",
    "governanceEmergencyStop", "governanceEmergencyStopClear",
    "governanceClaims", "toolWhitelist", "grantTool", "revokeTool",
    "verificationChecklist", "checkVerificationItem",
]


def test_registry_32_routes_and_36_page_files_after_zero_account_retire():
    if not LEGACY_PRESENT:
        import pytest; pytest.skip("旧 console 面已退役缺席，registry 旧面核对 present-only 跳过")
    ids = re.findall(r'\{id:"([^"]+)"', REGISTRY)
    assert len(ids) == 32, ids  # 三零账号页 2026-12-17 Hughes 批准退役
    pages = sorted((ROOT / "console-src" / "src" / "pages").glob("*.tsx"))
    assert len(pages) == 36


def test_adapter_exports_pages35_wiring():
    for name in NEW_EXPORTS:
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name


def test_index_small_card_uses_adapter_only_no_backend_paths():
    assert "p35Snapshot" in INDEX and "p35Load" in INDEX
    for label in ("例行程序", "提醒", "收件箱与通知", "治理状态", "验证交付清单"):
        assert label in INDEX, label
    # 单接缝纪律：页面不写后端路径
    assert "/v1/routines" not in PAGE
    assert "/v1/governance" not in PAGE
    assert "/v1/verification" not in PAGE


def test_adapter_calls_real_backend_paths_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
const JCOPY={offlineNoFakeSuccess:"还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",offlineManageUnavailable:"未连接后端，该管理操作不可用（演示模式不执行）",offlineNotExecuted:"未连接后端，未执行。",opFailedNoFake:"操作失败（未假装成功）：",statusReadFailed:"状态读取失败（后端未返回）",offlineNumbersNotReal:"未连接后端，数字不是真数据",createFirstEmployee:"先创建第一位员工",vaultEntrySpace:"保险库条目归属空间",approvalAskRisky:"重要动作先经你批准",loadingBackend:"正在从后端读取…"};globalThis.JarvisClean={copy:JCOPY};
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
globalThis.fetch = async (url, opts={}) => {
  calls.push([opts.method || "GET", String(url)]);
  const body = String(url).includes("local-session")
    ? { access_token: "t", principal: "owner" } : { ok: true };
  return { ok: true, status: 200, text: async () => JSON.stringify(body) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
await A.listRoutines();
await A.createRoutine({ name: "x", trigger_type: "schedule", action_kind: "chat_message" });
await A.setRoutineEnabled("r 1", false);
await A.runRoutine("r1");
await A.setRoutinesPauseAll(true);
await A.listReminders();
await A.createReminder({ text: "明天下午3点提醒我开会" });
await A.deleteReminder("m1");
await A.listInbox({ limit: 10, offset: 5 });
await A.inboxSummary();
await A.markInboxRead("n1");
await A.ackAllNotifications();
await A.governanceStatus();
await A.governanceEmergencyStop("test");
await A.governanceEmergencyStopClear();
await A.grantTool("bot1", "shell");
await A.verificationChecklist("run 1");
await A.checkVerificationItem("run1", "item1", "ok");
let validation = "";
try { await A.runRoutine("  "); } catch (e) { validation = e.code; }
console.log(JSON.stringify({ calls, validation }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    calls = [tuple(c) for c in data["calls"]]
    expected = [
        ("GET", "/v1/routines"),
        ("POST", "/v1/routines"),
        ("POST", "/v1/routines/r%201/disable"),
        ("POST", "/v1/routines/r1/run"),
        ("POST", "/v1/routines/settings/pause-all"),
        ("GET", "/v1/reminders"),
        ("POST", "/v1/reminders"),
        ("DELETE", "/v1/reminders/m1"),
        ("GET", "/v1/inbox/messages?limit=10&offset=5"),
        ("GET", "/v1/inbox/summary"),
        ("POST", "/v1/inbox/messages/n1/read"),
        ("POST", "/v1/me/notifications/ack-all"),
        ("GET", "/v1/governance/control/status"),
        ("POST", "/v1/governance/control/emergency-stop"),
        ("POST", "/v1/governance/control/emergency-stop/clear"),
        ("POST", "/v1/governance/tool-whitelist/grant"),
        ("GET", "/v1/verification/checklist?run_id=run%201"),
        ("POST", "/v1/verification/checklist/item1/check"),
    ]
    for item in expected:
        assert item in calls, (item, calls)
    assert data["validation"] == "validation_error"


# ===== pages35b：能力/记忆/知识/文件/关于/系统状态（6 页） =====
NEW_EXPORTS_B = [
    "listSkills", "skillLibraryCategories",
    "skillLibraryUsage", "listSkillBindings", "skillBindings",
    "setSkillEnabled", "bindSkill", "unbindSkill", "skillAudit", "listPlugins",
    "listMemoryEntries", "searchMemory", "memoryLayers", "listMemoryDecisions",
    "exportMemory", "deleteMemoryEntry",
    "knowledgeStatus", "listKnowledgeDocuments", "searchKnowledge",
    "deleteKnowledgeDocument", "knowledgeEnterpriseStatus",
    "listEnterpriseDocuments", "expiringEnterpriseDocuments",
    "listFiles", "searchFiles", "searchAllFiles",
    "aboutInfo", "networkEgress",
    "systemHealth", "identitySummary", "identityPrincipals",
    "identityPermissions",
]


def test_adapter_exports_pages35b_wiring():
    assert len(NEW_EXPORTS_B) == 32
    for name in NEW_EXPORTS_B:
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name


def test_index_pages35b_card_uses_adapter_only_no_backend_paths():
    assert "p35Snapshot" in INDEX and "p35bLoad" in INDEX
    for label in ("能力中心", "记忆", "知识中心", "文件", "关于与隐私", "系统状态"):
        assert label in INDEX, label
    for path in ("/v1/skills", "/v1/memory", "/v1/knowledge", "/v1/files",
                 "/v1/about", "/v1/system", "/v1/identity", "/v1/plugins"):
        assert path not in PAGE, path


def test_adapter_pages35b_calls_real_backend_paths_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness_b.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
const JCOPY={offlineNoFakeSuccess:"还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",offlineManageUnavailable:"未连接后端，该管理操作不可用（演示模式不执行）",offlineNotExecuted:"未连接后端，未执行。",opFailedNoFake:"操作失败（未假装成功）：",statusReadFailed:"状态读取失败（后端未返回）",offlineNumbersNotReal:"未连接后端，数字不是真数据",createFirstEmployee:"先创建第一位员工",vaultEntrySpace:"保险库条目归属空间",approvalAskRisky:"重要动作先经你批准",loadingBackend:"正在从后端读取…"};globalThis.JarvisClean={copy:JCOPY};
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
globalThis.fetch = async (url, opts={}) => {
  calls.push([opts.method || "GET", String(url)]);
  const body = String(url).includes("local-session")
    ? { access_token: "test-token", principal: "owner" } : {};
  return { ok: true, status: 200, text: async () => JSON.stringify(body) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
await A.listSkills({ q: "a b", category: "office" });
await A.skillLibrary();
await A.listSkillBindings("Mia");
await A.setSkillEnabled("s 1", true, { confirm: true, acknowledge_risk: "high" });
await A.setSkillEnabled("s1", false);
await A.bindSkill("s1", "Mia");
await A.unbindSkill("s1", "Mia");
await A.skillAudit("s1", 10);
await A.listPlugins();
await A.listMemoryEntries({ q: "x", limit: 20, offset: 0 });
await A.searchMemory("hello world", 5);
await A.memoryLayers();
await A.listMemoryDecisions();
await A.exportMemory("md", "self");
await A.deleteMemoryEntry("e1");
await A.knowledgeStatus();
await A.listKnowledgeDocuments(20, 0);
await A.searchKnowledge("what is jarvis", 4);
await A.deleteKnowledgeDocument("doc 1");
await A.knowledgeEnterpriseStatus();
await A.expiringEnterpriseDocuments(30, 100);
await A.listFiles("");
await A.searchFiles("report", 60);
await A.searchAllFiles("report", 60);
await A.aboutInfo();
await A.networkEgress();
await A.systemHealth();
await A.identitySummary();
let validation = "";
try { await A.searchKnowledge("  "); } catch (e) { validation = e.code; }
let validation2 = "";
try { await A.bindSkill("s1", ""); } catch (e) { validation2 = e.code; }
console.log(JSON.stringify({ calls, validation, validation2 }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    calls = [tuple(c) for c in data["calls"]]
    expected = [
        ("GET", "/v1/skills?q=a%20b&category=office"),
        ("GET", "/v1/skills/library/catalog"),
        ("GET", "/v1/skills/bindings?employee=Mia"),
        ("POST", "/v1/skills/s%201/enable"),
        ("POST", "/v1/skills/s1/disable"),
        ("POST", "/v1/skills/s1/bind"),
        ("DELETE", "/v1/skills/s1/bind/Mia"),
        ("GET", "/v1/skills/s1/audit?limit=10"),
        ("GET", "/v1/plugins"),
        ("GET", "/v1/memory/entries?q=x&limit=20&offset=0"),
        ("GET", "/v1/memory/search?q=hello%20world&limit=5"),
        ("GET", "/v1/memory/layers"),
        ("GET", "/v1/memory/decisions"),
        ("POST", "/v1/memory/export"),
        ("DELETE", "/v1/memory/entries/e1"),
        ("GET", "/v1/knowledge/status"),
        ("GET", "/v1/knowledge/documents?limit=20&offset=0"),
        ("POST", "/v1/knowledge/search"),
        ("DELETE", "/v1/knowledge/documents/doc%201"),
        ("GET", "/v1/knowledge/enterprise/status"),
        ("GET", "/v1/knowledge/enterprise/expiring?days=30&limit=100"),
        ("GET", "/v1/files"),
        ("GET", "/v1/files/search?q=report&limit=60"),
        ("GET", "/v1/files/search-all?q=report&limit=60"),
        ("GET", "/v1/about"),
        ("GET", "/v1/network/egress"),
        ("GET", "/v1/system/health"),
        ("GET", "/v1/identity/summary"),
    ]
    for item in expected:
        assert item in calls, (item, calls)
    assert data["validation"] == "validation_error"
    assert data["validation2"] == "validation_error"


# ===== pages35c：余10页 connections/ops/Allowlist/Backup/SharedThreads/
# Support/MyData/Operations/Overview/SelfModReview =====
NEW_EXPORTS_C = [
    "connectionDetail", "startConnectionOAuth", "revokeConnection",
    "setConnectionVisibleBots", "connectWordpress", "connectNotion",
    "connectSlack",
    "opsLayer0", "opsFleet", "opsInbox", "opsUnitCost", "opsRouting",
    "opsBalanceAlerts", "setOpsBalanceAlert", "opsLedgerDrilldown",
    "opsDailySummary", "opsTokenWeekly", "opsTokenRanking", "opsLockStatus",
    "opsLock", "opsUnlock", "opsControl", "employeeBudget",
    "setEmployeeBudget",
    "hostAllowlist", "hostAllowlistVersions", "addHostAllowlist",
    "deleteHostAllowlist", "rollbackHostAllowlist",
    "backupStatus", "backupRunNow", "backupRestoreLatest",
    "backupExportBundle",
    "listSharedThreads", "getSharedThread", "createSharedThread",
    "sendSharedThreadMessage", "handoffSharedThread",
    "submitFeedback", "listSupportTickets",
    "getSupportTicket", "setSupportTicketStatus", "closeSupportTicket",
    "myDataExport", "myUsagePolicy", "exportChat", "deleteMyDataPreview",
    "deleteMyDataConfirm",
    "dashboardSummary", "dashboardAnalytics", "systemMetrics", "listAlerts",
    "alertRules", "readyCheck",
    "dashboardActivity", "dashboardRoster", "pendingPolicyApprovals",
    "productionPreflight",
    "listSelfModProposals", "getSelfModProposal", "selfModConfirmTest",
    "selfModRunOnCopy", "selfModConfirmPromote", "selfModFinalize",
    "selfModRollback",
]


def test_adapter_exports_pages35c_wiring():
    assert len(NEW_EXPORTS_C) == 65
    for name in NEW_EXPORTS_C:
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name
    # fe25：整表替换白名单危险重复整删（add/delete/rollback 单通道）
    assert "replaceHostAllowlist" not in ADAPTER


def test_index_pages35c_card_uses_adapter_only_no_backend_paths():
    assert "p35Snapshot" in INDEX and "p35cLoad" in INDEX
    for label in ("连接中心", "操作台", "主机命令白名单", "备份与恢复",
                  "共享话题", "反馈与支持", "我的数据", "运行概况",
                  "总览", "自改审查"):
        assert label in SURFACE, label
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
    # 单接缝纪律：页面零后端路径
    assert PAGE.count("/v1/") == 1 and 'navigator.serviceWorker.register("/v1/push/sw.js"' in PAGE


def test_adapter_pages35c_calls_real_backend_paths_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness_c.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
const JCOPY={offlineNoFakeSuccess:"还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",offlineManageUnavailable:"未连接后端，该管理操作不可用（演示模式不执行）",offlineNotExecuted:"未连接后端，未执行。",opFailedNoFake:"操作失败（未假装成功）：",statusReadFailed:"状态读取失败（后端未返回）",offlineNumbersNotReal:"未连接后端，数字不是真数据",createFirstEmployee:"先创建第一位员工",vaultEntrySpace:"保险库条目归属空间",approvalAskRisky:"重要动作先经你批准",loadingBackend:"正在从后端读取…"};globalThis.JarvisClean={copy:JCOPY};
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
globalThis.fetch = async (url, opts={}) => {
  calls.push([opts.method || "GET", String(url),
              opts.body ? JSON.parse(opts.body) : null]);
  const u = String(url);
  let body = {};
  if (u.includes("local-session")) body = { access_token: "x" };
  else if (u.endsWith("/v1/connect-apps/catalog")) body = { services: [
    { service_id: "notion x", display_name: "Notion X" },
    { service_id: "notion", display_name: "Notion" },
    { service_id: "wordpress", display_name: "WordPress" },
    { service_id: "slack", display_name: "Slack" }] };
  else if (u.includes("/v1/connect-apps/accounts?service_id=")) {
    const sid = decodeURIComponent(u.split("service_id=")[1].split("&")[0]);
    body = { accounts: [{ account_id: "acct-" + sid, service_id: sid,
      status: "connected", verified: true, space_id: null,
      updated_at: 1 }], count: 1 };
  }
  return { ok: true, status: 200, text: async () => JSON.stringify(body) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
await A.connectionDetail("notion x");
await A.startConnectionOAuth("notion", "http://127.0.0.1/cb", ["read"]);
await A.revokeConnection("notion");
await A.setConnectionVisibleBots("notion", ["b1"]);
await A.connectWordpress({ site_url: "https://example.com",
  username: "u", app_password: "p" });
await A.connectNotion({ token: "x" });
await A.connectSlack({ bot_token: "xoxb-x", signing_secret: "s" });
await A.opsLayer0(); await A.opsFleet(); await A.opsInbox();
await A.opsUnitCost(); await A.opsRouting(); await A.opsBalanceAlerts();
await A.setOpsBalanceAlert("open ai", { alert_ratio: 0.8 });
await A.opsLedgerDrilldown({ bot: "Mia", since: "2026-12-01" });
await A.opsDailySummary(); await A.opsTokenWeekly();
await A.opsTokenRanking(); await A.opsLockStatus();
await A.opsLock({}); await A.opsUnlock({});
await A.opsControl("bot 1", "pause");
await A.employeeBudget("Mia");
await A.setEmployeeBudget("Mia", { monthly_cap: 10 });
await A.hostAllowlist(); await A.hostAllowlistVersions();
await A.addHostAllowlist({ capability_id: "git-status", program: "git", confirm: true });
await A.deleteHostAllowlist("git-status", { confirm: true });
await A.rollbackHostAllowlist("v1.json", true);
await A.backupStatus(); await A.opsBackupList();
await A.backupRunNow(); await A.backupRestoreLatest();
await A.backupExportBundle("passphrase123", "all");
await A.listSharedThreads(); await A.getSharedThread("t 1");
await A.createSharedThread("话题", ["Mia", "Nadia"]);
await A.sendSharedThreadMessage("t1", "Mia", "你好");
await A.handoffSharedThread("t1", "Nadia");
await A.submitFeedback("主题", "内容");
await A.listSupportTickets(); await A.getSupportTicket("tk1");
await A.setSupportTicketStatus("tk1", "closed");
await A.closeSupportTicket("tk1");
await A.myDataExport(); await A.myUsagePolicy();
await A.exportChat(null, "json");
await A.deleteMyDataPreview(); await A.deleteMyDataConfirm();
await A.dashboardSummary(); await A.dashboardAnalytics();
await A.systemMetrics(); await A.listAlerts(); await A.alertRules();
await A.readyCheck();
await A.dashboardActivity(); await A.dashboardRoster();
await A.pendingPolicyApprovals(); await A.productionPreflight();
await A.listSelfModProposals(); await A.getSelfModProposal("p 1");
await A.selfModConfirmTest("p1", {});
await A.selfModRunOnCopy("p1", {});
await A.selfModConfirmPromote("p1", {});
await A.selfModFinalize("p1", {});
await A.selfModRollback("p1", {});
let v1 = "", v2 = "", v3 = "";
try { await A.revokeConnection("  "); } catch (e) { v1 = e.code; }
try { await A.backupExportBundle(""); } catch (e) { v2 = e.code; }
try { await A.sendSharedThreadMessage("t1", "Mia", " "); } catch (e) { v3 = e.code; }
console.log(JSON.stringify({ calls, v1, v2, v3 }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    calls = [(c[0], c[1]) for c in data["calls"]]
    expected = [
        # B28 界面迁片A：旧单条目面 7 处全走账号面（先解析账号）
        ("GET", "/v1/connect-apps/catalog"),
        ("GET", "/v1/connect-apps/accounts?service_id=notion%20x"),
        ("GET", "/v1/connect-apps/accounts?service_id=notion"),
        ("POST", "/v1/connect-apps/accounts/acct-notion/oauth/start"),
        ("GET", "/v1/connect-apps/accounts?service_id=notion"),
        ("POST", "/v1/connect-apps/accounts/acct-notion/revoke"),
        ("GET", "/v1/connect-apps/accounts?service_id=notion"),
        ("PUT", "/v1/connect-apps/accounts/acct-notion/visible-bots"),
        ("GET", "/v1/connect-apps/accounts?service_id=wordpress"),
        ("POST", "/v1/connect-apps/accounts/acct-wordpress/connect-wordpress"),
        ("GET", "/v1/connect-apps/accounts?service_id=notion"),
        ("POST", "/v1/connect-apps/accounts/acct-notion/connect-api-key"),
        ("GET", "/v1/connect-apps/accounts?service_id=slack"),
        ("POST", "/v1/connect-apps/accounts/acct-slack/connect-slack"),
        ("GET", "/v1/ops/layer0"), ("GET", "/v1/ops/fleet"),
        ("GET", "/v1/ops/inbox"), ("GET", "/v1/ops/unit-cost"),
        ("GET", "/v1/ops/routing"), ("GET", "/v1/ops/balance-alerts"),
        ("PUT", "/v1/ops/balance-alerts/open%20ai"),
        ("GET", "/v1/ops/ledger/drilldown?bot=Mia&since=2026-12-01"),
        ("GET", "/v1/ops/daily-summary"),
        ("GET", "/v1/ops/token-efficiency/weekly"),
        ("GET", "/v1/ops/token-efficiency/ranking"),
        ("GET", "/v1/ops/lock/status"),
        ("POST", "/v1/ops/lock"), ("POST", "/v1/ops/unlock"),
        ("POST", "/v1/ops/control/bot%201"),
        ("GET", "/v1/employees/Mia/budget"),
        ("PUT", "/v1/employees/Mia/budget"),
        ("GET", "/v1/owner/host-command/allowlist"),
        ("GET", "/v1/owner/host-command/allowlist/versions"),
        ("POST", "/v1/owner/host-command/allowlist"),
        ("DELETE", "/v1/owner/host-command/allowlist/git-status?confirm=true"),
        ("POST", "/v1/owner/host-command/allowlist/rollback"),
        ("GET", "/v1/me/backup/status"), ("GET", "/v1/me/backup/list"),
        ("POST", "/v1/me/backup/run-now"),
        ("POST", "/v1/me/backup/restore-latest"),
        ("POST", "/v1/owner/backup/export"),
        ("GET", "/v1/threads/shared"), ("GET", "/v1/threads/shared/t%201"),
        ("POST", "/v1/threads/shared"),
        ("POST", "/v1/threads/t1/message"),
        ("POST", "/v1/threads/t1/handoff"),
        ("POST", "/v1/support/feedback"),
        ("GET", "/v1/support/tickets"), ("GET", "/v1/support/tickets/tk1"),
        ("PATCH", "/v1/support/tickets/tk1/status"),
        ("POST", "/v1/support/tickets/tk1/close"),
        ("GET", "/v1/me/export"), ("GET", "/v1/me/usage-policy"),
        ("POST", "/v1/chat/export"),
        ("POST", "/v1/owner/delete-my-data"),
        ("GET", "/v1/dashboard/summary"), ("GET", "/v1/dashboard/analytics"),
        ("GET", "/v1/metrics"), ("GET", "/v1/alerts"),
        ("GET", "/v1/alerts/rules"), ("GET", "/v1/ready"),
        ("GET", "/v1/dashboard/activity"), ("GET", "/v1/dashboard/roster"),
        ("GET", "/v1/policy/approvals/pending"),
        ("GET", "/v1/production/preflight"),
        ("GET", "/v1/selfmod/proposals"),
        ("GET", "/v1/selfmod/proposals/p%201"),
        ("POST", "/v1/selfmod/proposals/p1/confirm-test"),
        ("POST", "/v1/selfmod/proposals/p1/run-on-copy"),
        ("POST", "/v1/selfmod/proposals/p1/confirm-promote"),
        ("POST", "/v1/selfmod/proposals/p1/finalize"),
        ("POST", "/v1/selfmod/proposals/p1/rollback"),
    ]
    for item in expected:
        assert item in calls, (item, calls)
    # 删除两段 body 必须区分 dry_run
    deletes = [c[2] for c in data["calls"]
               if c[1] == "/v1/owner/delete-my-data"]
    assert deletes == [{"confirm": True, "dry_run": True},
                       {"confirm": True, "dry_run": False}]
    assert data["v1"] == data["v2"] == data["v3"] == "validation_error"


# ===== pages35d：非路由件收尾 + 零账号3页定版 =====
NEW_EXPORTS_D = [
    "vaultStatus", "vaultLock", "vaultUnlock", "vaultGeneratePassword",
    "vaultPasswordStrength", "vaultExportMasked", "listVaultEntries",
    "createVaultEntry", "getVaultEntry", "updateVaultEntry",
    "deleteVaultEntry",
    "accountSettings", "updateAccountSettings", "saveTimezone",
    "globalSearch", "healthBar",
    "desktopDownloadLink",
]


def test_adapter_exports_pages35d_wiring():
    assert len(NEW_EXPORTS_D) == 17
    for name in NEW_EXPORTS_D:
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name
    # fe25：searchBots/searchSessions 只供 globalSearch 内部聚合，
    # 函数保留、导出键删（宿主零直调）
    for internal in ("searchBots", "searchSessions"):
        assert f"function {internal}(" in ADAPTER, internal
        assert f"{internal}: {internal}" not in ADAPTER, internal


def test_index_pages35d_card_uses_adapter_only_no_backend_paths():
    assert "p35Snapshot" in INDEX and "p35dLoad" in INDEX
    for label in ("系统类", "时区与账号设置", "全局搜索",
                  "主机健康", "桌面版下载", "设置聚合"):
        assert label in SURFACE, label
    # W1 保险库整合：设置分散入口与旧名清零（守卫扩到宿主 PAGE），
    # 独有能力在保险库内页（宿主 JarvisVault + org VaultView）。
    for gone in ("后端保险库", "ownQuick", "p35f-vault-space",
                 "p35f-conn-space", "保险库（后端凭据库）"):
        assert gone not in PAGE, gone
    for kept in ("os_keyring", "securityOverview", "vaultPasswordStrength",
                 "vault-conn-space", "再次确认：真的删除条目",
                 "锁定保险库？", "解锁保险库？"):
        assert kept in PAGE, kept
    # 单接缝纪律：页面零后端路径；完整凭据不在小卡取回
    assert PAGE.count("/v1/") == 1 and 'navigator.serviceWorker.register("/v1/push/sw.js"' in PAGE
    # 完整凭据不在 p35 小卡取回：页面唯一 getVaultEntry 调用是保险库
    # 揭示弹窗（关闭即清除），p35 段零调用，新增任何调用即红。
    assert PAGE.count("getVaultEntry") == 1
    # B 组归属接线后揭示调用带当前 spaceId 参数,仍是唯一调用点
    assert "JarvisAdapter.getVaultEntry(id," in PAGE
    # W1 起解锁在保险库内页确认后真触发;完整凭据仍不在页面取回
    assert "vaultUnlock" in INDEX


def test_zero_account_pages_retired_frontend_and_dedicated_backend():
    # Hughes 2026-12-17 批准：前端都没了，没人用的后端删干净。
    # 三页文件与 registry 入口已删；专属端点已删；共用身份底座保留。
    for label in ("Members", "MembersPermissions", "MyAccountSecurity"):
        assert not (ROOT / "console-src" / "src" / "pages" / f"{label}.tsx").exists(), label
        if LEGACY_PRESENT:
            assert f'id:"{label}"' not in REGISTRY, label
    doc = (ROOT / "docs" / "jarvis-2.0-pages35-migration.md").read_text(encoding="utf-8")
    assert "零账号3页退役" in doc
    assert "专属后端已删" in doc and "共用身份底座保留" in doc


def test_adapter_pages35d_calls_real_backend_paths_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness_d.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
const JCOPY={offlineNoFakeSuccess:"还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",offlineManageUnavailable:"未连接后端，该管理操作不可用（演示模式不执行）",offlineNotExecuted:"未连接后端，未执行。",opFailedNoFake:"操作失败（未假装成功）：",statusReadFailed:"状态读取失败（后端未返回）",offlineNumbersNotReal:"未连接后端，数字不是真数据",createFirstEmployee:"先创建第一位员工",vaultEntrySpace:"保险库条目归属空间",approvalAskRisky:"重要动作先经你批准",loadingBackend:"正在从后端读取…"};globalThis.JarvisClean={copy:JCOPY};
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
globalThis.fetch = async (url, opts={}) => {
  const u = String(url);
  calls.push([opts.method || "GET", u, opts.body ? JSON.parse(opts.body) : null]);
  let body = {};
  if (u.includes("local-session")) body = { access_token: "t", principal: "owner" };
  else if (u.includes("/v1/system/health")) body = { cpu_percent: 12.4,
    memory_percent: -1.0, disk_used_percent: 55, disk_free_gb: 40.5,
    gateway_status: "ok", gateway_port: 8993, uptime_seconds: 3600 };
  else if (u.includes("/v1/workbench/bots")) body = { bots: [{ name: "Mia" }] };
  else if (u.includes("/v1/sessions/search")) body = { results: [{ title: "s" }] };
  else if (u.includes("/v1/files/search")) throw new Error("boom");
  else if (u.includes("/v1/memory/search")) body = { results: [{ key: "k" }] };
  return { ok: true, status: 200, text: async () => JSON.stringify(body) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
await A.vaultStatus(); await A.vaultLock(); await A.vaultUnlock();
await A.vaultGeneratePassword(24);
await A.vaultPasswordStrength("Abc123!xyz");
await A.vaultExportMasked();
await A.listVaultEntries({ type: "login", q: "git hub" });
await A.createVaultEntry("login", "GitHub", { username: "u", password: "p" });
await A.getVaultEntry("e 1");
await A.updateVaultEntry("e1", { label: "新名" });
await A.deleteVaultEntry("e1");
await A.accountSettings();
await A.updateAccountSettings({ language: "zh" });
await A.saveTimezone("America/Tijuana");
const gs = await A.globalSearch("Mia", 10);
const hb = await A.healthBar();
const dl = A.desktopDownloadLink();
let v1 = "", v2 = "", v3 = "";
try { await A.createVaultEntry("login", "  ", {}); } catch (e) { v1 = e.code; }
try { await A.saveTimezone(""); } catch (e) { v2 = e.code; }
try { await A.globalSearch("  "); } catch (e) { v3 = e.code; }
console.log(JSON.stringify({ calls, gs, hb, dl, v1, v2, v3 }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    calls = [(c[0], c[1]) for c in data["calls"]]
    expected = [
        ("GET", "/v1/vault/status"),
        ("POST", "/v1/vault/lock"), ("POST", "/v1/vault/unlock"),
        ("POST", "/v1/vault/generate-password"),
        ("POST", "/v1/vault/strength"),
        ("GET", "/v1/vault/export"),
        ("GET", "/v1/vault/entries?type=login&q=git%20hub"),
        ("POST", "/v1/vault/entries"),
        ("GET", "/v1/vault/entries/e%201"),
        ("PATCH", "/v1/vault/entries/e1"),
        ("DELETE", "/v1/vault/entries/e1"),
        ("GET", "/v1/me/settings"),
        ("PUT", "/v1/me/settings"),
        # fe25: searchBots/searchSessions 内部化，经 globalSearch("Mia")
        ("GET", "/v1/workbench/bots?q=Mia"),
        ("GET", "/v1/sessions/search?q=Mia&limit=10"),
        ("GET", "/v1/system/health"),
    ]
    for item in expected:
        assert item in calls, (item, calls)
    bodies = {(c[0], c[1]): c[2] for c in data["calls"]}
    assert bodies[("POST", "/v1/vault/generate-password")] == {"length": 24}
    assert bodies[("POST", "/v1/vault/entries")] == {
        "type": "login", "label": "GitHub",
        "fields": {"username": "u", "password": "p"}}
    tz_bodies = [c[2] for c in data["calls"]
                 if c[0] == "PUT" and c[1] == "/v1/me/settings"]
    assert tz_bodies == [{"language": "zh"}, {"timezone": "America/Tijuana"}]
    # 全局搜索：文件源失败明示进 errors，其余三源真结果不冒充
    gs = data["gs"]
    assert [b["name"] for b in gs["bots"]] == ["Mia"]
    assert len(gs["sessions"]) == 1 and len(gs["memory"]) == 1
    assert gs["files"] == [] and "files" in gs["errors"]
    # 健康条：-1 哨兵映射 null，绝不当真值
    hb = data["hb"]
    assert hb["cpuPercent"] == 12.4 and hb["memoryPercent"] is None
    assert hb["gatewayStatus"] == "ok" and hb["gatewayPort"] == 8993
    # ci-da: 同 client_split，公开仓 jarvis releases 列表页（无 /latest）。
    assert data["dl"]["url"] == \
        "https://github.com/yhd952700-prog/jarvis/releases"
    assert data["v1"] == data["v2"] == data["v3"] == "validation_error"


# pages35e 可操作：写动作在页面真触发（adapter 单接缝、危险确认、失败诚实）
P35E_WRITE_OPS = [
    "createReminder", "deleteReminder",
    "setRoutineEnabled", "runRoutine", "skipNextRoutine", "deleteRoutine",
    "setRoutinesPauseAll",
    "listNotifications", "ackNotification", "ackAllNotifications",
    "deleteNotification", "listInbox", "markInboxRead",
    "submitFeedback", "closeSupportTicket",
    "backupRunNow", "backupRestoreLatest", "saveTimezone",
    "governancePause", "governanceResume", "governanceEmergencyStop",
    "governanceEmergencyStopClear", "setSkillEnabled",
    "searchMemory", "searchKnowledge", "searchFiles",
    "deleteMemoryEntry", "deleteKnowledgeDocument",
    "createSharedThread", "sendSharedThreadMessage",
    "vaultLock", "revokeConnection",
]


def test_index_pages35e_operable_card_wiring():
    assert "p35eCardHTML" not in SURFACE and "p35OpsSnapshot" in INDEX
    assert "p35OpsAction" in INDEX and "日常操作" in SURFACE and "通知、反馈、备份、治理与连接" in SURFACE
    for name in P35E_WRITE_OPS:
        assert name in INDEX, name  # 页面真触发，不再只接 adapter
    for label in ("日常操作", "新建提醒", "手动跑", "全部确认", "提交反馈",
                  "立即备份", "恢复最近备份", "同步时区", "紧急停止",
                  "锁定保险库", "撤销连接", "还没连接后端：下面的按钮点了会明说未连接"):
        assert label in SURFACE, label
    # 单接缝：index 零后端路径
    assert PAGE.count("/v1/") == 1 and 'navigator.serviceWorker.register("/v1/push/sw.js"' in PAGE
    # 危险动作二次确认文案在位（删除/撤销/恢复/急停）
    for msg in ("删除例行", "删除提醒", "撤销连接", "再次确认：真的恢复最近备份",
                "再次确认：真的紧急停止", "风险档位"):
        assert msg in SURFACE, msg


def test_pages35e_actions_behavior_via_node_harness(tmp_path):
    snippet = _p35_snippet(include_f=False)
    harness = tmp_path / "p35e_harness.mjs"
    harness.write_text(
        """
let LIVE = false;
let confirmQueue = [];
let calls = [];
globalThis.window = globalThis;
const JCOPY={offlineNoFakeSuccess:"还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",offlineManageUnavailable:"未连接后端，该管理操作不可用（演示模式不执行）",offlineNotExecuted:"未连接后端，未执行。",opFailedNoFake:"操作失败（未假装成功）：",statusReadFailed:"状态读取失败（后端未返回）",offlineNumbersNotReal:"未连接后端，数字不是真数据",createFirstEmployee:"先创建第一位员工",vaultEntrySpace:"保险库条目归属空间",approvalAskRisky:"重要动作先经你批准",loadingBackend:"正在从后端读取…"};globalThis.JarvisClean={copy:JCOPY};
globalThis.renderSettings = () => {};
// 确认框已全换页内 inlineConfirm（原生 confirm 退役），桩同队列语义
globalThis.inlineConfirm = async () => confirmQueue.length ? confirmQueue.shift() : false;
globalThis.state = { companies: [], curCompanyId: "" };
globalThis.document = { body: { classList: { contains: () => false } },
  querySelector: (sel) => (sel === ".app" || sel === "#phone")
    ? { querySelector: () => null } : null,
  querySelectorAll: () => [] };
globalThis.uiSet = { timezone: "Asia/Shanghai" };
globalThis.detectedTZ = () => "UTC";
globalThis.esc = (s) => String(s || "");
window.JarvisAdapter = {
  errorText: (e) => (e.message || String(e)) + (e.code ? "(" + e.code + ")" : ""),
  deleteReminder: async (id) => { calls.push(["deleteReminder", id]); return {}; },
  setSkillEnabled: async (id, en, body) => { calls.push(["setSkillEnabled", id, en, body]); return {}; },
  governanceEmergencyStop: async (r) => { calls.push(["estop", r]); return {}; },
  backupRestoreLatest: async () => { const e = new Error("boom"); e.code = "restore_failed"; throw e; },
  listReminders: async () => ({ reminders: [] }),
  listSkills: async () => ({ skills: [], total: 0 }),
  governanceStatus: async () => ({}),
  backupStatus: async () => ({}),
};
""" + snippet + """
const out = {};
// 原型模式：不执行、不假成功
p35eState.lists.reminders = [{ id: "r1", title: "开会" }];
confirmQueue = [true];
await p35eAct("reminders-delete", 0);
out.protoCalls = calls.length;
out.protoText = p35eState.text;
LIVE = true;
// 取消确认：不调用后端
confirmQueue = [false];
await p35eAct("reminders-delete", 0);
out.cancelCalls = calls.length;
// 确认删除：真调用
confirmQueue = [true];
await p35eAct("reminders-delete", 0);
out.deleteCalls = calls.filter(c => c[0] === "deleteReminder");
// 高危技能启用：确认后带 confirm+acknowledge_risk
p35eState.lists.skills = [{ id: "s1", name: "危险技能", enabled: false, risk: "high" }];
confirmQueue = [true];
await p35eAct("skills-toggle", 0);
out.skillCalls = calls.filter(c => c[0] === "setSkillEnabled");
// 急停双确认：只确认一次不执行
confirmQueue = [true, false];
await p35eDo("gov-estop");
out.estopAfterOneConfirm = calls.filter(c => c[0] === "estop").length;
confirmQueue = [true, true];
await p35eDo("gov-estop");
out.estopAfterDoubleConfirm = calls.filter(c => c[0] === "estop").length;
// 恢复备份失败：诚实报错不假成功
confirmQueue = [true, true];
await p35eDo("backup-restore");
out.restoreFailText = p35eState.text;
console.log(JSON.stringify(out));
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["node", str(harness)], capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    assert out["protoCalls"] == 0 and "未执行" in out["protoText"]
    assert out["cancelCalls"] == 0
    assert out["deleteCalls"] == [["deleteReminder", "r1"]]
    assert out["skillCalls"] == [[
        "setSkillEnabled", "s1", True,
        {"confirm": True, "acknowledge_risk": "high"},
    ]]
    assert out["estopAfterOneConfirm"] == 0
    assert out["estopAfterDoubleConfirm"] == 1
    assert "失败" in out["restoreFailText"]
    assert "restore_failed" in out["restoreFailText"]
    assert "已恢复" not in out["restoreFailText"]


P35F_OPS = [
    "createRoutine", "updateRoutine", "routineRuns", "checkVerificationItem",
    "handoffSharedThread", "bindSkill", "unbindSkill", "importSkill",
    "addHostAllowlist", "deleteHostAllowlist", "rollbackHostAllowlist",
    "opsLock", "opsUnlock", "setEmployeeBudget", "opsControl",
    "governanceClaims", "grantTool", "revokeTool",
    "getSelfModProposal", "selfModConfirmTest", "selfModRunOnCopy",
    "selfModConfirmPromote", "selfModFinalize", "selfModRollback",
    "downloadMyDataZip", "downloadOpsLedger", "myDataExport", "exportChat",
    "exportMemory", "deleteMyDataPreview", "deleteMyDataConfirm",
    "vaultUnlock", "createVaultEntry", "deleteVaultEntry",
    "vaultGeneratePassword", "vaultPasswordStrength", "vaultExportMasked",
    "backupExportBundle", "setConnectionVisibleBots", "connectionDetail",
    "startConnectionOAuth", "connectNotion", "connectSlack",
    "connectWordpress", "setSupportTicketStatus", "globalSearch",
    "healthBar", "dashboardActivity", "alertRules",
    "pendingPolicyApprovals", "productionPreflight", "systemMetrics",
    "memoryLayers", "listSkillBindings", "opsLockStatus", "opsUnitCost",
    "opsBalanceAlerts", "opsTokenWeekly", "hostAllowlist",
    "hostAllowlistVersions", "listSelfModProposals", "listVaultEntries",
    "verificationChecklist",
]


def test_index_pages35f_operable2_card_wiring():
    assert "p35fCardHTML" not in SURFACE and "高级操作" in SURFACE and "白名单、自改审查、我的数据与连接表单" in SURFACE
    for name in P35F_OPS:
        assert name in INDEX, name  # 页面真触发
    for label in ("高级操作", "新建例行", "逐条打勾", "交接", "导入技能",
                  "主机命令白名单", "锁定操作台", "自改批准链", "下载ZIP",
                  "删除我的数据", "解锁保险库", "生成强密码", "连接 Notion",
                  "全局搜索", "常驻轮询", "自动同步到后端"):
        assert label in SURFACE, label
    assert PAGE.count("/v1/") == 1 and 'navigator.serviceWorker.register("/v1/push/sw.js"' in PAGE  # 单接缝
    # 危险动作确认文案 + 凭据不留存口径
    for msg in ("再次确认：真的合入", "再次确认：真的回滚",
                "打字「删除我的数据」", "只发后端", "不显示假成功"):
        assert msg in SURFACE, msg
    # adapter:下载面/导入/白名单删除查询参数契约
    for frag in ("downloadMyDataZip", "downloadOpsLedger", "importSkill",
                 "?confirm=", "content-disposition"):
        assert frag in ADAPTER, frag


def test_pages35f_actions_behavior_via_node_harness(tmp_path):
    snippet = _p35_snippet(include_f=True)
    harness = tmp_path / "p35f_harness.mjs"
    harness.write_text(
        """
let LIVE = false;
let confirmQueue = [];
let calls = [];
globalThis.window = globalThis;
const JCOPY={offlineNoFakeSuccess:"还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",offlineManageUnavailable:"未连接后端，该管理操作不可用（演示模式不执行）",offlineNotExecuted:"未连接后端，未执行。",opFailedNoFake:"操作失败（未假装成功）：",statusReadFailed:"状态读取失败（后端未返回）",offlineNumbersNotReal:"未连接后端，数字不是真数据",createFirstEmployee:"先创建第一位员工",vaultEntrySpace:"保险库条目归属空间",approvalAskRisky:"重要动作先经你批准",loadingBackend:"正在从后端读取…"};globalThis.JarvisClean={copy:JCOPY};
globalThis.renderSettings = () => {};
// 确认框已全换页内 inlineConfirm（原生 confirm 退役），桩同队列语义
globalThis.inlineConfirm = async () => confirmQueue.length ? confirmQueue.shift() : false;
globalThis.state = { companies: [], curCompanyId: "" };
// 密钥现走 island bridge payload 瞬态传入 p35OpsAction，动作后即清
let mobileSideUnused = false;
let mobileSide = false;
globalThis.document = {
  body: { classList: { contains: (c) => c === "mobile" && mobileSide } },
  querySelector: (sel) => (sel === ".app" || sel === "#phone")
      ? { querySelector: () => null } : null,
  querySelectorAll: () => [] };
// 搜索历史存储助手非本测对象（global-search 未在此实跑），桩之
globalThis.lsLoadJSON = () => null;
globalThis.lsSaveJSON = () => true;
globalThis._isObj = (v) => !!v && typeof v === "object" && !Array.isArray(v);
globalThis._strArr = (v) => Array.isArray(v) ? v.filter(x => typeof x === "string") : [];
globalThis.localStorage = { _d: {}, getItem(k){return this._d[k]||null},
  setItem(k,v){this._d[k]=v} };
globalThis.location = { origin: "http://x", pathname: "/ui2/" };
globalThis.uiSet = { timezone: "UTC" };
globalThis.detectedTZ = () => "UTC";
globalThis.esc = (s) => String(s || "");
const rec = (name, ret) => async (...a) => { calls.push([name, ...a]); return ret || {}; };
window.JarvisAdapter = {
  errorText: (e) => (e.message || String(e)) + (e.code ? "(" + e.code + ")" : ""),
  createRoutine: rec("createRoutine"), listRoutines: async () => ({ routines: [] }),
  addHostAllowlist: rec("addHostAllowlist"),
  hostAllowlist: async () => ({ entries: [] }),
  hostAllowlistVersions: async () => ({ versions: [] }),
  deleteMyDataConfirm: rec("deleteMyDataConfirm"),
  selfModConfirmTest: async (id) => { calls.push(["confirmTest", id]); return { test_token: "tok-test" }; },
  selfModRunOnCopy: rec("runOnCopy", { status: "tested" }),
  listSelfModProposals: async () => ({ proposals: [] }),
  createVaultEntry: rec("createVaultEntry"),
  listVaultEntries: async () => ({ entries: [], total: 0 }),
  checkVerificationItem: rec("checkItem"),
  verificationChecklist: async () => ({ items: [], summary: { total: 0, passed: 0, pending: 0, failed: 0 } }),
};
""" + snippet + """
const out = {};
// 原型模式不执行
p35eState.forms.routineName = "晨报"; p35eState.forms.routineAction = "汇总";
await p35fDo("routine-create");
out.protoCalls = calls.length; out.protoText = p35eState.text;
LIVE = true;
// 例行新建真调用且字段契约正确
await p35fDo("routine-create");
out.routineCalls = calls.filter(c => c[0] === "createRoutine");
// 白名单新增:取消确认不调用,确认带 confirm=true
p35eState.forms.allowId = "git-status"; p35eState.forms.allowProgram = "git";
p35eState.forms.allowSubs = "status,pull";
confirmQueue = [false]; await p35fDo("allowlist-add");
out.allowAfterCancel = calls.filter(c => c[0] === "addHostAllowlist").length;
confirmQueue = [true]; await p35fDo("allowlist-add");
out.allowCalls = calls.filter(c => c[0] === "addHostAllowlist");
// 我的数据删除:未打字不执行;打字但只确认一次不执行;双确认执行
confirmQueue = [true, true]; await p35fDo("mydata-delete");
out.delNoType = calls.filter(c => c[0] === "deleteMyDataConfirm").length;
p35eState.forms.mydataDeleteType = "删除我的数据";
confirmQueue = [true, false]; await p35fDo("mydata-delete");
out.delOneConfirm = calls.filter(c => c[0] === "deleteMyDataConfirm").length;
confirmQueue = [true, true]; await p35fDo("mydata-delete");
out.delDouble = calls.filter(c => c[0] === "deleteMyDataConfirm").length;
// 自改链:confirm-test 令牌链式传给 run-on-copy,不显示在文案
p35eState.lists.selfmod = [{ id: "p1", title: "改标题", status: "proposed" }];
confirmQueue = [true]; await p35fAct("selfmod-test", 0);
out.selfmodCalls = calls.filter(c => ["confirmTest", "runOnCopy"].includes(c[0]));
out.selfmodTextHasToken = p35eState.text.includes("tok-test");
// W1: 保险库新增/连接已迁内页，p35 不再受理 vault 动作
await window.p35OpsAction({ act: "fdo", kind: "vault-entry-add",
  forms: { vaultLabel: "邮箱", vaultUser: "u1" },
  secrets: { vaultEntryPw: "s3cret-value" }, file: null });
out.transientCleared = Object.keys(p35fTransient.secrets).length === 0;
out.vaultCalls = calls.filter(c => c[0] === "createVaultEntry");
out.formsHasSecret = JSON.stringify(p35eState.forms).includes("s3cret-value");
// 验证打勾:确认后真调用
p35eState.forms.verRunId = "run-1";
p35eState.lists.verItems = [{ id: "i1", title: "构建", status: "pending" }];
confirmQueue = [true]; await p35fAct("verItems-check", 0);
out.checkCalls = calls.filter(c => c[0] === "checkItem");
// 两端归属选框：桌面(.app)/手机(#phone)均无选框时同为空归属，不串端
out.ownDesktop = ownFromPick("vault-conn-space");
mobileSide = true;
out.ownMobile = ownFromPick("vault-conn-space");
console.log(JSON.stringify(out));
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["node", str(harness)], capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    assert out["protoCalls"] == 0 and "未执行" in out["protoText"]
    assert out["routineCalls"][0][1]["trigger_type"] == "schedule"
    assert out["routineCalls"][0][1]["action_kind"] == "chat_message"
    assert out["allowAfterCancel"] == 0
    assert out["allowCalls"][0][1]["confirm"] is True
    assert out["allowCalls"][0][1]["subcommands"] == ["status", "pull"]
    assert out["delNoType"] == 0 and out["delOneConfirm"] == 0
    assert out["delDouble"] == 1
    assert out["selfmodCalls"] == [["confirmTest", "p1"],
                                   ["runOnCopy", "p1", {"token": "tok-test"}]]
    assert out["selfmodTextHasToken"] is False
    assert out["vaultCalls"] == []  # W1: p35 不再新增保险库条目
    assert out["formsHasSecret"] is False
    assert out["transientCleared"] is True
    assert out["checkCalls"] == [["checkItem", "run-1", "i1", "工作台人工确认"]]
    assert out["ownDesktop"] == {"spaceId": "", "companyId": ""}
    assert out["ownMobile"] == {"spaceId": "", "companyId": ""}


def test_vault_inner_tools_secret_not_retained_via_node_harness(tmp_path):
    """W1 保险库整合：原 p35 秘密不留存覆盖迁内页路径——强度只发
    不存、生成一次显示+清除、连接凭据只进 adapter 调用、锁定确认
    后才触发；快照 msg/gen 之外不留秘密。"""
    seg = _segment("/*模块7 保险库", "window.JarvisVault=api;") \
        + "window.JarvisVault=api;\n})();\n"
    harness = tmp_path / "vault_inner_harness.mjs"
    harness.write_text(
        """
let calls = [], confirmQueue = [], lastSnap = null;
globalThis.window = globalThis;
const JCOPY={offlineNoFakeSuccess:"还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",offlineManageUnavailable:"未连接后端，该管理操作不可用（演示模式不执行）",offlineNotExecuted:"未连接后端，未执行。",opFailedNoFake:"操作失败（未假装成功）：",statusReadFailed:"状态读取失败（后端未返回）",offlineNumbersNotReal:"未连接后端，数字不是真数据",createFirstEmployee:"先创建第一位员工",vaultEntrySpace:"保险库条目归属空间",approvalAskRisky:"重要动作先经你批准",loadingBackend:"正在从后端读取…"};globalThis.JarvisClean={copy:JCOPY};
globalThis.document = { body: { classList: { contains: () => false } } };
globalThis.toast = () => {};
globalThis.closeModal = () => {};
globalThis.jcOpenModal = () => {};
globalThis.inlineConfirm = async () =>
  confirmQueue.length ? confirmQueue.shift() : false;
globalThis.curSpaceId = () => undefined;
globalThis.ownFromPick = () => ({ spaceId: "", companyId: "" });
globalThis.ownBody = (o) => ({ space_id: o.spaceId, company_id: null });
globalThis.ownLabel = () => "所有空间都能用（未隔离）";
globalThis.jcOwnPickSnap = (cls, _c, label) =>
  ({ cls, label, selected: "", options: [] });
globalThis.__jcOrgStage = () =>
  ({ renderVault: (_id, snap) => { if (snap) lastSnap = snap; } });
const rec = (name, ret) => async (...a) => {
  calls.push([name, ...a]); return ret || {}; };
window.JarvisAdapter = {
  live: true, errorText: (e) => String(e && e.message || e),
  vaultStatus: async () => ({ locked: false, total: 1,
    os_keyring: { available: true, backend: "keyring" } }),
  securityOverview: async () => ({ vault: { summary:
    { entries: 3, space_isolated: 2, global_legacy: 1 } } }),
  listVaultEntries: async () => ({ entries: [], total: 0,
    corrupt_entry_ids: ["c1", "c2"] }),
  vaultPasswordStrength: rec("strength", { score: 2 }),
  vaultGeneratePassword: rec("generate",
    { password: "gen-secret", strength: { score: 4 } }),
  connectNotion: rec("connectNotion"),
  vaultLock: rec("vaultLock"), vaultUnlock: rec("vaultUnlock"),
};
""" + seg + """
const flush = async () => { for (let i = 0; i < 8; i++) await null; };
const out = {};
window.JarvisVault.open(); await flush();
out.keyring = lastSnap.keyring; out.posture = lastSnap.posture;
out.corruptIds = lastSnap.corruptIds;
await window.__jcVaultAct("strength", "", { vaultStrengthPw: "pw-secret" });
await flush();
out.strengthCalls = calls.filter(c => c[0] === "strength");
out.msgHasPw = lastSnap.msg.includes("pw-secret");
await window.__jcVaultAct("generate", "", {}); await flush();
out.genShown = lastSnap.genShown; out.genStrength = lastSnap.genStrength;
await window.__jcVaultAct("gen-clear", "", {}); await flush();
out.genAfterClear = lastSnap.genShown;
confirmQueue = [true];
await window.__jcVaultAct("conn-notion", "", { notionToken: "tok-secret" });
await flush();
out.connCalls = calls.filter(c => c[0] === "connectNotion");
out.msgHasTok = lastSnap.msg.includes("tok-secret");
confirmQueue = [false];
await window.__jcVaultAct("lock", "", {}); await flush();
out.lockAfterCancel = calls.filter(c => c[0] === "vaultLock").length;
confirmQueue = [true];
await window.__jcVaultAct("lock", "", {}); await flush();
out.lockAfterConfirm = calls.filter(c => c[0] === "vaultLock").length;
console.log(JSON.stringify(out));
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["node", str(harness)], capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    assert "系统钥匙串保管" in out["keyring"]
    assert "保险库条目 3" in out["posture"] and "未隔离旧条目 1" in out["posture"]
    assert out["corruptIds"] == ["c1", "c2"]
    assert out["strengthCalls"] == [["strength", "pw-secret"]]
    assert out["msgHasPw"] is False
    assert out["genShown"] == "gen-secret" and "4" in out["genStrength"]
    assert out["genAfterClear"] == ""
    assert out["connCalls"][0][1]["token"] == "tok-secret"
    assert out["msgHasTok"] is False
    assert out["lockAfterCancel"] == 0 and out["lockAfterConfirm"] == 1
