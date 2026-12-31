"""技能草稿 UI 契约：adapter 单接缝 + index 渲染钩子 + 队列预览。

adapter 草稿方法走既有后端（草稿队列/技能页决定/审批中心
allow-once·deny 决定漏斗），审批卡按 ref_id 合并校验/风险；
blocked 映射不可批。index 零 /v1/ 路径，原型明示未连接。
Node harness mock fetch 实跑 adapter，不连真实后端。
后端队列 content_preview 由 test_skill_draft_chain HTTP 面覆盖。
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



def test_adapter_exports_draft_methods():
    for name in ("listSkillDrafts", "decideSkillDraft",
                 "listSkillDraftApprovals", "decideSkillDraftApproval"):
        assert f"function {name}(" in ADAPTER, name
        assert f"{name}: {name}" in ADAPTER, name
    assert '"/v1/skills/learn/drafts"' in ADAPTER
    assert '"/v1/approvals-center?status=pending&kind=skill_draft"' in ADAPTER
    assert '"/allow-once"' in ADAPTER and '"/deny"' in ADAPTER


def test_index_draft_ui_wired_single_seam():
    for hook in ("draftSnapshot", "liveLoadDrafts", "liveDecideDraft",
                 "liveDecideDraftApproval", "listSkillDraftApprovals",
                 "技能草稿待审", "待审草稿", "不可批", "草稿内容",
                 "校验通过", "风险命中",
                 # review 字段展示（队列与审批卡共用 draftMetaLine）
                 "draftReviewLine", "工作流运行复盘", "目标复盘",
                 "队员任务复盘", "reviewSourceKind", "reviewOutcome"):
        assert hook in SURFACE, hook
    # 懒 chunk 内五岛真接线直调后端（batch15 口径），不再是零
    # /v1/；逐字枚举现行路径集，新增后端路径进 chunk 必须同批
    # 登记，不许静默扩面。
    assert collections.Counter(re.findall(
        r"/v1/[A-Za-z0-9_./${}?=&-]*", SECONDARY)) == {
        "/v1/channels/": 4, "/v1/memory/entries/": 2,
        "/v1/skills/": 2, "/v1/skills/approvals/": 2,
        "/v1/memory/entries?limit=100&q=": 1,
        "/v1/memory/entries": 1, "/v1/channels": 1,
        "/v1/skills": 1, "/v1/text-tools/catalog": 1,
        "/v1/text-tools/run/": 1}
    # 单接缝纪律：页面零后端路径（剥内嵌 adapter 段，SW 注册除外）
    _code = _page_code(INDEX)
    assert _code.count("/v1/") == _code.count(
        'serviceWorker.register("/v1/push/sw.js"') >= 1
    # 原型明示未连接，不摆假草稿
    assert "还没连接后端，连接后在这里审核员工自写的技能草稿。" in SURFACE
    # blocked 禁用批准（宿主快照 blocked/busy + island disabled 等强）；
    # 批准后进技能列表（approved 网格卡）
    assert "blocked:!!d.blocked" in INDEX
    assert "busy:!!liveDrafts.busyId" in INDEX
    _skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
        encoding="utf-8")
    assert "disabled={it.blocked || it.busy}" in _skills
    assert "draftSectionHTML" not in SURFACE
    # 草稿加载/处置重渲钩子必须有定义（fe17 visual 实拍 pageerror 回归）
    assert "function _draftRender()" in INDEX
    assert INDEX.count("_draftRender()") >= 6
    assert "liveDrafts.approved" in INDEX and "自写技能" in SURFACE


def test_adapter_draft_contract_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
const draft = (id, name, meta) => ({ id, name, description: name + "说明",
  enabled: false, content_preview: "做法正文 " + id, content_truncated: false,
  metadata: Object.assign({ origin: "skill_learn", status: "draft",
    grade: "A", validation_status: "passed", risk_findings: [] }, meta) });
globalThis.fetch = async (url, opts = {}) => {
  const u = String(url);
  const body = opts.body ? JSON.parse(opts.body) : null;
  calls.push([opts.method || "GET", u, body]);
  let status = 200, payload = { ok: true };
  if (u.includes("local-session")) {
    payload = { access_token: "tok", principal: "hughes" };
  } else if (u.endsWith("/v1/skills/learn/drafts")) {
    payload = { drafts: [
      draft("sk-1", "经验：对账", { approval_id: "ap-1", task_id: "t1",
        review_source_kind: "workflow_run", review_source_id: "run-1",
        review_outcome: "failed", review_employee_id: "employee-1",
        review_occurred_at: "2026-12-16T10:00:00+00:00",
        review_definition_id: "def-1",
        review_completed_step_count: 1, review_failed_step_count: 2 }),
      draft("sk-2", "经验：危险", { grade: "D",
        validation_status: "blocked", risk_findings: ["pipe-to-shell"] }),
    ] };
  } else if (u.includes("/v1/approvals-center?")) {
    payload = { groups: [{ kind: "skill_draft", approvals: [
      { approval_id: "ap-1", kind: "skill_draft", ref_id: "sk-1",
        title: "Skill 草稿待审：经验：对账", reason: "分级 A",
        impact: "批准后默认可用", status: "pending", can_decide: true },
    ] }], total: 1 };
  } else if (u.endsWith("/allow-once") || u.endsWith("/deny") ||
             u.endsWith("/approve") || u.endsWith("/reject")) {
    payload = { approval: { approval_id: "ap-1", status: "approved" } };
  }
  return { ok: status < 300, status,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const drafts = await A.listSkillDrafts();
const cards = await A.listSkillDraftApprovals();
await A.decideSkillDraftApproval("ap-1", true);
await A.decideSkillDraft("sk-2", false);
console.log(JSON.stringify({ calls, drafts, cards }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    drafts = {d["id"]: d for d in data["drafts"]}
    assert drafts["sk-1"]["blocked"] is False
    assert drafts["sk-1"]["validationStatus"] == "passed"
    # review 字段映射（复盘来源/结局/员工/时间/成败计数）
    assert drafts["sk-1"]["reviewSourceKind"] == "workflow_run"
    assert drafts["sk-1"]["reviewSourceId"] == "run-1"
    assert drafts["sk-1"]["reviewOutcome"] == "failed"
    assert drafts["sk-1"]["reviewEmployeeId"] == "employee-1"
    assert drafts["sk-1"]["reviewCompletedCount"] == 1
    assert drafts["sk-1"]["reviewFailedCount"] == 2
    assert drafts["sk-2"]["reviewSourceKind"] == ""
    assert drafts["sk-1"]["contentPreview"] == "做法正文 sk-1"
    # D 级 + 风险命中 = blocked 不可批
    assert drafts["sk-2"]["blocked"] is True
    assert drafts["sk-2"]["riskFindings"] == ["pipe-to-shell"]
    # 审批卡合并草稿校验/风险（按 ref_id）
    assert len(data["cards"]) == 1
    card = data["cards"][0]
    assert card["kind"] == "skill_draft" and card["canDecide"] is True
    assert card["draft"]["name"] == "经验：对账"
    assert card["draft"]["grade"] == "A"
    urls = [(m, u) for m, u, _b in data["calls"]]
    assert ("POST", "/v1/approvals-center/ap-1/allow-once") in urls
    assert ("POST", "/v1/skills/learn/sk-2/reject") in urls
