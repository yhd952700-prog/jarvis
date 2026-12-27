"""MCP shape judgement sole authority (mcp-check 20261226).

MCP surfaces (server registry store, discovery bridge, protocol
adapter) take shapes from three untrusted directions: owner-edited
config, gateway payloads, and external servers' own tool listings.
A wrong shape reading here is fail-open in the worst places: a
``readOnlyHint="false"`` string read as read-only exposes a write
tool without approval, ``set_enabled(name, "false")`` enables a
disabled server, a bare-string ``args`` splits into single letters
handed to a subprocess, and a plaintext ``--api-key value`` pair
lands in ``servers.json``. This module only judges shapes,
fail-closed, delegating label/URL judgement to ``catalog_value``:
containers are never str()-ified into repr identities, a bare
string is one entry, and only the true boolean ``True`` opens a
gate. Which server/tool is authorized stays with the existing
store/bridge/approval gates; preset catalogue judgement stays
with ``preset_value`` and the TS ``mcp.presets`` core.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit

from .catalog_value import base_url_or_none, label_or_none

MAX_NAME = 64
MAX_TOOL_NAME = 200
MAX_ARGS = 64
MAX_ARG = 4096
MAX_MAPPING_ENTRIES = 64
MAX_MAPPING_KEY = 128
MAX_MAPPING_VALUE = 8192
MAX_TIMEOUT = 600.0

_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$")
_TRANSPORTS = ("stdio", "http")


def mcp_name_or_none(value: Any) -> Optional[str]:
    """Server name shape: bounded identifier or None (never repr)."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if _NAME_RE.match(text) else None


def mcp_tool_name_or_none(value: Any) -> Optional[str]:
    """External tool name shape: bounded single-line text or None."""
    return label_or_none(value, MAX_TOOL_NAME)


def mcp_transport_or_none(value: Any) -> Optional[str]:
    """Transport shape: stdio/http (streamable-http aliases fold)."""
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if text in ("streamable-http", "streamable_http"):
        text = "http"
    return text if text in _TRANSPORTS else None


def mcp_timeout_or_none(value: Any) -> Optional[float]:
    """Timeout seconds: a true finite number in (0, 600] or None.

    A string ``"30"``/``"nan"``, ``True`` (reads 1s), NaN/inf and
    unbounded values never pass; callers refuse or fall back to
    their documented default, never wait forever.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0 or number > MAX_TIMEOUT:
        return None
    return number


def mcp_args_or_none(value: Any) -> Optional[List[str]]:
    """Stdio args: a bounded list of bounded strings or None.

    A bare string is one would-be argument, never split into
    single letters for the subprocess.
    """
    if not isinstance(value, (list, tuple)) or len(value) > MAX_ARGS:
        return None
    out: List[str] = []
    for item in value:
        if not isinstance(item, str) or len(item) > MAX_ARG:
            return None
        out.append(item)
    return out


def mcp_mapping_or_none(value: Any) -> Optional[Dict[str, str]]:
    """Env/headers mapping: bounded str->str entries or None.

    Non-string keys/values (a list value str()-ified into a repr
    credential, an int key crashing the subprocess env) never
    ride into config or execution.
    """
    if not isinstance(value, dict) or len(value) > MAX_MAPPING_ENTRIES:
        return None
    out: Dict[str, str] = {}
    for key, item in value.items():
        clean_key = label_or_none(key, MAX_MAPPING_KEY)
        if clean_key is None or not isinstance(item, str) \
                or len(item) > MAX_MAPPING_VALUE:
            return None
        out[clean_key] = item
    return out


def mcp_url_or_none(value: Any) -> Optional[str]:
    """Http endpoint URL: http(s) with a host, no userinfo, or None.

    Delegates the base shape to ``catalog_value.base_url_or_none``
    and additionally refuses an empty/missing host remnant; secret
    query/fragment screening stays with the store (it owns the
    secret-key vocabulary).
    """
    text = base_url_or_none(value)
    if not text:
        return None
    try:
        parts = urlsplit(text)
        _ = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    return text


def mcp_flag_true(value: Any) -> bool:
    """Gate flag: only the true boolean True opens (``"false"`` no)."""
    return value is True


MAX_IDENTITY = 200
MAX_ARGUMENTS_BYTES = 262144
MAX_ARGUMENT_DEPTH = 12
MAX_RESULT = 4194304
MAX_REASON = 2000


def mcp_identity_or_none(value: Any) -> Optional[str]:
    """Principal/bot/agent/space/approval id: bounded label or None.

    A container identity str()-ified into ``"['SECRET']"`` must
    never be stored as who submitted/approved/executed a write
    call, nor match a real identity on the callback path.
    """
    from .catalog_value import label_or_none as _label

    return _label(value, MAX_IDENTITY)


def mcp_identity_or_empty(value: Any) -> str:
    """Stored identity read surface: garbage reads empty, no repr."""
    return mcp_identity_or_none(value) or ""


def mcp_optional_identity_or_none(value: Any) -> Optional[str]:
    """Optional identity: unset (None/"") reads "", garbage None."""
    if value is None or value == "":
        return ""
    return mcp_identity_or_none(value)


def _arguments_jsonable(value: Any, depth: int, seen: set) -> bool:
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, int):
        return abs(value) <= 10 ** 18
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= 65536
    if depth > MAX_ARGUMENT_DEPTH or id(value) in seen:
        return False
    if isinstance(value, (list, tuple)):
        if len(value) > 1000:
            return False
        seen.add(id(value))
        try:
            return all(_arguments_jsonable(v, depth + 1, seen)
                       for v in value)
        finally:
            seen.discard(id(value))
    if isinstance(value, dict):
        if len(value) > 1000:
            return False
        seen.add(id(value))
        try:
            return all(
                isinstance(k, str) and len(k) <= 256
                and _arguments_jsonable(v, depth + 1, seen)
                for k, v in value.items())
        finally:
            seen.discard(id(value))
    return False


def mcp_arguments_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Write-call arguments: a bounded JSON dict copy or None.

    None reads {} (unset). A bare string / list of pairs is never
    dict()-coerced, NaN/cycles/containers never stored, and the
    copy is exact -- the owner approves these arguments, so no
    silent truncation or secret-key dropping rewrites them.
    """
    if value is None:
        return {}
    if not isinstance(value, dict) \
            or not _arguments_jsonable(value, 0, set()):
        return None
    import json

    try:
        encoded = json.dumps(value)
        if len(encoded) > MAX_ARGUMENTS_BYTES:
            return None
        # JSON round-trip copy: tuples normalise to lists so the
        # stored form and the reusable-match form agree exactly.
        return json.loads(encoded)
    except (TypeError, ValueError):
        return None


def mcp_claim_executed(value: Any) -> bool:
    """Stored claim read: only a real claim record reads executed.

    ``"false"``/containers/numbers are tampered shapes and read
    not-executed (the store CAS still blocks a second claim).
    """
    return value is True or (isinstance(value, dict) and bool(value))


def mcp_result_text_or_empty(value: Any) -> str:
    """Executor result: bounded text or empty (never repr)."""
    if not isinstance(value, str) or len(value) > MAX_RESULT:
        return ""
    if any(ord(ch) < 32 and ch not in "\n\t\r" for ch in value):
        return ""
    return value


def mcp_reason_or_none(value: Any) -> Optional[str]:
    """Decision comment: bounded text (unset reads "") or None."""
    if value is None or value == "":
        return ""
    if not isinstance(value, str) or len(value) > MAX_REASON:
        return None
    if any(ord(ch) < 32 and ch not in "\n\t\r" for ch in value):
        return None
    return value
