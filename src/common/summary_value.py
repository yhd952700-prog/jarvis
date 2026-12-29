"""Summary shape judgement sole authority (summary-check 20261227).

Health summary points are stored rows that may be tampered and
caller shapes that may be garbage: a container space/source/date
must never ride (repr) into the ledger or the summary, bool/NaN/
inf/string values must never be stored or averaged, a garbage
date must never become a summary day, and one poisoned stored
row must never crash the whole summary/export/delete.
"""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import date
from typing import Any, Mapping, Optional

__all__ = ["summary_space", "summary_metric", "summary_number",
           "summary_recorded_at", "summary_source", "summary_point",
           "judged_summary_space", "judged_summary_method",
           "judged_summary_params", "summary_error_parts",
           "summary_status_fact", "summary_stamp_fact",
           "summary_counts_or_none", "project_verdict_or_none",
           "owner_window_verdict_or_none",
           "owner_summary_verdict_or_none",
           "connect_summary_verdict_or_none",
           "connect_exceptions_verdict_or_none",
           "connect_activepieces_verdict_or_none"]

_MAX_TEXT = 200
_MAX_ABS_VALUE = 1e12
_TIME_TAIL = re.compile(
    r"^[T ]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?"
    r"(Z|[+-]\d{2}:?\d{2})?$")


def _shadow_text(text: str) -> bool:
    return bool(text) and (
        unicodedata.category(text[0]).startswith("M")
        or any(unicodedata.category(ch) in ("Cf", "Co", "Cn", "Me")
               for ch in text))


def _text(value: Any) -> Optional[str]:
    # Exact type: an evil str subclass strip hook crashed the
    # summary and threw secret (summary-check-c).
    if type(value) is not str or len(value) > _MAX_TEXT:
        return None
    text = value.strip()
    if not text or len(text) > _MAX_TEXT:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    # Bidi/private-use/unassigned/enclosing/leading-mark shadow
    # spellings and secret-shaped text never ride a summary
    # space/source label (summary-check-c). Entity/percent-split
    # secret (``&#115;k-...`` / ``%73k-...``) rode the source
    # label while the plain spelling refused (summary-check-e);
    # secret judgement delegates to the distill authority.
    from src.common.distill_value import secret_shaped
    # Labelled PII / bank-pin / leet-sensitive text
    # (``身份证号-<number>`` / ``bank_account-<digits>`` /
    # ``pin code 1234`` / ``passw0rd``) rode the source label
    # and point export while mascot/profile faces already
    # refused it (summary-check-f); judgement delegates to
    # the mascot labelled authority, bare email/prose keep.
    from src.common.mascot_value import _labelled_bad_text
    if _shadow_text(text) or secret_shaped(text) \
            or _labelled_bad_text(text):
        return None
    return text


def summary_space(value: Any) -> Optional[str]:
    """One canonical Space identity; second spellings read None.

    Namespace/reserved (``agent:alice``, ``null``,
    ``global_legacy``), Windows alias (``CON``, ``alice.``),
    path (``a/b``) and shadow/secret spellings posed beside
    the bare Space, splitting its health ledger in two
    (summary-check-c). Reserved judgement delegates to the
    principal authority, alias/shape to the path authority.
    """
    text = _text(value)
    if text is None:
        return None
    from src.common.path_value import component_or_none
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        reserved_principal_identity)
    # Edge/injection spellings (``.alice`` / ``(alice)`` /
    # ``alice;rm`` / ``a..b``) posed beside the bare Space
    # (summary-check-e); shape/edge delegate to principal.
    if reserved_principal_identity(text) \
            or identity_shape_refused(text) \
            or identity_edge_refused(text) \
            or any(ch in text for ch in ";|&$`"):
        return None
    # Non-ASCII/synonym namespace (``human密alice`` /
    # ``account密alice``), leet reserved (``nu11`` /
    # ``gl0bal_legacy``) and variant-separator
    # (``alice•bob``) spellings posed beside the bare Space
    # (summary-check-f); judgement delegates to the mascot
    # identity authority, café/alice密bob/mary-ann keep.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.mascot_value import (
        _leet_reserved, _nonascii_fold_variants,
        _synonym_namespace_refused)
    if _synonym_namespace_refused(text) \
            or _leet_reserved(text) \
            or _encoded_variant_refused(text) \
            or (not text.isascii() and any(
                reserved_principal_identity(variant)
                for variant in _nonascii_fold_variants(text)
                if ":" in variant)):
        return None
    return component_or_none(text)


