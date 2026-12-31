"""fe32: adapter guard synced to 380 keys (373 integration incl backend-five25 claim + global29 localWeights/workflowGraph*2 + evidence listEvidence, host-settings consumer); console step1/2/8
evidence; selfmod expansion scheme measured recommendation.

Adapter: 380 keys unique, host (index author + external
host-settings.js) property set == key set, zero-call 0.
Selfmod: frontend/src has no style files and only
locales/en.json copy surface; ui2 author is single-file
index.html. Expanding phase1 to frontend/ui2 (scheme b)
would allow ~nothing safe or else tsx logic (40 tsx files,
credential/permission surfaces). Recommendation: scheme (a)
close frontend selfmod surface at delete-tree batch, backend
selfmod only. Repointed (patch2-C ruling): phase1 root is
frontend/src/ copy surface, tsx stays denied.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def _keys() -> list[str]:
    i = HTML.index("window.JarvisAdapter = {")
    b = HTML.index("{", i)
    depth, j, instr, esc = 0, b, None, False
    while j < len(HTML):
        c = HTML[j]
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
    obj = HTML[b:j + 1]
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
    return keys


def test_adapter_380_zero_call_including_host_settings():
    keys = _keys()
    # 接口338/B28 后实测 921 (fe30 登记)；ci-cf-b +2 = 923
    # (ownerSummary/listWorkflowApprovals 主人汇总接线, 宿主
    # 真调用, 零引用登记仍 15; fe30 模块头全登记)。
    # ci-cj 登记 +1 = 924: takeoverTask (POST /v1/tasks/{id}
    # /takeover 人工接管, 宿主 onTakeover 真调用; 与 iface338
    # takeoverTaskF 同端点双通道——顶层为任务详情直达、F 为
    # 任务台账管理动作, 均真调用不删; census /takeover 2->3、
    # /v1/tasks/ 12->13 已在 fe30 登记)。零引用仍 15。
    # ci-cx 登记 +42 = 966 (first16/security6/stock16 宿主
    # 真接; first16 重复导出两键删重; fe25/29/30 同登记)。
    # ci-dc 登记 -1 = 965 (2026-12-25, CI 51802115208 shard6):
    # ac483e9a0 删 requestVaultUse 顶层键, 申请使用改走 owner-action
    # requestVaultEntryUse dispatch (同端点 /use-requests 单通道,
    # 功能不删); 零引用仍 15。
    # ci-ddA 登记 +1 = 966 (2026-12-25, CI 51815290616 shard6):
    # owner6 bf0df9d22 新增 recoveryLocal 顶层键 (POST
    # /v1/owner/recovery/local 本机恢复码单通道, 宿主
    # p35dLoad recovery 真调用 A.recoveryLocal()); 零引用仍 15。
    # ci-repair-beauty-fe 登记 +1 = 967 (2026-12-26, CI 51955255380):
    # Paperclip E getDispatchStatus (GET /v1/tasks/{id}/dispatch 宿主真调用); 零引用仍 15。
    assert len(keys) == 991 and len(set(keys)) == 991  # +4 realJobs/textTools  # ci8 实测/公开头键集一致, 登记多计纠正
    author = (HTML[:HTML.index("/*__JARVIS_ISLANDS_START__*/")]
              + HTML[HTML.index("/*__JARVIS_ISLANDS_END__*/"):])
    host = author + (ROOT / "ui2-workbench" / "assets"
                   / "host-settings.js").read_text(encoding="utf-8")
    props = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)", host))
    props |= set(re.findall(r"JarvisAdapter\.([A-Za-z_$][\w$]*)", host))
    assert set(keys) - props == {  # B28 片C 15 + ci37 eventStream = 16 零宿主引用
        "eventStream", "intelCausalCheck", "intelEmotionTriage",
        "intelEvalVerdict",
        "intelGraphPathCheck", "intelMultimodalManifest",
        "intelRetryGate", "intelStateSandbox", "localWeights",
        "securityDrReadiness", "securityPermissionAudit",
        "securityVaultPosture", "techFlagDefine",
        "techUploadLedgerAppend", "techUploadLedgerComplete",
        "techUploadLedgerCreate"}
    assert props - set(keys) == set()  # no unexported access


def test_selfmod_frontend_expansion_measured_recommend_close():
    tracked = subprocess.run(
        ["git", "ls-files", "frontend/src", "ui2-clean"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    style = [p for p in tracked
             if p.endswith((".css", ".scss", ".less"))]
    # Only monaco vendor css; no author style surface to expand to.
    assert style == ["ui2-clean/assets/monaco.css"], style
    copy = [p for p in tracked
            if any(d in p for d in ("locales/", "i18n/", "copy/"))
            and p.endswith(".json")]
    assert copy == ["frontend/src/workbench/locales/en.json"], copy
    from src.gateway.selfmod import is_phase1_allowed
    assert not is_phase1_allowed("console-src/src/a.css")
    assert is_phase1_allowed("frontend/src/workbench/locales/en.json")
    assert not is_phase1_allowed("frontend/src/workbench/x.tsx")
    assert not is_phase1_allowed("ui2-clean/assets/monaco.css")
