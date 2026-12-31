"""Rakazo computer status, transplanted for Jarvis.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo)
Upstream commit  : 1cf4ae3349e602973d8212eb30edb941a26698b3
Upstream path    : apps/api/src/computers/computer-status.ts
                   (toComputerStatus / resolveComputerWork;
                   ComputerStatus contract in @rakazo/contracts)
License          : Apache-2.0 (LICENSE.txt / NOTICE.txt beside this
                   package; attribution in THIRD_PARTY_NOTICES.md)

The status judgement (state normalisation
quarantined->error, suspending->running,
maintenance->booting, unknown->stopped,
``screenAvailable`` only while running/booting
without maintenance, ``busyBotName`` from the
work holder, the takeover privacy rule -- only
the person the bot asked learns
``takeoverRequested`` -- and the disk-full
warning) is the ONE authority of the TypeScript
core ``sidecar/src/computer-status-judgement.ts``
(dual-engine 224A, IPC ``computer.status``,
global_legacy envelope); the former Python
judgement was deleted. This module is only an
adapter: it probes in the old order staged per
phase (work truthiness, kind/state extraction,
maintenance and state equality probes, scope,
holder, takeover, screen maintenance,
dimensions, busy name, capability flags, id,
shared, then disk figures and only past the
warning line the dismissed percent), extracts
typed facts only (truthiness/equality booleans,
dimension decimal text, float bit patterns) and
refills ids/names/payload values locally by
slot. Ids, names and exception text never cross
IPC. Core unavailable fails closed: no computer
verdict is fabricated.

Jarvis adaptation: the computer record is derived by the gateway
from real desktop-session / browser / terminal state; no session
means state ``stopped`` and ``screenAvailable`` False (honest, no
fake screen). ``controlLeaseId`` is emitted only for the verified
holder upstream; Jarvis has no such lease, so it is never
fabricated. Disk-full percent is omitted unless real disk
figures are supplied.
"""
from __future__ import annotations

import struct
from collections.abc import Mapping
from typing import Any

DISK_WARNING_PERCENT = 90

_KNOWN_STATES = ("stopped", "booting", "running", "suspended", "error")


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer_status_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    return judge("computer_status", GLOBAL_SPACE, params)


def _float_bits(value: float) -> str:
    return struct.pack(">d", value).hex()


