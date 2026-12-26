"""Failover shape sole authority (failover-check 20261226).

Covers the fallback decision surface: upstream reason/hints,
served-model attribution, config fingerprints, cancel tokens, and
model-gateway load-balancer endpoint/config/lifecycle shapes.
Provider identity/config/health shapes stay in ``provider_value``
(delegated, not re-judged); circuit state judgement stays in
``circuit_breaking``/pybreaker.

Garbage is never truthy here: ``"false"`` hints must not open
fallback, credential rotation, or circuit recording; a list model
must never ride into the failover notice or the billing ledger as
its repr; a disabled endpoint (``enabled="false"``) must never
read available.
"""
from __future__ import annotations

import copy
import math
from typing import Any, Dict, Optional

from src.common import provider_value as _pv

MAX_ENDPOINT_ID = 256
MAX_MODEL_ID = 256
MAX_REGION = 128
MAX_WEIGHT = 100000
MAX_CONNECTIONS = 100000
MAX_COUNT = 10 ** 12
MAX_LATENCY_MS = 3600000.0
MAX_ENDPOINTS = 1000


def _single_line(value: Any, max_len: int) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > max_len:
        return ""
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return ""
    return text


# -- upstream error / decision shapes --------------------------------

def hints(value: Any) -> Dict[str, bool]:
    """Four failover hints, true-True only (provider_value authority)."""
    return _pv.hints_or_empty(value)


def reason(value: Any) -> str:
    return _pv.reason_or_unknown(value)


def known_reason(value: Any) -> Optional[str]:
    """A judged upstream reason, or None when unknown/garbage."""
    text = _single_line(value, 64)
    if not text or text == "unknown":
        return None
    return text


def status_code(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 100 or value > 599:
        return None
    return value


def retry_after(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None
    return min(number, 86400.0)


def detail_text(value: Any, max_len: int = 512) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > max_len:
        text = text[:max_len]
    return "".join(
        ch for ch in text if ord(ch) >= 0x20 and ord(ch) != 0x7F)


def kind_text(value: Any) -> str:
    return _single_line(value, 64)


# -- served attribution / fingerprint --------------------------------

def served_model(value: Any, fallback: str = "default") -> str:
    return _pv.model_or_default(value, fallback)


def served_owner(value: Any) -> str:
    return _single_line(value, 256)


def served_config_id(value: Any) -> str:
    return _pv.credential_ref_or_none(value) or ""


def fingerprint_part(value: Any) -> str:
    """Equality-only fingerprint part: only real strings count, so a
    list ``['k']`` never collides with the string ``"['k']"`` and
    garbage never str()-ifies into a credential identity."""
    if not isinstance(value, str):
        return ""
    return value


# -- cancel token -----------------------------------------------------

def cancel_mode(value: Any) -> str:
    return _single_line(value, 64) or "client_disconnected"


def is_cancelled(token: Any) -> bool:
    return getattr(token, "cancelled", None) is True


# -- load-balancer shapes ---------------------------------------------

def endpoint_id(value: Any) -> str:
    return _single_line(value, MAX_ENDPOINT_ID)


def model_id(value: Any) -> str:
    return _single_line(value, MAX_MODEL_ID)


def region(value: Any) -> str:
    return _single_line(value, MAX_REGION) or "default"


def url_text(value: Any) -> str:
    return _pv.base_url_or_none(value) or ""


def provider_name(value: Any) -> str:
    return _single_line(value, 128)


def weight(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 100
    return max(0, min(MAX_WEIGHT, value))


def max_connections(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return 100
    return min(MAX_CONNECTIONS, value)


def count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return min(MAX_COUNT, value)


def latency_ms(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0.0
    return min(number, MAX_LATENCY_MS)


def timestamp(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0.0
    return number


def flag(value: Any) -> bool:
    return value is True


def threshold(value: Any, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return default
    return min(value, 1000)


def seconds(value: Any, default: float, low: float = 0.01,
            high: float = 86400.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number):
        return default
    return max(low, min(number, high))


def metadata(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    items = list(value.items())[:1000]
    try:
        return copy.deepcopy(dict(items))
    except Exception:
        return {}


def latency_rank(value: Any) -> float:
    """Unknown latency (0/garbage) ranks last, never first."""
    judged = latency_ms(value)
    return judged if judged > 0 else float("inf")


def request_key(value: Any) -> str:
    return _single_line(value, 1024)


def health_transition(current: str, ok: bool, consecutive_failures: int,
                      consecutive_successes: int, failure_threshold: int,
                      success_threshold: int) -> str:
    """Health state after one judged check (loadbalance-check).

    A single failure degrades; only ``failure_threshold``
    consecutive failures mark unhealthy. Recovery from unhealthy
    needs ``success_threshold`` consecutive successes; from any
    other state one success is healthy (existing contract).
    """
    if ok:
        if current == "unhealthy" and consecutive_successes < max(
                1, success_threshold):
            return "unhealthy"
        return "healthy"
    if consecutive_failures >= max(1, failure_threshold):
        return "unhealthy"
    return "degraded"
