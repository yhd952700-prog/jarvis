"""Org shape judgement (org-check 2026-12-26).

Single authority for org node/assignment/version/template-pref
shapes.  Legacy rows are read fail-closed: ``is_lead='false'``
(text in an INTEGER column) was bool()-read as True, so a
non-lead rendered as the node lead; a garbage ``sort_order``
crashed the whole tree load; titles/labels were silently
truncated and newline-riding.  Text judgement delegates to
``profile_value`` (single-line authority); flags only accept
canonical True/1.
"""
from __future__ import annotations
from src.common.policy_value import JOINER_CHARS, finite_number_or_none

import re
import unicodedata
from typing import Any, Optional

from .path_value import _windows_alias_stem, mixed_homoglyph
from .principal_names import reserved_principal_identity, shadow_fold_text
from .profile_value import judge_single_line, profile_flag, single_line_for_prompt
from .session_value import secret_shaped_text
from src.common.policy_value import true_bool
from src.common.policy_value import nonnegative_count_or_zero as _nonnegative_count_or_zero
from src.common.policy_value import UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import SECRET_PREFIX_SEGMENTS
from src.common.distill_value import bare_email_text as _bare_email  # noqa: F401

_ENCODED_SHADOW = re.compile(r"%(?:2e|2f|3a|5c|00)", re.IGNORECASE)
_DOMAIN_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")


def _shadow_text(text: str) -> bool:
    """PUA/unassigned/enclosing/leading-mark/edge-joiner shadow."""
    if not text:
        return True
    if unicodedata.category(text[0]).startswith("M"):
        return True
    if text[0] in JOINER_CHARS or text[-1] in JOINER_CHARS:
        return True
    return any(
        unicodedata.category(ch) in UNASSIGNED_PRIVATE_MARK_CATEGORIES
        or 0x20D0 <= ord(ch) <= 0x20F0
        or 0xFE20 <= ord(ch) <= 0xFE2F
        for ch in text)


def _split_secret(text: str) -> bool:
    """Separator-split secret is the same secret (org-check-b)."""
    # Sender identity forms are not credentials: bare email
    # and "Name <email>" (inbox sender face, ci45).  A secret
    # label in the display name still judges below.
    if re.fullmatch(
            r"(?:[^<>@]{1,80}\s*)?"
            r"<[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}>"
            r"|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text.strip()) and not re.search(
                r"(?i)password|secret|token|api[_-]?key|credential",
                text):
        return False
    if secret_shaped_text(text):
        return True
    # ci50: compacting a whole filesystem path across segments
    # fabricated a labelled secret from benign topic segments
    # (pytest tmp .../test_wrong_token_does_not_free.../lease
    # refused as a lease directory). Separator-split secrets
    # are single tokens; a multi-segment path judges per
    # segment (callers already do), never compacted whole --
    # unless a segment itself is a secret-prefix fragment.
    if "/" in text and not any(
            segment.strip("._-").casefold() in SECRET_PREFIX_SEGMENTS
            for segment in text.split("/")):
        return False
    compact = "".join(
        ch for ch in text
        if ch not in "./|:_@#+=~% \t"
        and not unicodedata.category(ch).startswith("M"))
    return compact != text and secret_shaped_text(compact)


ORG_KINDS = (
    "company", "business_unit", "branch", "department", "team", "position",
)
SUBJECT_TYPES = ("employee", "human")
MAX_TITLE = 120
MAX_LABEL = 200
MAX_NAME = 200
MAX_DESCRIPTION = 2000


def org_flag(value: Any) -> bool:
    """is_lead/is_primary/hidden: only canonical True/1 is on."""
    return profile_flag(value)


def org_sort_order(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, -1000000, 1000000)


org_seq = _nonnegative_count_or_zero  # sole authority (ci-other-cluster-b13)


def org_epoch(value: Any) -> float:
    result = finite_number_or_none(value)
    if result is None or result < 0 or result > 4102444800:
        return 0.0
    return result + 0.0


