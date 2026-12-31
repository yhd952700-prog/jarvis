"""Forecast shape sole authority (forecast-check 20261227).

Residual series-forecast surfaces took tampered shapes straight
through: a container space stringified (secret included) into
the IPC envelope, unhashable/unknown method crashed or echoed,
bare/secret params rode, non-mapping response/error crashed
unwrap while container error reprs rode, transport/sidecar
exceptions echoed raw text, garbage envelopes touched the
sidecar, a non-mapping sidecar outcome crashed, the steps fact
repr()-rode container/string content into IPC, and the verdict
backfill char-split a bare-string projected, accepted NaN
confidence / inf slope / container trend / bool basis and
crashed on a non-mapping result. Judgement only: the TS core
stays the forecast authority; envelope judgement delegates
``failure_value`` and the verdict backfill only accepts the
shape the TS core really emits. Garbage fails closed, nothing
echoes.
"""
from __future__ import annotations

import math
from types import MappingProxyType
from typing import Any, Dict, Optional
from .policy_value import exact_str_keys
from src.common.policy_value import finite_number
from src.common.policy_value import TREND_WORDS as _TRENDS
from src.common.policy_value import FORMAT_SURROGATE_SEPARATOR_CATEGORIES
from src.common.policy_value import OK_RESULT_KEYS, OK_ERROR_KEYS
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_forecast_method = _failure_method_or_none

__all__ = [
    "forecast_envelope_or_none",
    "forecast_error_parts",
    "forecast_exception_name",
    "forecast_outcome_or_none",
    "forecast_refusal_parts_or_none",
    "forecast_steps_fact",
    "forecast_values_facts_or_none",
    "forecast_verdict_or_none",
    "judged_forecast_method",
    "judged_forecast_params",
    "judged_forecast_space",
]

_SAFE_INT = 2**53 - 1
_MAX_PROJECTED = 1_000_000
_MAX_STEPS = _MAX_PROJECTED
_MAX_SAMPLES = 1_000_000
_MAX_BASIS = _MAX_SAMPLES  # capped sample walk (check-c)
_VERDICT_KEYS = frozenset({
    "projected", "historical_avg", "trend", "confidence",
    "basis_points", "slope"})


def _invisible(c: str) -> bool:
    import unicodedata
    o = ord(c)
    return unicodedata.category(c) in FORMAT_SURROGATE_SEPARATOR_CATEGORIES \
        or o == 0x034F \
        or 0xFE00 <= o <= 0xFE0F or 0xE0100 <= o <= 0xE01EF \
        or 0xFDD0 <= o <= 0xFDEF \
        or o & 0xFFFE == 0xFFFE


def _secret_or_bidi(text: str) -> bool:
    import unicodedata

    from src.common.redaction import contains_secret
    # forecast-check-d: variation-selector / noncharacter /
    # CGJ / NBSP insertion split a secret past the exact
    # screen and rode params/error/space verbatim.
    if any(_invisible(c) for c in text):
        return True
    if contains_secret(text):
        return True
    compact = "".join(
        c for c in text
        if unicodedata.category(c) != "Zs")
    return compact != text and contains_secret(compact)


_exact_keys = exact_str_keys


def _plain_copy(value: Any, depth: int = 0) -> Any:
    """Bounded plain copy; alias refill after judgement
    never changes the accepted envelope (check-d)."""
    if depth > 32:
        return value
    if type(value) is dict:
        if not all(type(k) is str for k in dict.keys(value)):
            return value
        return {k: _plain_copy(v, depth + 1)
                for k, v in dict.items(value)}
    if type(value) is list:
        return [_plain_copy(v, depth + 1) for v in value]
    return value


def _judged_type_name(kind: type) -> str:
    # forecast-check-d: a class named with a secret rode
    # the steps/values type fact into IPC verbatim.
    import re
    name = kind.__name__
    if type(name) is not str or len(name) > 128 \
            or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) is None \
            or _secret_or_bidi(name):
        return "other"
    return name


