"""Deliverable shape sole authority (deliverable-check 20261226).

Covers task outcome/verification deliverable projection and
artifact-report journal facts. Artifact index records stay in
index_value, delivery channels stay in delivery_value, report
aggregation judgement stays in the TS artifact-report core.
Garbage is never str()-ified into deliverable evidence: NaN,
reprs, circular/huge shapes read as no deliverable, and a legacy
bad row never crashes the whole projection.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Optional

MAX_KEY = 4096
MAX_KEYS = 1000
MAX_SCAN = 10000
MAX_RESULT = 20000
MAX_ERROR = 2000
MAX_TOKEN = 64
MAX_PERSON = 512
MAX_ATTEMPTS = 1_000_000_000
PEER_REVIEW_KIND = "peer_review"


def _has_control(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def key_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_KEY or _has_control(text):
        return None
    return text


def _json_native(value: Any, depth: int = 0) -> bool:
    if depth > 8:
        return False
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, int):
        return abs(value) <= 2**63 - 1
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= MAX_KEY and not _has_control(value)
    if isinstance(value, (list, tuple)):
        return len(value) <= 100 and all(
            _json_native(v, depth + 1) for v in value)
    if isinstance(value, dict):
        return len(value) <= 100 and all(
            isinstance(k, str) and len(k) <= 256 and not _has_control(k)
            and _json_native(v, depth + 1)
            for k, v in value.items())
    return False


def artifact_key(item: Any) -> Optional[str]:
    """Normalised deliverable identity; garbage is not evidence."""
    if isinstance(item, str):
        return key_or_none(item)
    if isinstance(item, dict):
        for field in ("path", "url", "name", "id", "title"):
            judged = key_or_none(item.get(field))
            if judged is not None:
                return judged
        if not item or not _json_native(item):
            return None
        if all(v is None or (isinstance(v, str) and not v.strip())
               for v in item.values()):
            return None
        try:
            text = json.dumps(item, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError, OverflowError):
            return None
        return text if len(text) <= MAX_KEY else None
    if isinstance(item, bool):
        return None
    if isinstance(item, int):
        return str(item) if abs(item) <= 2**63 - 1 else None
    if isinstance(item, float):
        return repr(item) if math.isfinite(item) else None
    return None


def artifact_keys(value: Any) -> List[str]:
    if isinstance(value, (str, dict)):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    keys: List[str] = []
    seen = set()
    for item in value[:MAX_SCAN]:
        key = artifact_key(item)
        if key and key not in seen:
            seen.add(key)
            keys.append(key)
            if len(keys) >= MAX_KEYS:
                break
    return keys


def bounded_text_or_none(value: Any, max_len: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    return text[:max_len]


def token_or_empty(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip().lower()
    if len(text) > MAX_TOKEN or _has_control(text):
        return ""
    return text


def attempt_count_or_zero(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= MAX_ATTEMPTS else 0


def person_id_or_empty(value: Any) -> str:
    if isinstance(value, dict):
        value = value.get("id")
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value) if abs(value) <= 2**63 - 1 else ""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > MAX_PERSON or _has_control(text):
        return ""
    return text


def is_review_step(step: Any) -> bool:
    if not isinstance(step, dict):
        return False
    inputs = step.get("inputs") if isinstance(step.get("inputs"), dict) else {}
    return PEER_REVIEW_KIND in (
        token_or_empty(step.get("kind")),
        token_or_empty(step.get("capability_id")),
        token_or_empty(step.get("status_source")),
        token_or_empty(inputs.get("kind")),
    )


def dict_rows(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, (list, tuple)):
        return []
    return [row for row in value[:MAX_SCAN] if isinstance(row, dict)]


def journal_event_fact(event: Any) -> Optional[Dict[str, Any]]:
    event_type = getattr(event, "event_type", None)
    payload = getattr(event, "payload", None)
    if not isinstance(event_type, str):
        return None
    if not isinstance(payload, dict):
        payload = {}
    if event_type == "execution_cancelled":
        kind = "cancelled"
    elif event_type == "execution_completed":
        kind = "completed"
    else:
        kind = "other"
    failed = payload.get("failed")
    status = payload.get("status")
    if status in ("completed", "success"):
        status_kind = str(status)
    elif isinstance(status, str):
        status_kind = "other"
    else:
        status_kind = "none"
    return {
        "kind": kind,
        "failed_positive": isinstance(failed, int)
        and not isinstance(failed, bool) and failed > 0,
        "status_kind": status_kind,
    }


def failed_task_names_or_empty(value: Any) -> List[str]:
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    names = {key_or_none(v) for v in list(value)[:MAX_SCAN]}
    names.discard(None)
    return sorted(names)[:MAX_KEYS]
