"""pages35 核销补接契约：adapter 五组接线 + 设置小卡 + 35 页计数对账。

后端路由均为既有 /v1 面（routines/reminders/inbox/a2a/governance/
verification），本轮只补 2.0 adapter 接线，不删旧 API。
Node harness 用 mock fetch 实跑 adapter，断言路径/方法/校验，
不连真实后端、不编造成功。
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADAPTER = (ROOT / "ui2-workbench" / "adapter.js").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
REGISTRY = (ROOT / "console-src" / "src" / "pages" / "registry.ts").read_text(encoding="utf-8")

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


def test_registry_still_35_routes_and_39_page_files():
    ids = re.findall(r'\{id:"([^"]+)"', REGISTRY)
    assert len(ids) == 35, ids
    pages = sorted((ROOT / "console-src" / "src" / "pages").glob("*.tsx"))
    assert len(pages) == 39


def test_adapter_exports_pages35_wiring():
    for name in NEW_EXPORTS:
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name


def test_index_small_card_uses_adapter_only_no_backend_paths():
    assert "p35CardHTML" in INDEX and "p35Load" in INDEX
    for label in ("例行程序", "提醒", "收件箱与通知", "治理状态", "验证交付清单"):
        assert label in INDEX, label
    # 单接缝纪律：页面不写后端路径
    assert "/v1/routines" not in INDEX
    assert "/v1/governance" not in INDEX
    assert "/v1/verification" not in INDEX


def test_adapter_calls_real_backend_paths_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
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
        ["node", str(harness), str(ROOT / "ui2-workbench" / "adapter.js")],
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
        ("POST", "/v1/a2a/notifications/ack-all"),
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
    "listSkills", "skillLibraryCatalog", "skillLibraryCategories",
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
    assert len(NEW_EXPORTS_B) == 33
    for name in NEW_EXPORTS_B:
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name


def test_index_pages35b_card_uses_adapter_only_no_backend_paths():
    assert "p35bCardHTML" in INDEX and "p35bLoad" in INDEX
    for label in ("能力中心", "记忆", "知识中心", "文件", "关于与隐私", "系统状态"):
        assert label in INDEX, label
    for path in ("/v1/skills", "/v1/memory", "/v1/knowledge", "/v1/files",
                 "/v1/about", "/v1/system", "/v1/identity", "/v1/plugins"):
        assert path not in INDEX, path


def test_adapter_pages35b_calls_real_backend_paths_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness_b.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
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
await A.skillLibraryCatalog();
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
        ["node", str(harness), str(ROOT / "ui2-workbench" / "adapter.js")],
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
