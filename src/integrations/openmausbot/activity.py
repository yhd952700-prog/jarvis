"""OpenMausBot activity rows, transplanted for Jarvis.

Provenance
----------
Upstream project : OpenMausBot
Upstream commit  : a6a2b8b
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
from typing import Any, Mapping, Optional

OUTCOMES = ("ran", "failed", "running", "allowed", "denied", "waiting")

BUILTIN_LABELS = {
    "Bash": ("activity.tool.ranCommand", "Ran a command"),
    "Read": ("activity.tool.readFile", "Read a file"),
    "Edit": ("activity.tool.editedFile", "Edited a file"),
    "MultiEdit": ("activity.tool.editedFiles", "Edited files"),
    "Write": ("activity.tool.wroteFile", "Wrote a file"),
    "Glob": ("activity.tool.searchedFiles", "Searched files"),
    "Grep": ("activity.tool.searchedFiles", "Searched files"),
    "LS": ("activity.tool.listedFolder", "Listed a folder"),
    "WebSearch": ("activity.tool.searchedWeb", "Searched the web"),
    "WebFetch": ("activity.tool.fetchedPage", "Fetched a page"),
    "Skill": ("activity.tool.usedSkill", "Used a skill"),
    "Task": ("activity.tool.ranSubagent", "Ran a subagent"),
    "Agent": ("activity.tool.ranSubagent", "Ran a subagent"),
    "AskUserQuestion": ("activity.tool.askedQuestion",
                        "Asked you a question"),
    "TodoWrite": ("activity.tool.updatedTasks", "Updated its task list"),
    "update_plan": ("activity.tool.updatedTasks", "Updated its task list"),
}

TOOLKIT_NAMES = {
    "GMAIL": "Gmail", "GITHUB": "GitHub", "GOOGLESHEETS": "Google Sheets",
    "GOOGLECALENDAR": "Google Calendar", "GOOGLEDRIVE": "Google Drive",
    "GOOGLEDOCS": "Google Docs", "HUBSPOT": "HubSpot",
    "LINKEDIN": "LinkedIn", "YOUTUBE": "YouTube", "TWITTER": "X",
    "WHATSAPP": "WhatsApp", "ONEDRIVE": "OneDrive",
}


def humanize(raw: str) -> str:
    spaced = re.sub(r"_+", " ", str(raw or ""))
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", spaced)
    spaced = re.sub(r"\s+", " ", spaced).strip().lower()
    return spaced[0].upper() + spaced[1:] if spaced else str(raw or "")


def toolkit_name(slug: str) -> str:
    return TOOLKIT_NAMES.get(slug, slug[:1] + slug[1:].lower())


def describe_tool(tool: str) -> dict:
    """Upstream label derivation for one tool name."""
    name = str(tool or "")
    if name in BUILTIN_LABELS:
        key, label = BUILTIN_LABELS[name]
        return {"app": None, "label": label, "labelKey": key}
    return {"app": None, "label": humanize(name)}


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
        if self.outcome not in OUTCOMES:
            raise ValueError(f"unknown activity outcome: {self.outcome}")

    def to_dict(self) -> dict:
        row: dict[str, Any] = {
            "at": self.at, "threadId": self.thread_id,
            "tool": self.tool, "app": self.app, "label": self.label,
            "outcome": self.outcome,
        }
        if self.label_key:
            row["labelKey"] = self.label_key
        if self.app_key:
            row["appKey"] = self.app_key
        if self.turn_id:
            row["turnId"] = self.turn_id
        if self.request_id:
            row["requestId"] = self.request_id
        if self.summary:
            row["summary"] = self.summary
        return row


_TASK_OUTCOME = {
    "running": "running", "queued": "waiting", "blocked": "waiting",
    "completed": "ran", "failed": "failed", "cancelled": "denied",
}


def employee_activity(bot_id: str, snapshot: Any) -> dict:
    """Real-event activity for one employee (upstream row format).

    ``snapshot`` is the avatar-engine Snapshot; rows derive from its
    task states / waiting / blocked / collaboration only.
    """
    no_event = not getattr(snapshot, "last_event_id", None)
    state = "offline" if no_event else snapshot.state.value
    rows: list[dict] = []
    if not no_event:
        at = snapshot.updated_at_iso or ""
        thread_id = f"workbench-{bot_id}"
        for task in (getattr(snapshot, "task_states", {}) or {}).values():
            d = task.to_dict() if hasattr(task, "to_dict") else dict(task)
            outcome = _TASK_OUTCOME.get(str(d.get("status") or ""), "running")
            rows.append(ActivityRow(
                at=at, thread_id=thread_id, tool="Task", app="Team",
                label=describe_tool("Task")["label"],
                label_key=describe_tool("Task")["labelKey"],
                outcome=outcome,
                request_id=str(d.get("task_id") or "") or None,
            ).to_dict())
        activity = getattr(snapshot, "activity", None)
        if activity:
            rows.append(ActivityRow(
                at=at, thread_id=thread_id, tool="coordinate_bots",
                app="Team", label=humanize("coordinate_bots"),
                outcome="running",
                summary=str(activity.get("step") or "") or None,
            ).to_dict())
    return {
        "botId": bot_id,
        "state": state,
        "label": getattr(snapshot, "label_zh", "") if not no_event else "离线",
        "seq": max(int(getattr(snapshot, "last_seq", 0) or 0), 0),
        "lastEventId": getattr(snapshot, "last_event_id", None),
        "updatedAt": getattr(snapshot, "updated_at_iso", None),
        "rows": rows,
    }
