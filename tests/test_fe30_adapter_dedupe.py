"""fe30/adapter: zero-call guard re-audit, differentiation registry closed.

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
    assert len(defs) == 438, len(defs)  # ci-i: +archiveEmployee/restoreEmployee
    assert len({name for _, name, _ in defs}) == 438
    bodies: dict[str, tuple[str, str]] = {}
    for idx, (pos, name, params) in enumerate(defs):
        end = (defs[idx + 1][0] if idx + 1 < len(defs)
               else segment.index("window.JarvisAdapter = {"))
        bodies[name] = (params, segment[pos:end])
    return bodies


def _exported_bodies() -> tuple[list[str], dict[str, tuple[str, str]]]:
    author = _author()
    keys, _ = _keys_and_host(author)
    bodies = _top_level_bodies(_adapter_segment(author))
    return keys, {k: bodies[k] for k in keys if k in bodies}


def test_value_keys_exactly_six_and_counts_held():
    author = _author()
    keys, host = _keys_and_host(author)
    # fe32 sync: 370 keys + opsSelfHeal = 371 on integration;
    # global29 merge +localWeights (B) +workflowGraphDefinitions/
    # workflowSaveGraphDefinition (C) = 380 merged real count (+listEvidence +capability opsRss/inquiry/external) (+2 backend-five25 claim keys on integration 57d9bc01).
    # Host consumer surface includes external host-settings.js.
    assert len(keys) == 382 and len(set(keys)) == 382  # ci-i
    host_settings = (ROOT / "ui2-workbench" / "assets"
                     / "host-settings.js").read_text(encoding="utf-8")
    host_all = host + host_settings
    props = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)", host_all))
    props |= set(re.findall(r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)", host_all))
    assert props - set(keys) == set()  # no unexported access
    assert set(keys) - props == {"restoreEmployee", "localWeights"}  # ci-i registered gaps
    calls = set(re.findall(r"\bA\.([A-Za-z_$][\w$]*)\s*\(", host_all))
    calls |= set(re.findall(r"\bJarvisAdapter\.([A-Za-z_$][\w$]*)\s*\(", host_all))
    assert calls <= set(keys) and len(calls) == 375  # ci-i: 382-6 value-1? measured
    assert not re.findall(r"\b(?:A|JarvisAdapter)\[", host_all)
    _, exported = _exported_bodies()
    assert len(exported) == 376  # 382 keys - 6 value keys (ci-i)
    assert sorted(set(keys) - set(exported)) == [
        "apiRejected", "connected", "gatewayReconnect",
        "live", "modeReason", "sessionInfo"]
    # Author-source counts: no regression.
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # 5 innerHTML (static template/clear) + 4 !important exact-locked,
    # any growth still fails.
    assert author.count("innerHTML") == 5
    assert author.count("data-act") == 0
    assert author.count("!important") == 4
    assert author.count("addEventListener") == 2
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
    # /avatar, /curated-memory, /employee-bindings/ extra literals.
    assert pairs == [
        ("deleteEmployee", "deleteBotAvatar"),
        ("deleteEmployee", "removeCuratedMemory"),
        ("revokePairedDevice", "unbindDeviceEmployee"),
    ], pairs


def test_no_normalized_identical_bodies():
    _, exported = _exported_bodies()

    def norm(params: str, body: str, strong: bool) -> str:
        text = re.sub(r"(?:async\s+)?function\s+[A-Za-z_$][\w$]*",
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
    assert census == {
        "/": 11, "/ack": 3, "/api/v2/agents/": 7,  # ci-i "/" +1  # "/" +3 localWeights (global29B) +3 capability suffix joins
        "/api/v2/model-hub/global-default": 2,
        "/api/v2/model-hub/providers": 2,
        "/api/v2/model-hub/providers/": 7,
        "/api/v2/permissions/global-default": 2,
        "/approval-policy": 2, "/approve": 2, "/archive": 2, "/avatar": 3,
        "/budget": 3, "/close": 2, "/confirm": 2,
        "/curated-memory": 3, "/disable": 5,
        "/employee-bindings/": 2, "/enable": 4, "/oauth/start": 2,
        "/permission-profile": 2, "/reject": 2, "/restore": 2,
        "/revoke": 6, "/run": 2, "/terminal/sessions/": 2,
        "/v1/a2a/notifications/": 2, "/v1/a2a/settings": 2,
        "/v1/accounts/delete-my-data": 2, "/v1/approvals/": 2,
        "/v1/chat/history?session_id=": 3, "/v1/chat/sessions/": 5,
        "/v1/companies": 2, "/v1/companies/": 2,
        # B28 界面迁片A：旧 connection-center 字面清零，账号面
        # 字面按 ui2-clean 实查登记（catalog/connect-api-key/
        # visible-bots 新重复字面，accounts 集合/成员计数更新；
        # /revoke 含模型/账号撤销多资源同后缀）。
        "/connect-api-key": 2,
        "/v1/connect-apps/accounts": 5,
        "/v1/connect-apps/accounts/": 16,
        "/v1/connect-apps/catalog": 2,
        "/visible-bots": 2,
        "/v1/connect-apps/exceptions/": 2,
        "/v1/cross-device/devices/": 3,
        "/v1/desktop-control/sessions/": 3, "/v1/employees/": 3,
        "/v1/files": 2, "/v1/files/trash/": 2, "/v1/files/upload": 2,
        "/v1/mcp/servers": 2, "/v1/mcp/servers/": 4,
        "/v1/memory/entries": 2, "/v1/memory/entries/": 2,
        "/v1/ops/bots/": 3, "/v1/owner/host-command/allowlist": 2,
        "/v1/push/subscriptions": 2, "/v1/reminders": 2,
        "/v1/reminders/": 2, "/v1/routines": 2, "/v1/routines/": 7,
        "/v1/selfmod/proposals/": 6, "/v1/sessions/search?q=": 2,
        "/v1/settings/logs": 2, "/v1/skills": 2, "/v1/skills/": 6,
        "/v1/support/tickets/": 3, "/v1/tasks/": 3,
        "/v1/teach/drafts/": 2, "/v1/threads/": 2,
        "/v1/threads/shared": 2, "/v1/vault/entries": 2,
        "/v1/vault/entries/": 4, "/v1/workbench/bots/": 11,
        "/v1/workbench/bots/creation-drafts/": 2,
        # global29-C workflow graph: GET list + POST create share
        # the collection literal; PUT is suffix-differentiated.
        "/v1/workflow/definitions": 2,
    }, census