def to_computer_status(bot_id: str,
                       computer: Mapping[str, Any] | None,
                       work: Mapping[str, Any] | None = None,
                       shared: bool = False,
                       viewer_id: str | None = None) -> dict:
    """Upstream toComputerStatus over a Jarvis-derived computer row."""
    work = work or {"busyBotName": None, "takeoverRequested": False}
    kind = str((computer or {}).get("kind") or "local")
    raw_state = str((computer or {}).get("state") or "stopped")
    maintenance_truthy: bool | None = None
    eq_quarantined: bool | None = None
    eq_suspending: bool | None = None
    known_matches: list[bool] | None = None
    if computer:
        maintenance_truthy = bool(computer.get("maintenanceId"))
    if maintenance_truthy is not True:
        eq_quarantined = bool(raw_state == "quarantined")
        if not eq_quarantined:
            eq_suspending = bool(raw_state == "suspending")
            if not eq_suspending:
                known_matches = []
                for label in _KNOWN_STATES:
                    matched = bool(raw_state == label)
                    known_matches.append(matched)
                    if matched:
                        break
    mode_computer_truthy = bool(computer)
    scope_ne_team: bool | None = None
    if mode_computer_truthy:
        scope_ne_team = bool(computer.get("scope") != "team")  # type: ignore[union-attr]
    control_holder = str((computer or {}).get("controlHolder") or "none")
    control_bot_id = (computer or {}).get("controlBotId")
    takeover_bool = bool(work.get("takeoverRequested"))
    viewer_truthy: bool | None = None
    takeover_eq_result: Any = None
    if takeover_bool:
        viewer_truthy = bool(viewer_id)
        if viewer_truthy:
            takeover_eq_result = work.get("takeoverUserId") == viewer_id
    screen_computer_bool = bool(computer)
    screen_maintenance_truthy: bool | None = None
    if screen_computer_bool:
        screen_maintenance_truthy = bool(
            computer.get("maintenanceId"))  # type: ignore[union-attr]
    screen_width = int((computer or {}).get("screenWidth") or 1280)
    screen_height = int((computer or {}).get("screenHeight") or 800)
    home_revision = (computer or {}).get("homeRevision")
    busy_bot_name = work.get("busyBotName")
    can_update = bool((computer or {}).get("canUpdate"))
    terminal_available = bool((computer or {}).get("terminalAvailable"))
    id_computer_truthy = bool(computer)
    id_truthy: bool | None = None
    computer_id: Any = None
    if id_computer_truthy:
        id_truthy = bool(computer.get("id"))  # type: ignore[union-attr]
        if id_truthy:
            computer_id = computer["id"]  # type: ignore[index]
    shared_truthy = bool(shared)

    verdict = _judge({
        "phase": "status",
        "maintenance_truthy": maintenance_truthy,
        "eq_quarantined": eq_quarantined,
        "eq_suspending": eq_suspending,
        "known_matches": known_matches,
        "mode_computer_truthy": mode_computer_truthy,
        "scope_ne_team": scope_ne_team,
        "takeover_bool": takeover_bool,
        "viewer_truthy": viewer_truthy,
        "screen_computer_bool": screen_computer_bool,
        "screen_maintenance_truthy": screen_maintenance_truthy,
        "screen_width": str(screen_width),
        "screen_height": str(screen_height),
        "can_update": can_update,
        "terminal_available": terminal_available,
        "id_computer_truthy": id_computer_truthy,
        "id_truthy": id_truthy,
        "shared_truthy": shared_truthy,
    })
    refill = {
        "botId": bot_id,
        "mode": verdict["mode"],
        "kind": kind,
        "state": verdict["state"],
        "controlHolder": control_holder,
        "controlBotId": control_bot_id,
        "takeoverRequested": (
            takeover_eq_result
            if verdict["takeover_kind"] == "eq_result"
            else verdict["takeover_kind"] == "true"),
        "screenAvailable": verdict["screen_available"],
        "screenWidth": screen_width,
        "screenHeight": screen_height,
        "homeRevision": home_revision,
        "busyBotName": busy_bot_name,
        "canUpdate": verdict["can_update"],
        "terminalAvailable": verdict["terminal_available"],
        "computerId": computer_id,
        "shared": True,
    }
    status: dict[str, Any] = {
        slot: refill[slot] for slot in verdict["slots"]}

    disk_computer_truthy = bool(computer)
    used_none: bool | None = None
    free_none: bool | None = None
    used_bits: str | None = None
    free_bits: str | None = None
    used2_bits: str | None = None
    if disk_computer_truthy:
        used = computer.get("diskUsedBytes")  # type: ignore[union-attr]
        free = computer.get("diskFreeBytes")  # type: ignore[union-attr]
        used_none = used is None
        free_none = free is None
        if not used_none and not free_none:
            used_float = float(used)
            free_float = float(free)
            total = used_float + free_float
            used_bits = _float_bits(used_float)
            free_bits = _float_bits(free_float)
            if total > 0:
                used2_bits = _float_bits(float(used))
    disk_verdict = _judge({
        "phase": "disk",
        "computer_truthy": disk_computer_truthy,
        "used_none": used_none,
        "free_none": free_none,
        "used_bits": used_bits,
        "free_bits": free_bits,
        "used2_bits": used2_bits,
    })
    if disk_verdict["needs_dismissed"]:
        dismissed = float(
            computer.get("diskDismissedPercent") or 0)  # type: ignore[union-attr]
        final = _judge({
            "phase": "disk_final",
            "percent_bits": disk_verdict["percent_bits"],
            "dismissed_bits": _float_bits(dismissed),
        })
        if final["include"]:
            status["diskFullPercent"] = struct.unpack(
                ">d", bytes.fromhex(final["percent_bits"]))[0]
    return status
