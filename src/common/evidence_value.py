"""Evidence shape sole authority (evidence-check 20261226).

Covers evidence-chain source/claim/run shapes and scholarly
provider payload shapes. Trust-tier/guard/conflict judgement stays
in the TS evidence-chain core; deliverable identity stays in
deliverable_value. Garbage is never str()-ified into evidence: a
repr excerpt, a non-date fetched_at, or a NaN claim value must
never read as valid/supported evidence, and one legacy bad run
row never crashes the whole ledger read.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

MAX_ID = 128
MAX_SPACE = 256
MAX_TEXT = 1000
MAX_TOPIC = 200
MAX_QUESTION = 500
MAX_TITLE = 300
MAX_URL = 2048
MAX_EXCERPT = 2000
MAX_FIELD = 512
MAX_CLAIMS = 200
MAX_SOURCES = 50
MAX_ERRORS = 20
MAX_RUNS_SCAN = 10000
CLAIM_STATUSES = ("supported", "conflict", "not_found", "unverified")
_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")


def _has_control(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def text_or_empty(value: Any, max_len: int = MAX_FIELD, *,
                  single_line: bool = False) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if single_line:
        text = re.sub(r"\s+", " ", text)
    if _has_control(text):
        text = "".join(ch for ch in text
                       if ord(ch) >= 32 and ord(ch) != 127)
    return text[:max_len]


def id_or_empty(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > MAX_ID or not _TOKEN_RE.match(text):
        return ""
    return text


def space_or_empty(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > MAX_SPACE or _has_control(text):
        return ""
    return text


def stamp_or_empty(value: Any, *, fetched: bool = False) -> str:
    """ISO date/datetime only; garbage/far-future fetch stamps are
    not evidence of when a source was fetched."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > 64 or _has_control(text):
        return ""
    candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if fetched and parsed > datetime.now(timezone.utc) + timedelta(days=1):
        return ""
    return text


def claim_value_or_none(value: Any) -> Optional[str]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return str(value) if abs(value) <= 2**63 - 1 else None
    if isinstance(value, float):
        return repr(value) if math.isfinite(value) else None
    if isinstance(value, str):
        text = text_or_empty(value, 200, single_line=True)
        return text or None
    return None


def dict_rows(value: Any, cap: int) -> List[Dict[str, Any]]:
    if not isinstance(value, (list, tuple)):
        return []
    return [row for row in value[:cap] if isinstance(row, dict)]


def provider_errors_or_empty(value: Any) -> List[str]:
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value[:MAX_ERRORS]:
        text = text_or_empty(item, 200, single_line=True)
        if text:
            out.append(text)
    return out


