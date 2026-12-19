"""Rakazo computer status, transplanted for Jarvis.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo)
Upstream commit  : 1cf4ae3
Upstream path    : apps/api/src/computers/computer-status.ts
                   (toComputerStatus / resolveComputerWork;
                   ComputerStatus contract in @rakazo/contracts)
License          : Apache-2.0 (LICENSE.txt / NOTICE.txt beside this
                   package; attribution in THIRD_PARTY_NOTICES.md)

Transplanted semantics (upstream format verbatim, camelCase keys):
state normalisation (quarantined->error, suspending->running,
maintenance->booting, unknown->stopped), ``screenAvailable`` only
while running/booting without maintenance, ``busyBotName`` from the
work holder, and the takeover privacy rule -- only the person the
bot asked learns ``takeoverRequested``; everyone else is told
nothing is pending for them. ``controlLeaseId`` is emitted only for
the verified holder; Jarvis has no such lease, so it is never
fabricated.

Jarvis adaptation: the computer record is derived by the gateway
from real desktop-session / browser / terminal state; no session
means state ``stopped`` and ``screenAvailable`` False (honest, no
fake screen). Disk-full percent is omitted unless real disk figures
are supplied.
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

DISK_WARNING_PERCENT = 90


def _disk_percent(computer: Mapping[str, Any]) -> Optional[float]:
    used, free = computer.get("diskUsedBytes"), computer.get("diskFreeBytes")
    if used is None or free is None:
        return None
    total = float(used) + float(free)
    return (float(used) / total * 100.0) if total > 0 else None


def to_computer_status(bot_id: str,
                       computer: Optional[Mapping[str, Any]],
                       work: Optional[Mapping[str, Any]] = None,
                       shared: bool = False,
                       viewer_id: Optional[str] = None) -> dict:
    """Upstream toComputerStatus over a Jarvis-derived computer row."""
    work = work or {"busyBotName": None, "takeoverRequested": False}
    kind = str((computer or {}).get("kind") or "local")
    raw_state = str((computer or {}).get("state") or "stopped")
    if computer and computer.get("maintenanceId"):
        state = "booting"
    elif raw_state == "quarantined":
        state = "error"
    elif raw_state == "suspending":
        state = "running"
    elif raw_state in ("stopped", "booting", "running", "suspended",
                       "error"):
        state = raw_state
    else:
        state = "stopped"
    status: dict[str, Any] = {
        "botId": bot_id,
        "mode": "dedicated"
        if computer and computer.get("scope") != "team" else "team",
        "kind": kind,
        "state": state,
        "controlHolder": str((computer or {}).get("controlHolder")
                             or "none"),
        "controlBotId": (computer or {}).get("controlBotId"),
        "takeoverRequested": bool(work.get("takeoverRequested")) and (
            not viewer_id or work.get("takeoverUserId") == viewer_id),
        "screenAvailable": bool(computer)
        and not computer.get("maintenanceId")
        and state in ("running", "booting"),
        "screenWidth": int((computer or {}).get("screenWidth") or 1280),
        "screenHeight": int((computer or {}).get("screenHeight") or 800),
        "homeRevision": (computer or {}).get("homeRevision"),
        "busyBotName": work.get("busyBotName"),
        "canUpdate": bool((computer or {}).get("canUpdate")),
        "terminalAvailable": bool((computer or {}).get("terminalAvailable")),
    }
    if computer and computer.get("id"):
        status["computerId"] = computer["id"]
    if shared:
        status["shared"] = True
    percent = _disk_percent(computer) if computer else None
    if percent is not None and percent >= DISK_WARNING_PERCENT and \
            percent > float(computer.get("diskDismissedPercent") or 0):
        status["diskFullPercent"] = percent
    return status
