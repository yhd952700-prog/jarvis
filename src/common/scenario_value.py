"""Scenario/twin shape judgement sole authority (scenario-check 20261226).

Causal-check already judged scenario_sim itself; this module judges
the surfaces around it: decision-twin adapter rows/verdicts and the
simulation gateway body shapes. Judgement of *whether* an entry may
be recorded stays with the TS decision-twin core; only shapes are
judged here. A stored ``"false"`` verdict never bool()-reads as ok,
non-string text never str()-ifies into repr, and stock garbage rows
never ride into gateway JSON.
"""
from __future__ import annotations

import unicodedata
import math as _math
import re as _re
from types import MappingProxyType as _MappingProxyType
from typing import Any, Optional

from .policy_value import strict_int
from src.common.policy_value import exact_dict_or_none as _exact_dict_or_none
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import SPACE_FAILURE_REASONS
from src.common.policy_value import exact_int_between as _exact_int_between
exact_int_in_range = _exact_int_between
from src.common.policy_value import CONTROL_FORMAT_SEPARATOR_CATEGORIES
verdict_or_none = _exact_dict_or_none  # sole authority: policy_value.exact_dict_or_none (ci-other-cluster-a21)

MAX_TWIN_ROWS = 1000
MAX_TWIN_TEXT = 500
MAX_TWIN_ID = 64
MAX_SPACE_ID = 128
MAX_TWIN_RAW_TEXT = 5000
MAX_TWIN_RAW_IDENTITY = 1024
MAX_TWIN_SCAN_ROWS = 10000


def _clean_controls(text: str) -> str:
    # Cc controls, bidi/format spoofing (Cf except ZWJ/ZWNJ),
    # line/paragraph separators never ride into stored text.
    return "".join(
        ch for ch in text
        if ch in "\n\t\u200c\u200d"
        or unicodedata.category(ch) not in CONTROL_FORMAT_SEPARATOR_CATEGORIES)


def twin_text_or_none(value: Any) -> Optional[str]:
    """Entry text: real string only, controls stripped, bounded."""
    if type(value) is not str or len(value) > MAX_TWIN_RAW_TEXT:
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    clean = _clean_controls(value).strip()
    if len(clean) > MAX_TWIN_TEXT:
        return None
    return clean


def twin_text_fact(value: Any) -> tuple:
    """(clean_or_none, length_fact) for the TS add gate.

    twin-check-c: garbage/overlong text passed length 0, so the
    core honestly judged "empty" for a 600-char entry. Exact
    text passes its real cleaned length (raw scan bounded;
    past the raw cap the fact is cap+1, still too-long);
    non-text/surrogate passes a non-empty fact so consent/kind
    gate order runs first, then the adapter refuses the shape.
    """
    if type(value) is not str:
        return None, 1
    if len(value) > MAX_TWIN_RAW_TEXT:
        return None, MAX_TWIN_TEXT + 1
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None, 1
    clean = _clean_controls(value).strip()
    if len(clean) > MAX_TWIN_TEXT:
        return None, len(clean)
    return clean, len(clean)


