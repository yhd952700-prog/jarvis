"""fe30/adapter: zero-call guard re-audit, differentiation registry closed.

Baseline 862c6d6c (fe29 merge, 364 keys): full re-audit found keys
unique (364), host property accesses exactly equal to the exported
key set (364 = 364), host calls 359 subset of exported keys,
zero-call [], no unexported access, no bracket/destructuring
access, and islands TS JarvisAdapter mentions (5) all exported.
Exported surface = 358 function definitions + exactly 6 value keys
(apiRejected, connected, gatewayReconnect, live, modeReason,
sessionInfo); 423 top-level definitions, no duplicate names.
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
    assert len(defs) == 426, len(defs)  # +saveFileContent +opsBackendDStatus/opsChaosDrill
    assert len({name for _, name, _ in defs}) == 426
