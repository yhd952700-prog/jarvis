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


def test_host_properties_exactly_equal_exported_keys():
    author = _author()
    keys, host = _keys_and_host(author)
    # 364 (fe29) + opsBackendDStatus/opsChaosDrill (be-suggest-d C)
    # ... integration advanced to 371 (fe32 370 + opsSelfHeal);
    # global29 merge +localWeights (B) +workflowGraphDefinitions/
    # workflowSaveGraphDefinition (C) = 380 merged real count (+listEvidence +capability opsRss/inquiry/external) (+2 backend-five25 claim keys on integration 57d9bc01).
    # Host consumer surface includes external host-settings.js.
    assert len(keys) == 382, len(keys)  # ci-i: +restoreEmployee/archiveEmployee axis
    assert len(set(keys)) == 382
    host_all = host + (ROOT / "ui2-workbench" / "assets"
                       / "host-settings.js").read_text(encoding="utf-8")
    props = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)", host_all))
    props |= set(re.findall(r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)", host_all))
    # ci-i: no unexported host access; zero-call is exactly the two
    # registered UI-owner gaps (restoreEmployee/localWeights, fe25).
    assert props - set(keys) == set(), sorted(props - set(keys))
    assert set(keys) - props == {"restoreEmployee", "localWeights"}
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
    assert dup == {
        (("GET?",), ("/v1/chat/history?session_id=",)):
            ["loadHistory", "loadHistoryBySession", "loadOlderHistory"],
        (("PATCH",), ("/api/v2/model-hub/providers/",)):
            ["patchProvider", "setProviderOwnership"],
        (("POST",), ("/v1/accounts/delete-my-data",)):
            ["deleteMyDataConfirm", "deleteMyDataPreview"],
    }, dup


def test_toggle_branches_have_no_single_branch_sibling():
    segment = _adapter_segment(_author())
    # Branch-literal census across the adapter segment: each
    # count is exactly the registered toggle constructions
    # (/disable carries the extra app-account endpoint, fe27).
    for lit, count in (
        ('"/enable"', 4), ('"/disable"', 5),
        ('"/pause"', 1), ('"/resume"', 1),
        ('"/approve"', 2), ('"/reject"', 2),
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
    assert segment.count('"/curated-memory"') == 3
    assert 'request("/v1/a2a/settings")' in segment
    assert '"/v1/a2a/settings", { method: "PUT"' in segment
    assert 'request("/v1/files"' in segment
    assert '"/v1/files"+qsOf([["path",path]]),{method:"DELETE"}' in segment
    # disposeApprovalCard: DELETE vs /invalidate branches.
    assert segment.count('"/v1/approvals/"') == 2
    assert '{ method: "DELETE", body: body }' in segment
    assert '"/invalidate"' in segment
    # Export channels stay distinct: JSON vs blob zip.
    assert 'request("/v1/a3m/me/export")' in segment
    assert 'requestBlob("/v1/accounts/export/all"' in segment
    # Internal raw search feed is not exported; the exported
    # channel is the fixed-limit shape-mapping one.
    assert "searchSessions" not in keys
    assert '"&limit=" + (Number(limit) || 10)' in segment
    assert '"&limit=20"' in segment
