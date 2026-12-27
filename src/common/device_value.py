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

import re
from typing import Any, Dict, List, Set

from .heartbeat_value import heartbeat_text, now_or_default
from .pairing_value import device_id_or_none
from .token_value import optional_label_or_none

_HASH_RE = re.compile(r"[^\s]{16,128}")
MAX_ID_LIST = 1000
_SENSITIVE_KEYS = ("secret", "password")
_SENSITIVE_SUFFIXES = ("_token", "_key", "_hash", "_code_hash")


def device_now(value: Any) -> float:
    """Injected now: garbage reads wall clock, never stored."""
    return now_or_default(value)


def secret_hash_or_raise(value: Any) -> str:
    """Stored secret hash: bounded whitespace-free text only
    (hash_value mints sha256 hex), never a container."""
    if not isinstance(value, str) or not _HASH_RE.fullmatch(value):
        raise ValueError("secret_hash must be a bounded digest")
    return value


def secret_hash_or_none(value: Any):
    if isinstance(value, str) and _HASH_RE.fullmatch(value):
        return value
    return None


def clean_id_list(value: Any) -> List[str]:
    """Stored id list: bare string reads [], garbage skipped,
    duplicates dropped, capped."""
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value[:MAX_ID_LIST]:
        text = heartbeat_text(item)
        if text and text not in out:
            out.append(text)
    return out


def online_id_set(value: Any) -> Set[str]:
    """Relay online ids: bare string/container reads empty,
    only judged device ids count as online proof."""
    if not isinstance(value, (list, tuple, set, frozenset)):
        return set()
    out = set()
    for item in list(value)[:MAX_ID_LIST]:
        judged = device_id_or_none(item)
        if judged:
            out.add(judged)
    return out


def true_flag(value: Any) -> bool:
    """Owner/root/available flags: only real True counts."""
    return value is True


def audit_text(value: Any, cap: int = 256) -> str:
    return optional_label_or_none(value, cap) or ""


def audit_details(value: Any) -> Dict[str, Any]:
    """Audit details: scalar labels/counts only; sensitive
    keys and containers dropped, never repr-ridden."""
    if not isinstance(value, dict):
        return {}
    out: Dict[str, Any] = {}
    for key, item in list(value.items())[:32]:
        name = audit_text(key, 64)
        lower = name.lower()
        if not name or lower in ("token", "key", "hash") or any(
                s in lower for s in _SENSITIVE_KEYS) or lower.endswith(
                _SENSITIVE_SUFFIXES):
            continue
        if isinstance(item, bool):
            out[name] = item
        elif isinstance(item, int) and abs(item) <= 10 ** 12:
            out[name] = item
        elif isinstance(item, float) and item == item \
                and abs(item) != float("inf"):
            out[name] = item
        else:
            text = audit_text(item, 128)
            if text:
                out[name] = text
    return out


def collection_total(value: Any, fallback: int) -> int:
    """Collection total: real non-negative int only."""
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0:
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
    """Stored subnet: bounded IPv4 network text only."""
    import ipaddress

    text = heartbeat_text(value, limit=64)
    if not text:
        return None
    try:
        network = ipaddress.ip_network(text, strict=False)
    except ValueError:
        return None
    return str(network) if network.version == 4 else None


def principal_or_empty(value: Any) -> str:
    """Stored principal: judged single-line text, never repr."""
    return heartbeat_text(value, limit=256)


def snapshot_urls(value: Any) -> List[str]:
    """Relay URL list: bare string reads [], judged items only."""
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value[:16]:
        text = heartbeat_text(item, limit=512)
        if text and text not in out:
            out.append(text)
    return out


def pair_code_or_none(value: Any):
    text = heartbeat_text(value, limit=128)
    return text or None


def expires_in_or_zero(value: Any) -> float:
    """Pair-code countdown: finite non-negative number only."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")) \
            or number < 0:
        return 0
    return min(number, 86400.0)


def judged_device_rows(value: Any) -> List[Dict[str, Any]]:
    """Relay device snapshot rows: dict rows with scalar judged
    fields only; bare string/container rows never ride."""
    if not isinstance(value, (list, tuple)):
        return []
    out: List[Dict[str, Any]] = []
    for row in value[:256]:
        if isinstance(row, dict):
            cleaned = audit_details(row)
            out.append({k: v for k, v in cleaned.items()
                        if k.lower() != "code"
                        and not k.lower().endswith("_code")})
    return out


def trust_score_or_none(value: Any):
    """Trust score: finite real number only, NaN/container None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return number


def enum_text(value: Any) -> str:
    """Enum/label text: judged .value or judged text, never repr."""
    inner = getattr(value, "value", None)
    if isinstance(inner, str):
        return heartbeat_text(inner, limit=128)
    return heartbeat_text(value, limit=128)


def dt_text_or_none(value: Any):
    """Datetime text: real isoformat() string only; a container
    or garbage object reads None, never str() repr."""
    if value is None or isinstance(value, (str, bytes, dict, list,
                                           tuple, set)):
        return None
    isoformat = getattr(value, "isoformat", None)
    if not callable(isoformat):
        return None
    try:
        text = isoformat()
    except Exception:  # noqa: BLE001 - garbage dt reads None
        return None
    return heartbeat_text(text, limit=64) or None


def entity_text(value: Any) -> str:
    return heartbeat_text(value, limit=256)
