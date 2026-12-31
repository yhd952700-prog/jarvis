"""fe30/adapter: zero-call guard re-audit, differentiation registry closed.

B28 片C 全量重登记（2026-12-23，ui2-workbench 同步 ui2-clean
后实测，基线 7926cdef5）：921 键（561 顶层简写 + 356 内联
function + 4 值键 apiRejected/gatewayReconnect/live/modeReason；
connected/sessionInfo 已内联化）、640 顶层定义无重名、宿主
调用 901、零宿主引用登记 15 键（intel/security/tech 适配器
先行未接宿主）、字面子集对 19（全后缀分化）、归一化同体 0
（含内联体，强归一亦 0）、委托边仍 12、重复路径字面 census
174 条（旧 connection-center 字面零命中）。
ci-cf-b 登记（2026-12-24，基线 8646c34a5，CI run 51634179115
shard6）：主人汇总五数接线 +2 顶层简写键 ownerSummary
（GET /v1/owner-summary 五数只读聚合，宿主汇总条 load 真
调用）+ listWorkflowApprovals（GET /v1/approvals?status=
pending&limit=100 流程审批待批列表，与五数 pending_approvals
同查询同 Space 门，宿主 loadAppr 真调用；与
listApprovalRequests 的 /api/v2/approval-requests、技能草稿
listSkillDraftApprovals 的 /v1/approvals-center 均不同通道）。
923 键（563 顶层简写 + 356 内联 + 4 值键）、642 顶层定义
无重名、exported 919、宿主调用 903、零宿主引用仍 15。
逐项核实新键不重复不死：两路径字面各出现 1 次（重复字面
census 仍 174）、字面子集对仍 19 且不涉及新键、归一化同体
仍 0、委托边仍 12（新键函数体只调内部 request，无
exported->exported 边）、同签名组两键均单例。内联函数体自本片
起纳入子集/同体/委托审计（此前只切顶层定义，356 条内联通道
不在审计内）；adapter 对象内中文注释曾使键解析崩溃，解析器
已跳注释。以下 fe30 基线叙述为历史登记，不作现行计数。
ci-cj 登记（2026-12-24，CI run 51649381625 shard6）：
takeoverTask +1 顶层简写键（POST /v1/tasks/{id}/takeover
人工接管，宿主 onTakeover 真调用；与 iface338 takeoverTaskF
同端点双通道均真调用，登记不删）。924 键（564 简写 + 356
内联 + 4 值键）、643 顶层定义、exported 920、宿主调用 904、
零宿主引用仍 15、重复字面 census 仍 174 条（/takeover 2->3、
/v1/tasks/ 12->13，其余不变）、子集对/同体/委托边不变。

Baseline 862c6d6c (fe29 merge, 364 keys): full re-audit found keys
unique (364), host property accesses exactly equal to the exported
key set (364 = 364), host calls 359 subset of exported keys,
zero-call [], no unexported access, no bracket/destructuring
access, and islands TS JarvisAdapter mentions (5) all exported.
Exported surface = 358 function definitions + exactly 6 value keys
(apiRejected, connected, gatewayReconnect, live, modeReason,
sessionInfo); 420 top-level definitions (fe31: -3, see test_fe31), no duplicate names.
True-duplicate hunt, fe29 five routes re-run:
- same method + path-literal signature: only the three registered
  differentiated groups (fe29 guard pins them);
- literal strict-subset same-method pairs: exactly 3, all
  suffix-differentiated resources (deleteEmployee inside
  deleteBotAvatar / removeCuratedMemory, revokePairedDevice inside
  unbindDeviceEmployee);
- normalized identical bodies: none, also under strong
  normalization (enc == encodeURIComponent, needId unwrapped).
  Bodies are sliced on top-level definition boundaries; slicing
  on inner definitions truncates at `function once` and fakes a
  screenStreamFrame/voiceSpeak/voiceTranscribe group whose real
  endpoints all differ;
- ternary toggle branches: 8 toggle functions, branch-literal
  census unchanged, no single-branch sibling (fe29 guard pins
  the census);
- delegation: exported->exported call edges are exactly the 12
  registered (connect convergence, sessionIdFor helper,
  healthBar/saveTimezone shape mapping, listSkillDraftApprovals
  aggregation); no fixed-argument alias of the cancelTask class
  remains. download* endpoints and browser/desktopScreen blobOnce
  paths are all distinct.
Differentiation registry re-verified item by item (employee-axis
vs skill-axis bindings, implicit-latest vs explicit backup_id
restore, /close vs /status ticket channels, selfMod five actions,
ack/resolve, runs/share, bindings/audit, restore/purge, budget /
curated-memory method trios, disposeApprovalCard DELETE vs
/invalidate, JSON export vs blob zip, internal raw searchSessions
vs fixed-limit searchChatSessions). Duplicate path literals: 65,
all method-, suffix- or resource-differentiated.
No true duplicate, so nothing deleted and no count padding: keys
stay 364 at fe30 baseline (365 after global28-D saveFileContent), zero-call stays 0, author source untouched. This guard
pins what fe29 did not: the exact literal-subset pairs, zero
normalized-identical bodies, the exported->exported edge census,
the duplicate-literal census, the exact value-key set, author
counts (innerHTML/data-act/!important 0, addEventListener 1),
and islands TS mentions staying inside the exported set. A new
duplicate channel, alias, or unregistered duplicate literal
fails here and must be registered or deleted, not waved through.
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
    return HTML[:start] + HTML[end:]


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
            # B28 片C: 中文注释进 adapter 对象后，注释内 CJK
            # isalpha 为真而 ASCII 标识符正则不匹配曾使解析崩；
            # 注释整段跳过，注释词也不得伪造键。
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


def _top_level_bodies(segment: str) -> dict[str, tuple[str, str]]:
    """Bodies sliced on top-level definition boundaries only.

    Top-level definitions sit at two-space indent or follow a
    closing brace on the same line (the ops* one-liners). Inner
    definitions (function once/attempt/pump) must not slice an
    outer body: that truncates distinct channels into a fake
    identical prefix.
    """
    defs = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(
        r"(?m)(?:^  |\}\s{2,})(?:async\s+)?function\s+"
        r"([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{", segment)]
    # B28 片C 全量重登记（ui2-workbench 同步后实测）：640 顶层
    # 定义无重名（ci-i 登记 438 已漂移，接口338 等批次新增）。
    # ci-cf-b +2 = 642（ownerSummary/listWorkflowApprovals，
    # 见模块头登记）。
    # ci-cj +1 = 643（takeoverTask 顶层定义，见模块头登记）。
    # ci-cx +46 = 689 (first16/security6/stock16 顶层定义,
    # 见 test_value_keys 登记; 无重名)。
    # ci-dc -1 = 688 (requestVaultUse 定义随键删除, 见下登记)。
    # ci-ddA +1 = 689 (owner6 bf0df9d22 recoveryLocal 顶层定义,
    # CI 51815290616 shard6; 宿主真调用, 见 test_value_keys 登记)。
    # ci-repair-beauty-fe +1 = 690 (Paperclip E getDispatchStatus 顶层定义, fe31 同登记)。
    # ci8: 实测 689 (getDispatchStatus 定义此前已在内, 登记多计 1)
    assert len(defs) == 714, len(defs)  # ci43 710 + 真活/文本工具4定义 (realJobsCatalog/runRealJob/textToolsCatalog/runTextTool, 2026-12-30登记)
    assert len({name for _, name, _ in defs}) == 714
    bodies: dict[str, tuple[str, str]] = {}
    for idx, (pos, name, params) in enumerate(defs):
        end = (defs[idx + 1][0] if idx + 1 < len(defs)
               else segment.index("window.JarvisAdapter = {"))
        bodies[name] = (params, segment[pos:end])
    return bodies


def _inline_bodies(author: str) -> dict[str, tuple[str, str]]:
    """Inline `name: function (...) {...}` entries in the adapter
    object (B28 片C: 356 of 921 keys, ci-cf-b 356 of 923;
    fe30 originally only sliced
    top-level definitions, so inline channels escaped the subset /
    identical-body / delegation audits). Values are sliced on
    depth-1 commas with string/comment awareness."""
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
        elif author[j:j + 2] == "/*":
            j = author.find("*/", j + 2) + 2
            continue
        elif c in "\"'`":
            instr = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    obj = author[b:j + 1]
    entries: dict[str, str] = {}
    depth, instr, esc, k = 0, None, False, 0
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
        if obj[k:k + 2] == "/*":
            close = obj.find("*/", k + 2)
            k = len(obj) if close < 0 else close + 2
            continue
        if obj[k:k + 2] == "//":
            close = obj.find("\n", k + 2)
            k = len(obj) if close < 0 else close
            continue
        if c in "\"'`":
            instr = c
            k += 1
            continue
        if c in "{[(":
            depth += 1
            k += 1
            continue
        if c in "}])":
            depth -= 1
            k += 1
            continue
        if depth == 1 and ((c.isascii() and c.isalpha()) or c in "_$"):
            m = re.match(r"[A-Za-z_$][\w$]*", obj[k:])
            name = m.group(0)
            m2 = re.match(r"\s*:", obj[k + len(name):])
            if m2:
                vstart = k + len(name) + m2.end()
                d2, instr2, esc2, p = 1, None, False, vstart
                while p < len(obj):
                    c2 = obj[p]
                    if instr2:
                        if esc2:
                            esc2 = False
                        elif c2 == "\\":
                            esc2 = True
                        elif c2 == instr2:
                            instr2 = None
                    elif obj[p:p + 2] == "/*":
                        p = obj.find("*/", p + 2) + 2
                        continue
                    elif c2 in "\"'`":
                        instr2 = c2
                    elif c2 in "{[(":
                        d2 += 1
                    elif c2 in "}])":
                        d2 -= 1
                        if d2 == 0:
                            break
                    elif c2 == "," and d2 == 1:
                        break
                    p += 1
                entries[name] = obj[vstart:p].strip()
                k = p
                continue
            k += len(name)
            continue
        k += 1
    inline: dict[str, tuple[str, str]] = {}
    for name, val in entries.items():
        m = re.match(r"(?:async\s+)?function\s*\(([^)]*)\)", val)
        if m:
            inline[name] = (m.group(1), val)
    return inline


def _exported_bodies() -> tuple[list[str], dict[str, tuple[str, str]]]:
    author = _author()
    keys, _ = _keys_and_host(author)
    bodies = _top_level_bodies(_adapter_segment(author))
    bodies.update(_inline_bodies(author))
    return keys, {k: bodies[k] for k in keys if k in bodies}


def test_value_keys_exactly_six_and_counts_held():
    author = _author()
    keys, host = _keys_and_host(author)
    # B28 片C 全量重登记（2026-12-23，ui2-workbench 同步
    # ui2-clean 后实测；ci-i 登记 382 已漂移）：921 键无重复
    # （561 顶层函数简写 + 356 内联 function + 4 值键）。
    # ci-cf-b +2 = 923（563 简写，ownerSummary/
    # listWorkflowApprovals 主人汇总接线，见模块头登记）。
    # Host consumer surface includes external host-settings.js.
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
    # 966 = 606 函数简写 + 356 内联 function + 4 值键。
    # ci-dc 登记 -1 = 965 (2026-12-25, CI 51802115208 shard6):
    # ac483e9a0 删 requestVaultUse 顶层简写键, 申请使用改走
    # owner-action requestVaultEntryUse dispatch (同端点
    # /v1/vault/entries/{id}/use-requests 单通道, 功能不删,
    # 双通道重复字面随之消除)。965 = 605 简写 + 356 内联
    # + 4 值键; 零引用仍 15。
    # ci-ddA 登记 +1 = 966 (2026-12-25, CI 51815290616 shard6):
    # owner6 bf0df9d22 recoveryLocal 简写键 (POST
    # /v1/owner/recovery/local, 宿主真调用)。966 = 606 简写
    # + 356 内联 + 4 值键; 零引用仍 15。
    # ci-repair-beauty-fe 登记 +1 = 967 (2026-12-26, CI 51955255380):
    # Paperclip E getDispatchStatus 简写键 (GET /v1/tasks/{id}/dispatch
    # 任务详情执行认领真读, 宿主 JarvisAdapter.getDispatchStatus 真调用;
    # census /v1/tasks/ 13->14 已在 fe30 登记)。零引用仍 15。
    # 967 = 607 简写 + 356 内联 + 4 值键; 零引用仍 15。
    # ci8 纠正: 实测 966 且与公开头 ba4442871 键集逐键一致,
    # getDispatchStatus 键/定义此前已计入 966/689, 该轮新增
    # 仅宿主调用; 966 = 606 简写 + 356 内联 + 4 值键。
    # 2026-12-30 登记 +4 = 991: realJobsCatalog/runRealJob/
    # textToolsCatalog/runTextTool (真活98+文本工具面板宿主真调用,
    # 与 ci16 基线 a0658cf15 键集差集实测, 零引用仍16, 无删键)。
    assert len(keys) == 991 and len(set(keys)) == 991
    host_settings = (ROOT / "ui2-workbench" / "assets"
                     / "host-settings.js").read_text(encoding="utf-8")
    host_all = host + host_settings
    props = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)", host_all))
    props |= set(re.findall(r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)", host_all))
    assert props - set(keys) == set()  # no unexported access
    # B28 片C 实测零宿主引用 15 键（intel/security/tech 批次
    # 适配器先行、宿主未接）：登记为已知缺口，新增零引用键
    # 仍在此失败，须接宿主或登记，不得静默增长。
    # ci37-misc: +eventStream = 16 (islands live-updates 单消费者,
    # 宿主 author 零调用属实, 非死键)。
    assert set(keys) - props == {
        "eventStream", "intelCausalCheck", "intelEmotionTriage",
        "intelEvalVerdict",
        "intelGraphPathCheck", "intelMultimodalManifest",
        "intelRetryGate", "intelStateSandbox", "localWeights",
        "securityDrReadiness", "securityPermissionAudit",
        "securityVaultPosture", "techFlagDefine",
        "techUploadLedgerAppend", "techUploadLedgerComplete",
        "techUploadLedgerCreate"}
    calls = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)\s*\(", host_all))
    calls |= set(re.findall(r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)\s*\(", host_all))
    # B28 片C 实测 901；ci-cf-b +2 = 903；ci-cj takeoverTask
    # 宿主 onTakeover 真调用 +1 = 904。
    # ci-cx 宿主真调用 904 -> 946 (+42 新键均真调用)。
    # ci-dc -1 = 945 (JarvisAdapter.requestVaultUse 宿主调用
    # 改 owner-action dispatch 字符串, 不再计 adapter 调用)。
    # ci-ddA +1 = 946 (A.recoveryLocal() 宿主真调用)。
    # ci-repair-beauty-fe +1 = 947 (JarvisAdapter.getDispatchStatus 宿主真调用)。
    # ci8 纠正: 实测 946 (966 键 - 15 零引用 - 5 值/属性键), 与
    # fe25 零引用 exact 15 自洽, 登记多计 1 同上。
    assert calls <= set(keys) and len(calls) == 971  # ci16 967 + 上述4键宿主真调用 (991-16零引用-4值键)
    assert not re.findall(r"\b(?:A|JarvisAdapter)\[", host_all)
    _, exported = _exported_bodies()
    assert len(exported) == 987  # 991 keys - 4 value keys
    # connected/sessionInfo 已改为内联 function，不再是值键。
    assert sorted(set(keys) - set(exported)) == [
        "apiRejected", "gatewayReconnect", "live", "modeReason"]
    # Author-source counts: no regression.
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # ci41: beauty6 jc-* host rows exact-locked innerHTML 38 / listeners 99 / !important 10,
    # any growth still fails.
    assert author.count("innerHTML") == 138  # ci41 136 + b357真活面板/b358工具面板各1 (five-islands同登记)
    assert author.count("data-act") == 0
    # ci-ddA 登记 4 -> 7: beauty2 batch5 b7a8de996 日历组键
    # 首尾圆角+禁用透明度 3 处 !important 压 FullCalendar 高特异性
    # (形状收敛, 非新滥用; 再增长仍在此失败)。
    assert author.count("!important") == 10
    assert author.count("addEventListener") == 402  # ci41 392, 2026-12-30实测登记 (面板接线增长, 再增长仍失败)
    # Islands TS mentions stay inside the exported set.
    ts = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in (ROOT / "frontend" / "src").rglob("*")
        if p.suffix in (".ts", ".tsx"))
    mentions = set(re.findall(r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)", ts))
    assert mentions <= set(keys), sorted(mentions - set(keys))


def test_literal_subset_pairs_only_registered_three():
    _, exported = _exported_bodies()
    litsets = {n: set(re.findall(r'"(/[^"]*)"', body))
               for n, (_, body) in exported.items()}
    methods = {
        n: (tuple(sorted(set(re.findall(r'method:\s*"([A-Z]+)"', body))))
            or ("GET?",))
        for n, (_, body) in exported.items()}
    pairs = sorted(
        (a, b) for a in litsets if litsets[a] for b in litsets
        if a != b and litsets[a] < litsets[b] and methods[a] == methods[b])
    # Suffix-differentiated resources, not duplicate channels:
    # the wider body always adds a sub-resource literal
    # (/avatar, /curated-memory, /members, /tasks, ...).
    # B28 片C 全量重登记：含内联函数体后实测 19 对（原登记 3 对，
    # 内联通道此前不在审计内）。
    # ci-cx +2: bizListQuotes/listExternalRequestsI 的
    # GET /v1/external-requests 字面集是 bizFollowup
    # (POST .../followup, f16Post 介导) 的真子集, 后缀+
    # 方法差异化, 非重复通道。共 21 对。
    # ci-repair-beauty-fe +1: getTask 字面集是 getDispatchStatus
    # (GET /v1/tasks/{id}/dispatch 子资源) 的真子集, 后缀差异化。共 22 对。
    assert pairs == [
        ("bizListQuotes", "bizFollowup"),
        ("deleteEmployee", "deleteBotAvatar"),
        ("deleteEmployee", "deleteBotMemory"),
        ("deleteEmployee", "removeCuratedMemory"),
        ("deleteGroupChat", "removeGroupChatMember"),
        ("deleteOrgNode", "clearOrgLead"),
        ("deleteSpaceV1", "deleteSpaceTask"),
        ("deleteSpaceV1", "removeSpaceMemberV1"),
        ("getCatalogModel", "catalogKeyStatus"),
        ("getCompanySpaceDetail", "listCompanySpaceBots"),
        ("getCompanySpaceDetail", "listCompanySpaceMembers"),
        ("getCompanySpaceDetail", "listCompanySpaceRecords"),
        ("getMeeting", "getMeetingWrapUp"),
        ("getOrgTemplate", "exportOrgTemplate"),
        ("getTask", "getDispatchStatus"),
        ("getTask", "listTaskRunsF"),
        ("getTask", "listTaskStepsF"),
        ("getTeamMemberTask", "getTeamMemberTaskArtifact"),
        ("getTeamTask", "listTeamTaskEvents"),
        ("listExternalRequestsI", "bizFollowup"),
        ("revokePairedDevice", "unbindDeviceEmployee"),
        ("updateCatalogModel", "setCatalogLimits"),
        ("updateEmployee", "patchCuratedMemory"),
    ], pairs


def test_no_normalized_identical_bodies():
    _, exported = _exported_bodies()

    def norm(params: str, body: str, strong: bool) -> str:
        text = re.sub(r"(?:async\s+)?function\s*(?:[A-Za-z_$][\w$]*)?\s*\([^)]*\)",
                      "FN", body.strip(), count=1)
        names = [p.strip().split("=")[0].strip()
                 for p in params.split(",") if p.strip()]
        for idx, name in enumerate(names):
            if re.fullmatch(r"[A-Za-z_$][\w$]*", name):
                text = re.sub(r"\b" + name + r"\b", f"P{idx}", text)
        if strong:
            text = text.replace("encodeURIComponent", "enc")
            text = re.sub(r'needId(?:B2)?\((P\d+),\s*"[^"]*"\)',
                          r"\1", text)
        else:
            text = re.sub(r'needId\((P\d+),\s*"[^"]*"\)',
                          r"needId(\1)", text)
        return re.sub(r"\s+", "", text)

    for strong in (False, True):
        groups: dict[str, list[str]] = collections.defaultdict(list)
        for name, (params, body) in exported.items():
            groups[norm(params, body, strong)].append(name)
        identical = [sorted(v) for v in groups.values() if len(v) > 1]
        assert identical == [], (strong, identical)


def test_exported_delegation_edges_only_registered():
    keys, exported = _exported_bodies()
    keyset = set(keys)
    edges = {}
    for name, (_, body) in sorted(exported.items()):
        called = sorted({c for c in
                         re.findall(r"\b([A-Za-z_$][\w$]*)\s*\(", body)
                         if c in keyset and c != name})
        if called:
            edges[name] = called
    # connect convergence + sessionIdFor helper + two shape-mapping
    # wrappers + one aggregation; no fixed-argument alias remains.
    assert edges == {
        "avatarStream": ["connect"],
        "chatStream": ["connect", "sessionIdFor"],
        "healthBar": ["systemHealth"],
        "listSkillDraftApprovals": ["errorText", "listSkillDrafts"],
        "loadHistory": ["sessionIdFor"],
        "loadOlderHistory": ["sessionIdFor"],
        "opsDiagnostics": ["connect"],
        "saveTimezone": ["updateAccountSettings"],
        "screenStreamFrame": ["connect"],
        "uploadFile": ["connect"],
        "voiceSpeak": ["connect"],
        "voiceTranscribe": ["connect"],
    }, edges


def test_duplicate_path_literal_census_registered():
    segment = _adapter_segment(_author())
    census = {lit: count for lit, count in
              collections.Counter(
                  re.findall(r'"(/[^"]*)"', segment)).items()
              if count > 1}
    # Every duplicate literal is method-, suffix- or
    # resource-differentiated (registry in the module docstring).
    # A new duplicate literal or a count change must be registered
    # here with its differentiation, or the channel deleted.
    # B28 片C 全量重登记（2026-12-23 同步后实测 174 条重复
    # 字面；片A 报 ui2-clean 173、旧登记约 65 均已漂移）。
    # 旧 connection-center 字面零命中。
    # ci-cx 登记 174 -> 189 条: first16/security6/stock16
    # 新通道字面 (/v1/biz 前缀 20、contracts/social-drafts/
    # playlists/tracks/sessions/hardware-keys 等 GET 列表 vs
    # POST 创建同路径、/v1/support/tickets GET 列表 vs POST
    # 建单、external-requests price/followup 双通道、
    # code-graph/status 与 chaos-drill/last 顶层+I 内联双
    # 通道均宿主真调用, takeover 先例登记不删; /cancel、
    # / 与 external-requests 计数随新通道增长)。逐条差异化
    # 已核, 无同方法同路径别名新增 (fe29 同签名组登记)。
    # ci-dc 登记 189 -> 188 条: requestVaultUse 删除后
    # /use-requests 只剩 owner-action 一处脱册,
    # /v1/vault/entries/ 5 -> 4, 其余不变。
    # ci50 登记: R17 界面迁 owner/search, 旧 delete-my-data 面
    # 改名 owner/delete-my-data, knowledge/search 双通道入册。
    # ci16 登记 188 -> 192 条: connect-slack/wordpress
    # (账号直达 vs 服务解析), model-hub catalog/models,
    # workspace/name GET vs PUT, connect-apps/accounts/ +1。
    assert census == {
        "/": 14, "/ack": 3, "/api/v2/agents/": 10,
        "/api/v2/model-hub/auto-pick/settings": 2, "/api/v2/model-hub/catalog": 2, "/api/v2/model-hub/catalog/": 8,
        "/api/v2/model-hub/global-default": 2, "/api/v2/model-hub/models/": 2, "/api/v2/model-hub/providers": 2, "/api/v2/model-hub/providers/": 9,
        "/api/v2/permissions/global-default": 2, "/api/v2/permissions/policies": 2, "/api/v2/permissions/policies/": 2,
        "/apply": 2, "/approval-policy": 2, "/approvals": 2,
        "/approve": 9, "/archive": 4, "/avatar": 3,
        "/budget": 3, "/cancel": 6, "/close": 3,
        "/complete": 2, "/confirm": 3, "/connect-api-key": 2,
        "/connect-slack": 2, "/connect-wordpress": 2,
        "/contracts": 2, "/copy": 2, "/correction-rules": 2,
        "/curated-memory": 4, "/disable": 6, "/employee-bindings/": 2,
        "/enable": 6, "/events": 2, "/execute": 3,
        "/export": 4, "/followup": 2, "/hardware-keys": 2,
        "/lead": 2, "/members": 5, "/members/": 4,
        "/memory": 2, "/model": 4, "/model-binding": 2,
        "/models": 2, "/oauth/start": 2, "/pause": 3,
        "/permission-profile": 2, "/playlists": 2, "/playlists/": 2,
        "/price": 2, "/records": 2, "/reject": 8,
        "/resolve": 2, "/restore": 4, "/resume": 3,
        "/revoke": 6, "/rollback": 2, "/run": 4,
        "/runs": 2, "/sessions": 2, "/social-drafts": 2,
        "/social-drafts/": 2, "/status": 2, "/stop": 2,
        "/subtasks/": 2, "/takeover": 3, "/tasks/": 2,
        "/terminal/sessions/": 3, "/test": 2, "/tracks": 2,
        "/v1/me/notifications": 2, "/v1/me/notifications/": 2,
        "/v1/me/settings": 2, "/v1/knowledge/search": 2, "/v1/owner/delete-my-data": 2, "/v1/approvals-center/": 2,
        "/v1/approvals/": 4, "/v1/biz": 20, "/v1/briefing/broadcast/": 2,
        "/v1/calendar/events": 2, "/v1/channels/": 5, "/v1/chat/history?session_id=": 3,
        "/v1/chat/sessions/": 5, "/v1/code-graph/status": 2, "/v1/companies": 2,
        "/v1/companies/": 7, "/v1/company-spaces/": 8, "/v1/connect-apps/accounts": 5,
        "/v1/connect-apps/accounts/": 17, "/v1/connect-apps/catalog": 2, "/v1/connect-apps/exceptions/": 2,
        "/v1/connections/gmail/drafts/": 2, "/v1/cross-device/devices/": 3, "/v1/desktop-control/bots/": 3,
        "/v1/desktop-control/sessions/": 5, "/v1/employees/": 18, "/v1/employees/correction-rules/global": 2,
        "/v1/evidence/runs": 2, "/v1/external-plugins": 2, "/v1/external-plugins/": 5,
        "/v1/external-requests": 4, "/v1/external-requests/": 5, "/v1/files": 2,
        "/v1/files/trash/": 2, "/v1/files/upload": 2, "/v1/gate-approvals/": 3,
        "/v1/goals": 2, "/v1/goals/": 3, "/v1/kernels/": 2,
        "/v1/knowledge/documents/": 2, "/v1/knowledge/enterprise/categories": 2, "/v1/knowledge/enterprise/categories/": 2,
        "/v1/knowledge/enterprise/documents/": 3, "/v1/knowledge/enterprise/memory/": 3, "/v1/knowledge/export-grants": 2,
        "/v1/knowledge/ingest/jobs/": 2, "/v1/ledger/expenses": 2, "/v1/mcp/servers": 2,
        "/v1/mcp/servers/": 6, "/v1/meetings/": 3, "/v1/memory/custody": 2,
        "/v1/memory/entries": 2, "/v1/memory/entries/": 2, "/v1/network/research": 2,
        "/v1/ops/bots/": 3, "/v1/ops/chaos-drill/last": 2, "/v1/org/assignments/": 2,
        "/v1/org/nodes/": 7, "/v1/org/templates": 2, "/v1/org/templates/": 9,
        "/v1/org/versions/": 2, "/v1/owner/host-command/allowlist": 2, "/v1/owner/net-guard/allowlist": 3,
        "/v1/plans": 2, "/v1/plans/": 9, "/v1/policy/authority-mode": 2,
        "/v1/policy/host-command-confirmation": 2, "/v1/profile": 3, "/v1/profile/pending/": 2,
        "/v1/projects": 2, "/v1/projects/": 4, "/v1/push/subscriptions": 2,
        "/v1/reminders": 2, "/v1/reminders/": 2, "/v1/reminders/deliveries/": 2,
        "/v1/routines": 2, "/v1/routines/": 7, "/v1/scheduler/jobs/": 2,
        "/v1/security": 2, "/v1/selfmod/proposals/": 6, "/v1/sessions/search?q=": 2,
        "/v1/settings/logs": 2, "/v1/skills": 2, "/v1/skills/": 13,
        "/v1/skills/approvals/": 3, "/v1/spaces": 2, "/v1/spaces/": 7,
        "/v1/support/tickets": 2, "/v1/support/tickets/": 3, "/v1/tasks/": 14,
        "/v1/teach/drafts/": 4, "/v1/teach/recordings/": 3, "/v1/team/members": 2,
        "/v1/team/members/": 3, "/v1/team/members/tasks/": 5, "/v1/team/tasks": 2,
        "/v1/team/tasks/": 3, "/v1/tech-cluster/uploads/ledger/": 2, "/v1/threads/": 2,
        "/v1/threads/shared": 2, "/v1/vault/entries": 2, "/v1/vault/entries/": 4,
        "/v1/voice/settings": 2, "/v1/voice/turns": 2, "/v1/voice/voiceprint/enroll": 2,
        "/v1/voice/voiceprint/model/download": 2, "/v1/voice/wake/kws-model/download": 2, "/v1/workbench/bots/": 16, "/v1/workspace/name": 2,
        "/v1/workbench/bots/creation-drafts/": 2, "/v1/workbench/group-chats": 2, "/v1/workbench/group-chats/": 9,
        "/v1/workbench/groups": 2, "/v1/workbench/groups/": 2, "/v1/workbench/jarvis-routines": 2,
        "/v1/workflow/definitions": 2, "/v1/workflow/definitions/": 5, "/v1/workflow/runs/": 2,
        "/visible-bots": 2, "/whitelist": 2, "/wrap-up": 2,
    }, census
