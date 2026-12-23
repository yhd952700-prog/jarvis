"""fe27/adapter: duplicate-channel sweep continues, zero-call held at 0.

Baseline 854d12c5 (fe26 merge, 367 keys): full re-audit found keys
unique, host zero-call [], host A.*/JarvisAdapter.* calls subset of
exported keys (fe25 guard). Exact-duplicate hunt over the adapter
segment (method + path-literal signature, plus literal-subset pairs
for ternary toggle branches) found one remaining exact duplicate
pair:
- enableSkill/disableSkill POST /v1/skills/{id}/enable|disable,
  byte-equivalent to the two branches of setSkillEnabled (which
  additionally needId-validates the skill id). Deleted whole
  (function + key); both host callers rewired to setSkillEnabled
  (skills modal enable/disable), joining the pages35 toggle that
  already used the canonical channel.
Keys 367 -> 365, host zero-call stays 0.
Remaining same-signature groups are differentiated, registered not
deleted: loadHistory/loadOlderHistory/loadHistoryBySession (same
GET /v1/chat/history; older adds before-cursor + null guard,
BySession maps title/text shape), patchProvider/
setProviderOwnership (same PATCH; latter is the camelCase ->
snake_case ownership shape-mapping wrapper, like saveTimezone/
healthBar), deleteMyDataPreview/Confirm (dry_run preview vs
confirm). Literal-subset pairs deleteEmployee/removeCuratedMemory,
deleteBotAvatar and revokePairedDevice/unbindDeviceEmployee are
suffix-differentiated resources, not duplicate channels.
"""
from __future__ import annotations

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


def test_deleted_duplicates_gone_canonical_wired():
    author = _author()
    for name in ("enableSkill", "disableSkill"):
        assert not re.search(r"\b" + name + r"\b", author), name
    for call in (
        "JarvisAdapter.setSkillEnabled(sid,true,body)",
        "JarvisAdapter.setSkillEnabled(id,false)",
        "A.setSkillEnabled(id,!en,body)",
    ):
        assert call in author, call


def test_skill_toggle_single_channel_literals():
    segment = _adapter_segment(_author())
    # One /enable + one /disable construction per toggle resource:
    # channels, chat-tools, mcp servers, routines, skills (canonical
    # setSkillEnabled) = 5 pairs; /enable has one extra (workflow
    # definitions, no disable), /disable one extra (app-account).
    # A resurrected enableSkill/disableSkill pair would push both +1.
    assert segment.count('"/enable"') == 6
    assert segment.count('"/disable"') == 6
    assert segment.count(
        'body: confirmBody || {}') == 1  # setSkillEnabled body
