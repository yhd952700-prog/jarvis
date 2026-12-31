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

Continuation c (20261228): namespace/reserved/Windows-alias/PUA
executor identities beside the bare identity, shadow-duplicate
capabilities, correlation split-secret/bidi (evil subclass
crashing the pure judge), install-status secret (evil dict
crashing), failure-label split-secret echo, and an evil-int
last-token bypass.  Reserved/namespace judgement delegates to
``principal_names``, Windows stems to ``path_value``, split-secret
to ``org_value`` -- no second tables here.

Continuation d (20261228): variant-slash/wrapped-reserved/
variant-colon identities, entity/injection/QP/filler
correlation spellings (second replay key), install-status
shadow keys beside the exact verdict, filler/entity error
text.  Shape judgement delegates to ``principal_names`` and
``catalog_value`` -- no second tables here.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS

import json
import re
import time
import unicodedata
from typing import Any, Optional, Tuple

from src.common.expiry_value import epoch_or_none
from src.common.lease_value import (
    capabilities_or_none as _lease_capabilities_or_none,
    fence_or_none,
    id_or_none,
    true_flag,
)
from src.common.org_value import _shadow_text, _split_secret
from src.common.path_value import _windows_alias_stem, mixed_homoglyph
from src.common.principal_names import (
    _INVISIBLE_FILLERS,
    identity_shape_refused,
    reserved_principal_identity,
    shadow_fold_text,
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
MAX_STORED_CAPABILITIES_CHARS = 65536
_ENCODED_SHADOW = re.compile(r"%[0-9a-fA-F]{2}")


def _canonical(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text)
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in folded)
    return re.sub(r" {2,}", " ", folded).strip(" ")


def _shadow_or_secret(text: str) -> bool:
    # Fence-check-d: Khmer/Hangul fillers and variation selectors
    # rode correlation/install/failure text beside the bare
    # spelling; entity/QP/variant tokens are a second spelling
    # of the same label (catalog authority, no copy here).
    from src.common.catalog_value import _encoded_variant_refused

    return (
        _shadow_text(text)
        or mixed_homoglyph(text)
        or _split_secret(text)
        or any(ch in _INVISIBLE_FILLERS
               or "\ufe00" <= ch <= "\ufe0f"
               or "\U000e0100" <= ch <= "\U000e01ef"
               for ch in text)
        or any(_encoded_variant_refused(token)
               for token in text.split())
        or any(
            unicodedata.category(ch)
            in UNSAFE_TEXT_CATEGORIES
            for ch in text)
    )


def identity_or_none(value: Any) -> Optional[str]:
    """Bounded single-line executor/writer/owner identity, or None.

    Continuation c: ``agent:alice``/``null``/``CON``/PUA spellings
    rode beside the bare identity as a second executor; a
    fullwidth spelling is the one identity (canonicalised), a
    namespace/reserved/Windows-alias/encoded/shadow spelling
    refuses.  ``w:1``/``llama3:8b``/cafe/Chinese keep.
    """
    judged = id_or_none(value)
    if judged is None:
        return None
    text = _canonical(judged)
    if not text or _shadow_or_secret(text) \
            or identity_shape_refused(text) \
            or reserved_principal_identity(text) \
            or _windows_alias_stem(text) \
            or _ENCODED_SHADOW.search(text) \
            or "\\" in text or text.startswith("../") \
            or text in DOT_SEGMENTS or text.endswith(".") \
            or ":$" in text or text.casefold().endswith(":ads"):
        return None
    stem = text.split(":", 1)[0]
    if ":" in text and _windows_alias_stem(stem):
        return None
    return text


