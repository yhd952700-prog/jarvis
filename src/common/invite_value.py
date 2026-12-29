"""Invite shape judgement (invite check 2026-12-26).

Single authority for the owner-invites-member activation-code
shapes stored on account nodes.  a2a invite-link tokens stay with
``src.common.token_value`` (token-check-c); this module only
judges activation hash / expiry / attempt-count shapes so stored
garbage can neither crash verification, grant extra attempts,
nor ride a repr into the account record.

Stored faces clean garbage fail-closed: a malformed hash reads
empty (no live code), a malformed expiry reads None (expired),
and a malformed attempt count reads as exhausted.

Invite-check-d (2026-12-27): exact types only.  A str subclass
encode()/__format__ hook rode into generated codes and hash
keys, an int subclass __lt__/__gt__ hook bypassed the attempt
cap and account counters, and the hash key was unbounded.

Invite-check-b (2026-12-27) extends the same authority to the
one-time-code helpers themselves (prefix / presented code / hash
key) and the account-row counters beside the invite fields:
a container prefix used to ride its repr into the code handed
to the invitee, a container code hashed its repr, a container
key crashed hashing, and ``depth=inf`` crashed record loading
with OverflowError while container text fields rode reprs
(secret included) into the stored row.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional

from src.common.profile_value import judge_single_line

_HASH_RE = re.compile(r"sha256:[0-9a-f]{64}")
_PREFIX_RE = re.compile(r"[A-Z]{1,8}")

#: Presented one-time codes are ~29 chars; the bound only
#: refuses abuse/garbage, never a real code.
MAX_ONE_TIME_CODE_CHARS = 256

#: Hash keys are operator secrets, never megabytes of text.
MAX_CODE_HASH_KEY_CHARS = 4096


def _qp_decoded(text: str) -> str:
    """Quoted-printable ``=XX`` decoding (invite-check-f).

    ``=73k-...`` / ``AC=2D...`` are the same secret/code as the
    bare spelling; other faces already decode QP (threat-e).
    A bare ``=`` not followed by two hex digits keeps.
    """
    return re.sub(
        r"=([0-9a-fA-F]{2})",
        lambda m: chr(int(m.group(1), 16)), text)


def _decoded(text: str) -> str:
    """Entity/percent/escape + QP decoding, one spelling.

    Decoding delegates to the protocol authority; QP is the
    one encoding it does not cover.
    """
    from src.common.protocol_value import decoded_identity_text
    return _qp_decoded(decoded_identity_text(text))


def invite_identity_or_none(value: Any) -> Optional[str]:
    """Judged invite principal/creator, or None when garbage.

    Invite-check-f: entity/injection/filler/edge spellings and
    encoded/QP secrets rode a valid invite row beside the bare
    name while agent/workflow faces refused them.  Entity
    judgement delegates to grant, filler to path, edge to
    principal_names, secret shape to session.  Percent/escape
    spellings read the true name; ``AT&T``/café/model names
    keep.  Caller first judges the bounded subject text.
    """
    if type(value) is not str or not value:
        return None
    from src.common.grant_value import _named_entity_shadow
    from src.common.path_value import filler_or_noncharacter
    from src.common.principal_names import identity_edge_refused
    from src.common.session_value import secret_shaped_text
    if _named_entity_shadow(value) or filler_or_noncharacter(value) \
            or any(ch in ";|?#,<>。" for ch in value):
        return None
    decoded = _decoded(value)
    if _named_entity_shadow(decoded) \
            or filler_or_noncharacter(decoded) \
            or any(ch in ";|?#,<>。" for ch in decoded) \
            or identity_edge_refused(decoded) \
            or secret_shaped_text(decoded) \
            or secret_shaped_text(decoded.replace("‐", "-")
                                  .replace("‑", "-")):
        return None
    return decoded


def stored_code_hash_or_empty(value: Any) -> str:
    """Only a real ``sha256:<64 hex>`` digest is a live code hash.

    Shared by activation and recovery hashes: a tampered
    ``recovery_hash`` container/banana string used to ride the
    account record verbatim.  Invite-check-f: an uppercase-hex
    / ``SHA256:`` / padded spelling of the same digest read as
    no live code; it canonicalizes to the producer spelling.
    Code-check-b: encoded (entity/percent/QP) colon/hex
    spellings likewise canonicalize instead of reading dead.
    """
    if type(value) is not str or len(value) > 1024:
        return ""
    canonical = unicodedata.normalize(
        "NFKC", _decoded(value.strip(" \t"))).lower()
    if _HASH_RE.fullmatch(canonical):
        return canonical
    return ""


def activation_hash_or_empty(value: Any) -> str:
    return stored_code_hash_or_empty(value)


def code_prefix_or_default(value: Any, default: str = "LH") -> str:
    """One-time-code prefix: bounded uppercase token only.

    Internal callers pass ``AC``/``RC``; anything else (container,
    huge, lowercase, punctuated) reads the default instead of
    riding a repr into the code shown to the invitee.  The
    default itself is judged too (invite-check-e: a garbage
    default rode verbatim into the generated code).
    Invite-check-f: a fullwidth/padded/entity spelling of the
    caller's prefix read the default instead of that prefix;
    shadow spellings fold, lowercase still reads default.
    """
    for candidate in (value, default):
        if type(candidate) is str:
            folded = unicodedata.normalize(
                "NFKC", _decoded(candidate)).strip(" \t")
            if _PREFIX_RE.fullmatch(folded):
                return folded
    return "LH"


_CODE_RE = re.compile(r"[A-Z0-9]+(?:-[A-Z0-9]+)*")


def one_time_code_or_none(value: Any) -> Optional[str]:
    """Presented/generated code text, or None when garbage.

    Normalised the way hashing always has (trim + upper), so
    legitimate spellings keep matching; containers, blank and
    unbounded text never hash a repr or the empty string.

    Invite-check-e: shadow spellings (fullwidth/homoglyph) of
    the issued code folded via the principal authority, so a
    copied fullwidth code matches instead of never matching;
    and only the issued charset (uppercase alnum groups joined
    by hyphens) is a code -- free text with spaces/punctuation
    or ß-expansion no longer hashes as one.
    """
    judged = judge_single_line(value, MAX_ONE_TIME_CODE_CHARS)
    if not judged:
        return None
    # Invite-check-f: entity/percent/QP and Unicode-hyphen
    # spellings of the issued code never matched; decoding
    # delegates to protocol, hyphens fold to the issued "-".
    decoded = _decoded(judged)
    for hyphen in ("‐", "‑", "‒", "–", "—", "−", "－"):
        decoded = decoded.replace(hyphen, "-")
    from src.common.principal_names import (
        shadow_fold_text, strip_shadow_glyphs)
    folded = strip_shadow_glyphs(shadow_fold_text(decoded)).upper()
    # Casefold expansion (ß -> SS) must not mint a code spelling
    # that was never issued; shadow folds never grow the text.
    if len(folded) > len(decoded) or not _CODE_RE.fullmatch(folded):
        return None
    return folded


def code_hash_key_or_none(value: Any) -> Optional[str]:
    """Hash key: a string (possibly empty), or None when garbage.

    A container key used to crash ``key.encode``; silently
    downgrading to the unkeyed hash would weaken the integrity
    binding, so garbage refuses the hash instead.
    """
    if type(value) is str and len(value) <= MAX_CODE_HASH_KEY_CHARS:
        return value
    return None


def account_count_or_zero(value: Any, high: int) -> int:
    """Stored account counter (depth / security epoch).

    True int within ``0..high`` only; bool/float/str/container/
    inf/nan/negative reads 0 instead of crashing ``int()``
    (OverflowError on inf) or riding a tampered negative epoch.
    """
    if type(value) is not int or type(high) is not int:
        return 0
    if value < 0 or value > high:
        return 0
    return value


def activation_expires_or_none(value: Any) -> Optional[str]:
    """Only a parseable ISO timestamp proves a code is fresh.

    Expiry-check-e: issue caps the TTL at 30 days, so a stored
    stamp further ahead is malformed (never a live code), and
    an evil str subclass hook must not forge the stamp.
    Judgement delegates to ``expiry_value``.
    """
    from src.common.expiry_value import iso_expiry_or_none
    if iso_expiry_or_none(value, 30 * 86400.0, require_tz=False) is None:
        return None
    # Padded spelling is the same stamp; store it unpadded
    # (invite-check-e: padding rode into the record verbatim).
    return value.strip()


def activation_attempts_or_none(value: Any, cap: int) -> Optional[int]:
    """True int within ``0..cap`` only; bool/float/str/negative is garbage."""
    if type(value) is not int or type(cap) is not int:
        return None
    if value < 0 or value > cap:
        return None
    return value


def activation_status_allowed(value: Any) -> bool:
    """Only exact pending/active account states may activate.

    Activation-check-b: an evil-eq stored status passed the
    ``in (pending, active)`` tuple test (its __eq__ always
    true) and a suspended/garbage account activated.  Exact
    string identity only; the literals mirror
    ``_accounts.ACCOUNT_STATUS_PENDING/ACTIVE``.
    """
    return type(value) is str and value in ("pending_approval", "active")


def activation_attempts_stored(value: Any, cap: int) -> int:
    """Stored attempt count: garbage reads exhausted, never extra tries."""
    judged = activation_attempts_or_none(value, cap)
    if judged is not None:
        return judged
    return cap if type(cap) is int and cap > 0 else 0
