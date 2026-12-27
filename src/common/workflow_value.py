"""Workflow judgement (workflow check 2026-12-26).

Single authority for the store shape of a workflow as
``src/workflow/store.py`` owns it: definitions, runs and
triggers (write faces refuse, read faces clean stored rows
and never rewrite them).  Definition *graph* judgement
(nodes/edges/conditions/trigger normalisation) stays with
the TS core ``sidecar/src/workflow-definition.ts``; this
module judges only the shape around it, so a definition the
core normalised always passes, while a direct store caller
can no longer land a list name (sqlite bind crash), an
``enabled="false"`` that reads enabled, a garbage interval
that crashes ``sync_triggers`` *after* the definition row
landed (half-created definition), a daily ``99:99`` that
crashes ``_next_daily_due``, an unknown trigger type that
lands as a dead row, list inputs/payloads, a string
``def_version``, list owners/space (repr identity), or a
bare-string owners filter split per character (``"alice"``
invisible, owner ``"a"`` visible).  Stored bad rows
(``enabled='false'``, non-dict JSON, garbage version /
segment / timestamps) crashed or rode out verbatim into
consumers that call ``.get`` on them.

Primitive shape judgement (id/label/text/int/epoch) is
delegated to ``src/common/step_value.py`` -- one authority,
no second copy.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from src.common.step_value import (
    step_epoch_or_none,
    step_id_or_none,
    step_int_or_none,
    step_label_or_none,
    step_text_or_none,
)

WORKFLOW_NAME_MAX_CHARS = 500
WORKFLOW_VERSION_MAX = 1000000
WORKFLOW_TRIGGERS_MAX = 200
WORKFLOW_INTERVAL_MAX_SECONDS = 7 * 24 * 3600
WORKFLOW_PAYLOAD_MAX_CHARS = 2000000
WORKFLOW_SEGMENT_MAX = 1000000
WORKFLOW_MAX_STEPS_MAX = 100000
WORKFLOW_TIMEOUT_MAX_SECONDS = 86400

TRIGGER_TYPES = ("manual", "interval", "daily", "event")
DURABLE_STATES = ("", "active", "no_space", "invalid_space")

_TIME_PATTERN = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


def workflow_id_or_none(value: Any) -> Optional[str]:
    return step_id_or_none(value)


def workflow_label_or_none(value: Any) -> Optional[str]:
    """Bounded single-line label; "" is a valid empty label."""
    return step_label_or_none(value)


def workflow_name_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    return step_label_or_none(value)


def workflow_text_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    return step_text_or_none(value)


def workflow_bool_or_none(value: Any) -> Optional[bool]:
    """True bool / 0 / 1 only; "false" is never a flag."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    return None


def workflow_version_or_none(value: Any) -> Optional[int]:
    return step_int_or_none(value, 1, WORKFLOW_VERSION_MAX)


def workflow_max_steps_or_none(value: Any) -> Optional[int]:
    """True bounded step cap; NaN/str/huge never disable the loop guard."""
    return step_int_or_none(value, 1, WORKFLOW_MAX_STEPS_MAX)


def workflow_now_or_none(value: Any) -> Optional[float]:
    """Finite non-negative epoch; garbage never reads as never-expire."""
    return step_epoch_or_none(value)


def workflow_timeout_or_none(
        value: Any, *, default: int, low: int = 1) -> int:
    """Node timeout seconds: garbage reads default, range clamped."""
    judged = step_int_or_none(value, -10 ** 9, 10 ** 12)
    if judged is None:
        return default
    return max(low, min(WORKFLOW_TIMEOUT_MAX_SECONDS, judged))


def workflow_segment_or_none(value: Any) -> int:
    judged = step_int_or_none(value, 0, WORKFLOW_SEGMENT_MAX)
    return judged if judged is not None else 0


def workflow_segment_strict_or_none(value: Any) -> Optional[int]:
    """Write-face segment: true bounded int only, garbage None."""
    return step_int_or_none(value, 0, WORKFLOW_SEGMENT_MAX)


