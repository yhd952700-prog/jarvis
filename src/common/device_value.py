"""Device shape judgement (device-check 2026-12-27).

Single authority for residual device shapes not covered by
pairing/heartbeat/token judgement: write-face timestamps and
secret hashes, stored id lists, online-id sets, owner/root
flags, audit fields and collection totals. Garbage fails
closed: ``"false"`` never proves owner/root/available/audit,
containers never ride as repr, a bare string never splits
into characters. Epoch/text judgement delegates to
heartbeat_value / token_value.
"""
from __future__ import annotations

import datetime
import enum
import itertools
import re
from typing import Any, Dict, List, Set

from .heartbeat_value import heartbeat_text, now_or_default
from .pairing_value import device_id_or_none
from .token_value import optional_label_or_none

_HASH_RE = re.compile(r"[^\s]{16,128}")
MAX_ID_LIST = 1000
_SENSITIVE_KEYS = ("secret", "password")
_SENSITIVE_SUFFIXES = ("_token", "_key", "_hash", "_code_hash")
_BIDI = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff")
MAX_BINDINGS = 256


def _secret_shaped(text: str) -> bool:
    from .redaction import contains_secret

    return contains_secret(text)


def _clean_text(value: Any, limit: int = 256) -> str:
    """Exact single-line text; secret/bidi shapes read empty."""
    text = heartbeat_text(value, limit=limit)
    if not text or any(ch in _BIDI for ch in text) \
            or _secret_shaped(text):
        return ""
    return text


def device_now(value: Any) -> float:
    """Injected now: garbage reads wall clock, never stored."""
    return now_or_default(value)


def secret_hash_or_raise(value: Any) -> str:
    """Stored secret hash: bounded whitespace-free text only
    (hash_value mints sha256 hex), never a container."""
    if type(value) is not str or not _HASH_RE.fullmatch(value) \
            or any(ch in _BIDI or ord(ch) < 32 or ord(ch) == 127
                   for ch in value) or _secret_shaped(value):
        raise ValueError("secret_hash must be a bounded digest")
    return value


def secret_hash_or_none(value: Any):
    try:
        return secret_hash_or_raise(value)
    except ValueError:
        return None


def clean_id_list(value: Any) -> List[str]:
    """Stored id list: bare string reads [], garbage skipped,
    duplicates dropped, capped."""
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    seen = set()
    for item in value[:MAX_ID_LIST]:
        text = _clean_text(item)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def online_id_set(value: Any) -> Set[str]:
    """Relay online ids: bare string/container reads empty,
    only judged device ids count as online proof."""
    if type(value) not in (list, tuple, set, frozenset):
        return set()
    out = set()
    for item in itertools.islice(value, MAX_ID_LIST):
        judged = device_id_or_none(item) if type(item) is str else None
        if judged:
            out.add(judged)
    return out


def true_flag(value: Any) -> bool:
    """Owner/root/available flags: only real True counts."""
    return value is True


def audit_text(value: Any, cap: int = 256) -> str:
    if type(cap) is not int or not 1 <= cap <= 4096:
        cap = 256
    text = optional_label_or_none(value, cap) or ""
    if any(ch in _BIDI for ch in text) or _secret_shaped(text):
        return ""
    return text


def audit_details(value: Any) -> Dict[str, Any]:
    """Audit details: scalar labels/counts only; sensitive
    keys and containers dropped, never repr-ridden."""
    if type(value) is not dict:
        return {}
    out: Dict[str, Any] = {}
    for key, item in list(dict.items(value))[:32]:
        name = audit_text(key, 64)
        lower = name.lower()
        if not name or lower in ("token", "key", "hash") or any(
                s in lower for s in _SENSITIVE_KEYS) or lower.endswith(
                _SENSITIVE_SUFFIXES):
            continue
        if type(item) is bool:
            out[name] = item
        elif type(item) is int and abs(item) <= 10 ** 12:
            out[name] = item
        elif type(item) is float and item == item \
                and abs(item) != float("inf"):
            out[name] = item
        else:
            text = audit_text(item, 128)
            if text:
                out[name] = text
    return out


def collection_total(value: Any, fallback: int) -> int:
    """Collection total: real non-negative int only."""
    if type(value) is not int or value < 0:
        return fallback
    return min(value, 10 ** 12)


