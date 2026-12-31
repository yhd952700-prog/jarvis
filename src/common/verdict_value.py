"""Verdict shape judgement sole authority (verdict-check 2026-12-27).

First batch: container/huge space, unhashable/unknown method,
bare/secret params, non-mapping response/error, raw exception
echo, garbage envelope touching sidecar, non-mapping outcome.
Continuation d: entity/injection/case space second
identities, outcome live alias + unknown second payload,
params encoded duplicate keys and disagreeing params Space,
evil params key hooks, shadow error name losing refusal.
Continuation c: evil method containers ran hooks, non-bool
ok rode the envelope, bidi/invisible refusal text rode, and
reserved placeholder spaces (null/none/undefined/n/a) rode.
Continuation b (shadow/invisible/consistency): a fullwidth
space/method was a second identity beside the canonical one,
homoglyph/filler/noncharacter/pure-punctuation/reserved spaces
rode, separator-split secrets rode params (nested/list too)
and error text, -0.0 rode params, shadow ok/error/name/reason/
message/outcome fields hid the true value, ok beside error
read success, and a shadow-spelled typed refusal was lost.
Garbage fails closed; judgement delegates to failure_value,
audit_value (token/shadow-fields/split-secret) and
principal_names (shadow fold) -- no second copy. The TS
verdict core and result/criteria handling are not redone.
"""
from __future__ import annotations

from typing import Any, Optional
from src.common.principal_names import RESERVED_IDENTITY_PREFIXES as _RESERVED_PREFIXES
from src.common.policy_value import OK_RESULT_ERROR_KEYS, ERROR_PART_FIELDS

__all__ = [
    "judged_verdict_envelope",
    "judged_verdict_method",
    "judged_verdict_outcome",
    "judged_verdict_params",
    "judged_verdict_refusal",
    "judged_verdict_space",
    "verdict_error_parts",
]

_RESERVED = ("__unassigned__", "null", "none", "undefined", "n/a")


def judged_verdict_space(value: Any) -> Optional[str]:
    """Canonical bounded Space token; shadow/reserved garbage None.

    Fullwidth/NFD spellings are the canonical Space (one
    identity); homoglyph/filler/noncharacter/pure-punctuation/
    reserved spellings refuse. ``global_legacy`` itself is the
    legitimate envelope bucket and stays."""
    from src.common.audit_value import token_or_none
    from src.common.principal_names import shadow_fold_text

    # ci49: case spelling of the global bucket canonicalizes
    # before token judgement (which refuses reserved names).
    if type(value) is str and value.strip().casefold() \
            == "global_legacy":
        return "global_legacy"
    text = token_or_none(value, 128)
    if text is None:
        return None
    # verdict-check-d: entity spellings (&#110;ull,
    # role&#58;alice, global&#95;legacy) and injection
    # separators (alice;bob, alice/bob, alice:bob) rode as a
    # second Space beside the bare one; decoding judgement
    # delegates to protocol authority, separators refuse.
    from src.common.protocol_value import _decoded_fold_key
    if _decoded_fold_key(text) != shadow_fold_text(text):
        return None
    if any(ch in ";|<>?#,/\\:" for ch in text):
        return None
    squashed = "".join(shadow_fold_text(text).split()).casefold()
    if squashed in _RESERVED or squashed.startswith(_RESERVED_PREFIXES):
        return None
    # Case spellings of the global bucket are that bucket,
    # never a second GLOBAL_LEGACY identity beside it.
    if squashed == "global_legacy":
        return "global_legacy"
    return text


def judged_verdict_method(value: Any, methods: Any) -> Optional[str]:
    """Exact or shadow spelling reads the true method."""
    if type(value) is not str or len(value) > 128:
        return None
    if type(methods) not in (list, tuple, set, frozenset) \
            or len(methods) > 10000:
        # ci-other-cluster-b12: unbounded methods ran shadow
        # judgement per entry; oversized reads unknown. Exact
        # entries delegate to the policy authority.
        return None
    from src.common.policy_value import exact_str_items
    known = exact_str_items(methods)
    if value in known:
        return value
    from src.common.principal_names import shadow_fold_text

    folded = shadow_fold_text(value)
    hits = [m for m in known if shadow_fold_text(m) == folded]
    return hits[0] if len(hits) == 1 else None


def _clean(value: Any) -> Any:
    """Drop split-secret/invisible strings; -0.0 normalizes."""
    from src.common.audit_value import _split_secret, _unsafe

    if type(value) is str:
        if _split_secret(value) or any(_unsafe(c) for c in value):
            return None
        return value
    if type(value) is float:
        return 0.0 if value == 0.0 else value
    if type(value) is dict:
        out = {}
        for key, item in value.items():
            cleaned = _clean(item)
            if cleaned is not None or item is None:
                out[key] = cleaned
        return out
    if type(value) is list:
        return [c for c in (_clean(v) for v in value) if c is not None]
    return value


