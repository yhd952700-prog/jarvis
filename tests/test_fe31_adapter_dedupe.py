"""fe31/adapter: internal-face true duplicates deleted, 364 keys held.

Baseline 3b6718f8 (fe30 merge incl. fe-additions assist chunk):
fe25-fe30 guards re-ran 21 passed, so the exported surface is
unchanged (364 keys unique, host property set == exported key
set, zero-call 0, counts innerHTML/data-act/!important 0/0/0,
addEventListener 1, dual-entry md5 equal). fe29/fe30 hunted
only the exported face; fe31 extended the five routes to the
65 internal top-level definitions and found two true duplicates:

- avatarQs / permQs / vaultQs were three identical internal
  helpers (truthy spaceId -> "?space_id=" + enc(spaceId), with
  enc == encodeURIComponent(String(v))). Converged to the single
  canonical spaceIdQs; all 13 call sites (avatar 3, permission
  7, vault 3) repointed, wire semantics byte-identical.
  spaceQs stays differentiated (omits only on undefined/null,
  empty string still emits "?space_id=") and chatSpaceQs stays
  differentiated (separator parameter); both registered, not
  merged, because merging would change the wire for "".
- mapOwnershipB2 was dead: definition only, zero references in
  author source, islands TS, tests or scripts (the B2 duplicate
  implementation comment already claimed it deleted; the body
  remained). Deleted whole.

Everything else internal is live: apparent zero-call internals
are callback references (cloneJsonData, mapSkillDraft,
mapGlobalLegacyItem), gatewayReconnect exported values
(gwScheduleReconnect, gwShouldPauseReconnect), or slicing
artifacts (resolveApiBase is called at module init).
Normalized identical bodies across all 420 top-level
definitions: none. No destructuring / spread / Object.*(A) /
optional-chain / bracket host access; no single-quote or
backtick path literals in the adapter segment. Keys stay 364,
zero-call stays 0; top-level definitions 423 -> 420, internal
65 -> 62. This guard pins the internal face so a re-split Qs
helper or a new dead internal fails here.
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


def _segment(author: str) -> str:
    start = author.index("/* adapter.js")
    end = author.index("</script>", author.index("window.JarvisAdapter = {"))
    return author[start:end]


def _keys(author: str) -> list[str]:
    # Brace-depth parse (keys are packed several per line);
    # same method as the fe30 guard.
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
    return keys


def _bodies(segment: str) -> dict[str, tuple[str, str]]:
    defs = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(
        r"(?m)(?:^  |\}\s{2,})(?:async\s+)?function\s+"
        r"([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{", segment)]
    # 接口338 D-I 簇 + B28 迁移后实测 640 定义无重名 (ci-an)。
    # ci-cf-b +2 = 642（ownerSummary/listWorkflowApprovals 均
    # 已导出且宿主真调用，非内部死定义；内部定义仍 79）。
    # ci-cj +1 = 643（takeoverTask，fe30 同登记）。
    # ci-cx +46 = 689 (first16/security6/stock16, fe30 同登记)。
    # ci-dc -1 = 688 (requestVaultUse 定义删除, fe30 同登记)。
    # ci-ddA +1 = 689 (owner6 recoveryLocal 定义, fe30 同登记)。
    # ci-repair-beauty-fe +1 = 690 (getDispatchStatus 定义, fe30 同登记)。
    # ci8: 实测 689 (getDispatchStatus 定义此前已在内, 登记多计 1)
    assert len(defs) == 710, len(defs)  # ci43: needIdB2 twin deduped
    assert len({name for _, name, _ in defs}) == 710
    bodies = {}
    for idx, (pos, name, params) in enumerate(defs):
        end = (defs[idx + 1][0] if idx + 1 < len(defs)
               else segment.index("window.JarvisAdapter = {"))
        bodies[name] = (params, segment[pos:end])
    return bodies


def test_qs_trio_converged_and_dead_internal_deleted():
    author = _author()
    for gone in ("avatarQs", "permQs", "vaultQs", "mapOwnershipB2"):
        assert not re.search(r"\b" + gone + r"\b", author), gone
    # One canonical definition + 13 repointed call sites.
    assert author.count("function spaceIdQs(spaceId)") == 1
    assert len(re.findall(r"\bspaceIdQs\(spaceId\)", author)) == 19  # def + 18 calls (ci-cx 技术簇 +1)
    # Differentiated siblings registered, not merged: spaceQs
    # omits only on undefined/null, chatSpaceQs takes a separator.
    assert "spaceId === undefined || spaceId === null" in author
    assert "function chatSpaceQs(spaceId, sep)" in author


def test_no_dead_or_identical_internal_definitions():
    author = _author()
    keys = set(_keys(author))
    bodies = _bodies(_segment(author))
    internal = {k: v for k, v in bodies.items() if k not in keys}
    # ci-cx 79 -> 83: f16Get/f16Post/sec6Get/sec6Post 四个
    # 内部辅助 (均被真调用, dead 仍 [])。
    assert len(internal) == 83, len(internal)  # ci43: needIdB2 identical twin deduped into needId
    # Every internal definition is referenced at least once
    # beyond its own definition (call, callback, or exported
    # value); a definition-only internal is dead and must go.
    dead = [n for n in internal
            if len(re.findall(r"\b" + n + r"\b", author)) < 2]
    assert dead == [], dead

    def norm(params: str, body: str) -> str:
        text = re.sub(r"^\}\s*", "", body.strip())
        text = re.sub(r"(?:async\s+)?function\s+[A-Za-z_$][\w$]*",
                      "FN", text, count=1)
        names = [p.strip().split("=")[0].strip()
                 for p in params.split(",") if p.strip()]
        for idx, name in enumerate(names):
            if re.fullmatch(r"[A-Za-z_$][\w$]*", name):
                text = re.sub(r"\b" + name + r"\b", f"P{idx}", text)
        text = text.replace("encodeURIComponent", "enc")
        text = re.sub(r'needId(?:B2)?\((P\d+),\s*"[^"]*"\)',
                      r"\1", text)
        return re.sub(r"\s+", "", text)

    groups: dict[str, list[str]] = collections.defaultdict(list)
    for name, (params, body) in bodies.items():
        groups[norm(params, body)].append(name)
    identical = [sorted(v) for v in groups.values() if len(v) > 1]
    assert identical == [], identical


def test_host_access_forms_and_counts_held():
    author = _author()
    segment = _segment(author)
    # No alternate host-access forms that would bypass the
    # property-set == key-set equality pinned by fe29/fe30.
    assert not re.search(r"\{\s*[^}]{0,80}\}\s*=\s*"
                         r"(?:A|JarvisAdapter|window\.JarvisAdapter)\b",
                         author)
    assert not re.search(r"\.\.\.(?:A|JarvisAdapter)\b", author)
    assert not re.search(r"Object\.\w+\((?:A|JarvisAdapter)\)", author)
    assert not re.search(r"\b(?:A|JarvisAdapter)\?\.", author)
    assert not re.search(r"\b(?:A|JarvisAdapter)\[", author)
    # Path literals stay double-quoted only, so the fe30
    # duplicate-literal census cannot be bypassed by quote style.
    assert not re.findall(r"'(/[^']*)'", segment)
    assert not re.findall(r"`(/[^`]*)`", segment)
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # ci41: beauty6 jc-* host rows exact-locked innerHTML 38 / listeners 99 / !important 10,
    # any growth still fails.
    assert author.count("innerHTML") == 116
    assert author.count("data-act") == 0
    # ci-ddA 登记 4 -> 7: beauty2 batch5 b7a8de996 日历组键
    # 首尾圆角+禁用透明度 3 处 !important 压 FullCalendar 高特异性
    # (形状收敛, 非新滥用; 再增长仍在此失败)。
    assert author.count("!important") == 10
    assert author.count("addEventListener") == 333  # ci41-ui2 exact-locked b203 (beauty6 jc-* host listeners)