# ---- device-check-b: LAN-access switch + trust read face ----

def lan_port_or_none(value: Any):
    """LAN/listen port: real int in 1..65535 only; bool, string,
    container and astronomical ports read None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def subnet_or_none(value: Any):
    """Stored subnet: private/CGNAT IPv4 network only
    (remote_value sole authority; 0.0.0.0/0/public read None)."""
    from .remote_value import lan_subnet_or_none

    return lan_subnet_or_none(heartbeat_text(value, limit=64) or None)


def principal_or_empty(value: Any) -> str:
    """Stored principal: judged single-line text, never repr."""
    return _clean_text(value, limit=256)


def snapshot_urls(value: Any) -> List[str]:
    """Relay URL list: bare string reads [], judged items only."""
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    for item in list(value)[:16]:
        text = _clean_text(item, limit=512)
        if text and text not in out:
            out.append(text)
    return out


def pair_code_or_none(value: Any):
    text = heartbeat_text(value, limit=128)
    return text or None


def expires_in_or_zero(value: Any) -> float:
    """Pair-code countdown: finite non-negative number only."""
    if type(value) not in (int, float) or not 0 <= value <= 86400:
        return 0
    number = float(value)
    if number != number:
        return 0
    return number


def judged_device_rows(value: Any) -> List[Dict[str, Any]]:
    """Relay device snapshot rows: dict rows with scalar judged
    fields only; bare string/container rows never ride."""
    if type(value) not in (list, tuple):
        return []
    out: List[Dict[str, Any]] = []
    for row in list(value)[:256]:
        if type(row) is dict:
            cleaned = audit_details(row)
            out.append({k: v for k, v in cleaned.items()
                        if k.lower() != "code"
                        and not k.lower().endswith("_code")})
    return out


def trust_score_or_none(value: Any):
    """Trust score: finite real number only, NaN/container None."""
    if type(value) not in (int, float) \
            or not -10 ** 12 <= value <= 10 ** 12:
        return None
    number = float(value)
    if number != number:
        return None
    return number


def enum_text(value: Any) -> str:
    """Enum/label text: judged .value or judged text, never repr."""
    if isinstance(value, enum.Enum):
        inner = object.__getattribute__(value, "value")
        return _clean_text(inner, limit=128)
    return _clean_text(value, limit=128)


def dt_text_or_none(value: Any):
    """Datetime text: real isoformat() string only; a container
    or garbage object reads None, never str() repr."""
    if type(value) not in (datetime.datetime, datetime.date):
        return None
    text = value.isoformat()
    return _clean_text(text, limit=64) or None


def entity_text(value: Any) -> str:
    return _clean_text(value, limit=256)


def judged_bindings(value: Any) -> List[Dict[str, Any]]:
    """Employee bindings: exact rows only, capped, deduped.

    Evil containers never fabricate a binding; secret/bidi
    agent/space/bound_by never ride into events or storage.
    """
    if type(value) not in (list, tuple):
        return []
    from .heartbeat_value import last_seen_or_none

    out: List[Dict[str, Any]] = []
    seen = set()
    for entry in value[:MAX_BINDINGS]:
        if type(entry) is not dict:
            continue
        agent_id = _clean_text(dict.get(entry, "agent_id"))
        if not agent_id or agent_id in seen:
            continue
        seen.add(agent_id)
        out.append({
            "agent_id": agent_id,
            "space_id": _clean_text(dict.get(entry, "space_id")),
            "bound_at": last_seen_or_none(dict.get(entry, "bound_at")),
            "bound_by": _clean_text(dict.get(entry, "bound_by")),
        })
    return out


def connection_state_or_unknown(value: Any) -> str:
    """Connection state: exact known label only (evil-eq never
    proves connected/disconnected)."""
    if type(value) is str and value in (
            "connected", "disconnected", "unknown"):
        return value
    return "unknown"


def relay_secret_or_none(value: Any):
    """Relay shared secret: exact bounded strong text only.

    Generated secrets are token_urlsafe(32) (43 chars); a weak
    stored value (``"x"``) must rotate, never authenticate.
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not 32 <= len(text) <= 512:
        return None
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127
           or ch in _BIDI for ch in text):
        return None
    return text
