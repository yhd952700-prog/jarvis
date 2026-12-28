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
import math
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

WORKFLOW_OWNERS_MAX = 1000
WORKFLOW_PAYLOAD_DEPTH_MAX = 64
WORKFLOW_PAYLOAD_NODES_MAX = 200000


def _exact_str(value: Any) -> Optional[str]:
    return value if type(value) is str else None


def _secret_shaped(text: str) -> bool:
    from src.common.redaction import contains_secret
    return contains_secret(text)


def _judged_label(value: Any) -> Optional[str]:
    text = _exact_str(value)
    if text is None:
        return None
    judged = step_label_or_none(text)
    if judged is None or (judged and _secret_shaped(judged)):
        return None
    return judged


def _safe_attr(value: Any, name: str) -> Any:
    try:
        return getattr(value, name, None)
    except Exception:  # noqa: BLE001 - property hooks fail closed
        return None


def workflow_id_or_none(value: Any) -> Optional[str]:
    text = _exact_str(value)
    if text is None:
        return None
    judged = step_id_or_none(text)
    return judged if judged and not _secret_shaped(judged) else None


def workflow_label_or_none(value: Any) -> Optional[str]:
    """Bounded single-line label; "" is a valid empty label."""
    return _judged_label(value)


def workflow_name_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    return _judged_label(value)


def workflow_text_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    text = _exact_str(value)
    return step_text_or_none(text) if text is not None else None


def workflow_bool_or_none(value: Any) -> Optional[bool]:
    """True bool / 0 / 1 only; "false" is never a flag."""
    if type(value) is bool:
        return value
    if type(value) is int and value in (0, 1):
        return bool(value)
    return None


def workflow_version_or_none(value: Any) -> Optional[int]:
    return step_int_or_none(value, 1, WORKFLOW_VERSION_MAX) \
        if type(value) is int else None


def workflow_max_steps_or_none(value: Any) -> Optional[int]:
    """True bounded step cap; NaN/str/huge never disable the loop guard."""
    return step_int_or_none(value, 1, WORKFLOW_MAX_STEPS_MAX) \
        if type(value) is int else None


def workflow_now_or_none(value: Any) -> Optional[float]:
    """Finite non-negative epoch; garbage never reads as never-expire."""
    return step_epoch_or_none(value) \
        if type(value) in (int, float) else None


def workflow_timeout_or_none(
        value: Any, *, default: int, low: int = 1) -> int:
    """Node timeout seconds: garbage reads default, range clamped."""
    judged = step_int_or_none(value, -10 ** 9, 10 ** 12) \
        if type(value) is int else None
    if judged is None:
        return default
    return max(low, min(WORKFLOW_TIMEOUT_MAX_SECONDS, judged))


def workflow_segment_or_none(value: Any) -> int:
    judged = step_int_or_none(value, 0, WORKFLOW_SEGMENT_MAX) \
        if type(value) is int else None
    return judged if judged is not None else 0


def workflow_segment_strict_or_none(value: Any) -> Optional[int]:
    """Write-face segment: true bounded int only, garbage None."""
    return step_int_or_none(value, 0, WORKFLOW_SEGMENT_MAX) \
        if type(value) is int else None


def workflow_payload_or_none(
        value: Any) -> Optional[Dict[str, Any]]:
    """Exact dict payload of bounded strict JSON; None reads empty.

    Evil dict/list/str subclasses, NaN/Infinity, surrogates and
    unbounded depth/nodes never land (json.dumps alone accepted
    NaN and recursed on deep nests).
    """
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    nodes = 0
    stack: List[Tuple[Any, int]] = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > WORKFLOW_PAYLOAD_NODES_MAX \
                or depth > WORKFLOW_PAYLOAD_DEPTH_MAX:
            return None
        kind = type(item)
        if item is None or kind is bool:
            continue
        if kind is int:
            if abs(item) > 10 ** 18:
                return None
            continue
        if kind is float:
            if not math.isfinite(item):
                return None
            continue
        if kind is str:
            if any(0xD800 <= ord(char) <= 0xDFFF for char in item):
                return None
            continue
        if kind is list:
            stack.extend((child, depth + 1) for child in item)
            continue
        if kind is dict:
            for key, child in item.items():
                if type(key) is not str or len(key) > 1000 or any(
                        0xD800 <= ord(char) <= 0xDFFF for char in key):
                    return None
                stack.append((child, depth + 1))
            continue
        return None
    try:
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return None
    if len(encoded) > WORKFLOW_PAYLOAD_MAX_CHARS:
        return None
    return value


