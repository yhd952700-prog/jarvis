"""Pairing shape judgement (pairing-check 2026-12-26).

Single authority for device-pairing / sync-peer shapes:
device ids, device names, pairing-code liveness, stored
device-row cleaning and peer registration fields.  Generic
text/subject judgement delegates to ``token_value``; expiry
verdicts for well-formed epochs stay with ``expiry`` -- here
only the shape gate: a pairing code whose ``expires_at`` is
missing or garbage is dead, never permanent (``epoch_expired``
reads None as not-expired, which is right for optional
expiries elsewhere and wrong for a one-time pairing code).
Write faces raise ValueError; stored faces clean garbage
fail-closed and never str()-ify containers into repr ids.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

from .token_value import attempts_or_max, optional_label_or_none, subject_or_none

MAX_DEVICE_ID_CHARS = 64
MAX_DEVICE_NAME_CHARS = 64
MAX_PEER_NAME_CHARS = 64
MAX_PEER_URL_CHARS = 2048
MAX_PEER_TOKEN_CHARS = 512
DEFAULT_DEVICE_NAME = "手机"

_ID_RE = re.compile(r"[A-Za-z0-9_-]{4,64}")


def device_id_or_none(value: Any) -> Optional[str]:
    """Device/relay id: the relay-header id shape, exact.

    Reserved placeholders (``null``/``global_legacy``),
    Windows device aliases (``COM1``/``LPT9``) and pure
    punctuation rode as device ids beside real devices while
    the relay face already refused them (device-check-d);
    judgement delegates to the principal/path authorities.
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not _ID_RE.fullmatch(text) \
            or not any(ch.isalnum() for ch in text):
        return None
    from .path_value import _windows_alias_stem
    from .principal_names import reserved_principal_identity

    if _windows_alias_stem(text) \
            or reserved_principal_identity(text):
        return None
    return text


def device_name_or_default(value: Any) -> str:
    """Display name: bounded single line, garbage reads default."""
    return _display_text(
        value, MAX_DEVICE_NAME_CHARS) or DEFAULT_DEVICE_NAME


def epoch_or_none(value: Any) -> Optional[float]:
    """Stored epoch: true finite non-negative number only."""
    from .timestamp_value import judged_epoch

    return judged_epoch(value, minimum=0.0, maximum=None)


MAX_PAIR_CODE_ATTEMPTS = 5


def code_alive(entry: Any, *, now: float,
               max_attempts: int = MAX_PAIR_CODE_ATTEMPTS) -> bool:
    """One-time pairing code liveness, fail-closed on shape.

    Missing/garbage ``expires_at`` is dead (never permanent);
    any truthy ``used_at`` (incl. the string ``"false"``)
    means burned; attempts at/over the cap (or garbage,
    which reads exhausted) is dead even for the right code.
    """
    if not isinstance(entry, dict) or entry.get("used_at"):
        return False
    if attempts_or_max(entry.get("attempts", 0),
                       max_attempts) >= max_attempts:
        return False
    expires = epoch_or_none(entry.get("expires_at"))
    return expires is not None and expires > now


def revoked_flag(value: Any) -> bool:
    """Stored revoked_at: any truthy garbage stays revoked."""
    return bool(value)


def _display_text(value: Any, cap: int) -> Optional[str]:
    """Display label: split-secret/shadow glyphs never ride.

    ``s.k-<token>`` and PUA/enclosing spellings rode the
    public device name/source/reason verbatim
    (device-check-d); split-secret judgement delegates to
    the auth authority.
    """
    import unicodedata

    text = optional_label_or_none(value, cap)
    if text is None:
        return None
    from .auth_value import _split_secret

    if _split_secret(text) or any(
            unicodedata.category(ch) in ("Me", "Co", "Cn")
            or "\u20d0" <= ch <= "\u20f0"
            or "\ufe20" <= ch <= "\ufe2f" for ch in text):
        return None
    return text


def clean_public_device(d: Any) -> Dict[str, Any]:
    """Stored device row -> public shape, garbage cleaned.

    Never carries secret/hash; container name/principal/id
    never ride as repr, garbage timestamps read None.
    """
    row = d if type(d) is dict else {}
    bindings = []
    raw_bindings = row.get("employee_bindings")
    if type(raw_bindings) is list:
        for b in raw_bindings[:256]:
            if type(b) is not dict:
                continue
            from .principal_names import principal_or_none

            agent_id = principal_or_none(b.get("agent_id"))
            if not agent_id:
                continue
            bindings.append({
                "agent_id": agent_id,
                "space_id": principal_or_none(
                    b.get("space_id")) or "",
                "bound_at": epoch_or_none(b.get("bound_at")),
            })
    source = _display_text(row.get("source"), 64)
    state = optional_label_or_none(row.get("connection_state"), 32)
    reason = _display_text(row.get("disconnect_reason"), 128)
    return {
        "device_id": device_id_or_none(row.get("device_id")) or "",
        "name": _display_text(
            row.get("name"), MAX_DEVICE_NAME_CHARS) or "",
        "principal": subject_or_none(row.get("principal")) or "",
        "source": source or "pairing-code",
        "relay_device_id": device_id_or_none(row.get("relay_device_id")),
        "registered": True,
        "created_at": epoch_or_none(row.get("created_at")),
        "last_seen_at": epoch_or_none(row.get("last_seen_at")),
        "revoked": revoked_flag(row.get("revoked_at")),
        "revoked_at": epoch_or_none(row.get("revoked_at")),
        "employee_bindings": bindings,
        "connection_state": state or "unknown",
        "disconnect_reason": reason,
    }


def peer_name_or_raise(value: Any) -> str:
    name = optional_label_or_none(value, MAX_PEER_NAME_CHARS)
    if name is None:
        raise ValueError("peer name must be a bounded label")
    return name


def peer_url_or_raise(value: Any) -> str:
    url = optional_label_or_none(value, MAX_PEER_URL_CHARS)
    if url is None or any(ch.isspace() for ch in url):
        raise ValueError("peer base_url must be a bounded label")
    return url.rstrip("/")


def peer_token_or_raise(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("peer token must be a bounded label")
    token = value.strip()
    if (not token or len(token) > MAX_PEER_TOKEN_CHARS
            or any(ch.isspace() for ch in token)):
        raise ValueError("peer token must be a bounded label")
    return token
