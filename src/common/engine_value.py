"""Engine shape judgement sole authority (engine-check 2026-12-27).

Residual engine surfaces after dual-engine-check (TS sidecar
protocol/client): the Go engine client + file_hash sole exit and
the optional-engine EngineUnavailableError carrier. Probes before
fix: non-dict/garbage Go responses crashed AttributeError/
JSONDecodeError instead of failing closed; response id was never
checked so a stale/cross-talk answer rode as the current one;
error containers were repr-echoed with secret fields; hello
``protocol: true`` passed (True == 1) and container go_version /
bare-string methods rode into status(); container method/params/
space_id were sent verbatim; EngineUnavailableError container
detail/hint rode to the frontend and empty detail was accepted;
sha256_file returned str(container) as a hash.

Shape only: a method/space is bounded single-line text, params a
JSON object with text keys and finite values, a response an object
whose true-int id matches the request, an error bounded text or
nothing, hello protocol a true int with text version/method list,
a sha256 result 64 lowercase hex, an unavailable detail non-empty
bounded text. Garbage never rides into errors or status.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any, Optional

MAX_METHOD_LEN = 128
MAX_SPACE_LEN = 256
MAX_MESSAGE_LEN = 500
MAX_DETAIL_LEN = 2000
MAX_METHODS = 512
_METHOD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]*$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _text(value: Any, limit: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    if not value or value != value.strip() or len(value) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def engine_method(value: Any) -> Optional[str]:
    """Dotted method name text or None."""
    judged = _text(value, MAX_METHOD_LEN)
    if judged is None or not _METHOD_RE.match(judged):
        return None
    return judged


def engine_space_id(value: Any) -> Optional[str]:
    """Space envelope id text or None."""
    return _text(value, MAX_SPACE_LEN)


def _json_value(value: Any, depth: int) -> bool:
    if depth > 32:
        return False
    if value is None or isinstance(value, (str, bool)):
        return True
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, (list, tuple)):
        return all(_json_value(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return all(
            isinstance(key, str) and _json_value(item, depth + 1)
            for key, item in value.items()
        )
    return False


def engine_params(value: Any) -> Optional[dict]:
    """JSON-object params (text keys, finite values) or None."""
    if not isinstance(value, dict):
        return None
    if not _json_value(value, 0):
        return None
    return value


def engine_response(line: Any, expected_id: int) -> Optional[dict]:
    """Parsed response object with matching true-int id or None."""
    if not isinstance(line, str) or not line.strip():
        return None
    try:
        parsed = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if not isinstance(parsed, dict):
        return None
    resp_id = parsed.get("id")
    if isinstance(resp_id, bool) or not isinstance(resp_id, int):
        return None
    if resp_id != expected_id:
        return None
    return parsed


def engine_error_text(value: Any) -> Optional[str]:
    """Bounded error text; containers/empty read None (never echoed)."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    return text[:MAX_MESSAGE_LEN]


def engine_hello(value: Any, protocol: int) -> Optional[dict]:
    """Judged hello dict (true-int protocol, text fields) or None."""
    if not isinstance(value, dict):
        return None
    proto = value.get("protocol")
    if isinstance(proto, bool) or not isinstance(proto, int):
        return None
    if proto != protocol:
        return None
    judged = dict(value)
    judged["go_version"] = _text(value.get("go_version"), 128)
    judged["methods"] = engine_methods(value.get("methods"))
    engine = _text(value.get("engine"), 64)
    if engine is not None:
        judged["engine"] = engine
    else:
        judged.pop("engine", None)
    return judged


def engine_methods(value: Any) -> list:
    """Text method names only; bare string/container reads empty."""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value[:MAX_METHODS]:
        judged = engine_method(item)
        if judged is not None and judged not in out:
            out.append(judged)
    return out


def engine_status_hello(value: Any) -> tuple[Optional[str], list]:
    """(go_version, methods) judged for the status surface."""
    if not isinstance(value, dict):
        return None, []
    return _text(value.get("go_version"), 128), engine_methods(
        value.get("methods")
    )


def engine_detail(value: Any) -> Optional[str]:
    """Non-empty bounded unavailable detail or None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_DETAIL_LEN:
        return None
    return text


def engine_hint(value: Any) -> Optional[str]:
    """Install hint: empty allowed, container/oversize reads None."""
    if value == "":
        return ""
    return engine_detail(value)


def engine_sha256(value: Any) -> Optional[str]:
    """64-char lowercase hex digest from a result object or None."""
    if not isinstance(value, dict):
        return None
    digest = value.get("sha256")
    if not isinstance(digest, str) or not _SHA256_RE.match(digest):
        return None
    return digest
