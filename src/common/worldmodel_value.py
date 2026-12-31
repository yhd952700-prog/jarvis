"""World-model shape judgement sole authority (worldmodel-check).

Residual surfaces after vision/perception-check: the causal
guard read ``"false"`` confounder/refutation flags as declared
(identifiable on a string), treatment == outcome read
identifiable, node/state-key identities were unbounded,
newline-bearing or ``str()``-collision merged (``1`` vs ``"1"``),
a bare-string ``nonnegative_keys="cash"`` was split into
characters so the guard silently never applied, an unknown
guard key likewise left state unprotected, sandbox results
could overflow to ``inf``, and WorldModel stored the caller's
live Observation (mutating it after apply rewrote the event
log), recorded garbage/forged relations, merged distinct
overlong entities by truncation, and compared ``last_seen``
lexically across timezone offsets.

Judgement itself stays where it was: causal/sandbox verdicts
with the TS core ``sidecar/src/causal-world-judgement.ts``,
perception verdicts with the perception TS core.  This module
only judges shapes.  Bounded single-line text delegates to
``policy_value``, deep copy to ``vision_value`` -- no second
copy of those judgements.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

from src.common.policy_value import single_line_text
from src.common.vision_value import MAX_LABEL_CHARS, deep_copy
from src.common.policy_value import true_bool as _true_bool
flag_is_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_EDGES = 2000
MAX_STATE_KEYS = 200
MAX_TRANSITIONS = 2000
MAX_NAME_CHARS = 200


def name_or_none(value: Any,
                 cap: int = MAX_NAME_CHARS) -> Optional[str]:
    """Identity name: bounded single-line string, else None.

    Stripped; containers/numbers never ``str()``-ified into an
    identity (``1`` and ``"1"`` previously merged), control
    characters and overlong names reject rather than truncate
    (truncation merged distinct entities sharing a prefix).
    """
    if type(cap) is not int:
        return None
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > cap:
        return None
    if any(not ch.isprintable() for ch in text):
        return None
    return text


def entity_or_none(value: Any) -> Optional[str]:
    """WorldModel entity identity (label cap, no truncation)."""
    return name_or_none(value, MAX_LABEL_CHARS)


def guard_keys_or_none(value: Any) -> Optional[List[str]]:
    """Nonnegative guard keys: bare string is one key.

    ``set("cash")`` previously split into characters and the
    guard silently never applied; unhashable/garbage entries
    crashed or rode.  None reads no guard; garbage reads None
    (caller rejects -- an unjudged guard must not read as
    protection).  De-duplicated in order, capped.
    """
    if value is None:
        return []
    if isinstance(value, str):
        entries: Any = [value]
    elif type(value) in (list, tuple, set, frozenset):
        entries = value
    else:
        return None
    out: List[str] = []
    for entry in entries:
        name = name_or_none(entry)
        if name is None:
            return None
        if name not in out:
            out.append(name)
        if len(out) > MAX_STATE_KEYS:
            return None
    return out


def relation_or_none(value: Any) -> Optional[dict]:
    """Relation row: subject/predicate/object identities judged.

    Garbage rows (``{}``, list subject, numeric predicate)
    previously recorded verbatim; extra keys keep a bounded
    deep copy, ``source_observation`` is the caller's to stamp
    (a forged pre-set value never survives -- see WorldModel).
    """
    if type(value) is not dict:
        return None
    row = {}
    for key in ("subject", "predicate", "object"):
        name = name_or_none(value.get(key), MAX_LABEL_CHARS)
        if name is None:
            return None
        row[key] = name
    for key, item in value.items():
        if key in row or key == "source_observation":
            continue
        if isinstance(key, str) and key:
            row[single_line_text(key, 64)] = deep_copy(item)
    return row


def relations_or_empty(value: Any) -> List[dict]:
    """Judged relation rows only, capped like vision_value."""
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:1000]:
        row = relation_or_none(item)
        if row is not None:
            out.append(row)
    return out


def finite_state_or_none(bits: List[str]) -> Optional[List[float]]:
    """Sandbox state values from TS bit patterns: finite only.

    Finite inputs could overflow to ``inf`` mid-trace and ride
    into the result (invalid JSON, guard meaningless)."""
    import struct

    if type(bits) not in (list, tuple):
        return None
    values = []
    for item in bits:
        if type(item) not in (int, str):
            return None
        try:
            number = struct.unpack(
                ">d", struct.pack(">Q", int(item)))[0]
        except (TypeError, ValueError, OverflowError,
                struct.error):
            return None
        if not math.isfinite(number):
            return None
        values.append(number)
    return values