def _identity_or_none(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > MAX_TWIN_RAW_IDENTITY:
        return None
    clean = value.strip()
    if not clean or len(clean) > cap or any(
            ch.isspace() or not ch.isprintable() for ch in clean):
        return None
    return clean


def twin_id_or_none(value: Any) -> Optional[str]:
    return _identity_or_none(value, MAX_TWIN_ID)


def space_id_or_none(value: Any) -> Optional[str]:
    """None/blank is unbound; garbage identity is None sentinel pair.

    Returns (ok, space): ok False means reject, never repr-ify.
    """
    if value is None:
        return True, None
    if type(value) is not str or len(value) > MAX_TWIN_RAW_IDENTITY:
        return False, None
    if not value.strip():
        return True, None
    clean = _identity_or_none(value, MAX_SPACE_ID)
    return (clean is not None), clean


def twin_row_or_none(row: Any, kinds: tuple) -> Optional[dict]:
    if type(row) is not dict or type(kinds) is not tuple:
        return None
    rid = twin_id_or_none(row.get("id"))
    kind = row.get("kind")
    if type(kind) is not str:
        return None
    text = twin_text_or_none(row.get("text"))
    if rid is None or kind not in kinds or not text:
        return None
    return {"id": rid, "kind": kind, "text": text}


def twin_rows_or_empty(value: Any, kinds: tuple) -> list:
    """Stock rows cleaned: bad rows skipped, dup ids first wins, capped."""
    if type(value) is not list:
        return []
    rows, seen = [], set()
    for raw in value[:MAX_TWIN_SCAN_ROWS]:
        row = twin_row_or_none(raw, kinds)
        if row is None or row["id"] in seen:
            continue
        seen.add(row["id"])
        rows.append(row)
        if len(rows) >= MAX_TWIN_ROWS:
            break
    return rows


def count_or_none(value: Any, cap: int = MAX_TWIN_ROWS) -> Optional[int]:
    number = strict_int(value)
    if number is None or type(cap) is not int or number < 0 or number > cap:
        return None
    return number


def kept_indices_or_none(value: Any, row_count: int) -> Optional[list]:
    if type(value) is not list or len(value) > MAX_TWIN_ROWS:
        return None
    indices = []
    for raw in value:
        idx = strict_int(raw)
        if idx is None or idx < 0 or idx >= row_count \
                or idx in indices:
            return None
        indices.append(idx)
    return indices


# --- scenario-check 20261227: dual scenario adapters + verdict refill ---
# The two dual-engine scenario adapters (validation/defaults) took
# tampered shapes straight through: container space repr into the IPC
# envelope, unhashable/unknown method, bare-string/secret params,
# non-mapping response, container error repr, transport/sidecar
# exception echo, garbage envelopes touching the sidecar, and
# tampered verdict backfill (a fake validation "ok" ran a refused
# simulation; defaults basis "false" faked a basis). Judgement only:
# TS cores stay the authorities; envelope judgement delegates
# failure_value, verdicts only accept the shape the TS core emits
# and that agrees with the facts sent. Garbage fails closed.

_VALIDATION_INVALID_CODES = frozenset({
    "trials_invalid", "seed_invalid", "options_not_sequence",
    "option_not_scenario", "name_empty", "num_not_number",
    "num_overflow", "num_nonfinite", "num_below_min",
    "defect_gt_one", "quantity_not_positive", "options_empty",
    "names_duplicate", "captured_error"})
_VALIDATION_REASONS = frozenset({
    "steps_missing", "unknown_code", "space_mismatch",
    "space_missing", "unknown_method"})
_DEFAULTS_REASONS = frozenset(SPACE_FAILURE_REASONS)
_DEFAULTS_NOTE = (
    "默认值取真实账本聚合，只供方案对比，不自动执行；"
    "None 字段须手填，假设逐条显式如上")
_NUMERIC_TEXT = _re.compile(
    r"^(?:nan|inf|-inf|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)$")
_MAX_COUNT = 10 ** 12


def judged_scenario_space(value: Any) -> Optional[str]:
    """Exact bounded single-token Space; None/blank unbound."""
    if value is None:
        return "global_legacy"
    if type(value) is not str:
        return None
    if not value.strip():
        return "global_legacy"
    from .failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_scenario_method(value: Any, methods: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    from .failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_scenario_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks. Steps/daily facts nest
    past the log bounds, so wider explicit bounds."""
    from .failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, _MappingProxyType):
        return None
    return failure_params_or_none(
        value, max_depth=12, max_items=100000)


def scenario_error_parts(error: Any, core: str) -> dict:
    """Judged error parts; a refusal reason only from the TS set,
    message text never echoes (reason carries the refusal)."""
    if core == "validation":
        name_want = "ScenarioValidationCoreError"
        reasons = _VALIDATION_REASONS
        fallback = "scenario validation core refused"
    else:
        name_want = "ScenarioDefaultsCoreError"
        reasons = _DEFAULTS_REASONS
        fallback = "scenario defaults core refused"
    if type(error) not in (dict, _MappingProxyType):
        return {"name": "Error", "message": fallback,
                "reason": None, "params": {}}
    from .failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["name"] != name_want or parts["reason"] not in reasons:
        parts["name"] = "Error"
        parts["reason"] = None
    parts["message"] = fallback
    return parts


def validation_verdict_or_none(value: Any, steps: Any) -> Optional[dict]:
    """TS validation verdict: exact emitted shape, agreeing with
    the step facts sent (ok only when every step is ok; invalid
    names the first non-ok step, its code and field)."""
    if type(value) is not dict or type(steps) is not list:
        return None
    first_bad = None
    for index, step in enumerate(steps):
        if type(step) is not dict or type(step.get("code")) is not str:
            return None
        if step["code"] != "ok" and first_bad is None:
            first_bad = index
    if first_bad is None:
        return dict(value) if value == {"outcome": "ok"} else None
    step = steps[first_bad]
    if step["code"] not in _VALIDATION_INVALID_CODES:
        return None
    expected = {"outcome": "invalid", "step": first_bad,
                "code": step["code"]}
    field = step.get("field")
    if type(field) is str and field:
        expected["field"] = field
    return dict(value) if value == expected else None


def _count_fact(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 0, _MAX_COUNT)


def _numeric_text_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    if type(value) is not str or len(value) > 400 \
            or not _NUMERIC_TEXT.match(value):
        return None
    return value


def defaults_verdict_or_none(value: Any, facts: Any) -> Optional[dict]:
    """TS defaults verdict: exact emitted shape agreeing with the
    aggregate facts sent; basis flags are real booleans consistent
    with those facts, defaults are numeric text or None."""
    if type(value) is not dict or type(facts) is not dict:
        return None
    if set(value) == {"error", "message"}:
        # The only error verdict the TS core emits.
        if value["error"] == "OverflowError" and value["message"] == \
                "(34, 'Numerical result out of range')":
            return dict(value)
        return None
    if set(value) != {"error", "defaults", "unit_cost_basis",
                      "lead_basis", "defect_basis", "terminal",
                      "cycle_sample", "daily_days",
                      "volatility_status", "note"} \
            or value["error"] is not None \
            or value["note"] != _DEFAULTS_NOTE:
        return None
    completed = _count_fact(facts.get("completed"))
    failed = _count_fact(facts.get("failed"))
    sample = _count_fact(facts.get("cycle_sample"))
    daily_days = _count_fact(facts.get("daily_days"))
    if None in (completed, failed, sample, daily_days):
        return None
    if value["terminal"] != completed + failed \
            or value["cycle_sample"] != sample \
            or value["daily_days"] != daily_days:
        return None
    for key in ("unit_cost_basis", "lead_basis", "defect_basis"):
        if type(value[key]) is not bool:
            return None
    total_known = facts.get("total_known")
    if type(total_known) not in (int, float) \
            or isinstance(total_known, bool):
        return None
    if value["unit_cost_basis"] is not (
            completed > 0 and total_known > 0):
        return None
    if value["lead_basis"] is not (
            sample >= 3 and facts.get("p50_present") is True):
        return None
    if value["defect_basis"] is not (completed + failed > 0):
        return None
    raw = value["defaults"]
    if type(raw) is not dict or set(raw) != {
            "quantity", "fixed_cost", "unit_cost", "lead_days",
            "lead_std_days", "defect_rate", "volatility"} \
            or raw["quantity"] != "1" or raw["fixed_cost"] != "0":
        return None
    for key in ("unit_cost", "lead_days", "lead_std_days",
                "defect_rate", "volatility"):
        if raw[key] is not None \
                and _numeric_text_or_none(raw[key]) is None:
            return None
    if (raw["unit_cost"] is None) is value["unit_cost_basis"]:
        return None
    if (raw["lead_days"] is None) is value["lead_basis"] \
            or (raw["lead_std_days"] is None) is value["lead_basis"]:
        return None
    if (raw["defect_rate"] is None) is value["defect_basis"]:
        return None
    status = value["volatility_status"]
    if status == "derived":
        if daily_days < 4 or raw["volatility"] is None:
            return None
    elif status == "zero_mean":
        if daily_days < 4 or raw["volatility"] is not None:
            return None
    elif status == "insufficient_days":
        if daily_days >= 4 or raw["volatility"] is not None:
            return None
    else:
        return None
    return dict(value)


def float_fact_or_none(value: Any) -> Optional[dict]:
    """Aggregate numeric fact: exact int/float or None only."""
    if value is None:
        return {"t": "none"}
    if type(value) not in (int, float):
        return None
    try:
        converted = float(value)
    except (OverflowError, ValueError):
        return None
    if _math.isfinite(converted):
        return {"t": "float", "v": converted}
    repr_text = "nan" if _math.isnan(converted) else (
        "inf" if converted > 0 else "-inf")
    return {"t": "nonfinite", "repr": repr_text}


# --- scenario-check-b 20261227: evil subclass / exact shapes ---
# isinstance() let int/float/str subclasses run hooks: an evil
# int bypassed the trials cap (1e9 trials OOM), an evil float
# echoed its repr (secret) into the error and lied via
# __float__, an evil str strip() spoofed option identity.
# Exact types only; judgement stays here, sampling with numpy.


def scenario_number_fact(value: Any) -> tuple:
    """(code, number): exact int/float, finite, non-negative.

    Codes mirror the TS validation steps; no repr ever echoes.
    """
    if type(value) not in (int, float):
        return "num_not_number", None
    try:
        number = float(value)
    except OverflowError:
        return "num_overflow", None
    if not _math.isfinite(number):
        return "num_nonfinite", None
    if number < 0.0:
        return "num_below_min", None
    return "ok", number


def judged_scenario_name(value: Any) -> Optional[str]:
    """Exact str identity; subclass strip() never spoofs a name."""
    if type(value) is not str:
        return None
    from .causal_value import scenario_name_or_none
    return scenario_name_or_none(value)
