"""TOTP residual shape judgement sole authority (totp-check 20261226).

The shell gates in ``src/common/totp_core.py`` (secret shape,
digits/period, counter, code shape; TS core ``security.totp``)
are not redone. This module judges the residual shapes around
them at the point a wrong reading does harm:

* ``now``: garbage/NaN/inf/bool raised ``ValueError`` out of
  ``verify_code_at`` instead of refusing; a bool read as epoch 1.
* otpauth labels: container/``None``/empty principal or issuer
  rode ``str()`` repr into the provisioning URI.
* backup codes: count garbage crashed, negative minted none,
  bool minted one, huge counts were a minting DoS; canonical
  form stripped *any* garbage, so ``!!CODE!!`` matched a stored
  backup code.
* record ``enabled``: the string ``"false"`` (and ``1``) read
  as enabled via truthiness.
* MFA user ids / methods: unhashable ids crashed dict lookups,
  empty ids enabled, unknown methods fell through silently.

totp-check-b 20261228 residual shapes: giant/evil moments
crashed or fabricated the verification time, shadow user ids
sat beside the canonical one, secret-shaped labels rode the
otpauth URI. User identity delegates to the principal
authority and labels to the catalog label authority; the
local weak text copy is deleted.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Optional

# 2100-01-01 UTC; a verification moment past that is garbage,
# and the counter gate would refuse the step anyway.
_MAX_MOMENT = 4102444800.0
_MAX_LABEL = 128
_MAX_BACKUP_COUNT = 32
_BACKUP_CODE_LEN = 16
_BACKUP_WIRE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 \t\-]*$")


def _plain(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    # Underlying storage; subclass __len__/__iter__ lies do not ride.
    return str.__getitem__(value, slice(None))


def moment_or_none(value: Any) -> Optional[float]:
    """Verification moment: finite exact epoch seconds or None.

    Exact types only and the range is judged before any
    conversion: a giant int crashed ``float()`` instead of
    refusing, and an evil int/float subclass fabricated a
    moment different from its stored value (totp-check-b).
    """
    if type(value) is int:
        if value < 0 or value > _MAX_MOMENT:
            return None
        return float(value)
    if type(value) is float:
        if not math.isfinite(value) or value < 0 \
                or value > _MAX_MOMENT:
            return None
        return value
    return None


def step_or_none(step: Any, now: Any, period: Any) -> Optional[int]:
    """Matched TOTP time step: exact int near now or None.

    A giant provider step (10**18) was stored as last-used
    and pinned replay bookkeeping forever; a tampered giant
    last-used did the same (mfa-check 20261228). Period is
    the params-gate range 1..300; garbage period bounds by
    the most permissive legit period (1s) instead of
    widening further. One future step is the drift window.
    """
    if type(step) is not int or step < 0:
        return None
    moment = moment_or_none(now)
    if moment is None:
        return None
    judged_period = period if type(period) is int \
        and 1 <= period <= 300 else 1
    if step > int(moment // judged_period) + 1:
        return None
    return step


def label_or_none(value: Any) -> Optional[str]:
    """otpauth label part (principal/issuer) or None.

    Delegates to the catalog label authority: shadow
    spellings fold to one label and secret-shaped text
    refuses instead of riding into the provisioning
    URI/QR (totp-check-b).
    """
    from .catalog_value import label_or_none as _catalog_label

    return _catalog_label(value, _MAX_LABEL)


def user_id_or_none(value: Any) -> Optional[str]:
    """MFA principal id: canonical principal or None.

    Delegates to the principal authority: fullwidth /
    ``human:`` spellings are the same MFA user, not a
    second account beside the canonical one, and
    reserved/secret-shaped ids refuse (totp-check-b).
    """
    from .principal_names import principal_or_none

    return principal_or_none(value)


def backup_count_or_none(value: Any) -> Optional[int]:
    """Backup codes to mint: int 1..32, bool refused, or None."""
    if type(value) is not int:
        return None
    if value < 1 or value > _MAX_BACKUP_COUNT:
        return None
    return value


def digit_code_or_none(
        value: Any, *, min_len: int, max_len: int,
        ascii_only: bool = False) -> Optional[str]:
    """Presented digit code (TOTP / pairing) canonical or None.

    Shadow digits (fullwidth, Arabic-Indic, Devanagari) are
    the code the authenticator showed, not a second code
    that never matches (code-check 20261228, same fold as
    invite-check-e one-time codes); grouping separators
    people copy (space, hyphen, tab, NBSP) between digits
    are tolerated. Anything else -- letters, underscores,
    bidi controls, leading/trailing/doubled separators,
    expansion spellings -- refuses instead of being
    stripped into a match.  ``ascii_only`` faces (TOTP verify
    pyotp-equivalence, pairing claim model) refuse shadow
    digits outright instead of folding them.
    """
    text = _plain(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > 4 * max_len + 8:
        return None
    digits = []
    separator = False
    for ch in text:
        if ch in " \t-" or unicodedata.category(ch) == "Zs":
            if not digits or separator:
                return None
            separator = True
            continue
        separator = False
        if "0" <= ch <= "9":
            digits.append(ch)
            continue
        if ascii_only:
            return None
        folded = unicodedata.normalize("NFKD", ch)
        if len(folded) == 1 and "0" <= folded <= "9":
            digits.append(folded)
            continue
        if unicodedata.category(ch) == "Nd":
            digits.append(str(unicodedata.digit(ch)))
            continue
        return None
    if separator or not min_len <= len(digits) <= max_len:
        return None
    return "".join(digits)


def backup_code_canonical_or_none(value: Any) -> Optional[str]:
    """Backup code compare form or None.

    Only letters/digits with hyphen/space grouping may present;
    any other character (``!!CODE!!``, underscores, bidi
    controls) refuses instead of being stripped into a match.
    The canonical form is exactly 16 alphanumeric characters,
    the shape both minting surfaces produce.

    Code-check 20261228: shadow spellings (fullwidth,
    homoglyph) fold via the principal authority and tab/NBSP
    grouping is tolerated, so a copied code matches instead
    of never matching; casefold expansion (ß -> SS) refuses
    -- it would mint a spelling that was never issued.
    """
    text = _plain(value)
    if text is None:
        return None
    text = text.strip()
    if not text or any(
            unicodedata.category(ch) in ("Cc", "Cf", "Cs")
            and ch != "\t" for ch in text):
        return None
    from .principal_names import shadow_fold_text, strip_shadow_glyphs

    folded = strip_shadow_glyphs(shadow_fold_text(text)).upper()
    if len(folded) > len(text) \
            or not _BACKUP_WIRE_RE.fullmatch(folded):
        return None
    canonical = folded.replace("-", "").replace(" ", "") \
        .replace("\t", "")
    if len(canonical) != _BACKUP_CODE_LEN or not canonical.isalnum():
        return None
    return canonical


def record_enabled_or_none(record: Any) -> Optional[bool]:
    """Stored ``enabled`` flag: exactly True/False or None.

    ``"false"``/``1``/``["yes"]`` are malformed records, never
    truthiness-read as enabled (or as safely disabled).
    """
    if not isinstance(record, dict):
        return None
    enabled = record.get("enabled")
    if enabled is True or enabled is False:
        return enabled
    return None
