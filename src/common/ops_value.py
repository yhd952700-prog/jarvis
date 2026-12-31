"""Tech-ops residual shape judgement sole authority (ops-check).

The TS cores stay the gate authority (SSRF order, SQL read-only
order, log clustering); this module judges the Python-side shapes
around them only. Before this, ``approved="false"`` bool()-read
True and executed an external API-debug request, a bare-string
allowlist split into characters (single-character hosts matched),
container space/spec/headers crashed or rode repr (secrets
included) into errors and request headers, NaN timeout reached
the sidecar as invalid JSON and killed it, container expect
values echoed into assertion names, duplicate JSON keys flipped
a log line's space_id past the isolation gate, malformed
structured log lines fell back to plain text and leaked
cross-space content, and tampered verdict refills (negative
body_take, -1 header/signature indices, "false" flags, 999
counts) were trusted verbatim. Garbage reads None / False here;
callers refuse neutrally, never echo it.
"""

from __future__ import annotations
from src.common.policy_value import finite_number_or_none

import math
import re
from typing import Any, Optional
from src.common.policy_value import true_bool as _true_bool
judged_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_SPACE_CHARS = 256
MAX_METHOD_CHARS = 16
MAX_URL_CHARS = 8192
MAX_HEADER_ITEMS = 100
MAX_HEADER_NAME_CHARS = 128
MAX_HEADER_VALUE_CHARS = 4096
MAX_ALLOWLIST_ITEMS = 1000
MAX_HOST_CHARS = 253
MAX_JSON_PATH_CHARS = 512
MAX_BODY_CONTAINS_CHARS = 4096
_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_HOST_RE = re.compile(
    r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?"
    r"(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$")
MAX_BODY_CHARS = 256 * 1024
MAX_BODY_DEPTH = 32
MAX_BODY_NODES = 10000


def exact_text(value: Any, max_chars: int) -> Optional[str]:
    """Exact bounded single-line text; garbage None."""
    if type(value) is not str or type(max_chars) is not int \
            or len(value) > max_chars:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def judged_space_or_none(value: Any) -> Optional[str]:
    """Exact space text (blank stays blank for the TS refusal)."""
    return exact_text(value, MAX_SPACE_CHARS)




def judged_method_or_none(value: Any) -> Optional[str]:
    """Missing/None reads the GET default; garbage None."""
    if value is None:
        return "GET"
    text = exact_text(value, MAX_METHOD_CHARS)
    if text is None or not text.strip():
        return None
    return text.strip().upper()


def judged_url_or_none(value: Any) -> Optional[str]:
    """Missing/None reads blank (TS scheme refusal); garbage None."""
    if value is None:
        return ""
    return exact_text(value, MAX_URL_CHARS)


def judged_headers_or_none(value: Any) -> Optional[dict]:
    """Exact header mapping; container/CRLF/oversize None."""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > MAX_HEADER_ITEMS:
        return None
    out = {}
    for key, item in value.items():
        name = exact_text(key, MAX_HEADER_NAME_CHARS)
        val = exact_text(item, MAX_HEADER_VALUE_CHARS)
        if name is None or val is None \
                or not _HEADER_NAME_RE.match(name):
            return None
        out[name] = val
    return out


def judged_params_or_none(value: Any) -> Optional[Any]:
    """Query params: None or exact mapping of scalar values."""
    if value is None:
        return None
    if type(value) is not dict or len(value) > 100:
        return None
    for key, item in value.items():
        if exact_text(key, 256) is None:
            return None
        items = item if type(item) in (list, tuple) else [item]
        if len(items) > 100:
            return None
        for entry in items:
            if entry is not None and type(entry) not in (
                    str, int, float, bool):
                return None
            if type(entry) is str and exact_text(entry, 4096) is None:
                return None
            if type(entry) is float and not math.isfinite(entry):
                return None
    return value


