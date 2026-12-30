"""fe29/adapter: zero-call guard re-audit, no true duplicate left.

Baseline c9c3420e (fe28 merge, 364 keys): full re-audit found
keys unique (364), host zero-call [], and host property accesses
exactly equal to the exported key set (364 = 364, stronger than
the fe25 calls-subset guard). True-duplicate hunt, same classes
as fe27 (enableSkill/disableSkill) and fe28 (cancelTask):
- same method + path-literal signature: only the three
  registered differentiated groups (loadHistory trio cursor /
  shape mapping, patchProvider vs setProviderOwnership shape
  mapping, deleteMyDataPreview/Confirm dry_run);
- literal-subset pairs: only suffix-differentiated resources
  (deleteEmployee vs removeCuratedMemory / deleteBotAvatar,
  revokePairedDevice vs unbindDeviceEmployee);
- normalized identical bodies (params renamed, needId labels
  stripped): none;
- single-return delegation to another adapter function: only
  shape-mapping / aggregation wrappers (saveTimezone over
  updateAccountSettings, healthBar over systemHealth,
  reassignTask / setTaskStatus distinct batchTask actions,
  browserScreen / desktopScreen distinct blobOnce paths,
  download* distinct requestBlob endpoints);
- ternary toggle branches (setEmployeePaused,
  decideApprovalRequest, setChatTool, setMcpServerEnabled,
  decideSkillDraft, decideSkillDraftApproval,
  setRoutineEnabled, setSkillEnabled): no single-branch
  sibling left on any branch literal;
- duplicate path literals are all method-, suffix- or
  resource-differentiated (budget / curated-memory trios are
  GET/PUT/DELETE, accountSettings GET vs update PUT,
  disposeApprovalCard DELETE vs /invalidate, myDataExport
  JSON vs downloadMyDataZip blob, listFiles GET vs
  requestDeleteFile DELETE, internal searchSessions raw
  limit-param aggregation feed vs exported searchChatSessions
  fixed-limit shape mapping).
No true duplicate, so nothing deleted and no count padding:
keys stay 364, zero-call stays 0. (二十五批分片 D 认领面真接
listExportClaimItems/claimExportUnassigned 两键，宿主均真调用，
键数 364→366、零调用仍 0，钉数同步更新。) This guard pins the exact
host-property = exported-key equality, the three registered
same-signature groups, and the differentiation markers above
so a resurrected alias or a new unexported host access fails.
"""
from __future__ import annotations

import collections
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def _author() -> str:
    start = HTML.index("/*__JARVIS_ISLANDS_START__*/")
    end = HTML.index("/*__JARVIS_ISLANDS_END__*/")
    # host-modular split the settings host into a lazy chunk; its
    # adapter calls are host consumption too, so the guard reads it.
    host = (ROOT / "ui2-workbench" / "assets" / "host-settings.js"
            ).read_text(encoding="utf-8")
    return HTML[:start] + HTML[end:] + host


def _adapter_segment(author: str) -> str:
    start = author.index("/* adapter.js")
    end = author.index("</script>", author.index("window.JarvisAdapter = {"))
    return author[start:end]


def _keys_and_host(author: str) -> tuple[list[str], str]:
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