def workflow_payload_or_none(
        value: Any) -> Optional[Dict[str, Any]]:
    """Dict payload of bounded strict JSON; None reads empty."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        return None
    if any(not isinstance(key, str) for key in value):
        return None
    try:
        encoded = json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return None
    if len(encoded) > WORKFLOW_PAYLOAD_MAX_CHARS:
        return None
    return value


def owners_or_none(value: Any) -> Optional[List[str]]:
    """Owner filter: bare string is one owner, never split.

    None means the filter shape itself is invalid (callers
    read empty, fail-closed); a judged list may be empty.
    """
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return None
    owners: List[str] = []
    for item in value:
        label = step_label_or_none(item)
        if label is None:
            return None
        if label and label not in owners:
            owners.append(label)
    return owners


def _next_daily_due(at: str, now: float) -> float:
    hour, minute = (int(part) for part in at.split(":", 1))
    current = datetime.fromtimestamp(now)
    candidate = current.replace(
        hour=hour, minute=minute, second=0, microsecond=0)
    if candidate.timestamp() <= now:
        candidate = candidate + timedelta(days=1)
    return candidate.timestamp()


def trigger_rows_or_none(
        raw: Any, *, now: float
) -> Optional[List[Tuple[int, str, Dict[str, Any], Optional[float]]]]:
    """Judged non-manual trigger rows, None invalid.

    Bounds mirror the TS definition core (interval seconds
    1..7 days, daily HH:MM, event name bounded); the store
    refuses what the core would never emit instead of
    crashing in ``int()`` / ``datetime.replace`` after the
    definition already landed.
    """
    if raw is None:
        return []
    if not isinstance(raw, list) \
            or len(raw) > WORKFLOW_TRIGGERS_MAX:
        return None
    rows: List[Tuple[int, str, Dict[str, Any],
                     Optional[float]]] = []
    for index, trigger in enumerate(raw):
        if not isinstance(trigger, dict) \
                or workflow_payload_or_none(trigger) is None:
            return None
        kind = trigger.get("type", "manual")
        if kind not in TRIGGER_TYPES:
            return None
        if kind == "manual":
            continue
        next_due: Optional[float] = None
        if kind == "interval":
            seconds = step_int_or_none(
                trigger.get("every_seconds"), 1,
                WORKFLOW_INTERVAL_MAX_SECONDS)
            if seconds is None:
                return None
            next_due = now + seconds
        elif kind == "daily":
            at = trigger.get("at")
            if not isinstance(at, str) \
                    or not _TIME_PATTERN.match(at.strip()):
                return None
            next_due = _next_daily_due(at.strip(), now)
        elif kind == "event":
            event = step_label_or_none(trigger.get("event"))
            if not event or len(event) > 128:
                return None
            filters = trigger.get("filters")
            if filters is not None:
                if not isinstance(filters, dict) or any(
                        not isinstance(key, str)
                        or step_label_or_none(item) is None
                        for key, item in filters.items()):
                    return None
        rows.append((index, kind, trigger, next_due))
    return rows


def _clean_text(item: Dict[str, Any], key: str) -> None:
    if key in item and not isinstance(item.get(key), str):
        item[key] = ""


def _clean_epoch(item: Dict[str, Any], key: str) -> None:
    if key in item:
        item[key] = step_epoch_or_none(item.get(key))


def _clean_dict(item: Dict[str, Any], key: str) -> None:
    if not isinstance(item.get(key), dict):
        item[key] = {}


def workflow_definition_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_defs row; never rewrites."""
    item = dict(row)
    item["enabled"] = workflow_bool_or_none(
        item.get("enabled")) is True
    version = workflow_version_or_none(item.get("version"))
    item["version"] = version if version is not None else 1
    _clean_dict(item, "definition")
    for key in ("def_id", "name", "description",
                "owner_account_id", "created_by"):
        _clean_text(item, key)
    for key in ("created_at", "updated_at"):
        _clean_epoch(item, key)
    return item


def workflow_run_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_runs row; never rewrites.

    An unknown stored status rides as its string (honest,
    not invented); summary counts only known statuses.
    """
    item = dict(row)
    for key in ("definition", "inputs", "variables",
                "trigger_payload"):
        _clean_dict(item, key)
    version = workflow_version_or_none(item.get("def_version"))
    item["def_version"] = version if version is not None else 1
    segment = step_int_or_none(
        item.get("durable_segment"), 0, WORKFLOW_SEGMENT_MAX)
    item["durable_segment"] = segment if segment is not None else 0
    for key in ("run_id", "def_id", "name", "status",
                "trigger_type", "owner_account_id",
                "submitted_by", "space_id", "durable_state",
                "durable_segment_start", "outcome"):
        _clean_text(item, key)
    for key in ("current_node_id", "error", "error_code"):
        if key in item and not isinstance(item.get(key), str):
            item[key] = None
    for key in ("created_at", "started_at", "finished_at",
                "updated_at"):
        _clean_epoch(item, key)
    return item


def workflow_trigger_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_triggers row; never rewrites."""
    item = dict(row)
    _clean_dict(item, "config")
    if "definition" in item:
        _clean_dict(item, "definition")
    for key in ("enabled", "def_enabled"):
        if key in item:
            item[key] = workflow_bool_or_none(item.get(key)) is True
    for key in ("trigger_key", "def_id", "trigger_type"):
        _clean_text(item, key)
    for key in ("last_fired_at", "next_due_at", "updated_at"):
        _clean_epoch(item, key)
    return item


WORKFLOW_NODES_MAX = 200
WORKFLOW_EDGES_MAX = 400
WORKFLOW_SPACE_MAX_CHARS = 200


def workflow_space_or_none(value: Any) -> Optional[str]:
    """Bounded single-token Space id; "" reads unbound, garbage None."""
    if value is None:
        return ""
    text = step_label_or_none(value)
    if text is None or len(text) > WORKFLOW_SPACE_MAX_CHARS \
            or any(char.isspace() for char in text):
        return None
    return text