def capabilities_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Granted capabilities, shadow duplicates one grant.

    Lease judgement first (bare string is ONE), then every grant
    through the strict identity face; ``admin``/``ADMIN``/
    fullwidth-admin are one grant, never three rows.
    """
    judged = _lease_capabilities_or_none(value)
    if judged is None:
        return None
    out = []
    seen = set()
    for cap in judged:
        strict = identity_or_none(cap)
        if strict is None:
            return None
        fold = shadow_fold_text(strict)
        if fold not in seen:
            seen.add(fold)
            out.append(strict)
    return tuple(out)


def correlation_or_none(value: Any) -> Optional[str]:
    """Bounded single-line action/correlation label, or None.

    Exact str only (an evil subclass strip hook crashed the pure
    judge); secret/split-secret/bidi/PUA labels refuse instead of
    riding logs and replay keys.
    """
    if type(value) is not str or len(value) > MAX_CORRELATION_CHARS + 64:
        return None
    text = _canonical(value)
    # Injection separators split one replay key into a second
    # spelling (fence-check-d); ordinary action/correlation
    # labels never carry them.
    if not text or len(text) > MAX_CORRELATION_CHARS \
            or _shadow_or_secret(text) \
            or ";" in text or "|" in text:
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
    # Exact int only: an evil int subclass comparison hook read a
    # huge token as in-range (continuation c).  The canonical
    # FencingToken subclass is judged by fence_or_none.
    if type(value) is int:
        return value if -1 <= value <= 2**63 - 1 else -2
    judged = fence_or_none(value)
    return judged if judged is not None else -2


def epoch_seconds_or_none(value: Any) -> Optional[float]:
    """Stored epoch seconds; garbage/NULL reads None (not permanent)."""
    return epoch_or_none(value)


def stored_capabilities(value: Any) -> Tuple[str, ...]:
    """Stored capability JSON cleaned to a tuple; garbage reads empty.

    A stored bare JSON string is ONE capability (legacy rows), a
    stored list must hold only identities, anything else -- broken
    JSON, dicts, numbers -- reads as no grant (fail closed).
    """
    if type(value) in (list, tuple):
        judged = capabilities_or_none(value)
        return judged if judged is not None else ()
    if type(value) is not str \
            or len(value) > MAX_STORED_CAPABILITIES_CHARS:
        return ()
    try:
        parsed = json.loads(value)
    except (ValueError, TypeError, RecursionError):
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
        if name and len(name) <= 128 and name.isascii() \
                and name.isidentifier():
            try:
                message = str(exc)
            except Exception:  # noqa: BLE001 - label must never crash
                message = ""
            if message and not _shadow_or_secret(message):
                from src.common.redaction import redact_text

                clean = " ".join(redact_text(message).split())
                if clean and not _shadow_or_secret(clean):
                    return f"{name}: {clean}"[:MAX_STATUS_ERROR_CHARS]
            return name
    return "FenceInstallError"


def install_status_clean(raw: Any) -> dict:
    """Default-fence install status cleaned for presentation.

    A tampered ``attached="false"``/``1`` must never read installed
    (readiness bool() bypass), a container error must never ride
    the surface, and garbage timestamps read None.
    """
    if type(raw) is not dict:
        raw = {}
    # Shadow known keys (fence-check-d): an ``Attached`` row
    # beside ``attached=True`` was silently dropped and the
    # status read installed; a second verdict fails closed.
    from src.common.catalog_value import shadow_known_key

    known = {"attached", "error", "failed_at", "attached_at"}
    if len(raw) > 64 or any(
            shadow_known_key(key, known) for key in raw):
        raw = {}
    error = raw.get("error")
    if type(error) is not str or not error.strip() \
            or len(error) > MAX_STATUS_ERROR_CHARS \
            or _shadow_or_secret(error):
        error = None

    def _stamp(value: Any) -> Optional[float]:
        judged = epoch_or_none(value)
        if judged is None or judged > time.time() + 300:
            return None
        return judged + 0.0  # -0.0 reads plain 0.0

    return {
        "attached": true_flag(raw.get("attached")),
        "error": error,
        "failed_at": _stamp(raw.get("failed_at")),
        "attached_at": _stamp(raw.get("attached_at")),
    }