def bounded_int(value: Any, default: int, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(low, min(value, high))


def timeout_or_default(value: Any, default: float = 12.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number):
        return default
    return max(0.2, min(number, 120.0))


def _counts_or_empty(value: Any) -> Dict[str, int]:
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in list(value.items())[:32]:
        name = text_or_empty(key, 64, single_line=True)
        if name and isinstance(item, int) and not isinstance(item, bool) \
                and 0 <= item <= 1_000_000:
            out[name] = item
    return out


def run_row_or_none(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one stored run row for reading; bad rows are skipped,
    never rewritten, and never crash list/latest/status."""
    if not isinstance(row, dict):
        return None
    run_id = id_or_empty(row.get("run_id"))
    space = space_or_empty(row.get("space_id"))
    if not run_id or not space:
        return None
    claims = []
    for claim in dict_rows(row.get("claims"), MAX_CLAIMS):
        sources = [dict(s) for s in dict_rows(claim.get("sources"),
                                              MAX_SOURCES)]
        status = claim.get("status")
        claims.append({
            **claim,
            "claim_id": id_or_empty(claim.get("claim_id")),
            "text": text_or_empty(claim.get("text"), MAX_TEXT),
            "topic": text_or_empty(claim.get("topic"), MAX_TOPIC),
            "value": claim_value_or_none(claim.get("value")),
            "status": status if status in CLAIM_STATUSES else "unverified",
            "guard_note": text_or_empty(claim.get("guard_note"), 500),
            "sources": sources,
        })
    status = row.get("status")
    return {
        **row,
        "run_id": run_id,
        "space_id": space,
        "task_id": id_or_empty(row.get("task_id")),
        "session_id": id_or_empty(row.get("session_id")),
        "question": text_or_empty(row.get("question"), MAX_QUESTION),
        "status": status if status in CLAIM_STATUSES else "unverified",
        "not_found_reason": text_or_empty(
            row.get("not_found_reason"), 500),
        "claims": claims,
        "conflicts": dict_rows(row.get("conflicts"), MAX_CLAIMS),
        "counts": _counts_or_empty(row.get("counts")),
        "provider_errors": provider_errors_or_empty(
            row.get("provider_errors")),
        "created_at": stamp_or_empty(row.get("created_at")),
        "checked_at": stamp_or_empty(row.get("checked_at")),
    }


def clean_runs(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out, seen = [], set()
    for row in value[:MAX_RUNS_SCAN]:
        cleaned = run_row_or_none(row)
        if cleaned is None or cleaned["run_id"] in seen:
            continue
        seen.add(cleaned["run_id"])
        out.append(cleaned)
    return out


# --- dual-engine adapter judgement (evidence-check 20261227) ---
# Envelope/method/params/error shapes delegate to failure_value
# (sole authority there); only evidence facts/verdict shapes
# live here. A tampered verdict must never read as supported
# evidence: exact TS shape, consistent with the staged facts.

from src.common.failure_value import (  # noqa: E402
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)

TIERS = ("authoritative", "primary", "secondary", "community",
         "unknown")
GUARD_KINDS = ("", "no_valid_evidence", "value_not_in_excerpt")
REFUSAL_REASONS = ("space_missing", "space_mismatch",
                   "unknown_method")
_RUN_REASONS = {
    "conflict": "多源数值冲突，已并排标记，未擅自裁决",
    "supported": "",
    "not_found": "查不到可验证证据（insufficient），不编造结论",
    "unverified": "部分结论证据不足，见各条 guard_note",
}


def evidence_envelope_space(value: Any) -> str:
    return failure_space_or_none(value) or "global_legacy"


def evidence_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def evidence_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    return failure_params_or_none(
        value, max_depth=12, max_items=100000)


def evidence_error_parts(error: Any) -> Dict[str, Any]:
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "evidence chain core refused"
    if parts["reason"] not in REFUSAL_REASONS:
        parts["reason"] = None
    return parts


def _exact_text(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str or len(value) > limit \
            or _has_control(value):
        return None
    return value


def evidence_facts_or_none(sources: Any, claims: Any):
    """Judged (sources, claims) facts or None; garbage rejects."""
    if type(sources) is not list or len(sources) > 10000 \
            or type(claims) is not list or len(claims) > 10000:
        return None
    judged_sources = []
    for source in sources:
        if type(source) is not dict:
            return None
        host = _exact_text(dict.get(source, "host"), 512)
        provider = _exact_text(dict.get(source, "provider"), 128)
        if host is None or provider is None:
            return None
        judged_sources.append({"host": host, "provider": provider})
    judged_claims = []
    for claim in claims:
        if type(claim) is not dict:
            return None
        topic = _exact_text(dict.get(claim, "topic"), MAX_TOPIC)
        value = _exact_text(dict.get(claim, "value"), 1000)
        rows = dict.get(claim, "sources")
        if topic is None or value is None or type(rows) is not list \
                or len(rows) > 1000:
            return None
        judged_rows = []
        for row in rows:
            if type(row) is not dict:
                return None
            valid = dict.get(row, "valid")
            stance = _exact_text(dict.get(row, "stance"), 32)
            contains = dict.get(row, "excerpt_contains_value")
            if type(valid) is not bool or stance is None \
                    or type(contains) is not bool:
                return None
            judged_rows.append({
                "valid": valid, "stance": stance,
                "excerpt_contains_value": contains})
        judged_claims.append({"topic": topic, "value": value,
                              "sources": judged_rows})
    return judged_sources, judged_claims


def _exact_int(value: Any) -> bool:
    return type(value) is int


def evidence_verdict_or_none(verdict: Any, sources: Any,
                             claims: Any, topics: Any,
                             values: Any) -> Optional[Dict[str, Any]]:
    """Exact TS verdict shape consistent with staged facts."""
    if type(verdict) is not dict or set(dict.keys(verdict)) != {
            "tiers", "claims", "conflicts", "counts",
            "run_status", "run_reason"}:
        return None
    tiers = dict.get(verdict, "tiers")
    if type(tiers) is not list or len(tiers) != len(sources) \
            or any(tier not in TIERS for tier in tiers):
        return None
    rows = dict.get(verdict, "claims")
    if type(rows) is not list or len(rows) != len(claims):
        return None
    statuses = []
    for claim, row in zip(claims, rows):
        if type(row) is not dict or set(dict.keys(row)) != {
                "status", "guard_kind", "valid_source_indices"}:
            return None
        status = dict.get(row, "status")
        guard = dict.get(row, "guard_kind")
        indices = dict.get(row, "valid_source_indices")
        valid = [i for i, s in enumerate(claim["sources"])
                 if s["valid"] is True and s["stance"] != "contradicts"]
        if status not in CLAIM_STATUSES or guard not in GUARD_KINDS \
                or type(indices) is not list or indices != valid:
            return None
        if not valid:
            expected = ("not_found", "no_valid_evidence")
        elif claim["value"] and not any(
                claim["sources"][i]["excerpt_contains_value"] is True
                for i in valid):
            expected = ("not_found", "value_not_in_excerpt")
        else:
            expected = None
        if expected is not None:
            if (status, guard) != expected:
                return None
        elif status not in ("supported", "conflict") or guard != "":
            return None
        statuses.append(status)
    groups = dict.get(verdict, "conflicts")
    if type(groups) is not list:
        return None
    conflicted = []
    seen_topics = set()
    for group in groups:
        if type(group) is not dict or set(dict.keys(group)) != {
                "topic_code", "values"}:
            return None
        topic_code = dict.get(group, "topic_code")
        entries = dict.get(group, "values")
        if not _exact_int(topic_code) \
                or not 0 <= topic_code < len(topics) \
                or topic_code in seen_topics \
                or type(entries) is not list or len(entries) < 2:
            return None
        seen_topics.add(topic_code)
        seen_values = set()
        for entry in entries:
            if type(entry) is not dict or set(dict.keys(entry)) != {
                    "value_code", "claim_indices"}:
                return None
            value_code = dict.get(entry, "value_code")
            indices = dict.get(entry, "claim_indices")
            if not _exact_int(value_code) \
                    or not 0 <= value_code < len(values) \
                    or value_code in seen_values \
                    or type(indices) is not list or not indices \
                    or any(not _exact_int(i)
                           or not 0 <= i < len(claims)
                           for i in indices) \
                    or indices != sorted(set(indices)):
                return None
            seen_values.add(value_code)
            for i in indices:
                if claims[i]["topic"] != topics[topic_code] \
                        or claims[i]["value"] != values[value_code] \
                        or statuses[i] != "conflict":
                    return None
                conflicted.append(i)
    if sorted(conflicted) != [i for i, s in enumerate(statuses)
                               if s == "conflict"] \
            or len(conflicted) != len(set(conflicted)):
        return None
    counts = dict.get(verdict, "counts")
    if type(counts) is not dict \
            or set(dict.keys(counts)) != set(CLAIM_STATUSES) \
            or any(dict.get(counts, s) != statuses.count(s)
                   for s in CLAIM_STATUSES):
        return None
    if groups:
        run_status = "conflict"
    elif claims and counts["supported"] == len(claims):
        run_status = "supported"
    elif not claims or counts["supported"] == 0:
        run_status = "not_found"
    else:
        run_status = "unverified"
    if dict.get(verdict, "run_status") != run_status \
            or dict.get(verdict, "run_reason") != _RUN_REASONS[run_status]:
        return None
    return verdict