def judged_forecast_space(value: Any) -> Optional[str]:
    import unicodedata

    from src.common.failure_value import failure_space_or_none
    space = failure_space_or_none(value)
    # forecast-check-c: secret-shaped space rode the envelope.
    # forecast-check-d: NFD/NFC spellings were two shadow
    # Spaces; one NFC identity.
    # forecast-check-e: variant-separator spellings
    # (alice•bob) posed as a second Space beside the bare
    # name; judgement delegates to the metrics second-
    # identity authority, bare email/read:docs keep.
    from src.common.metrics_value import _second_identity_text
    # forecast-check-e: exact global_legacy sentinel was
    # refused by the tightened upstream space judgement,
    # breaking the check-d contract; sentinel keeps.
    if type(value) is str and value == "global_legacy":
        return "global_legacy"
    if space is None or _secret_or_bidi(space) \
            or _second_identity_text(space):
        return None
    return unicodedata.normalize("NFC", space)


def _drop_second_identity(value: Any, depth: int = 0) -> Any:
    """Drop second-identity/labelled string values (check-e)."""
    from src.common.metrics_value import _second_identity_text
    if depth > 8:
        return None
    if type(value) is dict:
        result = {}
        for key, item in value.items():
            if type(key) is str and _second_identity_text(key):
                continue
            cleaned = _drop_second_identity(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            if type(cleaned) is str \
                    and _second_identity_text(cleaned):
                continue
            result[key] = cleaned
        return result
    if type(value) is list:
        result = []
        for item in value:
            cleaned = _drop_second_identity(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            if type(cleaned) is str \
                    and _second_identity_text(cleaned):
                continue
            result.append(cleaned)
        return result
    return value


def judged_forecast_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks."""
    from src.common.failure_value import failure_params_or_none
    from src.common.report_value import _report_params_clean
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    judged = failure_params_or_none(value)
    if judged is None:
        return None
    # forecast-check-c: secret-shaped values under benign keys
    # rode IPC; legit facts never carry one, fail closed.
    # Scan the raw params before cleaning so a secret value
    # still reads None, never a silently dropped key
    # (check-e; failure_params already drops it upstream).
    # check-a47: cyclic raw params burned the 10k scan
    # budget on the same key; path cycle refuses at
    # once, shared DAG subtrees scan normally.
    stack = [(value if value is not None else judged, False)]
    seen = 0
    path: set = set()
    while stack:
        seen += 1
        if seen > 10000:
            return None
        item, exiting = stack.pop()
        if exiting:
            path.discard(id(item))
            continue
        if type(item) is str:
            if _secret_or_bidi(item):
                return None
        elif type(item) is dict or type(item) is list:
            if id(item) in path:
                return None
            path.add(id(item))
            stack.append((item, True))
            if type(item) is dict:
                for key, sub in item.items():
                    if type(key) is str and _secret_or_bidi(key):
                        return None
                    stack.append((sub, False))
            else:
                stack.extend((sub, False) for sub in item)
    # forecast-check-e: bank_account/pin_code/magic_link/
    # credit_score/ssh_key keys and leet shadow keys beside
    # the bare key rode params; clean via the report params
    # authority (first spelling wins), then drop space-token
    # second-identity values the report face does not judge.
    return _drop_second_identity(_report_params_clean(judged))


def forecast_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    from src.common.metrics_value import _second_identity_text
    parts = failure_error_parts(error)
    # forecast-check-c: secret/bidi error text rode verbatim
    # into the raised refusal; neutralise each field.
    # forecast-check-e: space-token second-identity text
    # rode the error face beside the judged params face.
    if _secret_or_bidi(parts["name"]) \
            or _second_identity_text(parts["name"]):
        parts["name"] = "Error"
    if _secret_or_bidi(parts["message"]) \
            or _second_identity_text(parts["message"]):
        parts["message"] = "series forecast core refused"
    if parts["reason"] and (_secret_or_bidi(parts["reason"])
                            or _second_identity_text(
                                parts["reason"])):
        parts["reason"] = None
    if parts["message"] == "model failure core refused":
        parts["message"] = "series forecast core refused"
    # forecast-check-d: secret values under benign params
    # keys rode the error parts unscreened.
    # forecast-check-e: sensitive/shadow params keys rode
    # because the cleaned params were never assigned back.
    parts["params"] = judged_forecast_params(parts["params"]) or {}
    return parts


def forecast_envelope_or_none(value: Any) -> Optional[dict]:
    """Exact response envelope (forecast-check-c): evil mapping
    hooks forged ok/result; only the emitted shape passes."""
    if type(value) is not dict:
        return None
    if dict.get(value, "ok") is True:
        if not _exact_keys(value, OK_RESULT_KEYS):
            return None
        return {"ok": True,
                "result": _plain_copy(dict.get(value, "result"))}
    if dict.get(value, "ok") is False:
        if not _exact_keys(value, OK_ERROR_KEYS):
            return None
        return {"ok": False,
                "error": _plain_copy(dict.get(value, "error"))}
    return None


def forecast_outcome_or_none(value: Any) -> Optional[dict]:
    """Exact sidecar outcome envelope; hooks never run."""
    if type(value) is not dict \
            or not _exact_keys(value, frozenset({"outcome"})):
        return None
    return {"outcome": _plain_copy(dict.get(value, "outcome"))}


def forecast_exception_name(exc: Any) -> str:
    """Bounded identifier type name; secret-shaped names and
    evil __name__ shapes read neutral (forecast-check-c)."""
    import re
    name = getattr(type(exc), "__name__", None)
    if type(name) is not str or len(name) > 128 \
            or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", name) is None \
            or _secret_or_bidi(name):
        return "Error"
    return name


def forecast_refusal_parts_or_none(exc: Any) -> Optional[dict]:
    """Sidecar refusal text from stored fields only: a message
    property hook / evil str / unbounded text never crosses
    (forecast-check-c)."""
    import re
    message = None
    stored = getattr(exc, "__dict__", None)
    if type(stored) is dict:
        candidate = dict.get(stored, "message")
        if type(candidate) is str:
            message = candidate
    if message is None:
        args = getattr(exc, "args", None)
        if type(args) is tuple and len(args) == 1 \
                and type(args[0]) is str:
            message = args[0]
    if message is None or len(message) > 4096:
        return None
    match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                     message, re.S)
    if not match or match.group(1) != "ForecastCoreError":
        return None
    return forecast_error_parts({
        "name": "ForecastCoreError",
        "reason": match.group(2),
        "message": match.group(3),
    })


def forecast_steps_fact(steps: Any) -> Dict[str, Any]:
    """Steps fact for the TS core: content never crosses IPC.

    Bool/finite-float reprs are safe constants; a string or
    container steps sends only its type name (the refusal text
    names the type, never the content); an astronomical int
    sends bounded text instead of a 100k-digit string.
    """
    if type(steps) is bool:
        return {"t": "bool", "repr": repr(steps)}
    if type(steps) is int:
        if steps > _MAX_STEPS:
            # forecast-check-b: int path had no cap; a
            # billion-step projection hung the sidecar
            # allocating. Over-cap reads as a non-int fact
            # and the TS core refuses forecast_invalid.
            return {"t": "other", "repr": "int"}
        if abs(steps) <= _SAFE_INT:
            return {"t": "int", "v": steps}
        if steps.bit_length() > 67:  # >20 digits: bounded
            return {"t": "other", "repr": "int"}
        return {"t": "bigint", "text": str(steps)}
    if type(steps) is float and math.isfinite(steps):
        return {"t": "other", "repr": repr(steps)}
    if type(steps) is float:
        return {"t": "other", "repr": repr(steps)}
    return {"t": "other", "repr": _judged_type_name(type(steps))}


def _element_fact(value: Any) -> Dict[str, Any]:
    """Exact-type sample fact; subclass hooks never run and
    content never crosses (forecast-check-b)."""
    kind = type(value)
    if kind is bool:
        return {"t": "bool"}
    if kind is int:
        if abs(value) <= _SAFE_INT:
            return {"t": "number", "v": value}
        if value.bit_length() > 1024:
            # beyond float range; bounded fact, TS refuses
            # with the overflow text instead of a raw crash
            # on a 100k-digit str() conversion.
            return {"t": "overflow"}
        return {"t": "bigint", "text": str(value)}
    if kind is float:
        if math.isfinite(value):
            return {"t": "number", "v": value}
        return {"t": "nonfinite", "repr": repr(value)}
    if value is None:
        return {"t": "none"}
    if kind is str:
        return {"t": "str"}
    if kind is list:
        return {"t": "list"}
    if kind is dict:
        return {"t": "dict"}
    return {"t": "other", "type": _judged_type_name(kind)}


def forecast_values_facts_or_none(
        values: Any) -> Optional[Dict[str, Any]]:
    """Bounded sample walk for the TS core (forecast-check-b).

    The shared descriptive walk was unbounded (an infinite
    generator hung, 2M samples built 2M IPC facts) and an
    evil iterable propagated its raw secret-bearing error.
    Over-cap / evil shapes read None; the caller refuses
    neutrally. Non-sequence kinds keep the TS refusal text.
    """
    if values is None:
        return {"values_kind": "none"}
    kind = type(values)
    if kind is str:
        return {"values_kind": "str"}
    if kind is bytes:
        return {"values_kind": "bytes"}
    if kind is dict:
        return {"values_kind": "dict"}
    if isinstance(values, (str, bytes, dict)):
        return {"values_kind": "other",
                "values_type": _judged_type_name(kind)}
    samples = []
    try:
        iterator = iter(values)
        for value in iterator:
            if len(samples) >= _MAX_SAMPLES:
                return None
            samples.append(_element_fact(value))
    except Exception:
        return None
    return {"values_kind": "sequence", "values": samples}


_finite = finite_number


def forecast_verdict_or_none(
        value: Any, expected_steps: Any = None) -> Optional[dict]:
    """TS series-forecast verdict backfill: only the emitted
    shape; tampered projected/trend/confidence/basis/slope
    read None (fail closed, neutral)."""
    if type(value) is not dict \
            or not _exact_keys(value, _VERDICT_KEYS):
        return None
    projected_raw = value["projected"]
    if type(projected_raw) is not list \
            or not 1 <= len(projected_raw) <= _MAX_PROJECTED:
        return None
    # forecast-check-c: garbage expected_steps was ignored.
    if expected_steps is not None:
        if type(expected_steps) is not int \
                or not 1 <= expected_steps <= _MAX_STEPS \
                or len(projected_raw) != expected_steps:
            return None
    projected = []
    for item in projected_raw:
        number = _finite(item)
        if number is None or number < 0:
            return None
        projected.append(number)
    historical = _finite(value["historical_avg"])
    slope = _finite(value["slope"])
    confidence = _finite(value["confidence"])
    trend = value["trend"]
    basis = value["basis_points"]
    if historical is None or slope is None or confidence is None:
        return None
    if not 0.0 <= confidence <= 1.0 or type(trend) is not str \
            or trend not in _TRENDS:
        return None
    # forecast-check-d: garbage basis crashed the fit loop
    # comparison (evil-int hooks ran) before its type check.
    if type(basis) is not int or not 0 <= basis <= _MAX_BASIS:
        return None
    # TS confidence is pyRound4 output (check-c).
    if abs(confidence * 10000 - round(confidence * 10000)) > 1e-6:
        return None
    # Projected must be the fit line clamped at zero:
    # avg + slope * ((basis + 1) / 2 + i) (check-c; a tampered
    # verdict fabricated any projection before).
    if basis >= 1:
        for i, item in enumerate(projected):
            expected = historical + slope * ((basis + 1) / 2 + i)
            if not math.isfinite(expected):
                return None
            expected = max(expected, 0.0)
            if abs(item - expected) > 1e-9 * max(
                    1.0, abs(item), abs(expected)):
                return None
    # TS consistency: empty/single sample fabricates nothing.
    if basis == 0:
        if historical != 0 or slope != 0 or confidence != 0 \
                or trend != "stable" or any(projected):
            return None
    elif basis == 1:
        if slope != 0 or confidence != 0 or trend != "stable" \
                or any(p != max(historical, 0.0) for p in projected):
            return None
    else:
        if confidence > min(basis / 10, 1.0) + 0.0001:
            return None
        rel = slope / historical if historical != 0 else (
            0.0 if slope == 0 else math.copysign(1.0, slope))
        expected_trend = ("increasing" if rel > 0.01 else
                          "decreasing" if rel < -0.01 else "stable")
        if trend != expected_trend:
            return None
    return {"projected": projected, "historical_avg": historical,
            "trend": trend, "confidence": confidence,
            "basis_points": basis, "slope": slope}
