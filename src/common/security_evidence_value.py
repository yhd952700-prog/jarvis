"""Security-evidence shape sole authority (evidence-check-b 20261226).

Covers the HD-05 security/evidence bundle/token/result shapes and
provider verify-result judgement. Evidence-chain source/claim shapes
stay in evidence_value; receipt shapes stay in receipt_value.

Fail-closed rules: a provider/signer result counts as verified only
when it is exactly True (the string "false" is truthy and must never
verify a bundle); a timestamp counts as independently attested only
when self_attested is exactly False (missing/garbage reads
self-attested, never independent); garbage token/bundle shapes are
refused, never str()-ified into evidence.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from src.common.policy_value import has_control
from src.common.policy_value import UTC_Z_SUFFIXES
from src.common.policy_value import flag_unless_exact_false as _flag_unless_exact_false
from src.common.policy_value import true_bool as _true_bool
self_attested_judged = _flag_unless_exact_false  # sole authority: policy_value.flag_unless_exact_false (ci-other-cluster-a21)
verified_judged = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_FIELD = 256
MAX_TOKEN = 65536
MAX_PEM = 65536
MAX_MANIFEST_KEYS = 1000
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")


_has_control = has_control  # sole authority (ci-other-cluster-a18)


def field_or_empty(value: Any, max_len: int = MAX_FIELD) -> str:
    if type(max_len) is not int:
        return ""
    if type(value) is not str:
        return ""
    text = value.strip()
    if not text or len(text) > max_len or _has_control(text):
        return ""
    return text


def name_or_empty(value: Any) -> str:
    text = field_or_empty(value, 128)
    return text if text and _NAME_RE.match(text) else ""


def token_or_empty(value: Any) -> str:
    if type(value) is not str:
        return ""
    text = value.strip()
    if not text or len(text) > MAX_TOKEN or _has_control(text):
        return ""
    return text


def digest_or_empty(value: Any) -> str:
    if type(value) is not str:
        return ""
    text = value.strip().lower()
    return text if _HEX64_RE.match(text) else ""


def stamp_or_empty(value: Any) -> str:
    text = field_or_empty(value, 64)
    if not text:
        return ""
    candidate = text[:-1] + "+00:00" if text.endswith(UTC_Z_SUFFIXES) else text
    try:
        datetime.fromisoformat(candidate)
    except ValueError:
        return ""
    return text


def pubkey_id_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return name_or_empty(value) or None


def bytes_judged(value: Any) -> Optional[bytes]:
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    return None


def manifest_judged(value: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(value, dict) or len(value) > MAX_MANIFEST_KEYS:
        return None
    if any(not isinstance(k, str) for k in value):
        return None
    return value


def text_list_judged(value: Any, max_items: int = 100) -> List[str]:
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    for item in value[:max_items]:
        text = field_or_empty(item, 512)
        if text:
            out.append(text)
    return out


def provider_name_judged(value: Any) -> str:
    if type(value) is not str:
        return ""
    return value.strip().lower()[:64]
