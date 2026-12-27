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
    "connectivity_cache_verdict_or_none",
    "connectivity_probe_verdict_or_none",
    "connectivity_target_verdict_or_none",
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


def connection_error_parts(
        error: Any,
        label: str = "connections status core refused",
        ) -> Dict[str, Any]:
    """Judged error parts; neutral core-refused label."""
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = label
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


# --- connect-check 20261227: connectivity-status verdicts ---
# The TS core (sidecar/src/connectivity-status.ts) is the sole
# judgement authority; these only refuse verdict shapes it never
# emits before Python refills detail text / socket target / cache
# use: online="false" rode as a truthy online claim, container
# method/latency rode secret into the status response, a
# container error crashed _conn_raise unhashable, use_cache=
# "false" read as cache-fresh, and a garbage port crashed int()
# echoing the value. Fact consistency is checked against the
# typed facts Python sent; judgement stays in TS.

_PROBE_ERRORS = {"OverflowError", "ValueError"}


def connectivity_probe_verdict_or_none(
        verdict: Any, has_probe: Any, failed: Any,
        truthy: Any) -> Optional[Dict[str, Any]]:
    if type(verdict) is not dict or set(dict.keys(verdict)) != {
            "online", "method", "detail_kind", "latency_ms",
            "error"}:
        return None
    if type(has_probe) is not bool or type(failed) is not bool \
            or type(truthy) is not bool:
        return None
    online = dict.get(verdict, "online")
    method = dict.get(verdict, "method")
    detail_kind = dict.get(verdict, "detail_kind")
    latency = dict.get(verdict, "latency_ms")
    error = dict.get(verdict, "error")
    expected_online = not failed and truthy
    if type(online) is not bool or online is not expected_online:
        return None
    if method != ("injected" if has_probe else "tcp"):
        return None
    expected_detail = "failed" if failed else (
        "reachable" if online else "unreachable")
    if detail_kind != expected_detail:
        return None
    if error is None:
        if type(latency) is not int or not 0 <= latency <= 2**53:
            return None
    elif error not in _PROBE_ERRORS or latency is not None:
        return None
    return {"online": online, "method": method,
            "detail_kind": detail_kind, "latency_ms": latency,
            "error": error}


def connectivity_cache_verdict_or_none(
        verdict: Any, force: Any, has_last: Any
        ) -> Optional[Dict[str, Any]]:
    if type(verdict) is not dict \
            or set(dict.keys(verdict)) != {"use_cache"}:
        return None
    if type(force) is not bool or type(has_last) is not bool:
        return None
    use_cache = dict.get(verdict, "use_cache")
    if type(use_cache) is not bool:
        return None
    if use_cache and (force or not has_last):
        return None
    return {"use_cache": use_cache}


def connectivity_target_verdict_or_none(
        verdict: Any, host_truthy: Any) -> Optional[Dict[str, Any]]:
    if type(verdict) is not dict or set(dict.keys(verdict)) != {
            "host_from", "port", "error"}:
        return None
    if type(host_truthy) is not bool:
        return None
    host_from = dict.get(verdict, "host_from")
    port = dict.get(verdict, "port")
    error = dict.get(verdict, "error")
    if host_from != ("env" if host_truthy else "default"):
        return None
    if error is None:
        # TS emits str(int(env port)) or the default "443": an
        # exact bounded integer string, nothing else reaches
        # int()/the socket.
        if type(port) is not str or not port or len(port) > 20 \
                or not port.lstrip("-").isdigit():
            return None
    else:
        if port is not None \
                or not failure_text_or_empty(error, 128):
            return None
        error = failure_text_or_empty(error, 128)
    return {"host_from": host_from, "port": port, "error": error}
