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
        elif c in "{[(":
            depth += 1
        elif c in "}])":
            depth -= 1
        elif depth == 1 and (c.isalpha() or c in "_$"):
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
    assert len(keys) == 382, len(keys)  # ci-g: +2 adapter keys registered
    assert len(set(keys)) == 382
    host_all = host + (ROOT / "ui2-workbench" / "assets"
                       / "host-settings.js").read_text(encoding="utf-8")
    zero = [k for k in keys
            if not re.search(r"\." + re.escape(k) + r"\b", host_all)]
    # ci-i 2026-12-21: exactly two registered zero-call keys remain
    # (restoreEmployee: no restore entry in定版 host; localWeights:
    # settings row shows state text but host never calls the adapter).
    # Both are UI-owner wiring gaps, listed in JOURNAL-ci-f I片C;
    # any third zero-call key still fails here.
    assert zero == ["restoreEmployee", "localWeights"], zero
    # ci-g: Living3D overlay exact counts (see five_islands).
    for pat, want in (("innerHTML", 5), ("data-act", 0), ("!important", 4)):
        assert author.count(pat) == want, pat
    # author listeners: fe-suggest2-c host sync converged back to 1
    assert author.count("addEventListener") == 2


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