def _enum_value(value: Any, allowed: tuple, fallback: str) -> str:
    # Shadow spelling reads the true enum (org-check-b):
    # fullwidth team read department, fullwidth human read
    # employee; evil str hooks never run.  Wrapped/leet
    # spelling ([team] / t34m / hum4n) and separator spelling
    # (business-unit) read the fallback (org-check-c); shadow
    # word delegates to retention, garbage still falls back.
    if type(value) is not str or len(value) > 128:
        return fallback
    kind = "".join(shadow_fold_text(value).split())
    if kind in allowed:
        return kind
    from .retention_value import shadow_word
    # 1-as-i leet (pos1tion / bus1ness_unit) read the
    # fallback beside the 1-as-l spelling shadow_word folds
    # (org-check-d; mascot _leet_reserved shape).
    folded = {shadow_word(value),
              shadow_word(value.replace("1", "i"))}
    for word in allowed:
        if shadow_word(word) in folded:
            return word
    return fallback


def org_kind(value: Any) -> str:
    return _enum_value(value, ORG_KINDS, "department")


def org_subject_type(value: Any) -> str:
    return _enum_value(value, SUBJECT_TYPES, "employee")


def org_id(value: Any) -> str:
    """Legacy id cell: bounded single-token string or "".

    Namespace/reserved/Windows-alias/encoded/shadow spellings
    posed as a second org identity beside the bare one
    (org-check-b); judgement delegates to the principal/path/
    session authorities.  Fullwidth canonicalises to the one
    identity; cafe/Chinese/model-colon ids keep.  Synonym/
    non-ASCII namespace, leet-reserved, wrapped and variant-
    separator spellings and labelled bank/pin ids rode beside
    the bare identity (org-check-c); identity shape delegates
    to grant, labelled text to mascot, bare email keeps.
    """
    if type(value) is not str or len(value) > 264:
        return ""
    judged = judge_single_line(
        unicodedata.normalize("NFKC", value), 200)
    if not judged or any(ch.isspace() for ch in judged):
        return ""
    from .grant_value import _identity_shape_refused
    from .mascot_value import (
        _labelled_bad_text, _synonym_namespace_refused)
    if "/" in judged or "\\" in judged or judged.endswith(".") \
            or _ENCODED_SHADOW.search(judged) \
            or reserved_principal_identity(judged) \
            or _windows_alias_stem(judged) \
            or _shadow_text(judged) or mixed_homoglyph(judged) \
            or _identity_shape_refused(judged) \
            or _synonym_namespace_refused(judged) \
            or _labelled_bad_text(judged) \
            or (not _bare_email(judged)
                and _split_secret(judged)):
        return ""
    return judged


def org_text(value: Any, cap: int) -> str:
    """Legacy stored text -> one safe capped line."""
    return single_line_for_prompt(value, cap)


def _org_write_text(value: Any, cap: int) -> Optional[str]:
    # Labelled bank/pin/PII rode title/label (org-check-c);
    # judgement delegates to mascot, bare email/prose keep.
    if type(value) is not str:
        return None
    judged = judge_single_line(value, cap)
    if judged is None:
        return None
    from .mascot_value import _labelled_bad_text
    if _shadow_text(judged) or _labelled_bad_text(judged) \
            or (not _bare_email(judged)
                and _split_secret(judged)):
        return None
    return judged


def org_title_or_none(value: Any) -> Optional[str]:
    return _org_write_text(value, MAX_TITLE)


def org_label_or_none(value: Any) -> Optional[str]:
    return _org_write_text(value, MAX_LABEL)


def org_capacity(value: Any) -> float:
    """Member capacity pct: finite true number in [0, 1000]."""
    if type(value) not in (int, float):
        raise ValueError("capacity_pct must be a finite number")
    result = finite_number_or_none(value)
    if result is None or result < 0 or result > 1000:
        raise ValueError("capacity_pct out of range")
    return result + 0.0


