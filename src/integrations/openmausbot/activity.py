"""OpenMausBot activity rows, transplanted for Jarvis.

Provenance
----------
Upstream project : OpenMausBot
Upstream commit  : a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11
Upstream paths   : packages/phone-protocol/src/activity.ts
                   (ActivityRow / ActivityOutcome, re-exported by
                   shared/activity.ts), server/activity.ts
                   (tool label derivation: BUILTIN_LABELS, humanize,
                   toolkitName)
License          : Apache-2.0 (LICENSE.txt / NOTICE.txt beside this
                   package; attribution in THIRD_PARTY_NOTICES.md)
                   enterprise/ was not read or touched.

Transplanted format (upstream keys verbatim): one activity-log line
``{at, threadId, turnId?, requestId?, tool, app, label, labelKey?,
appKey?, summary?, outcome}`` with outcome in
ran/failed/running/allowed/denied/waiting. Tool labels derive the
upstream way: builtin table first, humanised fallback.

The judgement (builtin label table, humanise spacing, toolkit
display names, outcome validation and conditional slot order,
offline state, task status -> outcome mapping, collaboration row,
seq clamp) is the ONE authority of the TypeScript core
``sidecar/src/activity-rows-judgement.ts`` (dual-engine 225A, IPC
``activity.rows``, global_legacy envelope); the former Python
judgement was deleted. This module is only an adapter: it probes
in the old order (snapshot attributes, task dict extraction,
status membership, request/summary extraction, then label/seq/
last-event probes), extracts typed facts only (truthiness/
membership booleans, per-character classes, matched enum text,
seq decimal text) and refills ids/timestamps/labels/summaries
locally by slot. Ids, summaries and exception text never cross
IPC. Core unavailable fails closed: no activity verdict is
fabricated.

Jarvis adaptation: rows are built only from real avatar-engine
events (task states, waiting/blocked tasks, collaboration activity)
-- no event, no row; an employee with no runtime event is
``offline`` with empty rows, never a fabricated "working" line.
Space filtering happens in the caller (workbench bots list /
activity endpoint) before this core is invoked.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional

OUTCOMES = ("ran", "failed", "running", "allowed", "denied", "waiting")

# Membership-probe vocabularies only: the adapter probes these
# sets exactly where legacy probed its tables (hash/eq order),
# and the label/name/outcome mapping itself lives in the TS core.
_BUILTIN_KEYS = frozenset({
    "Bash", "Read", "Edit", "MultiEdit", "Write", "Glob", "Grep",
    "LS", "WebSearch", "WebFetch", "Skill", "Task", "Agent",
    "AskUserQuestion", "TodoWrite", "update_plan",
})
_TOOLKIT_KEYS = frozenset({
    "GMAIL", "GITHUB", "GOOGLESHEETS", "GOOGLECALENDAR",
    "GOOGLEDRIVE", "GOOGLEDOCS", "HUBSPOT", "LINKEDIN", "YOUTUBE",
    "TWITTER", "WHATSAPP", "ONEDRIVE",
})
_TASK_STATUS_KEYS = frozenset({
    "running", "queued", "blocked", "completed", "failed",
    "cancelled",
})

_WHITESPACE = re.compile(r"\s")


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.activity_rows_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    return judge("activity_rows", GLOBAL_SPACE, params)


def _classes(text: str) -> list[int]:
    classes = []
    for ch in text:
        if ch == "_":
            classes.append(1)
        elif "a" <= ch <= "z" or "0" <= ch <= "9":
            classes.append(2)
        elif "A" <= ch <= "Z":
            classes.append(3)
        elif _WHITESPACE.match(ch):
            classes.append(4)
        else:
            classes.append(0)
    return classes


def _refill_humanize(text: str, verdict: dict[str, Any],
                     raw: Any) -> str:
    if verdict["empty"]:
        return str(raw or "")
    spaced = "".join(
        " " if unit == -1 else text[unit]
        for unit in verdict["units"])
    lowered = spaced.lower()
    return lowered[0].upper() + lowered[1:]


def humanize(raw: str) -> str:
    text = str(raw or "")
    verdict = _judge({"phase": "humanize", "classes": _classes(text)})
    return _refill_humanize(text, verdict, raw)


def toolkit_name(slug: str) -> str:
    fallback = slug[:1] + slug[1:].lower()
    hit = slug in _TOOLKIT_KEYS
    verdict = _judge({
        "phase": "toolkit",
        "hit": hit,
        "slug": slug if hit else None,
    })
    return verdict["name"] if verdict["kind"] == "mapped" else fallback


def describe_tool(tool: str) -> dict:
    """Upstream label derivation for one tool name."""
    name = str(tool or "")
    hit = name in _BUILTIN_KEYS
    if hit:
        verdict = _judge({
            "phase": "describe", "hit": True, "name": name,
            "classes": None,
        })
        return {"app": None, "label": verdict["label"],
                "labelKey": verdict["label_key"]}
    # Legacy humanize(name) re-probes str(name or "").
    text = str(name or "")
    verdict = _judge({
        "phase": "describe", "hit": False, "name": None,
        "classes": _classes(text),
    })
    return {"app": None,
            "label": _refill_humanize(text, verdict, name)}


@dataclass(frozen=True)
class ActivityRow:
    at: str
    thread_id: str
    tool: str
    app: Optional[str]
    label: str
    outcome: str
    label_key: Optional[str] = None
    app_key: Optional[str] = None
    turn_id: Optional[str] = None
    request_id: Optional[str] = None
    summary: Optional[str] = None

    def __post_init__(self):
        matches = []
        for label in OUTCOMES:
            matched = bool(self.outcome == label)
            matches.append(matched)
            if matched:
                break
        verdict = _judge({
            "phase": "row_validate",
            "outcome_matches": matches,
        })
        if not verdict["valid"]:
            raise ValueError(
                f"unknown activity outcome: {self.outcome}")

    def to_dict(self) -> dict:
        verdict = _judge({
            "phase": "row",
            "label_key_truthy": bool(self.label_key),
            "app_key_truthy": bool(self.app_key),
            "turn_id_truthy": bool(self.turn_id),
            "request_id_truthy": bool(self.request_id),
            "summary_truthy": bool(self.summary),
        })
        refill = {
            "at": self.at, "threadId": self.thread_id,
            "tool": self.tool, "app": self.app, "label": self.label,
            "outcome": self.outcome, "labelKey": self.label_key,
            "appKey": self.app_key, "turnId": self.turn_id,
            "requestId": self.request_id, "summary": self.summary,
        }
        return {slot: refill[slot] for slot in verdict["slots"]}


def employee_activity(bot_id: str, snapshot: Any) -> dict:
    """Real-event activity for one employee (upstream row format).

    ``snapshot`` is the avatar-engine Snapshot; rows derive from its
    task states / waiting / blocked / collaboration only.
    """
    no_event = not getattr(snapshot, "last_event_id", None)
    state_value = None
    at = ""
    thread_id = ""
    task_facts: list[dict[str, Any]] = []
    request_ids: list[Any] = []
    activity_truthy: bool | None = None
    summary: Any = None
    summary_truthy: bool | None = None
    if not no_event:
        state_value = snapshot.state.value
        at = snapshot.updated_at_iso or ""
        thread_id = f"workbench-{bot_id}"
        for task in (getattr(snapshot, "task_states", {}) or {}).values():
            d = task.to_dict() if hasattr(task, "to_dict") else dict(task)
            status = str(d.get("status") or "")
            hit = status in _TASK_STATUS_KEYS
            request_id = str(d.get("task_id") or "") or None
            request_ids.append(request_id)
            task_facts.append({
                "status_hit": hit,
                "status": status if hit else None,
                "request_id_truthy": bool(request_id),
            })
        activity = getattr(snapshot, "activity", None)
        activity_truthy = bool(activity)
        if activity_truthy:
            summary = str(activity.get("step") or "") or None
            summary_truthy = bool(summary)
    label_zh = getattr(snapshot, "label_zh", "") if not no_event else None
    seq_int = int(getattr(snapshot, "last_seq", 0) or 0)
    last_event_id = getattr(snapshot, "last_event_id", None)
    updated_at = getattr(snapshot, "updated_at_iso", None)

    verdict = _judge({
        "phase": "employee",
        "no_event": no_event,
        "tasks": task_facts,
        "activity_truthy": activity_truthy,
        "summary_truthy": summary_truthy,
        "seq_text": str(seq_int),
    })
    rows: list[dict] = []
    task_index = 0
    for plan in verdict["rows"]:
        if plan["kind"] == "task":
            refill = {
                "at": at, "threadId": thread_id, "tool": "Task",
                "app": "Team", "label": plan["label"],
                "outcome": plan["outcome"],
                "labelKey": plan["label_key"],
                "requestId": request_ids[task_index],
            }
            task_index += 1
        else:
            refill = {
                "at": at, "threadId": thread_id,
                "tool": "coordinate_bots", "app": "Team",
                "label": _refill_humanize(
                    "coordinate_bots",
                    {"empty": plan["label_empty"],
                     "units": plan["label_units"]},
                    "coordinate_bots"),
                "outcome": plan["outcome"],
                "summary": summary,
            }
        rows.append({slot: refill[slot] for slot in plan["slots"]})
    return {
        "botId": bot_id,
        "state": "offline" if verdict["state_kind"] == "offline"
        else state_value,
        "label": label_zh if verdict["label_kind"] == "snapshot"
        else "离线",
        "seq": int(verdict["seq"]),
        "lastEventId": last_event_id,
        "updatedAt": updated_at,
        "rows": rows,
    }