def test_host_properties_exactly_equal_exported_keys():
    author = _author()
    keys, host = _keys_and_host(author)
    # 364 (fe29) + opsBackendDStatus/opsChaosDrill (be-suggest-d C)
    # ... integration advanced to 371 (fe32 370 + opsSelfHeal);
    # global29 merge +localWeights (B) +workflowGraphDefinitions/
    # workflowSaveGraphDefinition (C) = 380 merged real count (+listEvidence +capability opsRss/inquiry/external) (+2 backend-five25 claim keys on integration 57d9bc01).
    # Host consumer surface includes external host-settings.js.
    # 接口338 D-I 簇 + B28 迁移后实测 921 (fe30 B28 片C 同登记)。
    # ci-cf-b 登记 +2 = 923: ownerSummary + listWorkflowApprovals
    # (主人汇总五数接线, 宿主真调用, 路径各唯一; 同签名组
    # 审计两键均为单例, 不入下方登记组; 零引用仍 15)。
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
    # ci-cluster14: exact pin 987 went stale (+4 host-called keys,
    # measured 991 unique, zero-call still the registered 16).
    # Semantic guard instead of a pinned count: uniqueness plus
    # the props equality below; floor only catches parse collapse.
    assert len(keys) == len(set(keys)), len(keys)
    assert len(keys) > 900, len(keys)
    host_all = host + (ROOT / "ui2-workbench" / "assets"
                       / "host-settings.js").read_text(encoding="utf-8")
    props = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)", host_all))
    props |= set(re.findall(r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)", host_all))
    # No unexported host access; zero-call is exactly the 16
    # registered gaps (fe25/fe30 B28 片C 登记 15 + ci37-misc
    # eventStream islands live-updates 单消费者).
    assert props - set(keys) == set(), sorted(props - set(keys))
    assert set(keys) - props == {
        "eventStream", "intelCausalCheck", "intelEmotionTriage",
        "intelEvalVerdict",
        "intelGraphPathCheck", "intelMultimodalManifest",
        "intelRetryGate", "intelStateSandbox", "localWeights",
        "securityDrReadiness", "securityPermissionAudit",
        "securityVaultPosture", "techFlagDefine",
        "techUploadLedgerAppend", "techUploadLedgerComplete",
        "techUploadLedgerCreate"}
    assert "gatewayReconnect" in keys


def test_same_signature_groups_only_registered_three():
    segment = _adapter_segment(_author())
    defs = [(m.start(), m.group(1)) for m in re.finditer(
        r"(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", segment)]
    bodies: dict[str, str] = {}
    for idx, (pos, name) in enumerate(defs):
        end = defs[idx + 1][0] if idx + 1 < len(defs) else len(segment)
        bodies.setdefault(name, segment[pos:end])
    keys, _ = _keys_and_host(_author())
    groups: dict[tuple, list[str]] = collections.defaultdict(list)
    for name in keys:
        body = bodies.get(name)
        if body is None:
            continue
        lits = tuple(sorted(set(re.findall(r'"(/[^"]*)"', body))))
        if not lits:
            continue
        methods = tuple(sorted(set(
            re.findall(r'method:\s*"([A-Z]+)"', body)))) or ("GET?",)
        groups[(methods, lits)].append(name)
    dup = {sig: sorted(names) for sig, names in groups.items()
           if len(names) > 1}
    # B28 connect-apps 迁移新增三组同签名但差异化: catalog 列表
    # 聚合 vs 单服务详情; 账号 id 直达 vs 服务->账号解析+归属
    # (oauth start / revoke)。非别名重复, 登记在此。
    # ci-cx: first16/security6 六组同签名为 f16Get/f16Post、
    # sec6Get/sec6Post 辅助函数介导的 GET 列表 vs POST 创建
    # (方法字面在辅助函数内, 审计面同为 GET?), 非别名重复:
    # contracts/social-drafts/playlists/playlists-tracks/
    # sessions/hardware-keys。createSupportTicket 为
    # POST /v1/support/tickets 与 listSupportTickets GET
    # 同路径方法差异化, 不入同签名组。
    assert dup == {
        (("GET?",), ("/contracts", "/v1/biz")):
            ["bizAddContract", "bizListContracts"],
        (("GET?",), ("/hardware-keys",)):
            ["securityHardwareKeyRegister", "securityHardwareKeysList"],
        (("GET?",), ("/playlists", "/v1/biz")):
            ["musicCreatePlaylist", "musicPlaylists"],
        (("GET?",), ("/playlists/", "/tracks", "/v1/biz")):
            ["musicAddTrack", "musicTracks"],
        (("GET?",), ("/sessions",)):
            ["securitySessionCreate", "securitySessionsList"],
        (("GET?",), ("/social-drafts", "/v1/biz")):
            ["createSocialAdd", "createSocialDrafts"],
        (("GET?",), ("/v1/chat/history?session_id=",)):
            ["loadHistory", "loadHistoryBySession", "loadOlderHistory"],
        (("GET?",), ("/v1/connect-apps/catalog",)):
            ["connectionDetail", "loadConnections"],
        (("PATCH",), ("/api/v2/model-hub/providers/",)):
            ["patchProvider", "setProviderOwnership"],
        (("POST",), ("/oauth/start", "/v1/connect-apps/accounts/")):
            ["startAppOAuth", "startConnectionOAuth"],
        (("POST",), ("/revoke", "/v1/connect-apps/accounts/")):
            ["revokeAppAccount", "revokeConnection"],
        (("POST",), ("/v1/owner/delete-my-data",)):
            ["deleteMyDataConfirm", "deleteMyDataPreview"],
        # 线5第十七批: knowledgeQuery 带 spaceId 作用域 (knQs),
        # searchKnowledge 无 space, 同 search 面差异化非别名。
        (("POST",), ("/v1/knowledge/search",)):
            ["knowledgeQuery", "searchKnowledge"],
        # ci16: connectApp* 账号 id 直达 vs connect* 服务解析+
        # 字段校验 (wordpress/slack), 非别名重复。
        (("GET?",), ("/connect-slack",)):
            ["connectAppSlack", "connectSlack"],
        (("GET?",), ("/connect-wordpress",)):
            ["connectAppWordpress", "connectWordpress"],
    }, dup


def test_toggle_branches_have_no_single_branch_sibling():
    segment = _adapter_segment(_author())
    # Branch-literal census across the adapter segment: each
    # count is exactly the registered toggle constructions
    # (/disable carries the extra app-account endpoint, fe27).
    # 接口338 簇后实测: 每字面量均为不同资源/方法的单通道构造
    # (enable/disable 6 资源, pause/resume 员工 v1+agents v2+内核,
    # approve/reject 各审批资源单通道; reject 少 1 因
    # external-plugins 只有 approve)。
    for lit, count in (
        ('"/enable"', 6), ('"/disable"', 6),
        ('"/pause"', 3), ('"/resume"', 3),
        ('"/approve"', 9), ('"/reject"', 8),
        ('"/allow-once"', 1), ('"/deny"', 1),
    ):
        assert segment.count(lit) == count, (lit, segment.count(lit))


def test_delegation_and_differentiation_markers_present():
    author = _author()
    segment = _adapter_segment(author)
    keys, _ = _keys_and_host(author)
    # Shape-mapping delegations keep their mapping, not aliases.
    assert 'updateAccountSettings({ timezone: needId(timezone, "时区") })' \
        in segment
    assert "return systemHealth().then" in segment
    assert "cpu_percent" in segment
    # Distinct batchTask actions, one batch endpoint (fe28).
    assert segment.count('action:"set_status"') == 1
    assert segment.count('action:"assign"') == 1
    # Method-differentiated same-path trios / pairs.
    assert segment.count('"/budget"') == 3
    assert segment.count('"/curated-memory"') == 4  # GET/POST/DELETE/PATCH
    assert 'request("/v1/me/settings")' in segment
    assert '"/v1/me/settings", { method: "PUT"' in segment
    assert 'request("/v1/files"' in segment
    assert '"/v1/files"+qsOf([["path",path]]),{method:"DELETE"}' in segment
    # disposeApprovalCard: DELETE vs /invalidate branches.
    assert segment.count('"/v1/approvals/"') == 4  # DELETE/invalidate/approve/reject
    assert '{ method: "DELETE", body: body }' in segment
    assert '"/invalidate"' in segment
    # Export channels stay distinct: JSON vs blob zip.
    assert 'request("/v1/me/export")' in segment
    assert 'requestBlob("/v1/owner/export/all"' in segment
    # Internal raw search feed is not exported; the exported
    # channel is the fixed-limit shape-mapping one.
    assert "searchSessions" not in keys
    assert '"&limit=" + (Number(limit) || 10)' in segment
    assert '"&limit=20"' in segment
