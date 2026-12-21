"""fe28/adapter: zero-call guard re-audit, one true duplicate deleted.

Baseline a7aa75a4 (fe27 merge, 365 keys): full re-audit found keys
unique, host zero-call [], host A.*/JarvisAdapter.* calls and
property accesses subset of exported keys (fe25 guard, 360 calls /
365 props). Same-signature sweep (method + path-literal set,
literal-subset pairs, ternary toggle branches, delegation edges
between exported functions) re-verified every fe26/fe27 registry
item as differentiated, and found one remaining true duplicate
the literal sweep could not see because it delegates instead of
building a path:
- cancelTask(id, spaceId) was a pure fixed-argument alias,
  batchTask set_status/cancelled, byte-equivalent to
  setTaskStatus(id, "cancelled", spaceId) with no validation or
  shape mapping of its own (same class as fe26 whitelistGrant /
  getTaskDetail). Deleted whole (function + key); all three host
  callers (task cancel, bulk cancel, stop-current-task) rewired
  to the canonical setTaskStatus channel, arguments unchanged
  (the stop caller passed no spaceId and still passes none).
Keys 365 -> 364, host zero-call stays 0.
Differentiated groups re-verified item by item, registered not
deleted: loadHistory/loadOlderHistory/loadHistoryBySession
(before-cursor + null guard / title-shape mapping),
patchProvider/setProviderOwnership (putOwnership camelCase ->
snake_case shape mapping), deleteMyDataPreview/Confirm
(dry_run true vs false), saveTimezone (needId + field mapping
over updateAccountSettings), healthBar (field mapping over
systemHealth), reassignTask (assign action + assignee shape
mapping over internal batchTask), listSkillBindings vs
skillBindings (employee axis vs skill axis), backupRestoreLatest
vs opsBackupRestore (implicit latest vs explicit backup_id),
closeSupportTicket vs setSupportTicketStatus (distinct backend
/close vs /status endpoints), and every same-prefix group is
suffix-differentiated (/ack vs /resolve, /runs vs /share,
/bindings vs /audit, /restore vs /purge, selfMod five actions,
toggle ternaries setChatTool/setMcpServerEnabled/
setRoutineEnabled/setSkillEnabled/setEmployeePaused/
decideApprovalRequest/decideSkillDraft/
decideSkillDraftApproval have no single-branch siblings left).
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


def test_cancel_task_alias_gone_canonical_wired():
    author = _author()
    assert not re.search(r"\bcancelTask\b", author)
    for call in (
        'JarvisAdapter.setTaskStatus(id,"cancelled",spaceId())',
        'A.setTaskStatus(tid,"cancelled")',
        "JarvisAdapter.setTaskStatus(id,status,spaceId())",
    ):
        assert call in author, call
    # Bulk + single cancel share the one canonical call form.
    assert author.count(
        'JarvisAdapter.setTaskStatus(id,"cancelled",spaceId())') == 2


def test_task_batch_single_channel_literals():
    segment = _adapter_segment(_author())
    # One batch endpoint construction (internal batchTask), one
    # set_status body (setTaskStatus), one assign body
    # (reassignTask shape mapping). A resurrected cancelTask
    # alias would push set_status to 2.
    assert segment.count('"/v1/tasks/batch"') == 1
    assert segment.count('action:"set_status"') == 1
    assert segment.count('action:"assign"') == 1
    assert "batchTask: batchTask" not in segment  # internal only


def test_differentiated_registry_markers_present():
    segment = _adapter_segment(_author())
    # delete-my-data dry_run preview vs confirm
    assert segment.count("dry_run: true") == 1
    assert segment.count("dry_run: false") == 1
    # loadHistory trio differentiation
    assert "&before=" in segment  # loadOlderHistory cursor
    assert "olderCursor == null" in segment  # null guard
    # shape-mapping wrappers keep their mapping, not bare aliases
    assert "putOwnership({}, ownership || {})" in segment
    assert 'updateAccountSettings({ timezone: needId(timezone, "时区") })' \
        in segment
    assert "cpu_percent" in segment  # healthBar mapping
    # suffix-differentiated siblings stay distinct endpoints
    for suffix in ('"/ack"', '"/resolve"', '"/runs"', '"/share"',
                   '"/bindings"', '"/restore"', '"/purge"',
                   '"/close"', '"/status"'):
        assert suffix in segment, suffix