def summary_metric(value: Any, metrics: Mapping) -> Optional[str]:
    """Exact known metric name only; unhashable garbage reads None."""
    if type(value) is not str:
        return None
    try:
        return value if value in metrics else None
    except Exception:
        return None


def summary_number(value: Any) -> Optional[float]:
    """Finite bounded real number; bool/str/container/NaN read None."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number) or abs(number) > _MAX_ABS_VALUE:
        return None
    # -0.0 is a second spelling of zero in dedupe/ledger keys.
    return number + 0.0 if number else 0.0


def summary_recorded_at(value: Any) -> Optional[str]:
    """Real ISO date, optionally with a time tail; garbage None."""
    text = _text(value)
    if text is None or len(text) < 10:
        return None
    try:
        parsed = date.fromisoformat(text[:10])
    except ValueError:
        return None
    # Year 9999/0001 and 99:99 rode as a summary day
    # (summary-check-c): real recorded years and clock only.
    if not 1900 <= parsed.year <= 2100:
        return None
    tail = text[10:]
    if tail:
        match = _TIME_TAIL.match(tail)
        if not match:
            return None
        hour, minute = int(tail[1:3]), int(tail[4:6])
        second = int(tail[7:9]) if len(tail) > 7 \
            and tail[6] == ":" else 0
        if hour > 23 or minute > 59 or second > 59:
            return None
        offset = re.search(r"([+-])(\d{2}):?(\d{2})$", tail)
        if offset:
            # +14:59 is no real zone offset (summary-check-e):
            # the whole offset, not each field, is bounded.
            total = int(offset.group(2)) * 60 \
                + int(offset.group(3))
            if int(offset.group(3)) > 59 or total > (
                    14 * 60 if offset.group(1) == "+"
                    else 12 * 60):
                return None
    return text


def summary_source(value: Any) -> Optional[str]:
    """Bounded real source label only; containers read None."""
    return _text(value)


def summary_point(row: Any, metrics: Mapping) -> Optional[dict]:
    """Cleaned stored point or None; unit always from the metric
    table, never from the stored row."""
    if type(row) is not dict:
        return None
    # A shadow known key (fullwidth ``space_id``) beside the
    # exact keys was a second payload silently dropped
    # (summary-check-e); shadow judgement delegates to catalog.
    from src.common.catalog_value import shadow_known_key
    known = ("space_id", "metric", "value", "unit",
             "recorded_at", "source", "id", "dedupe_key")
    if any(shadow_known_key(key, known) for key in dict.keys(row)):
        return None
    space = summary_space(dict.get(row, "space_id"))
    metric = summary_metric(dict.get(row, "metric"), metrics)
    value = summary_number(dict.get(row, "value"))
    recorded = summary_recorded_at(dict.get(row, "recorded_at"))
    if space is None or metric is None or value is None \
            or recorded is None:
        return None
    try:
        unit = metrics[metric][0]
    except Exception:
        return None
    # A secret/shadow unit from a tampered metric table rode
    # the point/export whole (summary-check-e).
    if _text(unit) is None:
        return None
    unit = _text(unit)
    return {
        "space_id": space,
        "metric": metric,
        "value": value,
        "unit": unit,
        "recorded_at": recorded,
        "source": summary_source(dict.get(row, "source"))
        or "manual",
    }


def judged_summary_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_summary_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_summary_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None.

    Summary typed facts nest deeper than the generic log cleaner
    (project > goals > tasks/artifacts > entries) and list more
    than a thousand facts legitimately, so wider explicit bounds:
    the generic depth silently truncated entry dicts to None
    (summary-check-c probe). Secret keys still drop."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(
        value, max_depth=12, max_items=100000)


def summary_error_parts(
        error: Any, label: str = "daily summary") -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def _fact_text(value: Any) -> Optional[str]:
    """Exact bounded single-line text for a typed fact; else None."""
    if type(value) is not str or len(value) > _MAX_TEXT:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value) \
            or _shadow_text(value):
        return None
    # A secret-shaped status/stamp/count key crossed IPC and
    # rode the verdict whole (summary-check-e); labelled
    # PII/bank-pin text rode the same faces (summary-check-f,
    # mascot labelled authority, bare email keeps).
    from src.common.distill_value import secret_shaped
    from src.common.mascot_value import _labelled_bad_text
    if secret_shaped(value) or _labelled_bad_text(value):
        return None
    return value


def summary_status_fact(value: Any) -> dict:
    """Typed status fact; only a bounded exact status string
    crosses IPC, garbage reads other (summary-check-c: a huge or
    evil-subclass status rode whole)."""
    text = _fact_text(value)
    if text is not None:
        return {"kind": "str", "value": text}
    if value is None:
        return {"kind": "null", "value": None}
    return {"kind": "other", "value": None}


def summary_stamp_fact(value: Any) -> dict:
    """Typed updated_at fact preserving Python max() semantics.

    Exact types only; a huge int stamp overflowed float() and
    crashed the summary (summary-check-c), now it encodes as
    Infinity like an infinite float stamp already did."""
    if type(value) is bool:
        return {"kind": "bool", "py_type": "bool", "value": value}
    if type(value) in (int, float):
        try:
            number = float(value)
        except OverflowError:
            encoded: Any = "Infinity" if value > 0 else "-Infinity"
            return {"kind": "number",
                    "py_type": type(value).__name__, "value": encoded}
        encoded = number
        if math.isnan(number):
            encoded = "NaN"
        elif math.isinf(number):
            encoded = "Infinity" if number > 0 else "-Infinity"
        return {"kind": "number",
                "py_type": type(value).__name__, "value": encoded}
    text = _fact_text(value)
    if text is not None:
        return {"kind": "str", "py_type": "str", "value": text}
    if value is None:
        return {"kind": "null", "py_type": "NoneType", "value": None}
    return {"kind": "other", "py_type": type(value).__name__,
            "value": None}


def summary_counts_or_none(entries: Any) -> Optional[dict]:
    """Judged count entries -> counts dict; garbage reads None.

    A bare string char-split crashed, a container status crashed
    unhashable, and a garbage/negative/duplicate count rode into
    the summary (summary-check-c verdict backfill). Only exact
    bounded status keys (or the null bucket) with exact bounded
    non-negative counts, each once, are a real verdict shape."""
    if type(entries) not in (list, tuple) or len(entries) > 10000:
        return None
    counts: dict = {}
    for entry in entries:
        # Producer emits exactly {kind, value, count}; an evil
        # kind eq-hook faked "str" and extra secret fields rode
        # beside the judged entry (summary-check-e).
        if type(entry) is not dict \
                or set(dict.keys(entry)) != {
                    "kind", "value", "count"}:
            return None
        kind = dict.get(entry, "kind")
        count = dict.get(entry, "count")
        if type(count) is not int or not 0 <= count <= 10 ** 9 \
                or type(kind) is not str:
            return None
        if kind == "str":
            key = _fact_text(dict.get(entry, "value"))
            if key is None:
                return None
        elif kind in ("other", "null"):
            if dict.get(entry, "value") is not None:
                return None
            key = None
        else:
            return None
        if key in counts:
            return None
        counts[key] = count
    return counts


def _exact_count(value: Any) -> Optional[int]:
    if type(value) is int and 0 <= value <= 10 ** 9:
        return value
    return None


def project_verdict_or_none(plan: Any, shape: Any) -> Optional[dict]:
    """Judged project-summary verdict or None (project-check).

    The TS core is the sole judgement authority; this only
    refuses a verdict shape it never emits before Python
    refills names/paths/owners by index: order was a
    -1/duplicate/bool wrap, artifact/output indices wrapped
    to another goal's files, counts and outputs_capped
    ("false") rode fake, and a container last_activity
    value rode secret into the response. ``shape`` is the
    local fact list [{preview, artifact_counts:[...]}]
    the verdict must line up with; judgement itself
    (which artifacts, which owner, sort) stays in TS."""
    if type(plan) is not dict or type(shape) is not list:
        return None
    if set(dict.keys(plan)) != {"entries", "order"}:
        return None
    entries = dict.get(plan, "entries")
    order = dict.get(plan, "order")
    if type(entries) is not list or len(entries) != len(shape):
        return None
    if type(order) is not list or len(order) != len(shape) \
            or any(type(i) is not int for i in order) \
            or sorted(order) != list(range(len(shape))):
        return None
    clean_entries = []
    for entry, fact in zip(entries, shape):
        if type(entry) is not dict or type(fact) is not dict:
            return None
        if set(dict.keys(entry)) != {
                "goal_count", "last_activity", "output_count",
                "outputs", "outputs_capped", "goals"}:
            return None
        artifact_counts = dict.get(fact, "artifact_counts")
        preview = dict.get(fact, "preview")
        if type(artifact_counts) is not list \
                or type(preview) is not bool:
            return None
        goals = dict.get(entry, "goals")
        if type(goals) is not list \
                or len(goals) != len(artifact_counts) \
                or dict.get(entry, "goal_count") != len(goals) \
                or type(dict.get(entry, "goal_count")) is not int:
            return None
        # A garbage artifact_count crashed the comparison and
        # a bool posed as one artifact (summary-check-e).
        if any(type(c) is not int or not 0 <= c <= 10 ** 9
               for c in artifact_counts):
            return None
        clean_goals = []
        total_indices = 0
        for goal, artifact_count in zip(goals, artifact_counts):
            if type(goal) is not dict or set(dict.keys(goal)) != {
                    "task_count", "completed_tasks", "failed_tasks",
                    "artifact_indices", "owners_is_dict"}:
                return None
            counts = [_exact_count(dict.get(goal, key)) for key in
                      ("task_count", "completed_tasks", "failed_tasks")]
            indices = dict.get(goal, "artifact_indices")
            if any(c is None for c in counts) \
                    or counts[1] + counts[2] > counts[0] \
                    or type(indices) is not list \
                    or type(dict.get(goal, "owners_is_dict")) is not bool \
                    or any(type(i) is not int
                           or not 0 <= i < artifact_count
                           for i in indices) \
                    or indices != sorted(set(indices)):
                return None
            total_indices += len(indices)
            clean_goals.append({
                "task_count": counts[0],
                "completed_tasks": counts[1],
                "failed_tasks": counts[2],
                "artifact_indices": list(indices),
                "owners_is_dict": dict.get(goal, "owners_is_dict"),
            })
        last = dict.get(entry, "last_activity")
        if type(last) is not dict:
            return None
        if dict.get(last, "kind") == "none" \
                and set(dict.keys(last)) == {"kind"}:
            clean_last: dict = {"kind": "none"}
        elif dict.get(last, "kind") == "float" \
                and set(dict.keys(last)) == {"kind", "value"}:
            value = dict.get(last, "value")
            if value in ("inf", "-inf", "nan") and type(value) is str:
                clean_last = {"kind": "float", "value": value}
            elif type(value) in (int, float):
                # A giant int stamp crashed float() refill
                # (summary-check-e).
                try:
                    finite = math.isfinite(float(value))
                except OverflowError:
                    finite = False
                if not finite:
                    return None
                clean_last = {"kind": "float", "value": value}
            else:
                return None
        else:
            return None
        outputs = dict.get(entry, "outputs")
        output_count = _exact_count(dict.get(entry, "output_count"))
        capped = dict.get(entry, "outputs_capped")
        if type(outputs) is not list or output_count is None \
                or type(capped) is not bool \
                or output_count > total_indices \
                or output_count < len(outputs):
            return None
        if preview:
            if len(outputs) != min(20, output_count) \
                    or capped != (output_count > 20):
                return None
        elif len(outputs) != output_count or capped is not False:
            return None
        clean_outputs = []
        previous = None
        for output in outputs:
            if type(output) is not dict \
                    or set(dict.keys(output)) != {
                        "goal", "artifact", "owner"}:
                return None
            goal_i = dict.get(output, "goal")
            artifact_i = dict.get(output, "artifact")
            owner = dict.get(output, "owner")
            if type(goal_i) is not int \
                    or not 0 <= goal_i < len(clean_goals) \
                    or type(artifact_i) is not int \
                    or artifact_i not in clean_goals[goal_i][
                        "artifact_indices"] \
                    or owner not in ("artifact", "goal", "default"):
                return None
            pair = (goal_i, artifact_i)
            if previous is not None and pair <= previous:
                return None
            previous = pair
            clean_outputs.append({"goal": goal_i,
                                  "artifact": artifact_i,
                                  "owner": owner})
        clean_entries.append({
            "goal_count": len(clean_goals),
            "last_activity": clean_last,
            "output_count": output_count,
            "outputs": clean_outputs,
            "outputs_capped": capped,
            "goals": clean_goals,
        })
    return {"entries": clean_entries, "order": list(order)}


_OWNER_ROWS = (("pending_approvals", "workflow_approvals"),
               ("failed_tasks", "task_ledger"),
               ("running_tasks", "task_ledger"),
               ("completed_last_24h", "task_ledger"),
               ("unread_notifications", "notifications"))
_OWNER_ERROR = "暂时读不到，请稍后重试。"
_CONNECT_STATUSES = ("not_connected", "pending_authorization",
                     "saved_unverified", "connected", "degraded",
                     "expired", "invalid", "revoked", "disabled")
_CONNECT_LABELS = {"not_connected": "未连接",
                   "pending_authorization": "待授权",
                   "saved_unverified": "已保存待验证",
                   "connected": "已连接（已验证）",
                   "degraded": "异常降级", "expired": "已过期",
                   "invalid": "凭证无效", "revoked": "已撤销",
                   "disabled": "已停用"}
_CONNECT_POLICIES = ["allow", "ask_each_time", "read_only", "deny"]
_ATTENTION = ("degraded", "expired", "invalid",
              "pending_authorization")


def _window_fields(plan: Any, generated_at: Any) -> Optional[dict]:
    if type(generated_at) not in (int, float):
        return None
    try:
        since = float(generated_at) - 86400
    except OverflowError:
        # A giant generated_at crashed the window refill
        # (summary-check-e); no TS verdict matches it.
        return None
    if math.isnan(since):
        kind, value = "nan", None
    elif math.isinf(since):
        kind = "pos_inf" if since > 0 else "neg_inf"
        value = None
    else:
        kind, value = "finite", since
    if dict.get(plan, "completed_hours") != 24 \
            or type(dict.get(plan, "completed_hours")) is not int \
            or dict.get(plan, "completed_since_kind") != kind \
            or dict.get(plan, "completed_since_value") != value:
        return None
    return {"completed_hours": 24,
            "completed_since_kind": kind,
            "completed_since_value": value}


def owner_window_verdict_or_none(plan: Any,
                                 generated_at: Any) -> Optional[dict]:
    """Judged owner window verdict or None (owner-check-e).

    A garbage kind/value crashed float() refill and fake
    hours rode; only the TS core's exact window shape for
    the local generated_at fact is accepted."""
    if type(plan) is not dict or set(dict.keys(plan)) != {
            "completed_hours", "completed_since_kind",
            "completed_since_value"}:
        return None
    return _window_fields(plan, generated_at)


def owner_summary_verdict_or_none(plan: Any, facts: Any,
                                  generated_at: Any) -> Optional[dict]:
    """Judged owner summary verdict or None (owner-check-e).

    Rows were refilled unchecked: one fake row with count
    999, available="false" and a secret error dict rode
    into the response, missing rows silently dropped.
    Only five rows in legacy key/source order, each
    consistent with the local ok/count fact, exact
    window fields and overall availability."""
    if type(plan) is not dict or set(dict.keys(plan)) != {
            "rows", "available", "completed_hours",
            "completed_since_kind", "completed_since_value"} \
            or type(facts) is not list or len(facts) != 5:
        return None
    window = _window_fields(plan, generated_at)
    rows = dict.get(plan, "rows")
    if window is None or type(rows) is not list or len(rows) != 5:
        return None
    clean = []
    for row, fact, (key, source) in zip(rows, facts, _OWNER_ROWS):
        if type(row) is not dict or set(dict.keys(row)) != {
                "key", "source", "available", "count", "error"} \
                or type(fact) is not dict \
                or dict.get(row, "key") != key \
                or dict.get(row, "source") != source \
                or type(dict.get(fact, "ok")) is not bool:
            return None
        if dict.get(fact, "ok"):
            count = dict.get(fact, "count")
            if type(count) is not str \
                    or not count.isdigit() \
                    or dict.get(row, "available") is not True \
                    or dict.get(row, "count") != count \
                    or dict.get(row, "error") is not None:
                return None
        elif dict.get(row, "available") is not False \
                or dict.get(row, "count") is not None \
                or dict.get(row, "error") != _OWNER_ERROR:
            return None
        clean.append({"key": key, "source": source,
                      "available": dict.get(fact, "ok"),
                      "count": dict.get(row, "count"),
                      "error": dict.get(row, "error")})
    available = all(r["available"] for r in clean)
    if dict.get(plan, "available") is not available:
        return None
    return {"rows": clean, "available": available, **window}


def _clean_count_entries(plan: Any) -> list:
    """Judged copy; the raw list aliased the caller's plan, so
    mutating it after judgement rewrote the verdict counts
    (summary-check-e). Call only after _connect_counts passes."""
    return [{"kind": dict.get(e, "kind"),
             "value": dict.get(e, "value"),
             "count": dict.get(e, "count")}
            for e in dict.get(plan, "count_entries")]


def _connect_counts(plan: Any, total: Any) -> Optional[dict]:
    counts = summary_counts_or_none(dict.get(plan, "count_entries")) \
        if type(plan) is dict else None
    if counts is None or type(total) is not int or total < 0 \
            or sum(counts.values()) != total:
        return None
    # Nine known statuses are always present (zero-filled);
    # unknown buckets may follow.
    if any(s not in counts for s in _CONNECT_STATUSES):
        return None
    return counts


def connect_summary_verdict_or_none(plan: Any,
                                    total: Any) -> Optional[dict]:
    """Judged connect summary verdict or None (owner-check-e).

    total/needs_attention/catalogues rode fake ("false",
    999, extra secret keys); only the TS exact shape
    consistent with the local account count and the
    judged count entries is accepted."""
    if type(plan) is not dict or set(dict.keys(plan)) != {
            "status_counts", "count_entries", "statuses",
            "status_labels", "tool_policies", "total_accounts",
            "needs_attention"}:
        return None
    counts = _connect_counts(plan, total)
    needs = sum(counts[s] for s in _ATTENTION) if counts else None
    if counts is None \
            or dict.get(plan, "statuses") != list(_CONNECT_STATUSES) \
            or dict.get(plan, "status_labels") != _CONNECT_LABELS \
            or dict.get(plan, "tool_policies") != _CONNECT_POLICIES \
            or dict.get(plan, "total_accounts") != total \
            or type(dict.get(plan, "total_accounts")) is not int \
            or dict.get(plan, "needs_attention") != needs \
            or type(dict.get(plan, "needs_attention")) is not int:
        return None
    return {"count_entries": _clean_count_entries(plan),
            "statuses": list(_CONNECT_STATUSES),
            "status_labels": dict(_CONNECT_LABELS),
            "tool_policies": list(_CONNECT_POLICIES),
            "total_accounts": total, "needs_attention": needs}


def _indices(value: Any, bound: Any) -> Optional[list]:
    if type(value) is not list or type(bound) is not int \
            or bound < 0 or any(type(i) is not int
                                or not 0 <= i < bound
                                for i in value) \
            or value != sorted(set(value)):
        return None
    return list(value)


def connect_exceptions_verdict_or_none(
        plan: Any, n_accounts: Any,
        n_incidents: Any) -> Optional[dict]:
    """Judged exception-centre verdict or None (owner-check-e).

    attention/open indices -1/bool/duplicate wrapped to
    another account/incident and fake counts rode; only
    strictly increasing in-range indices consistent
    with local row counts are accepted."""
    if type(plan) is not dict or set(dict.keys(plan)) != {
            "attention_indices", "open_incident_indices",
            "status_counts", "count_entries", "needs_attention",
            "open_incident_count"}:
        return None
    attention = _indices(dict.get(plan, "attention_indices"),
                         n_accounts)
    open_i = _indices(dict.get(plan, "open_incident_indices"),
                      n_incidents)
    if attention is None or open_i is None \
            or _connect_counts(plan, n_accounts) is None \
            or dict.get(plan, "needs_attention") != len(attention) \
            or type(dict.get(plan, "needs_attention")) is not int \
            or dict.get(plan, "open_incident_count") != len(open_i) \
            or type(dict.get(plan, "open_incident_count")) is not int:
        return None
    return {"attention_indices": attention,
            "open_incident_indices": open_i,
            "count_entries": _clean_count_entries(plan),
            "needs_attention": len(attention),
            "open_incident_count": len(open_i)}


def connect_activepieces_verdict_or_none(plan: Any) -> Optional[dict]:
    """Judged activepieces verdict or None (owner-check-e).

    Container status/label secret rode and verified/
    can_connect "false" read truthy; only exact text
    status with consistent label/verified/can_connect,
    or a non-text status reading unverified, accepted."""
    if type(plan) is not dict or set(dict.keys(plan)) != {
            "status", "status_kind", "status_label",
            "verified", "can_connect"}:
        return None
    kind = dict.get(plan, "status_kind")
    if kind == "str":
        status = _fact_text(dict.get(plan, "status"))
        label = _fact_text(dict.get(plan, "status_label"))
        if status is None or label is None \
                or label != _CONNECT_LABELS.get(status, status):
            return None
        verified = status == "connected"
    elif kind in ("other", "null"):
        if dict.get(plan, "status") is not None \
                or dict.get(plan, "status_label") is not None:
            return None
        status = label = None
        verified = False
    else:
        return None
    if dict.get(plan, "verified") is not verified \
            or dict.get(plan, "can_connect") is not (not verified):
        return None
    return {"status": status, "status_kind": kind,
            "status_label": label, "verified": verified,
            "can_connect": not verified}
