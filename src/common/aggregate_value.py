"""Aggregate shape judgement sole authority (aggregate-check 20261227).

Evaluation-aggregate contract shapes may be garbage: a container
space/method/params must never ride (repr, secret fields included)
into the IPC envelope, an unhashable method must never crash the
build, bare-string values/tokens must never char-split into the
judgement, and a container verdict/error must never echo back or
crash the decode. Judgement delegates to failure_value; no second
copy of the rules.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_IDS

from src.common.principal_names import RESERVED_IDENTITY_PREFIXES
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES
from src.common.policy_value import NUMERIC_KIND_NAMES
from src.common.policy_value import OK_RESULT_ERROR_KEYS, ERROR_PART_FIELDS, TV_KEYS

import math
import re
import unicodedata
from itertools import islice
from typing import Any, Optional

__all__ = [
    "aggregate_decode_num",
    "aggregate_error_parts",
    "aggregate_verdict_count",
    "aggregate_verdict_float",
    "judged_aggregate_groups",
    "judged_aggregate_method",
    "judged_aggregate_params",
    "judged_aggregate_space",
    "judged_aggregate_tokens",
    "judged_aggregate_values",
    "judged_aggregate_verdict",
    "aggregate_result_rows", "aggregate_text",
    "aggregate_latency", "aggregate_name",
    "aggregate_registry", "aggregate_kpi_row",
    "judged_aggregate_num_fact", "judged_aggregate_envelope",
    "judged_aggregate_outcome",
]


def judged_aggregate_space(value: Any) -> Optional[str]:
    """Canonical single-token envelope Space; garbage None.

    aggregate-check-c: a fullwidth ``global_legacy`` rode as a
    second Space beside the bucket, pure-punctuation and
    reserved spellings rode as Spaces.  The audit token
    authority canonicalises; only the legacy bucket itself
    keeps its reserved spelling.
    """
    from src.common.audit_value import token_or_none
    text = token_or_none(value, 128)
    if text is None:
        return None
    if text != "global_legacy" and (
            _reserved(text) or _identity_shape_bad(text)):
        return None
    return text


def _reserved(text: str) -> bool:
    from src.common.report_value import _squashed
    squashed = _squashed(text)
    return squashed.startswith(RESERVED_IDENTITY_PREFIXES) \
        or squashed in RESERVED_SPACE_IDS


def _identity_shape_bad(text: str) -> bool:
    """Edge/encoded/traversal second identity (aggregate-
    check-d): ``.alice`` / ``alice//bob`` / ``&#97;lice`` /
    ``conin$`` / ``(null)`` counted beside the bare task,
    group or Space identity while principal/label/report
    already refused them.  Judgement delegates to the
    principal authority, no local copy."""
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    return identity_shape_refused(text) \
        or identity_edge_refused(text)


def judged_aggregate_method(value: Any, methods: Any) -> Optional[str]:
    """Vocabulary method by exact/shadow spelling, else None."""
    from src.common.report_value import judged_report_vocab
    if type(methods) not in (tuple, list, set, frozenset, dict):
        return None
    from src.common.policy_value import exact_str_items
    vocab = exact_str_items(methods)
    return judged_report_vocab(value, vocab) or None


def judged_aggregate_params(value: Any) -> Optional[dict]:
    """Exact-dict params, secret-named keys dropped; else None.

    aggregate-check-c: an evil mapping subclass ran its hooks
    into the envelope build.
    """
    if value is not None and type(value) is not dict:
        return None
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def aggregate_error_parts(error: Any) -> dict:
    """Error parts by exact/shadow field spelling.

    aggregate-check-c: a shadow ``name``/``reason`` hid the
    typed refusal beside the exact fields.
    """
    from src.common.failure_value import failure_error_parts
    if type(error) is dict:
        from src.common.report_value import _fields
        fields = _fields(error, ERROR_PART_FIELDS)
        error = fields if fields is not None else {}
    elif error is not None:
        error = {}
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "evaluation aggregate core refused"
    return parts


_MAX_VALUES = 100000
_MAX_GROUPS = 10000


def judged_aggregate_values(value: Any) -> Optional[list]:
    """Exact list/tuple of operands only, bounded; a bare
    string/dict or evil container subclass is garbage, never
    char/key-split or hook-run into the judgement
    (aggregate-check-c: 200k operands rode IPC unbounded)."""
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_VALUES:
        return None
    return list(value)


def judged_aggregate_tokens(value: Any) -> Optional[list]:
    """Exact list/tuple of canonical text tokens only.

    aggregate-check-c: NFD/fullwidth spellings encoded as
    different token identities, filler-suffixed tokens rode,
    and the list was unbounded.  Tokens canonicalise NFKC
    (one identity); invisible/filler/noncharacter and
    whitespace-bearing tokens are garbage.  Token text itself
    never crosses IPC, only codes.
    """
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_VALUES:
        return None
    from src.common.audit_value import _unsafe
    out = []
    for token in value:
        if type(token) is not str or len(token) > 4096:
            return None
        text = unicodedata.normalize("NFKC", token)
        if not text or any(ch.isspace() or _unsafe(ch)
                           or unicodedata.category(ch) in
                           LINE_PARAGRAPH_SEPARATOR_CATEGORIES for ch in text):
            return None
        out.append(text)
    return out


def judged_aggregate_groups(value: Any) -> Optional[list]:
    """Exact list/tuple of (canonical name, judged values).

    aggregate-check-c: shadow duplicate metric names made
    two rows for one metric, pure-punctuation/secret names
    rode as result keys, evil name/container hooks ran, and
    the group list was unbounded.
    """
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_GROUPS:
        return None
    from src.common.report_value import report_text
    groups, seen, total = [], set(), 0
    for item in value:
        if type(item) not in (list, tuple) or len(item) != 2:
            return None
        name, values = item
        judged = judged_aggregate_values(values)
        canonical = report_text(name)
        if not canonical or judged is None \
                or canonical in seen or _reserved(canonical) \
                or _identity_shape_bad(canonical):
            return None
        # aggregate-check-e: each group was capped but the
        # total was not -- 200 groups x 100k operands rode
        # IPC unbounded.  The operand cap is the total.
        total += len(judged)
        if total > _MAX_VALUES:
            return None
        seen.add(canonical)
        groups.append((canonical, judged))
    return groups


_VERDICT_FIELDS = (
    "value", "error", "message", "total", "cost",
    "tokens_per_second", "lower", "upper", "degenerate",
    "count", "mean", "std_dev", "min", "max", "p25", "p50",
    "p75", "summaries",
)


def judged_aggregate_verdict(value: Any) -> Optional[dict]:
    """Whitelist verdict fields by exact/shadow spelling.

    aggregate-check-c: a shadow ``error`` hid a typed
    refusal, a shadow ``value`` read absent, evil mapping
    hooks ran, and unknown fields rode the verdict.
    Exact+shadow conflicts read None.
    """
    if type(value) is not dict:
        return None
    from src.common.report_value import _fields
    return _fields(value, _VERDICT_FIELDS)


def judged_aggregate_envelope(value: Any) -> Optional[dict]:
    """Whitelist IPC envelope fields by exact/shadow spelling;
    an ``ok`` beside a present error is malformed, never a
    success hiding the refusal (aggregate-check-c)."""
    from src.common.audit_value import judged_envelope_fields
    fields = judged_envelope_fields(value, OK_RESULT_ERROR_KEYS)
    if fields is None or type(fields.get("ok")) is not bool:
        return None
    if fields["ok"] is True:
        if "result" not in fields or fields.get("error"):
            return None
    elif "error" not in fields:
        return None
    return fields


def judged_aggregate_outcome(value: Any) -> Optional[dict]:
    """Whitelist sidecar outcome field by exact/shadow
    spelling; evil mapping hooks never run."""
    if type(value) is not dict:
        return None
    from src.common.report_value import _fields
    fields = _fields(value, ("outcome",))
    if fields is None or "outcome" not in fields:
        return None
    return fields


def judged_aggregate_num_fact(value: Any) -> dict:
    """Numeric operand fact, exact types only.

    aggregate-check-c: a giant int crashed ``str()`` past
    the int-string limit, evil int/float subclass hooks
    fabricated operands, and -0.0 rode as a distinct fact.
    Garbage/giant/evil operands read the typed error fact
    the core surfaces in evaluation order; bool reads 1/0
    as Python arithmetic treats it.
    """
    if type(value) is bool:
        return {"t": "int", "v": "1" if value else "0"}
    if type(value) is int:
        if value.bit_length() > 8192:
            return {"t": "error", "class": "ValueError",
                    "message": "evaluation aggregate operand "
                               "must be int or float, got int"}
        return {"t": "int", "v": str(value)}
    if type(value) is float:
        if math.isnan(value):
            return {"t": "float", "v": "nan"}
        if math.isinf(value):
            return {"t": "float",
                    "v": "inf" if value > 0 else "-inf"}
        return {"t": "float", "v": value + 0.0}
    return {
        "t": "error",
        "class": "ValueError",
        "message": (
            "evaluation aggregate operand must be int or "
            f"float, got {type(value).__name__}"),
    }


_ENCODE_FLOAT_TEXT = re.compile(
    r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?\Z")


def _encoded_float_or_none(value: Any) -> Optional[float]:
    """TS encodeFloat verdict text (JS String(number)) or a
    real number; nan/inf/underscore/space forms refuse."""
    if type(value) is str:
        if len(value) > 64 or not _ENCODE_FLOAT_TEXT.match(value):
            return None
        value = float(value)
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 1024:
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number + 0.0


def aggregate_verdict_float(verdict: Any, key: str) -> Optional[float]:
    """Finite verdict float: the TS core encodeFloats it as
    canonical decimal text; bool/container/other-string
    garbage reads None."""
    if type(key) is not str:
        return None
    judged = judged_aggregate_verdict(verdict)
    if judged is None:
        return None
    return _encoded_float_or_none(judged.get(key))


def aggregate_verdict_count(verdict: Any, key: str) -> Optional[int]:
    """Exact bounded verdict count; evil/huge counts refuse
    (aggregate-check-c)."""
    if type(key) is not str:
        return None
    judged = judged_aggregate_verdict(verdict)
    if judged is None:
        return None
    value = judged.get(key)
    if type(value) is not int or value < 0 or value > _MAX_VALUES:
        return None
    return value


def aggregate_decode_num(fact: Any) -> Optional[Any]:
    """Judged numeric fact decode: canonical exact int text
    or finite real double only; garbage reads None.

    aggregate-check-c: shadow ``t``/``v`` fields and shadow
    kind spellings read absent, leading-zero int text rode,
    evil keys ran hash hooks, and -0.0 rode non-canonical.
    """
    if type(fact) is not dict:
        return None
    from src.common.report_value import _fields, judged_report_vocab
    fields = _fields(fact, TV_KEYS)
    if fields is None:
        return None
    kind = judged_report_vocab(fields.get("t"), NUMERIC_KIND_NAMES)
    value = fields.get("v")
    if kind == "int":
        if type(value) is int:
            return value if value.bit_length() <= 8192 else None
        if type(value) is str and len(value) <= 64 \
                and re.fullmatch(r"-?(?:0|[1-9]\d*)", value):
            return int(value) + 0
        return None
    if kind == "float":
        return _encoded_float_or_none(value)
    return None


# --- aggregate-check-b: employee aggregate residual shapes ---
# aggregate_results / aggregate_pool_kpi read live state that may
# be tampered: garbage results/rows must never crash, container
# result/error/name must never ride (secret included), garbage
# latency must never crash or poison the average, a bare-string
# registry must never count characters.

_MAX_ROWS = 10000
_MAX_RESULT_TEXT = 20000


def aggregate_result_rows(value: Any) -> list:
    """Judged result rows only; garbage container reads no
    rows, a garbage row reads an empty row (still counted).

    Shadow status/result/error/latency fields are that field
    (kpi-check): a shadow ``completed`` never hides finished
    work, exact+shadow conflicts read an empty row.

    aggregate-check-c: shadow duplicate task ids counted
    one task two/three times, garbage/secret/reserved task
    keys counted as tasks, and the scan materialised the
    whole registry.  Task identity is the canonical key
    (first row wins), garbage keys are not tasks, and the
    scan is bounded with the output cap unchanged.
    """
    if type(value) is not dict:
        return []
    from src.common.report_value import (
        _fields, judged_report_vocab, report_text)
    rows, seen = [], set()
    # aggregate-check-d: 100k garbage keys hid every real
    # task past the scan cap; scan wider, collect judged
    # rows to the unchanged output cap.
    for key, row in islice(value.items(), 1000000):
        canonical = report_text(key)
        if not canonical or canonical in seen \
                or _reserved(canonical) \
                or _identity_shape_bad(canonical):
            continue
        seen.add(canonical)
        fields = _fields(row, ("status", "result", "error",
                               "latency_ms"))
        if fields is None:
            rows.append({})
        else:
            status = judged_report_vocab(
                fields.get("status"),
                ("pending", "assigned", "running",
                 "completed", "failed", "cancelled"))
            rows.append({
                # aggregate-check-e: cancelled read absent
                # from every bucket (kpi-check-d counts it
                # failed); its error vanished with it.
                "status": "failed" if status == "cancelled"
                else status,
                "result": aggregate_text(fields.get("result")),
                "error": aggregate_text(fields.get("error")),
                "latency_ms": aggregate_latency(
                    fields.get("latency_ms")),
            })
        if len(rows) >= _MAX_ROWS:
            break
    return rows


def aggregate_text(value: Any) -> str:
    """Bounded real body text only; containers read empty,
    never repr.  Secret-shaped (exact or separator-split)
    and invisible/noncharacter text never rides
    (kpi-check); ordinary multiline prose, café and emoji
    keep (aggregate-check-c: newline/tab body text read
    blank, and a secret straddling the truncation cut rode
    in part -- the secret scan covers past the cut, and
    whitespace-only padding reads empty)."""
    if type(value) is not str:
        return ""
    from src.common.audit_value import _unsafe
    from src.common.report_value import _secret
    window = value[:_MAX_RESULT_TEXT + 1024]
    if _secret(window):
        return ""
    # aggregate-check-d: entity/percent-encoded secret
    # (``&#115;k-...`` / ``%73k-...``) rode result text
    # while the exact/split spelling was refused; decoded
    # copies judge the same (discovery/oauth shape).
    if any(ch in window for ch in "%&\\"):
        import html as _html
        from urllib.parse import unquote
        decoded = window
        for _ in range(3):
            nxt = _html.unescape(unquote(decoded))
            if nxt == decoded:
                break
            decoded = nxt
            if _secret(decoded):
                return ""
    text = unicodedata.normalize(
        "NFC", value[:_MAX_RESULT_TEXT])
    if not text.strip():
        return ""
    if any(_unsafe(ch, body=True)
           or unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
           for ch in text):
        return ""
    return text


def aggregate_latency(value: Any) -> float:
    """Finite non-negative latency ms; garbage reads 0."""
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and value.bit_length() > 1024:
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0.0
    return min(number, 1e12) + 0.0


def aggregate_name(value: Any) -> str:
    # kpi-check-b: employee/pool names are identities, not
    # generic text (a namespace ``agent:pool`` rode beside
    # the bare name); judged by the report identity face.
    from src.common.report_value import judged_report_identity
    return judged_report_identity(value, strict_colon=True)


def aggregate_registry(value: Any) -> dict:
    """Real dict registry, bounded text keys (report authority)."""
    from src.common.report_value import report_mapping
    return report_mapping(value)


def aggregate_kpi_row(value: Any) -> Optional[dict]:
    """Whitelist-cleaned KPI row (report authority, kpi-check):
    shadow fields read true values, the success rate is
    derived, unknown/secret fields never ride; garbage and
    exact+shadow conflicts read None."""
    from src.common.report_value import clean_kpi_report_row
    return clean_kpi_report_row(value)