def _dict_rows(value: Any, cap: int) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [row for row in value[:cap] if isinstance(row, dict)]


def workflow_graph_out(definition: Any) -> Dict[str, Any]:
    """Clean graph presentation of a stored definition; never rewrites.

    Non-dict definition / non-list nodes crashed the gateway
    summary (``.get`` on list/str rows), garbage version /
    schema_version crashed ``int()``, and container space_id
    rode out as its repr identity.  Caps mirror the TS core.
    """
    graph = definition if isinstance(definition, dict) else {}
    nodes = []
    for row in _dict_rows(graph.get("nodes"), WORKFLOW_NODES_MAX):
        node = dict(row)
        judged_type = step_label_or_none(node.get("type"))
        node["type"] = judged_type if judged_type and \
            len(judged_type) <= 128 else ""
        nodes.append(node)
    edges = _dict_rows(graph.get("edges"), WORKFLOW_EDGES_MAX)
    triggers = _dict_rows(graph.get("triggers"), WORKFLOW_TRIGGERS_MAX)
    variables = graph.get("variables")
    node_types = sorted({
        judged for node in nodes
        if (judged := step_label_or_none(node.get("type")))
        and len(judged) <= 128})
    schema = workflow_version_or_none(graph.get("schema_version"))
    space = workflow_space_or_none(graph.get("space_id"))
    return {
        "nodes": nodes, "edges": edges, "triggers": triggers,
        "variables": variables if isinstance(variables, dict) else {},
        "node_types": node_types,
        "schema_version": schema if schema is not None else 1,
        "space_id": space or "",
    }


def workflow_http_error_parts(
        exc: Any) -> Tuple[int, str, str]:
    """Judged (status, code, message) for a non-coded failure.

    Garbage status_code crashed ``int()`` in the error path
    itself, a huge status rode out verbatim, and the exception
    text (secret-bearing) was echoed to the client.  Coded
    errors keep their own judged surface upstream; anything
    else reads a neutral 500 unless it carries a true bounded
    status and label code.
    """
    status = step_int_or_none(getattr(exc, "status_code", None), 400, 599)
    code = step_label_or_none(getattr(exc, "code", None))
    if not code or len(code) > 128 or any(c.isspace() for c in code):
        code = "workflow_failed"
    return (status if status is not None else 500, code,
            "工作流操作失败")


def workflow_core_definition_or_none(outcome: Any) -> Optional[Dict[str, Any]]:
    """Judged TS-core normalise outcome; garbage reads None (503).

    A dict-shaped outcome whose definition carried string nodes,
    ``enabled="false"`` or a container name was accepted as a
    normalised definition and rode into the store.  Caps mirror
    the TS core (nodes 200 / edges 400 / triggers 200).
    """
    if not isinstance(outcome, dict):
        return None
    definition = outcome.get("definition")
    if not isinstance(definition, dict):
        return None
    for key, cap in (("nodes", WORKFLOW_NODES_MAX),
                     ("edges", WORKFLOW_EDGES_MAX)):
        rows = definition.get(key)
        if not isinstance(rows, list) or len(rows) > cap or \
                any(not isinstance(row, dict) for row in rows):
            return None
    triggers = definition.get("triggers")
    if triggers is not None and (
            not isinstance(triggers, list)
            or len(triggers) > WORKFLOW_TRIGGERS_MAX
            or any(not isinstance(row, dict) for row in triggers)):
        return None
    if "enabled" in definition and \
            not isinstance(definition["enabled"], bool):
        return None
    if "variables" in definition and \
            not isinstance(definition["variables"], dict):
        return None
    for key in ("name", "owner_account_id", "created_by"):
        if key in definition and \
                step_label_or_none(definition[key]) is None:
            return None
    if "description" in definition and \
            step_text_or_none(definition["description"]) is None:
        return None
    if "schema_version" in definition and \
            workflow_version_or_none(definition["schema_version"]) is None:
        return None
    return definition


_FALSE_WORDS = frozenset({"", "false", "0", "no", "off", "none", "null"})


def workflow_condition_truthy(value: Any) -> bool:
    """Condition truthiness; ``"false"`` never selects a branch."""
    if value is None or isinstance(value, bool):
        return bool(value)
    if isinstance(value, (int, float)):
        return value == value and value not in (0, 0.0) and \
            abs(value) != float("inf")
    if isinstance(value, str):
        return value.strip().casefold() not in _FALSE_WORDS
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) > 0
    return False


def workflow_condition_eq(actual: Any, expected: Any) -> bool:
    """Equality where bool never equals int (``1 == True`` hole)."""
    if isinstance(actual, bool) != isinstance(expected, bool):
        return False
    try:
        return bool(actual == expected)
    except Exception:  # noqa: BLE001 - garbage compares unequal
        return False


def workflow_store_like(value: Any) -> bool:
    """True approval store shape; garbage injection reads no store."""
    # Approval gate surface is create_approval; requiring
    # get_approval too rejected legitimate minimal stores.
    return callable(getattr(value, "create_approval", None))
