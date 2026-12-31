"""Failover shape sole authority (failover-check 20261226, b/c 20261227).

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

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES

import math
import time
import unicodedata
from typing import Any, Dict, List, Optional

from src.common import provider_value as _pv
from src.common.policy_value import true_bool
from src.common.policy_value import strict_int
from src.common.session_value import secret_shaped_text

MAX_ENDPOINT_ID = 256
MAX_MODEL_ID = 256
MAX_REGION = 128
MAX_WEIGHT = 100000
MAX_CONNECTIONS = 100000
MAX_COUNT = 10 ** 12
MAX_LATENCY_MS = 3600000.0
MAX_ENDPOINTS = 1000
MAX_FINGERPRINT = 8192
MAX_TIMESTAMP = 253402300799.0  # 9999-12-31, garbage future rejected
MAX_METADATA_NODES = 1000
MAX_METADATA_CHARS = 65536
MAX_METADATA_STR = 4096
MAX_METADATA_DEPTH = 4
MAX_METADATA_LIST = 100


def _invisible_identity_char(ch: str) -> bool:
    # CGJ, variation selectors, tag/noncharacters are invisible
    # identity suffixes (c); tag chars are Cf already.
    code = ord(ch)
    return (
        ch == "\u034f"
        or 0xFE00 <= code <= 0xFE0F
        or 0xE0100 <= code <= 0xE01EF
        or 0xFDD0 <= code <= 0xFDEF
        or code & 0xFFFE == 0xFFFE)


def _unsafe_text(text: str, *, identity: bool = True) -> bool:
    # Cc/Cf/Cs/Zl/Zp (bidi/zero-width/surrogate) never ride a
    # failover identity/display field (failover-check-b); ZWNJ/ZWJ
    # stay legal in names. Identity fields also reject CGJ /
    # variation-selector / noncharacter shadow suffixes (c);
    # detail body keeps emoji variation selectors.
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES:
            return True
        if _invisible_identity_char(ch) and (
                identity is not False or not (0xFE00 <= ord(ch) <= 0xFE0F
                                              or 0xE0100 <= ord(ch) <= 0xE01EF)):
            return True
    return False


def _canonical(text: str) -> str:
    # NFC + Zs fold + whitespace collapse: NFD/NFC and NBSP/space
    # spellings were two endpoint/model identities (c).
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", text))
    return " ".join(folded.split())


def _visible_substance(text: str) -> bool:
    # Pure combining marks / pure joiners read as an identity (c).
    return any(
        unicodedata.category(ch)[0] not in ("M", "Z")
        and ch not in JOINER_CHARS
        for ch in text)


def _secret_compact(text: str) -> bool:
    # Whitespace/Zs-split secret ("sk- " + token) bypassed the
    # exact secret scan and rejoined downstream (c).
    compact = "".join(ch for ch in text if not ch.isspace()
                      and unicodedata.category(ch) != "Zs")
    return _secret_shaped(compact)


_secret_shaped = secret_shaped_text  # sole authority (ci-other-cluster-a18)


def _single_line(value: Any, max_len: int) -> str:
    # Exact str only: a subclass strip() hook forged "admin" as an
    # endpoint id; raw length first so giant padding is not
    # strip-scanned unbounded; secret/bidi text never rides the
    # notice or the billing ledger (b).
    if type(value) is not str or len(value) > max_len + 1024:
        return ""
    text = _canonical(value)
    if not text or len(text) > max_len:
        return ""
    if _unsafe_text(text) or not _visible_substance(text) \
            or _secret_shaped(text) or _secret_compact(text):
        return ""
    return text


_exact_int = strict_int  # sole authority (ci-other-cluster-a18)


def _finite_float(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 1024:
        # Giant int crashed float() with OverflowError (b).
        return None
    number = float(value)
    return number if math.isfinite(number) else None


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
    number = _exact_int(value)
    if number is None or number < 100 or number > 599:
        return None
    return number


def retry_after(value: Any) -> Optional[float]:
    number = _finite_float(value)
    if number is None or number < 0:
        return None
    return min(number, 86400.0)


def detail_text(value: Any, max_len: int = 512) -> str:
    # Garbage cap crashed the comparison; secret/bidi upstream
    # detail rode into errors/logs (b).
    cap = _exact_int(max_len)
    if cap is None or not 1 <= cap <= 8192:
        cap = 512
    if type(value) is not str:
        return ""
    text = unicodedata.normalize(
        "NFC", value[:cap + 1024]).strip()[:cap]
    # Adjacent-token concatenation catches "sk- <token>" splits;
    # whole-compact would attach the preceding word to the prefix.
    tokens = text.split()
    if _secret_shaped(text) or any(
            _secret_shaped(tokens[i] + tokens[i + 1])
            for i in range(len(tokens) - 1)):
        return ""
    return "".join(
        ch for ch in text if not _unsafe_text(ch, identity=False))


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
    if type(value) is not str or len(value) > MAX_FINGERPRINT:
        return ""
    # NFC: shadow spelling of the same config split the
    # fingerprint identity (c).
    return unicodedata.normalize("NFC", value)


# -- cancel token -----------------------------------------------------


def cancel_mode(value: Any) -> str:
    return _single_line(value, 64) or "client_disconnected"


def is_cancelled(token: Any) -> bool:
    # A raising cancelled property crashed the chain and echoed
    # its message; garbage reads not-cancelled (b). The real
    # TurnCancelToken property stays supported.
    try:
        return getattr(token, "cancelled", None) is True
    except Exception:
        return False


# -- load-balancer shapes ---------------------------------------------


def endpoint_id(value: Any) -> str:
    # pool-check-c: shadow spellings were a second pool/endpoint
    # identity (fullwidth/human:/case) and namespace/ADS/device/
    # encoded names rode as ids. Grant identity authority folds
    # the first, refuses the rest; casefold one identity.
    from src.common.grant_value import grant_id_or_none

    # pool-check-d: NBSP wrap read the true endpoint (checked
    # on the raw spelling; _single_line strips it away) and
    # the ideographic full stop was a second pool identity.
    if type(value) is str and value.strip(" \t") != value.strip():
        return ""
    single = _single_line(value, MAX_ENDPOINT_ID)
    if not single:
        return ""
    single = single.replace("\u3002", ".").replace("\uff61", ".")
    # Legitimate internal ZWNJ names stay (failover-check-c);
    # judge the ZWNJ-stripped spelling, keep the judged shape.
    if "\u200c" in single:
        if grant_id_or_none(single.replace("\u200c", "")) is None:
            return ""
        folded = unicodedata.normalize("NFKC", single).strip()
        if folded.casefold().startswith("human:"):
            folded = folded[6:].strip()
        return folded.casefold()
    judged = grant_id_or_none(single)
    return judged.casefold() if judged is not None else ""


def model_id(value: Any) -> str:
    return _single_line(value, MAX_MODEL_ID)


def region(value: Any) -> str:
    return _single_line(value, MAX_REGION) or "default"


def url_text(value: Any) -> str:
    return _pv.base_url_or_none(value) or ""


def provider_name(value: Any) -> str:
    return _single_line(value, 128)


def weight(value: Any) -> int:
    number = _exact_int(value)
    if number is None:
        return 100
    return max(0, min(MAX_WEIGHT, number))


def max_connections(value: Any) -> int:
    number = _exact_int(value)
    if number is None or number < 1:
        return 100
    return min(MAX_CONNECTIONS, number)


def count(value: Any) -> int:
    number = _exact_int(value)
    if number is None or number < 0:
        return 0
    return min(MAX_COUNT, number)


def latency_ms(value: Any) -> float:
    number = _finite_float(value)
    if number is None or number < 0:
        return 0.0
    return min(number, MAX_LATENCY_MS)


def timestamp(value: Any) -> float:
    number = _finite_float(value)
    # Future last-health/last-used stamps (9999) pinned the
    # endpoint fresh forever (c); 300s clock-skew tolerance.
    if number is None or number < 0 \
            or number > min(MAX_TIMESTAMP, time.time() + 300):
        return 0.0
    return number


flag = true_bool  # sole authority (ci-other-cluster-a18)


def threshold(value: Any, default: int) -> int:
    # Garbage default rode back verbatim (secret-shaped string as
    # a threshold) (b).
    number = _exact_int(value)
    if number is not None and number >= 1:
        return min(number, 1000)
    judged_default = _exact_int(default)
    if judged_default is None or judged_default < 1:
        return 1
    return min(judged_default, 1000)


def seconds(value: Any, default: float, low: float = 0.01,
            high: float = 86400.0) -> float:
    judged_low = _finite_float(low)
    judged_high = _finite_float(high)
    if judged_low is None or judged_high is None \
            or judged_low < 0 or judged_high < judged_low:
        judged_low, judged_high = 0.01, 86400.0
    number = _finite_float(value)
    if number is None:
        number = _finite_float(default)
    if number is None:
        return judged_low
    return max(judged_low, min(number, judged_high))


_SENSITIVE_KEY_PARTS = (
    "apikey", "password", "passwd", "accesstoken", "authtoken",
    "token", "secret", "credential", "authorization", "privatekey",
)
_SENSITIVE_KEY_SEGMENTS = {
    "cookie", "session", "bearer", "otp", "auth", "totp", "pin",
}


def _sensitive_key(key: str) -> bool:
    normalized = "".join(ch for ch in key.lower() if ch.isalnum())
    if any(part in normalized for part in _SENSITIVE_KEY_PARTS):
        return True
    # cookie/session/bearer/otp/auth rode as metadata keys (c);
    # segment judgement keeps "author" legitimate.
    segments = []
    current = ""
    for ch in key:
        if ch.isalnum():
            if ch.isupper() and current and current[-1].islower():
                segments.append(current.lower())
                current = ch
            else:
                current += ch
        elif current:
            segments.append(current.lower())
            current = ""
    if current:
        segments.append(current.lower())
    return any(segment in _SENSITIVE_KEY_SEGMENTS
               for segment in segments)


def metadata(value: Any) -> Dict[str, Any]:
    """Bounded plain copy (b): evil dict items() forged entries,
    secret keys/values rode into endpoint stats, and 100 huge
    values totalled 10MB. Secret/sensitive/evil entries drop;
    legitimate plain metadata survives."""
    if type(value) is not dict:
        return {}
    budget = {"nodes": MAX_METADATA_NODES, "chars": MAX_METADATA_CHARS}

    def plain(item: Any, depth: int) -> Any:
        if budget["nodes"] <= 0 or depth > MAX_METADATA_DEPTH:
            return None
        budget["nodes"] -= 1
        if item is None or type(item) is bool:
            return item
        if type(item) is int:
            return item if abs(item) <= 10 ** 15 else None
        if type(item) is float:
            return item if math.isfinite(item) \
                and abs(item) <= 10 ** 12 else None
        if type(item) is str:
            if len(item) > MAX_METADATA_STR or _unsafe_text(item) \
                    or not _visible_substance(item) \
                    or _secret_shaped(item) or _secret_compact(item) \
                    or len(item) > budget["chars"]:
                return None
            budget["chars"] -= len(item)
            return unicodedata.normalize("NFC", item)
        if type(item) is dict:
            out: Dict[str, Any] = {}
            for key in list(dict.keys(item))[:MAX_METADATA_NODES]:
                if type(key) is not str or len(key) > 256 \
                        or _unsafe_text(key) or _secret_shaped(key) \
                        or _sensitive_key(key):
                    continue
                # Normalised duplicate keys (NFD/NFC, NBSP/space)
                # double-presented; first wins (c).
                canonical_key = _canonical(key)
                if not canonical_key or canonical_key in out \
                        or not _visible_substance(canonical_key):
                    continue
                judged = plain(dict.get(item, key), depth + 1)
                if judged is not None:
                    out[canonical_key] = judged
            return out
        if type(item) in (list, tuple):
            out_list: List[Any] = []
            for entry in item[:MAX_METADATA_LIST]:
                judged = plain(entry, depth + 1)
                if judged is not None:
                    out_list.append(judged)
            return out_list
        return None

    judged = plain(value, 0)
    return judged if type(judged) is dict else {}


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
    # Garbage ok ("false") read healthy, evil counts/thresholds
    # crashed or forged the transition (b).
    # Shadow spelling ("unhealthy\u00a0", "UNHEALTHY") read
    # healthy on one success, skipping recovery threshold (c).
    state = ""
    if type(current) is str and len(current) <= 64:
        folded = _canonical(current).lower()
        if folded in ("healthy", "degraded", "unhealthy"):
            state = folded
    failures = count(consecutive_failures)
    successes = count(consecutive_successes)
    if ok is True:
        if state == "unhealthy" and successes < threshold(
                success_threshold, 2):
            return "unhealthy"
        return "healthy"
    if failures >= threshold(failure_threshold, 3):
        return "unhealthy"
    return "degraded"
