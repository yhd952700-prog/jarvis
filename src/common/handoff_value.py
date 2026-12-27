"""handoff-check 20261227: sole judgement authority for the local
recovery-code handoff file and the local-proof token bundle.

Previously a container ``code`` rode its repr (secret included) out
of ``take_handoff``, duplicate ``expires_at`` keys revived an
expired fallback file, the wrapper schema was never checked, the
handoff path was read unbounded through symlinks, garbage
principal/code were written verbatim, a ``"false"`` legacy notice
read as rotate-recommended, and container / fragment-injecting
tokens rode ``str()`` into the console URL fragment.  Strict JSON
parsing and bounded no-follow reads delegate to ``upgrade_value``;
principal judgement delegates to ``principal_names``.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from .principal_names import principal_or_none
from .upgrade_value import parse_marker_json, read_marker_json_file

SCHEMA = "jarvis.recovery-handoff/1"
NOTICE_SCHEMA = "jarvis.recovery-handoff-notice/1"
_CODE_RE = re.compile(r"^RC-[A-Z0-9-]{10,124}$")
# token_urlsafe(32) alphabet; fragment metacharacters never ride.
_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{8,512}$")
_BLOB_RE = re.compile(r"^[A-Za-z0-9+/=]{16,32768}$")


def code_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    code = value.strip()
    return code if _CODE_RE.match(code) else None


def payload_or_none(value: Any) -> Optional[dict]:
    """Exact payload shape; extra (secret) keys reject the whole row."""
    if type(value) is not dict or set(value) - {"code", "principal", "created_at"}:
        return None
    code = code_or_none(value.get("code"))
    principal = principal_or_none(value.get("principal"))
    if code is None or principal is None:
        return None
    created = value.get("created_at")
    if created is not None and (type(created) is not str or len(created) > 64):
        return None
    return {"code": code, "principal": principal, "created_at": created}


def wrapper_or_none(value: Any) -> Optional[dict]:
    """Exact wrapper shape for either protection mode."""
    if type(value) is not dict or value.get("schema") != SCHEMA:
        return None
    protection = value.get("protection")
    if protection == "dpapi-current-user":
        if set(value) - {"schema", "protection", "description", "blob"}:
            return None
        blob = value.get("blob")
        if type(blob) is not str or not _BLOB_RE.match(blob):
            return None
        return {"protection": protection, "blob": blob}
    if protection == "acl-fallback":
        if set(value) - {"schema", "protection", "created_at",
                         "expires_at", "payload"}:
            return None
        payload = payload_or_none(value.get("payload"))
        expires = value.get("expires_at")
        if payload is None or type(expires) is not str or len(expires) > 64:
            return None
        return {"protection": protection, "expires_at": expires,
                "payload": payload}
    return None


def read_wrapper_file(path: Any) -> tuple:
    """(missing|unreadable|ok, judged wrapper|None); no symlink follow,
    bounded strict JSON via the marker authority."""
    status, parsed = read_marker_json_file(path)
    if status != "ok":
        return status, None
    judged = wrapper_or_none(parsed)
    return ("ok", judged) if judged is not None else ("unreadable", None)


def read_notice_file(path: Any) -> bool:
    status, parsed = read_marker_json_file(path)
    return bool(status == "ok" and type(parsed) is dict
                and parsed.get("schema") == NOTICE_SCHEMA
                and parsed.get("legacy_plaintext_migrated") is True)


def parse_payload_bytes(raw: Any) -> Optional[dict]:
    return payload_or_none(parse_marker_json(raw))


def bundle_or_none(raw: Any) -> Optional[dict]:
    """Local-proof reply: strict JSON, exact token charset, judged
    expiry; extra keys never ride into the console fragment."""
    parsed = parse_marker_json(raw)
    if type(parsed) is not dict:
        return None
    handoff, reset = parsed.get("handoff_token"), parsed.get("reset_token")
    if type(handoff) is not str or not _TOKEN_RE.match(handoff):
        return None
    if type(reset) is not str or not _TOKEN_RE.match(reset):
        return None
    expires = parsed.get("expires_in")
    if expires is not None and (type(expires) not in (int, float)
                                 or not 0 < expires <= 86400):
        return None
    return {"handoff_token": handoff, "reset_token": reset,
            "expires_in": expires}


def wiped_bytes_or_zero(value: Any) -> int:
    return value if type(value) is int and 0 <= value <= 1048576 else 0


def degradation_or_empty(value: Any) -> str:
    if type(value) is not str or len(value) > 512:
        return ""
    return value if all(ord(ch) >= 0x20 for ch in value) else ""
