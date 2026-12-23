"""自动纠错闸 / 反思复盘校验 / 经验候选台账（智能20 之 2/7/8）。

存量权威保留：机主纠正规矩库 src.ai.correction_rules、反思循环
src.ai.reasoning.reflection、技能提取管线。无成熟开源纠错/复盘整包
（整包 Runtime 即第二系统，G）；本模块只补确定性闸门与结构校验：
同类失败两次换路线、敏感动作永不自动重试、经验只进候选不自动生效。
"""
from __future__ import annotations

import itertools
from typing import Any

from ._common import IntelError, nonneg_int, require_space, same_space_items

SENSITIVE_ACTIONS = {"send", "payment", "delete", "contract", "publish"}


def retry_gate(space_id: str, *, attempts: Any, action_kind: str,
               max_attempts: Any = 3) -> dict:
    space = require_space(space_id)
    cap = nonneg_int(max_attempts, "max_attempts")
    if cap == 0:
        raise IntelError("max_attempts must be positive")
    if not isinstance(action_kind, str) or not action_kind.strip():
        raise IntelError("action_kind required")
    kept, dropped = same_space_items(space, attempts, "attempts")
    classes = []
    for att in kept:
        cls = att.get("failure_class")
        if not isinstance(cls, str) or not cls.strip():
            raise IntelError("failure_class required per attempt")
        classes.append(cls)
    sensitive = action_kind in SENSITIVE_ACTIONS
    repeated = [c for c in set(classes) if classes.count(c) >= 2]
    if sensitive:
        verdict = "approval_required_no_auto_retry"
    elif len(classes) >= cap:
        verdict = "stop_max_attempts"
    elif repeated:
        verdict = "switch_route_same_failure_twice"
    else:
        verdict = "retry_allowed_change_one_variable"
    return {"space_id": space, "verdict": verdict,
            "attempts": len(classes), "repeated_failure_classes": sorted(repeated),
            "auto_retry": verdict == "retry_allowed_change_one_variable",
            "approval_required": sensitive,
            "dropped_cross_space": dropped}


def postmortem_check(space_id: str, *, record: Any) -> dict:
    """Structured postmortem completeness; one changed variable only."""
    space = require_space(space_id)
    if not isinstance(record, dict):
        raise IntelError("record required")
    if record.get("space_id") not in (None, space):
        raise IntelError("record belongs to another space")
    missing = [f for f in ("root_cause", "evidence_ref", "preventive_action")
               if not (isinstance(record.get(f), str) and record[f].strip())]
    changed = record.get("changed_variable")
    multi = isinstance(changed, list) and len(changed) > 1
    if not changed or (isinstance(changed, list) and not changed):
        missing.append("changed_variable")
    return {"space_id": space, "complete": not missing and not multi,
            "missing": missing, "multiple_variables_changed": multi,
            "entered_memory": False}


class ExperienceLedger:
    """Candidate experiences: evidence+scope required, never auto-applied.

    Conflicting candidates (same scope+key, different text) are kept
    side by side for ruling; nothing overwrites a standing rule.
    """

    def __init__(self) -> None:
        self._rows: list[dict] = []
        self._ids = itertools.count(1)

    def add(self, space_id: str, *, key: str, text: str, evidence_ref: str,
            scope: str, expires_at: str | None = None) -> dict:
        space = require_space(space_id)
        for name, val in (("key", key), ("text", text),
                          ("evidence_ref", evidence_ref), ("scope", scope)):
            if not isinstance(val, str) or not val.strip():
                raise IntelError(f"{name} required")
        conflict = any(r["space_id"] == space and r["scope"] == scope
                       and r["key"] == key and r["text"] != text
                       for r in self._rows)
        row = {"id": next(self._ids), "space_id": space, "key": key,
               "text": text, "evidence_ref": evidence_ref, "scope": scope,
               "expires_at": expires_at, "status": "candidate",
               "conflict": conflict, "auto_applied": False}
        self._rows.append(row)
        return dict(row)

    def list(self, space_id: str) -> list[dict]:
        space = require_space(space_id)
        return [dict(r) for r in self._rows if r["space_id"] == space]
