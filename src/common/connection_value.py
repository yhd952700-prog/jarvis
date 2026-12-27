"""Connection shape judgement sole authority (connection-check,
2026-12-27).

Residual connection surfaces took tampered shapes straight
through: a container space stringified (secret fields included)
into the connections-status IPC envelope, an unhashable method
crashed ``build_request``, unknown methods echoed, bare-string
params crashed, secret-named params rode into the request,
non-mapping responses/errors crashed ``unwrap_response`` while
container error name/message rode repr into the raised error,
transport/sidecar exceptions echoed raw, a garbage sidecar
envelope reached the sidecar, a non-mapping outcome crashed,
single-platform lookup crashed on garbage platform shapes and
echoed unknown ones, spread extraction crashed on garbage and
let container/secret keys ride into status entries, and a
tampered meet probe read the string ``"false"`` as configured
while raw missing/setup fields rode into the entry. Garbage
now fails closed: only bounded real text, real mappings and
judged params cross; nothing echoes. Envelope/params/error
judgement delegates to ``failure_value`` (params cleaning via
``log_value.judged_jsonable``, secret-named keys drop); no
second copy. Connection-center shapes (integration-check-b)
and the TS connections-status judgement core are not redone.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional, Tuple

from src.common.failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
    failure_text_or_empty,
)
from src.common.log_value import judged_jsonable

__all__ = [
    "connection_error_parts",
    "connection_spread_items",
    "connection_text_list",
    "judged_connection_method",
    "judged_connection_params",
    "judged_connection_space",
    "platform_key_or_none",
]


def judged_connection_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    return failure_space_or_none(value)


def judged_connection_method(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def judged_connection_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None."""
    return failure_params_or_none(value)


def connection_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error parts; neutral connections-status label."""
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "connections status core refused"
    return parts


def platform_key_or_none(value: Any) -> Optional[str]:
    """Bounded single-line platform key, stripped/lowered.

    Garbage (container/int/huge/control text) reads None so the
    caller fails closed without echoing the input.
    """
    text = failure_text_or_empty(value, 128)
    return text.lower() if text else None


def connection_spread_items(source: Any) -> List[Tuple[str, Any]]:
    """Judged spread items of a status mapping, order kept.

    Non-mapping garbage reads no items; container/secret-named
    keys drop and values are JSON-judged, so nothing secret or
    unhashable rides into a status entry.
    """
    if not isinstance(source, Mapping):
        return []
    cleaned = judged_jsonable(dict(source))
    if not isinstance(cleaned, dict):
        return []
    return list(cleaned.items())


def connection_text_list(value: Any) -> List[str]:
    """Only a real list/tuple of bounded single-line text survives.

    A bare string is garbage, never char-split; container or
    control-text rows drop, one bad row never poisons the rest.
    """
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value[:1000]:
        text = failure_text_or_empty(item)
        if text:
            out.append(text)
    return out
