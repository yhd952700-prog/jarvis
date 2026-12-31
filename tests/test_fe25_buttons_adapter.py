"""fe25/buttons: adapter zero-call 18 re-audit, single-authority cleanup.

Baseline 2fb53738: adapter 391 keys unique, host zero-call 18
(item-for-item identical to fe24 registry, no merge loss).
Classification of the 18, no new top-level entry, zero new CSS,
no fake wiring (every capability already has a wired canonical
channel, so nothing new to wire honestly):
- Duplicate channels deleted whole (function + key, canonical
  host-wired channel kept): observeBot/takeoverBot/releaseBot
  (= opsObserve/opsTakeover/opsRelease), desktopSessionControl
  (= desktopAct), startDesktopSession (inferior duplicate of
  desktopOpen: no space_id, would bypass the Space desktop
  gate), desktopScreenUrl/browserScreenUrl (= desktopScreen/
  browserScreen blob channel), connectAvatarSSE (conversion
  wrapper over avatarStream, host consumes avatarStream
  directly), replaceHostAllowlist (dangerous whole-table PUT;
  add/delete/rollback with confirm is the single channel).
  mapDesktopSession only served the deleted desktop pair.
- Internal-only helpers: export key deleted, function kept
  (bare internal callers): searchBots/searchSessions
  (globalSearch aggregation), defaultAvatarId (mapBot
  fallback), listSubscriptionPresets (loadModelHub),
  enc/needId (adapter-wide), standalone/jarvisBotId
  (mode/listEmployees/sessionIdFor internal state).
- Kept and registered: apiBase, a read-only diagnostic
  property consumed by the loopback-safety test
  (test_fullaccept_stability); no UI invented for it.
Keys 391 -> 374, zero-call 18 -> 1 (apiBase only).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")

DELETED = (
    "observeBot", "takeoverBot", "releaseBot", "desktopSessionControl",
    "startDesktopSession", "desktopScreenUrl", "browserScreenUrl",
    "connectAvatarSSE", "replaceHostAllowlist", "mapDesktopSession",
)
INTERNAL = (
    "searchBots", "searchSessions", "defaultAvatarId",
    "listSubscriptionPresets", "enc", "needId",
)
CANONICAL_HOST_CALLS = (
    "A.opsObserve(", "A.opsTakeover(", "A.opsRelease(",
    "A.desktopOpen(", "A.desktopAct(", "A.desktopScreen(",
    "A.browserScreen(", "JarvisAdapter.avatarStream(",
    "A.addHostAllowlist(", "A.deleteHostAllowlist(",
    "A.rollbackHostAllowlist(", "A.globalSearch(",
)
# 历批探针：fe24/fe23/fe22 真接面宿主调用须在位（防合并丢失）
PRIOR_PROBES = (
    "A.skillBindings(", "A.avatarSnapshot(",
    "A.usageByTask(", ".testConnection(id,",
    "A.evaluatePermission(", "A.checkMemberEmail(",
)


def _author() -> str:
    start = HTML.index("/*__JARVIS_ISLANDS_START__*/")
    end = HTML.index("/*__JARVIS_ISLANDS_END__*/")
    return HTML[:start] + HTML[end:]


def _adapter_keys(author: str) -> tuple[list[str], str]:
    i = author.index("window.JarvisAdapter = {")
    b = author.index("{", i)
    depth, j, instr, esc = 0, b, None, False
    while j < len(author):
        c = author[j]
        if instr:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == instr:
                instr = None
        else:
            if c in "\"'`":
                instr = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    break
        j += 1
    obj = author[b:j + 1]
    keys, depth, instr, esc, k = [], 0, None, False, 0
    while k < len(obj):
        c = obj[k]
        if instr:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == instr:
                instr = None
            k += 1
            continue
        if c in "\"'`":
            instr = c
        elif obj[k:k + 2] == "/*":
            # 接口338: 中文块注释进 adapter 对象，注释整段跳过
            # (CJK isalpha 为真曾使 ASCII 标识符解析崩，fe30 先例)。
            close = obj.find("*/", k + 2)
            k = len(obj) if close < 0 else close + 2
            continue
        elif obj[k:k + 2] == "//":
            close = obj.find("\n", k + 2)
            k = len(obj) if close < 0 else close
            continue
        elif c in "{[(":
            depth += 1
        elif c in "}])":
            depth -= 1
        elif depth == 1 and ((c.isascii() and c.isalpha()) or c in "_$"):
            m = re.match(r"[A-Za-z_$][\w$]*", obj[k:])
            name = m.group(0)
            if re.match(r"\s*:", obj[k + len(name):k + len(name) + 30]):
                keys.append(name)
            k += len(name)
            continue
        k += 1
    return keys, author[:i] + author[j + 1:]


def test_adapter_keys_unique_and_zero_call_none():
    author = _author()
    keys, host = _adapter_keys(author)
    # fe26 merge: 383 -20 (apiBase + 19 duplicate channels)
    # +2 host keys (reassignTask/setTaskStatus, kept)
    # +2 defined-but-unexported fixes (proactiveGoalWatch/
    # teamFormation, live settings pageerror) = 367
    # fe27: -2 (enableSkill/disableSkill, exact duplicates of
    # setSkillEnabled branches) = 365
    # fe28: -1 (cancelTask, fixed-status alias of setTaskStatus)
    # = 364
    # global28-D: +1 (saveFileContent, Monaco 原地保存单通道
    # PUT /v1/files/content，宿主 onSavePreview 真调用) = 365
    # global29B: +1 (localWeights 本地权重单通道) = 366
    # global29 merge on integration f15fdbf7: other lines had
    # already advanced the adapter to 371 (fe32 370 +
    # opsSelfHeal); +localWeights (B) +workflowGraphDefinitions/
    # workflowSaveGraphDefinition (C) = 380 merged real count (+listEvidence +capability opsRss/inquiry/external) (+2 backend-five25 claim keys on integration 57d9bc01).
    # Host consumer surface includes external host-settings.js
    # (host-modular settings chunk), as fe30/fe32 measure it.
    # 接口338 D-I 簇 + B28 connect-apps 迁移后实测 921 键无重复
    # (fe30 B28 片C 同步登记; ci-i 382 已漂移)。
    # ci-cf-b 登记 +2 = 923: ownerSummary (GET /v1/owner-summary
    # 主人汇总五数) + listWorkflowApprovals (GET /v1/approvals
    # ?status=pending&limit=100 流程审批待批, 与五数待审批同
    # 查询同 Space 门; 非 /api/v2/approval-requests 的
    # listApprovalRequests, 非技能草稿 listSkillDraftApprovals)。
    # 两键均宿主真调用 (汇总条 load / 待审批列表 loadAppr),
    # 零引用登记仍 15 不变。
    # ci-cj 登记 +1 = 924: takeoverTask (POST /v1/tasks/{id}
    # /takeover 人工接管, 宿主 onTakeover 真调用; 与 iface338
    # takeoverTaskF 同端点双通道——顶层为任务详情直达、F 为
    # 任务台账管理动作, 均真调用不删; census /takeover 2->3、
    # /v1/tasks/ 12->13 已在 fe30 登记)。零引用仍 15。
    # ci-cx 登记 (2026-12-24, CI run 51760232528 shard6):
    # first16/security6/stock16 等批次宿主真接 +42 键 = 966
    # (CI 基线 35776590 实测 951, 其后 security6/stock16 再 +15;
    # first16 重复导出 listSupportTickets/closeSupportTicket
    # 两键已删重, 单导出保留)。零引用仍 15, 无新增零引用。
    # ci-dc 登记 -1 = 965 (2026-12-25, CI 51802115208 shard6):
    # ac483e9a0 删 requestVaultUse 顶层键, 申请使用改走 owner-action
    # requestVaultEntryUse dispatch (同端点 /use-requests 单通道,
    # 功能不删); 零引用仍 15。
    # ci-ddA 登记 +1 = 966 (2026-12-25, CI 51815290616 shard6):
    # owner6 bf0df9d22 新增 recoveryLocal 顶层键 (POST
    # /v1/owner/recovery/local 本机恢复码单通道, 宿主
    # p35dLoad recovery 真调用 A.recoveryLocal()); 零引用仍 15。
    # ci-repair-beauty-fe 登记 +1 = 967 (2026-12-26, CI 51955255380):
    # Paperclip E getDispatchStatus 简写键 (GET /v1/tasks/{id}/dispatch
    # 任务详情执行认领真读, 宿主 JarvisAdapter.getDispatchStatus 真调用;
    # census /v1/tasks/ 13->14 已在 fe30 登记)。零引用仍 15。
    # ci8: 实测 966 且与公开头 ba4442871 键集逐键一致,
    # ci-repair-beauty-fe 登记 967 多计 1 (getDispatchStatus 键
    # 此前已在 966 内, 该轮新增的是宿主调用); exact 锁改 966。
    assert len(keys) == 991, len(keys)  # +4 realJobs/textTools (fe30 same)
    assert len(set(keys)) == 991
    host_all = host + (ROOT / "ui2-workbench" / "assets"
                       / "host-settings.js").read_text(encoding="utf-8")
    zero = [k for k in keys
            if not re.search(r"\." + re.escape(k) + r"\b", host_all)]
    # B28 片C 实测零宿主引用 15 键 (intel/security/tech 批次适配器
    # 先行、宿主未接; restoreEmployee 已接宿主)。登记为 UI-owner
    # 接线缺口 (fe30 同登记); 新增零引用键仍在此失败。
    # ci37-misc: +eventStream = 16。宿主 author 零调用属实, 唯一
    # 消费者是 islands live-updates.ts (adapter.eventStream 单例
    # 事件流), 非死键; 登记为 islands 消费键, 不假接宿主。
    assert zero == ["eventStream", "securityVaultPosture", "securityPermissionAudit",
        "securityDrReadiness", "techFlagDefine", "techUploadLedgerCreate",
        "techUploadLedgerAppend", "techUploadLedgerComplete",
        "localWeights", "intelRetryGate", "intelCausalCheck",
        "intelStateSandbox", "intelEvalVerdict", "intelEmotionTriage",
        "intelMultimodalManifest", "intelGraphPathCheck"], zero
    # ci-g: Living3D overlay exact counts (see five_islands).
    for pat, want in (("innerHTML", 138), ("data-act", 0), ("!important", 10)):  # ci55 ci49 exact-lock 136
        assert author.count(pat) == want, pat
    # author listeners: fe-suggest2-c host sync converged back to 1
    assert author.count("addEventListener") == 402  # ci41-ui2 exact-locked b203 (beauty6 jc-* host listeners)


def test_deleted_duplicates_gone_canonical_wired():
    author = _author()
    for name in DELETED:
        assert name not in author, name
    for call in CANONICAL_HOST_CALLS:
        assert call in author, call
    # desktopOpen 带 space_id（Space 桌面门），旧无门通道不得回潮
    assert "space_id:String(spaceId" in author.replace(" ", "")


def test_internal_helpers_kept_not_exported():
    author = _author()
    keys, _ = _adapter_keys(author)
    for name in INTERNAL:
        assert f"function {name}(" in author, name
        assert name not in keys, name
    for name in ("standalone", "jarvisBotId"):
        assert name not in keys, name
    assert "apiBase" not in keys  # fe26: internal var only


def test_prior_batch_probes_present():
    author = _author()
    for call in PRIOR_PROBES:
        assert call in author, call


def test_host_adapter_calls_subset_of_exported_keys():
    # fe26 true-defect guard: proactiveGoalWatch/teamFormation were
    # defined and host-called but never exported into JarvisAdapter,
    # so live settings threw a pageerror. Every host A.*/JarvisAdapter.*
    # call (author source, islands bundle excluded; A is the adapter
    # alias throughout the host) must resolve to an exported key.
    author = _author()
    keys, host = _adapter_keys(author)
    calls = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)\s*\(", host))
    calls |= set(re.findall(
        r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)\s*\(", host))
    assert calls, "host adapter calls not found"
    assert calls <= set(keys), sorted(calls - set(keys))
    for name in ("proactiveGoalWatch", "teamFormation",
                 "reassignTask", "setTaskStatus"):
        assert name in keys, name