def owners_or_none(value: Any) -> Optional[List[str]]:
    """Owner filter: bare string is one owner, never split.

    None means the filter shape itself is invalid (callers
    read empty, fail-closed); a judged list may be empty.
    Exact containers only, capped, secret-shaped identities
    refused (evil list iteration fabricated owners).
    """
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > WORKFLOW_OWNERS_MAX:
        return None
    owners: List[str] = []
    for item in value:
        label = _judged_label(item)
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
    if type(raw) is not list \
            or len(raw) > WORKFLOW_TRIGGERS_MAX:
        return None
    rows: List[Tuple[int, str, Dict[str, Any],
                     Optional[float]]] = []
    for index, trigger in enumerate(raw):
        if type(trigger) is not dict \
                or workflow_payload_or_none(trigger) is None:
            return None
        kind = trigger.get("type", "manual")
        if kind not in TRIGGER_TYPES:
            return None
        if kind == "manual":
            continue
        next_due: Optional[float] = None
        if kind == "interval":
            raw_seconds = trigger.get("every_seconds")
            seconds = step_int_or_none(
                raw_seconds, 1, WORKFLOW_INTERVAL_MAX_SECONDS) \
                if type(raw_seconds) is int else None
            if seconds is None:
                return None
            next_due = now + seconds
        elif kind == "daily":
            at = trigger.get("at")
            if type(at) is not str \
                    or not _TIME_PATTERN.match(at.strip()):
                return None
            next_due = _next_daily_due(at.strip(), now)
        elif kind == "event":
            event = _judged_label(trigger.get("event"))
            if not event or len(event) > 128:
                return None
            filters = trigger.get("filters")
            if filters is not None:
                if type(filters) is not dict or len(filters) > 100 or any(
                        type(key) is not str
                        or _judged_label(item) is None
                        for key, item in filters.items()):
                    return None
        rows.append((index, kind, trigger, next_due))
    return rows


def _clean_text(item: Dict[str, Any], key: str) -> None:
    if key in item:
        value = item.get(key)
        item[key] = value if type(value) is str \
            and not _secret_shaped(value) else ""


def _clean_epoch(item: Dict[str, Any], key: str) -> None:
    if key in item:
        value = item.get(key)
        item[key] = step_epoch_or_none(value) \
            if type(value) in (int, float) else None


def _clean_dict(item: Dict[str, Any], key: str) -> None:
    if type(item.get(key)) is not dict:
        item[key] = {}


def workflow_definition_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_defs row; never rewrites."""
    item = dict(row) if type(row) is dict else {}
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
    item = dict(row) if type(row) is dict else {}
    for key in ("definition", "inputs", "variables",
                "trigger_payload"):
        _clean_dict(item, key)
    version = workflow_version_or_none(item.get("def_version"))
    item["def_version"] = version if version is not None else 1
    raw_segment = item.get("durable_segment")
    segment = step_int_or_none(
        raw_segment, 0, WORKFLOW_SEGMENT_MAX) \
        if type(raw_segment) is int else None
    item["durable_segment"] = segment if segment is not None else 0
    for key in ("run_id", "def_id", "name", "status",
                "trigger_type", "owner_account_id",
                "submitted_by", "space_id", "durable_state",
                "durable_segment_start", "outcome"):
        _clean_text(item, key)
    for key in ("current_node_id", "error", "error_code"):
        if key in item and type(item.get(key)) is not str:
            item[key] = None
    for key in ("created_at", "started_at", "finished_at",
                "updated_at"):
        _clean_epoch(item, key)
    return item


def workflow_trigger_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_triggers row; never rewrites."""
    item = dict(row) if type(row) is dict else {}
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
    text = _judged_label(value)
    if text is None or len(text) > WORKFLOW_SPACE_MAX_CHARS \
            or any(char.isspace() for char in text):
        return None
    return text