def org_domain_input(value: Any) -> Optional[str]:
    """Domain text crossing to the core: canonical domain.

    Namespace/port/path/secret/shadow spellings rode to the
    core beside the real domain (org-check-b); case/fullwidth/
    trailing-dot spellings canonicalise to the one domain.
    """
    if type(value) is not str or len(value) > 317:
        return None
    judged = judge_single_line(
        unicodedata.normalize("NFKC", value.strip()), 253)
    if not judged or _shadow_text(judged) \
            or mixed_homoglyph(judged) or _split_secret(judged):
        return None
    domain = judged.rstrip(".").casefold()
    if not domain or len(domain) > 253 or ".." in domain:
        return None
    labels = domain.split(".")
    if any(not _DOMAIN_LABEL.match(label) for label in labels):
        return None
    if _windows_alias_stem(domain):
        return None
    return domain


def org_domain_raw_input(value: Any) -> Optional[str]:
    """Raw domain for the upstream normalize judgement (ci36).

    ``org_domain_input`` canonicalises (trailing dot folded,
    leading ``@`` refused), which silently overrode the Rakazo
    core contract: normalize drops one leading ``@`` and
    refuses a trailing dot.  This face only safety-screens
    (shadow/homoglyph/secret, single line, bounded) and folds
    fullwidth spelling to the one domain; the ``@``/trailing
    dot/hostname judgement stays with the TS core.
    """
    if type(value) is not str or len(value) > 317:
        return None
    judged = judge_single_line(value, 253)
    if not judged or any(ch.isspace() for ch in judged):
        return None
    folded = unicodedata.normalize("NFKC", judged)
    if _shadow_text(folded) or mixed_homoglyph(folded) \
            or _split_secret(folded):
        return None
    return folded


def org_email_input(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 384:
        return None
    judged = judge_single_line(
        unicodedata.normalize("NFKC", value.strip()), 320)
    # Bare email read secret-shaped and refused whole
    # (org-check-c); labelled local part still refuses via
    # mascot, domain judgement stays with org_domain_input.
    if not judged or judged.count("@") != 1 \
            or any(ch.isspace() for ch in judged) \
            or _shadow_text(judged):
        return None
    local, _, domain = judged.partition("@")
    from .grant_value import _identity_shape_refused
    from .mascot_value import _labelled_bad_text
    # Wrapped/variant-separator local (【alice】 / alice。bob)
    # posed beside the bare identity while org_id refused
    # the same spellings (org-check-d); shape delegates to
    # grant, o'brien/alice+tag keep.
    if not local or len(local) > 64 or ":" in local \
            or _identity_shape_refused(local) \
            or local.startswith(".") or local.endswith(".") \
            or ".." in local or reserved_principal_identity(local) \
            or _labelled_bad_text(local) \
            or _split_secret(local):
        return None
    judged_domain = org_domain_input(domain)
    if judged_domain is None:
        return None
    return local + "@" + judged_domain


def org_space_input(value: Any) -> str:
    """Space id text; garbage reads unbound, never repr-riding."""
    return org_id(value)


def org_domain_list(value: Any) -> Optional[list]:
    """Allowlist: bare string is one domain; garbage reads None.

    Shadow duplicates are one entry; evil containers refuse.
    """
    if type(value) is str:
        judged = org_domain_input(value)
        return [judged] if judged else None
    if type(value) not in (list, tuple) or len(value) > 100:
        return None
    result = []
    for item in value:
        judged = org_domain_input(item)
        if judged is None:
            return None
        if judged not in result:
            result.append(judged)
    return result


def org_matches(result: Any) -> bool:
    """Core match verdict: only canonical True matches."""
    # Evil dict subclass get() crashed the verdict
    # (org-check-d); only a canonical dict matches.
    return type(result) is dict and result.get("matches") is True


org_cli_flag = true_bool  # sole authority (ci-other-cluster-a18)
