"""fe26/adapter: zero-call remainder + duplicate-channel convergence.

Baseline 6b75ecf2 (fe25 merge, 383 keys): full re-audit found keys
unique, host zero-call exactly [apiBase], and 19 exported wrappers
duplicating a canonical channel to the same backend surface.
Disposition (no new top-level entry, zero new CSS, no fake wiring):
- apiBase: export key deleted, internal var kept. Its only external
  consumer was the loopback-safety test, which now observes the
  actual fetch URL connect() issues (stronger, end-to-end).
- Exact duplicates deleted whole (function + key), host rewired to
  the canonical channel: govStatus/govEstop/govEstopClear
  (= governanceStatus/governanceEmergencyStop/Clear),
  opsHealth (= systemHealth), opsAbout (= aboutInfo),
  opsBackupStatus/opsBackupRun (= backupStatus/backupRunNow),
  opsDevices/opsPairCode/opsDeviceRevoke (= listPairedDevices/
  createPairingCode/revokePairedDevice), generateVaultPassword
  (= vaultGeneratePassword), whitelistGrant (= grantTool with
  tool_name control_desktop), artifactText (= readFileContent,
  host maps the same fields), listMemory (= listMemoryEntries),
  deleteMemory (= deleteMemoryEntry, now space-scoped),
  getTaskDetail (= getTask with run_limit), pushSubscribe
  (= registerPushSubscription, validated), setPushEnabled
  (= pushSetEnabled; mapped result was unused), pushTest
  (= sendPushTest, now the single mapped channel).
Keys 383 -> 363, host zero-call 1 -> 0.
Remaining same-literal groups are method- or suffix-differentiated
(GET vs POST on one path, /skills/{id}/audit vs /bindings, task
list vs per-bot assignee aggregation, delete-my-data dry_run
preview vs confirm); healthBar/saveTimezone are shape-mapping
wrappers over the single channel, not second channels.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")

DELETED = (
    "govStatus", "govEstop", "govEstopClear", "opsHealth", "opsAbout",
    "opsBackupStatus", "opsBackupRun", "opsDevices", "opsPairCode",
    "opsDeviceRevoke", "generateVaultPassword", "whitelistGrant",
    "artifactText", "listMemory", "deleteMemory", "getTaskDetail",
    "setPushEnabled", "pushTest",
)
CANONICAL_HOST_CALLS = (
    "A.governanceStatus(", 'A.governanceEmergencyStop("manual")',
    "A.governanceEmergencyStopClear(", "A.systemHealth(",
    "A.aboutInfo(", "A.backupStatus(", "A.backupRunNow(",
    "A.listPairedDevices(", "A.createPairingCode(",
    "A.revokePairedDevice(", "JarvisAdapter.vaultGeneratePassword(",
    'A.grantTool(id,"control_desktop")', "A.readFileContent(",
    "JarvisAdapter.listMemoryEntries({q:st.q",
    "JarvisAdapter.deleteMemoryEntry(id,spaceId())",
    "A.getTask(taskId(cur),undefined,50)",
    "JarvisAdapter.registerPushSubscription(",
    "A.pushSetEnabled(true)", "A.pushSetEnabled(false)",
    "JarvisAdapter.sendPushTest(",
)
# Converged endpoints: exactly one literal in the adapter segment.
SINGLE_LITERAL_ENDPOINTS = (
    '"/v1/about"', '"/v1/system/health"', '"/v1/a2a/backup/status"',
    '"/v1/a2a/backup/run-now"', '"/v1/governance/control/status"',
    '"/v1/governance/control/emergency-stop"',
    '"/v1/governance/control/emergency-stop/clear"',
    '"/v1/governance/tool-whitelist/grant"',
    '"/v1/vault/generate-password"', '"/v1/push/test"',
    '"/v1/cross-device/pairing-codes"',
)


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
    for name in DELETED:
        assert not re.search(r"\b" + name + r"\b", author), name
    # pushSubscribe: adapter wrapper gone; host subscribe flow stays
    segment = _adapter_segment(author)
    assert "function pushSubscribe(" not in segment
    assert "pushSubscribe: pushSubscribe" not in segment
    assert "async function pushSubscribe()" in author
    # apiBase: internal var stays, export key gone
    assert "var apiBase = _api.base;" in segment
    assert "apiBase: apiBase" not in segment
    for call in CANONICAL_HOST_CALLS:
        assert call in author, call


def test_converged_endpoints_single_literal():
    segment = _adapter_segment(_author())
    for literal in SINGLE_LITERAL_ENDPOINTS:
        assert segment.count(literal) == 1, (literal, segment.count(literal))
    # files/content: readFileContent is the single channel
    assert segment.count("/v1/files/content?path=") == 1
    # memory entries list: one GET construction (createMemory POST
    # is the method-differentiated sibling on the same path)
    assert segment.count('"/v1/memory/entries" + qsOf') == 1