def judged_verdict_params(
        value: Any, space: Any = None) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None.

    Split-secret/invisible string values (nested/list too)
    drop, -0.0 normalizes (continuation b)."""
    from src.common.failure_value import failure_params_or_none

    params = failure_params_or_none(value)
    if params is None:
        return None
    cleaned = _clean(params)
    if type(cleaned) is not dict:
        return None
    # verdict-check-d: encoded duplicate keys (a beside
    # &#97;) were a second identity in one params mapping,
    # and a params Space disagreeing with the envelope Space
    # rode to IPC; both refuse before any sidecar touch.
    from src.common.protocol_value import _decoded_fold_key

    def walk(node: Any, depth: int = 0) -> bool:
        # check-a47: walk runs on the raw presented
        # mapping too; a cyclic/deep params recursed to
        # RecursionError instead of failing closed.
        # Cleaned params are depth<=6, so a raw tree
        # deeper than 64 is garbage and refuses whole.
        if depth > 64:
            return False
        if type(node) is dict:
            seen = set()
            for key, item in node.items():
                fold = _decoded_fold_key(key)
                if fold in seen:
                    return False
                seen.add(fold)
                if depth == 0 and space is not None and fold in (
                        "space_id",
                        "verification_verdict_space_id"):
                    if judged_verdict_space(item) != space:
                        return False
                if not walk(item, depth + 1):
                    return False
        elif type(node) is list:
            return all(walk(item, depth + 1) for item in node)
        return True

    # Duplicate judgement on the presented mapping too:
    # cleaning drops the encoded twin, hiding the second
    # identity (ci45).
    return cleaned if walk(value) and walk(cleaned) else None


def verdict_error_parts(error: Any) -> dict:
    """Judged error parts; shadow fields read true, secrets drop."""
    from src.common.audit_value import _shadow_fields, _split_secret
    from src.common.failure_value import failure_error_parts

    fields = _shadow_fields(
        error, ERROR_PART_FIELDS)
    parts = failure_error_parts(fields if fields is not None else error)
    for key in ("name", "message", "reason"):
        text = parts.get(key)
        if type(text) is str and _split_secret(text):
            parts[key] = None if key == "reason" else (
                "Error" if key == "name"
                else "verification verdict core refused")
    # verdict-check-d: a homoglyph/entity core name lost the
    # typed refusal classification; shadow spelling is that
    # core, canonicalized like the refusal message face.
    from src.common.principal_names import shadow_fold_text
    from src.common.protocol_value import _decoded_fold_key
    if type(parts.get("name")) is str and _decoded_fold_key(
            parts["name"]) == shadow_fold_text(
            "VerificationVerdictCoreError"):
        parts["name"] = "VerificationVerdictCoreError"
    if parts["message"] == "model failure core refused":
        parts["message"] = "verification verdict core refused"
    return parts


def judged_verdict_envelope(response: Any) -> Optional[dict]:
    """Envelope fields by exact/shadow spelling; conflict garbage.

    ok beside a present error is malformed, never success."""
    from src.common.audit_value import judged_envelope_fields

    fields = judged_envelope_fields(
        response, OK_RESULT_ERROR_KEYS)
    if fields is None or type(fields.get("ok")) is not bool:
        return None
    if fields["ok"] is True:
        if "result" not in fields \
                or fields.get("error") is not None:
            return None
    elif "error" not in fields:
        return None
    return fields


def judged_verdict_outcome(outcome: Any) -> tuple:
    """(ok, result) from sidecar outcome; shadow field reads true."""
    # verdict-check-d: the outcome was a live alias refillable
    # after judgement and an unknown error field beside it
    # read success; exact envelope judgement (unknown/encoded
    # refuse, bounded plain copy) delegates to audit authority.
    from src.common.audit_value import judged_envelope_fields

    fields = judged_envelope_fields(outcome, ("outcome",))
    if fields is None or "outcome" not in fields:
        return False, None
    return True, fields["outcome"]


def judged_verdict_refusal(message: Any) -> Optional[tuple]:
    """(reason, message) from a typed refusal spelling, else None.

    A shadow-spelled core name is that refusal; split-secret
    reason/message never ride."""
    import re

    from src.common.audit_value import _split_secret, _unsafe
    from src.common.principal_names import shadow_fold_text

    if type(message) is not str or len(message) > 4096:
        return None
    if any(_unsafe(c) for c in message if c != "\n"):
        return None
    match = re.match(r"^(\S+?)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
    if not match:
        return None
    if shadow_fold_text(match.group(1)) != shadow_fold_text(
            "VerificationVerdictCoreError"):
        return None
    reason, text = match.group(2), match.group(3)
    if reason is not None and _split_secret(reason):
        return None
    if _split_secret(text):
        text = "verification verdict core refused"
    return reason, text