def _dict_rows(value: Any, cap: int) -> List[Dict[str, Any]]:
    if type(value) is not list:
        return []
    from src.common.export_value import clean_export_value
    rows = []
    for row in value[:cap]:
        if type(row) is not dict:
            continue
        cleaned = clean_export_value(row)
        if type(cleaned) is dict:
            rows.append(cleaned)
    return rows


def workflow_graph_out(definition: Any) -> Dict[str, Any]:
    """Clean graph presentation of a stored definition; never rewrites.

    Non-dict definition / non-list nodes crashed the gateway
    summary (``.get`` on list/str rows), garbage version /
    schema_version crashed ``int()``, and container space_id
    rode out as its repr identity.  Caps mirror the TS core.
    """
    graph = definition if type(definition) is dict else {}
    nodes = []
    for row in _dict_rows(graph.get("nodes"), WORKFLOW_NODES_MAX):
        node = dict(row)
        judged_type = _judged_label(node.get("type"))
        node["type"] = judged_type if judged_type and \
            len(judged_type) <= 128 else ""
        nodes.append(node)
    edges = _dict_rows(graph.get("edges"), WORKFLOW_EDGES_MAX)
    triggers = _dict_rows(graph.get("triggers"), WORKFLOW_TRIGGERS_MAX)
    from src.common.export_value import clean_export_value
    raw_variables = graph.get("variables")
    variables = clean_export_value(raw_variables) \
        if type(raw_variables) is dict else {}
    node_types = sorted({
        judged for node in nodes
        if (judged := _judged_label(node.get("type")))
        and len(judged) <= 128})
    schema = workflow_version_or_none(graph.get("schema_version"))
    space = workflow_space_or_none(graph.get("space_id"))
    return {
        "nodes": nodes, "edges": edges, "triggers": triggers,
        "variables": variables if type(variables) is dict else {},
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
    raw_status = _safe_attr(exc, "status_code")
    status = step_int_or_none(raw_status, 400, 599) \
        if type(raw_status) is int else None
    code = _judged_label(_safe_attr(exc, "code"))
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
    if type(outcome) is not dict:
        return None
    definition = outcome.get("definition")
    if type(definition) is not dict:
        return None
    for key, cap in (("nodes", WORKFLOW_NODES_MAX),
                     ("edges", WORKFLOW_EDGES_MAX)):
        rows = definition.get(key)
        if type(rows) is not list or len(rows) > cap or \
                any(type(row) is not dict for row in rows):
            return None
    triggers = definition.get("triggers")
    if triggers is not None and (
            type(triggers) is not list
            or len(triggers) > WORKFLOW_TRIGGERS_MAX
            or any(type(row) is not dict for row in triggers)):
        return None
    if "enabled" in definition and \
            type(definition["enabled"]) is not bool:
        return None
    if "variables" in definition and \
            type(definition["variables"]) is not dict:
        return None
    for key in ("name", "owner_account_id", "created_by"):
        if key in definition and \
                _judged_label(definition[key]) is None:
            return None
    if "description" in definition and \
            workflow_text_or_none(definition["description"]) is None:
        return None
    if "schema_version" in definition and \
            workflow_version_or_none(definition["schema_version"]) is None:
        return None
    return definition


_FALSE_WORDS = frozenset({"", "false", "0", "no", "off", "none", "null"})


def workflow_condition_truthy(value: Any) -> bool:
    """Condition truthiness; ``"false"`` never selects a branch."""
    kind = type(value)
    if value is None or kind is bool:
        return bool(value)
    if kind in (int, float):
        return math.isfinite(value) and value != 0
    if kind is str:
        return value.strip().casefold() not in _FALSE_WORDS
    if kind in (list, tuple, set, dict):
        return len(value) > 0
    return False


def workflow_condition_eq(actual: Any, expected: Any) -> bool:
    """Exact equality; bool/int and evil __eq__ never match."""
    if type(actual) is not type(expected):
        # int/float numeric equality is legitimate condition data.
        if type(actual) in (int, float) and type(expected) in (int, float):
            return math.isfinite(actual) and math.isfinite(expected) \
                and actual == expected
        return False
    if type(actual) in (list, tuple, dict, set):
        return workflow_payload_or_none(
            {"a": actual, "e": expected}) is not None \
            and actual == expected
    if type(actual) is float:
        return math.isfinite(actual) and actual == expected
    return actual == expected


def workflow_store_like(value: Any) -> bool:
    """True approval store shape; garbage injection reads no store."""
    return callable(_safe_attr(value, "create_approval"))


def workflow_retry_policy(retry: Any) -> Tuple[int, int]:
    """Exact retry config -> (attempts 1..5, backoff 0..120)."""
    if type(retry) is not dict:
        return 1, 0

    def bounded(key: str, default: int, lo: int, hi: int) -> int:
        value = retry.get(key)
        if type(value) is int:
            return max(lo, min(hi, value))
        if type(value) is float:
            if math.isnan(value):
                return default
            if math.isinf(value):
                return hi if value > 0 else lo
            return max(lo, min(hi, int(value)))
        return default

    return (bounded("max_attempts", 1, 1, 5),
            bounded("backoff_seconds", 0, 0, 120))


def workflow_goal_result(result: Any) -> Optional[Dict[str, Any]]:
    """Judged execution-layer goal result; garbage reads None."""
    if type(result) is not dict:
        return None
    goal_id = workflow_id_or_none(result.get("id")) or \
        workflow_id_or_none(result.get("goal_id"))
    if not goal_id:
        return None
    state = _judged_label(result.get("state"))
    return {"goal_id": goal_id,
            "state": state.casefold() if state else "running"}


def workflow_goal_outcome(
        result: Any, goal_id: str) -> Optional[Dict[str, Any]]:
    """Judged completed-goal outcome; secret/container fields stripped."""
    if type(result) is not dict:
        return None
    state = _judged_label(result.get("state"))
    state = state.casefold() if state else ""
    summary = result.get("summary")
    if type(summary) is not str or _secret_shaped(summary):
        summary = result.get("result")
    if type(summary) is not str or _secret_shaped(summary):
        summary = ""
    artifacts = result.get("artifacts")
    clean_artifacts: List[Any] = []
    if type(artifacts) is list:
        from src.common.export_value import clean_export_value
        for item in artifacts[:20]:
            if type(item) is str and not _secret_shaped(item):
                clean_artifacts.append(item[:2000])
            elif type(item) is dict:
                cleaned = clean_export_value(item)
                if type(cleaned) is dict and cleaned:
                    clean_artifacts.append(cleaned)
    tasks = result.get("tasks")
    return {
        "goal_id": goal_id, "state": state,
        "summary": summary[:2000], "artifacts": clean_artifacts,
        "task_count": len(tasks) if type(tasks) is list else 0,
    }


def workflow_receipt(event: Any) -> Dict[str, Any]:
    """Judged audit receipt; property/evil-dict hooks never run."""
    if type(event) is dict:
        raw = event
        getter = raw.get
    else:
        raw = {}
        getter = lambda key: _safe_attr(event, key)  # noqa: E731
    out: Dict[str, Any] = {}
    for key in ("event_id", "event_hash", "link_hash", "hash_alg",
                "correlation_id"):
        out[key] = workflow_id_or_none(getter(key))
    seq = getter("seq") if type(event) is dict else None
    out["seq"] = seq if type(seq) is int and 0 <= seq <= 10 ** 12 else None
    stamp = getter("timestamp")
    out["timestamp"] = step_epoch_or_none(stamp) \
        if type(stamp) in (int, float) else None
    return out


def workflow_attribution(run: Any) -> Dict[str, Any]:
    """Judged avatar attribution from run inputs; secret ids refused."""
    inputs = run.get("inputs") if type(run) is dict else None
    if type(inputs) is not dict:
        return {}
    out: Dict[str, Any] = {}
    for key in ("from_bot", "bot_id", "agent_id", "employee_id"):
        judged = workflow_id_or_none(inputs.get(key))
        if judged:
            out["agent_id"] = judged
            out["employee_id"] = judged
            break
    task_id = workflow_id_or_none(inputs.get("task_id"))
    if task_id:
        out["task_id"] = task_id
    return out
