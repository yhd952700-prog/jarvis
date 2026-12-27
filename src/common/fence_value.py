"""Fence residual shape judgement (fence-check 20261226).

Fence *decisions* stay with their authorities -- the executor fence
(``src.kernels.execution.fence``), the audit single-writer fence
(``src.kernels.audit.fencing``) and the distributed executor bridge.
This module only judges shapes at their boundaries, where garbage
was coerced into a grant (bare-string capabilities split into
characters, ``True`` matching token 1, ``"false"`` audit/registry
callbacks read as available/known, NaN last-token bypassing fence
detection, NULL audit expiry read as permanent, inf audit TTL) or
crashed the reader (container identities, stored garbage rows).
Identity/capability judgement delegates to ``lease_value``;
finite/epoch judgement delegates to ``expiry_value`` -- no second
identity or numeric authority.
"""
from __future__ import annotations

import json
from typing import Any, Optional, Tuple

from src.common.expiry_value import epoch_or_none
from src.common.lease_value import (
    capabilities_or_none,
    fence_or_none,
    id_or_none,
    true_flag,
)

__all__ = [
    "boot_gen_or_none",
    "capabilities_or_none",
    "correlation_or_none",
    "count_or_zero",
    "counter_or_none",
    "epoch_seconds_or_none",
    "failure_label",
    "identity_or_none",
    "install_status_clean",
    "last_token_or_sentinel",
    "stored_capabilities",
    "token_or_none",
    "true_flag",
]

MAX_CORRELATION_CHARS = 1024
MAX_STATUS_ERROR_CHARS = 512


def identity_or_none(value: Any) -> Optional[str]:
    """Bounded single-line executor/writer/owner identity, or None."""
    return id_or_none(value)


def correlation_or_none(value: Any) -> Optional[str]:
    """Bounded single-line action/correlation label, or None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_CORRELATION_CHARS:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in text):
        return None
    return text


def token_or_none(value: Any) -> Optional[int]:
    """Positive fencing token (real int only), or None.

    ``True``/``1.0``/``"1"`` never match token 1.
    """
    judged = fence_or_none(value)
    return judged if judged else None


def counter_or_none(value: Any) -> Optional[int]:
    """Non-negative epoch/boot counter (real int only), or None."""
    return fence_or_none(value)


def boot_gen_or_none(value: Any) -> Optional[int]:
    """Optional boot generation: None stays None, garbage is -1.

    The ``-1`` sentinel lets callers refuse malformed boot gens
    instead of treating them as unknown (which refuses takeover
    forever) or crashing on comparison.
    """
    if value is None:
        return None
    judged = fence_or_none(value)
    return judged if judged is not None else -1


def last_token_or_sentinel(value: Any) -> Optional[int]:
    """Optional last-known token: None stays None, garbage is -2.

    ``-1`` is the callers' "no last token" floor, so garbage needs
    its own sentinel: a NaN/string last token must refuse, never
    compare False and bypass fence detection. A real ``-1`` floor
    and positive tokens pass; 0 is accepted as "held nothing yet".
    """
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool) and -1 <= value <= 2**63 - 1:
        return value
    return -2


def epoch_seconds_or_none(value: Any) -> Optional[float]:
    """Stored epoch seconds; garbage/NULL reads None (not permanent)."""
    return epoch_or_none(value)


def stored_capabilities(value: Any) -> Tuple[str, ...]:
    """Stored capability JSON cleaned to a tuple; garbage reads empty.

    A stored bare JSON string is ONE capability (legacy rows), a
    stored list must hold only identities, anything else -- broken
    JSON, dicts, numbers -- reads as no grant (fail closed).
    """
    if isinstance(value, (list, tuple)):
        judged = capabilities_or_none(value)
        return judged if judged is not None else ()
    if not isinstance(value, str):
        return ()
    try:
        parsed = json.loads(value)
    except (ValueError, TypeError):
        return ()
    judged = capabilities_or_none(parsed)
    return judged if judged is not None else ()


def count_or_zero(value: Any) -> int:
    """Non-negative counter (real int only); garbage reads 0."""
    judged = fence_or_none(value)
    return judged if judged is not None else 0


def failure_label(exc: Any) -> str:
    """Install-failure label: type + redacted reason.

    The readiness surface is the operator's first stop when the
    fence fails to attach, so a bare type name ("ValueError") is
    not actionable; the reason rides only after the redaction
    authority (secrets/paths/env names masked), single-line and
    bounded. Non-exception garbage reads as a neutral label,
    never repr.
    """
    if isinstance(exc, BaseException):
        name = type(exc).__name__
        if name and len(name) <= 128 and name.isidentifier():
            try:
                message = str(exc)
            except Exception:  # noqa: BLE001 - label must never crash
                message = ""
            if message:
                from src.common.redaction import redact_text

                clean = " ".join(redact_text(message).split())
                if clean:
                    return f"{name}: {clean}"[:MAX_STATUS_ERROR_CHARS]
            return name
    return "FenceInstallError"


def install_status_clean(raw: Any) -> dict:
    """Default-fence install status cleaned for presentation.

    A tampered ``attached="false"``/``1`` must never read installed
    (readiness bool() bypass), a container error must never ride
    the surface, and garbage timestamps read None.
    """
    if not isinstance(raw, dict):
        raw = {}
    error = raw.get("error")
    if not isinstance(error, str) or not error.strip() \
            or len(error) > MAX_STATUS_ERROR_CHARS \
            or any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in error):
        error = None
    return {
        "attached": true_flag(raw.get("attached")),
        "error": error,
        "failed_at": epoch_or_none(raw.get("failed_at")),
        "attached_at": epoch_or_none(raw.get("attached_at")),
    }