def judged_allowlist(value: Any) -> frozenset:
    """Allowlist hosts; a bare string is one host, never split
    into characters. Garbage entries drop (fail-closed)."""
    if value is None:
        return frozenset()
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)[:MAX_ALLOWLIST_ITEMS]
    else:
        return frozenset()
    out = set()
    for item in items:
        text = exact_text(item, MAX_HOST_CHARS)
        if text is None:
            continue
        # debug-check: only bare hostnames can ever match the
        # parsed URL host; scheme/port/userinfo/wildcard entries
        # silently never matched (operator believed them allowed).
        host = text.strip().lower().rstrip(".")
        if host and _HOST_RE.match(host):
            out.add(host)
    return frozenset(out)


def _body_shape_ok(value, depth, budget) -> bool:
    """Exact JSON shape, bounded; secret keys preserved (caller
    payload), cycles/deep/huge/NaN/evil types rejected."""
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_BODY_DEPTH:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        return abs(value) <= 10 ** 18
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        budget[1] -= len(value)
        return budget[1] >= 0
    if type(value) is list:
        return all(_body_shape_ok(v, depth + 1, budget)
                   for v in value)
    if type(value) is dict:
        for key, item in value.items():
            if exact_text(key, 256) is None:
                return False
            budget[1] -= len(key)
            if budget[1] < 0 or not _body_shape_ok(
                    item, depth + 1, budget):
                return False
        return True
    return False


def judged_request_body_or_none(json_body, data):
    """(json, data) judged pair or None. Both set is ambiguous
    (httpx sends both); garbage/deep/huge never reaches transport."""
    if json_body is not None and data is not None:
        return None
    if json_body is not None:
        if not _body_shape_ok(
                json_body, 0, [MAX_BODY_NODES, MAX_BODY_CHARS]):
            return None
        return (json_body, None)
    if data is None:
        return (None, None)
    if type(data) in (str, bytes):
        return (None, data) if len(data) <= MAX_BODY_CHARS else None
    if type(data) is dict and len(data) <= 100:
        for key, item in data.items():
            if exact_text(key, 256) is None:
                return None
            items = item if type(item) in (list, tuple) else [item]
            if len(items) > 100 or any(
                    type(v) not in (str, int, float, bool)
                    or (type(v) is str
                        and exact_text(v, 4096) is None)
                    or (type(v) is float
                        and not math.isfinite(v))
                    for v in items):
                return None
        return (None, data)
    return None


def judged_timeout_or_none(value: Any) -> Optional[float]:
    """Missing/None/0 reads the 10s default (old ``or`` shape);
    str/bool/NaN/inf/container None. TS still clamps."""
    if value is None:
        return 10.0
    number = finite_number_or_none(value)
    if number is None:
        return None
    return number if number != 0 else 10.0


def judged_expect_or_none(value: Any) -> Optional[dict]:
    """Assertion spec shapes; garbage None, secret never echoes."""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 16:
        return None
    out = {}
    for key, item in value.items():
        if exact_text(key, 64) is None:
            return None
        out[key] = item
    if "status" in out:
        status = out["status"]
        if type(status) is not int or not 100 <= status <= 599:
            return None
    if "json_path" in out and exact_text(
            out["json_path"], MAX_JSON_PATH_CHARS) is None:
        return None
    if "body_contains" in out and exact_text(
            out["body_contains"], MAX_BODY_CONTAINS_CHARS) is None:
        return None
    return out


def judged_index(value: Any, size: int) -> Optional[int]:
    """Exact in-range index; bool/-1/999 garbage None."""
    if type(value) is not int or type(size) is not int \
            or not 0 <= value < size:
        return None
    return value


def judged_count(value: Any, cap: int) -> Optional[int]:
    """Exact bounded non-negative count; garbage None."""
    if type(value) is not int or type(cap) is not int \
            or not 0 <= value <= cap:
        return None
    return value


def judged_finite(value: Any, low: float,
                  high: float) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not math.isfinite(number) \
            or type(low) not in (int, float) \
            or type(high) not in (int, float) \
            or not math.isfinite(low) or not math.isfinite(high) \
            or not low <= number <= high:
        return None
    return number
