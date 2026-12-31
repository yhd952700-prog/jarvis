"""Capability-grant shape judgement (capability check 2026-12-26).

Single authority for what may shape a capability grant across the
capability registry, sovereignty approval grants, and knowledge
export grants (``shell_value`` owns host-command grants;
``permission_value`` / ``identity_value`` own their faces -- this
module delegates token/list/text judgement to ``shell_value``).

Before this, each grant face read its own inputs loosely: a retired
capability still passed its scope check when named by exact
version, re-registering a capability silently widened its scope
and left stale owner/tag indexes, bare-string tags/actions were
split into characters, ``allow_wildcard="false"`` opened an
all-targets sovereignty grant, a hand-built grant object opened a
delegation window, list identities were stored as their repr, and
a stored export grant with a garbage scope read as
``knowledge_all`` at export time.  Write faces refuse (None /
caller raises); read faces clean garbage to empty/inactive and
never match a real grant.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_IDS

from src.common.principal_names import RESERVED_IDENTITY_PREFIXES
from .enum_value import canonical_enum_or_none

from typing import Any, FrozenSet, List, Optional, Tuple

from .shell_value import (
    description_or_none as _shell_description_or_none,
    metadata_or_none as _shell_metadata_or_none,
    string_list_or_none,
    token_or_none as _shell_token_or_none)
from src.common.policy_value import is_noncharacter
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import judged_cap_or_none as _judged_cap_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import JOINER_NEWLINE_TAB_CHARS
true_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)
_judged_cap = _judged_cap_or_none  # sole authority: policy_value.judged_cap_or_none (ci-other-cluster-a20)

MAX_TOKEN_CHARS = 256
MAX_TEXT_CHARS = 2000
# Ceilings for caller-supplied caps (check c): an evil/huge/inf cap
# silently widened every bound below it.
MAX_SINGLE_LINE_CHARS = 8192
MAX_TOKEN_CAP_CHARS = 4096
MAX_TEXT_CAP_CHARS = 64 * 1024 * 1024
MAX_EPOCH = 253402300799.0  # 9999-12-31 UTC (timestamp_value)
MAX_TTL_CAP_SECONDS = 365 * 86400.0 * 1000.0  # duration-ms face
MAX_DAYS_CAP = 3650
MAX_ITEMS = 128
MAX_CAPABILITIES = 10000
MAX_GRANTS = 10000

__all__ = [
    "MAX_CAPABILITIES", "MAX_GRANTS", "actions_or_none",
    "audit_text_or_none", "days_or_none", "enum_value_or_none",
    "finite_epoch_or_none",
    "description_text_or_none", "metadata_or_none",
    "single_line_or_none", "string_items_or_none",
    "principal_token_or_none", "string_set_or_none", "text_or_none",
    "token_or_none", "true_flag", "ttl_or_none",
]


def _invisible(ch: str) -> bool:
    """Format/line-separator invisibles that split one visual
    identity into shadow spellings (check d): Cf, Zl/Zp, CGJ and
    variation selectors (Mn, so category checks alone miss them).
    """
    import unicodedata

    return unicodedata.category(ch) in FORMAT_SEPARATOR_CATEGORIES \
        or ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f" \
        or "\U000e0100" <= ch <= "\U000e01ef"


_noncharacter = is_noncharacter


def _bad_line_text(text: str) -> bool:
    from .session_value import secret_shaped_text

    return secret_shaped_text(text) or any(
        _invisible(ch) or _noncharacter(ch) for ch in text)


def _has_substance(text: str) -> bool:
    """Visible substance: a letter/number/symbol, or the exact
    wildcard.  Pure punctuation / pure combining marks are a
    shadow identity with nothing to read (check e)."""
    import unicodedata

    return text == "*" or any(
        unicodedata.category(ch)[0] in "LNS" for ch in text)


def _canonical_line(text: str) -> str:
    """One spelling for a single-line identity (check e): NFC,
    every Zs space folds to a plain space, runs collapse -- an
    NBSP / ideographic-space / double-space spelling is the same
    name/target, never a second grant row."""
    import unicodedata

    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", text))
    # Only plain-space runs collapse: Zl/Zp stay in place for the
    # invisible check below to refuse (check d), never folded.
    import re

    return re.sub(" +", " ", folded).strip(" ")


def single_line_or_none(value: Any,
                        max_chars: int = 512) -> Optional[str]:
    """Bounded single-line text (targets, document ids), or None."""
    cap = _judged_cap(max_chars, MAX_SINGLE_LINE_CHARS)
    if cap is None or type(value) is not str or len(value) > cap + 4096:
        return None
    text = _canonical_line(value)
    if not text or len(text) > cap or not _has_substance(text):
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    if _bad_line_text(text):
        return None
    return text


def text_or_none(value: Any, max_chars: int = MAX_TEXT_CHARS,
                 *, allow_empty: bool = True) -> Optional[str]:
    """Bounded free text (name/description/reason/note), or None."""
    cap = _judged_cap(max_chars, MAX_TEXT_CAP_CHARS)
    if cap is None or type(allow_empty) is not bool:
        return None
    if value is None:
        return "" if allow_empty is True else None
    if type(value) is not str or len(value) > cap \
            or "\x00" in value \
            or any(_noncharacter(ch) for ch in value) \
            or any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    if allow_empty is not True and not value.strip():
        return None
    return value


def audit_text_or_none(value: Any, max_chars: int = MAX_TEXT_CHARS,
                       *, allow_empty: bool = True) -> Optional[str]:
    """Display/audit free text (name-adjacent description, grant
    reason, export note): bounded text that is secret-shaped or
    carries bidi/format invisibles is garbage, never stored or
    read back onto a screen or audit record (check d).  Plain
    ``text_or_none`` stays raw for owner content (diff text);
    ZWNJ/ZWJ keep their legitimate joining use, emoji variation
    selectors stay legal in prose.
    """
    judged = text_or_none(value, max_chars, allow_empty=allow_empty)
    if judged is None:
        return None
    # ci49: audit prose mentioning an id field
    # (api_key_id: abc123) is not a credential; actual
    # secret values / split / synonym assignments refuse.
    from .grant_value import _split_secret
    from .payload_value import secret_text
    from .redaction import contains_secret

    if contains_secret(judged) or _split_secret(judged) \
            or secret_text(judged):
        return None
    import unicodedata

    for ch in judged:
        if ch in JOINER_NEWLINE_TAB_CHARS:
            continue
        if ord(ch) < 0x20 or ord(ch) == 0x7f or ch == "\u034f" \
                or _noncharacter(ch) \
                or unicodedata.category(ch) in FORMAT_SEPARATOR_CATEGORIES:
            return None
    return judged


def enum_value_or_none(value: Any,
                       allowed: Tuple[str, ...]) -> Optional[str]:
    """Exact enum value (member or its string), or None.

    No case-folding: ``"l7"`` / ``"ACTIVE"`` are garbage, not a
    scope/status the caller may stumble into.
    """
    return canonical_enum_or_none(value, allowed)


def actions_or_none(value: Any) -> Optional[FrozenSet[str]]:
    """Granted action names: bare string is ONE action, garbage None."""
    if type(value) in (set, frozenset):
        if len(value) > MAX_ITEMS:
            return None
        value = list(value)
    elif type(value) in (list, tuple):
        if len(value) > MAX_ITEMS:
            return None
        value = list(value)
    elif type(value) is not str:
        return None
    items_raw = [value] if type(value) is str else value
    if any(type(item) is not str for item in items_raw):
        return None
    items = string_list_or_none(
        value, max_items=MAX_ITEMS, max_chars=MAX_TOKEN_CHARS)
    if items is None:
        return None
    judged = [token_or_none(item, MAX_TOKEN_CHARS) for item in items]
    if any(item is None for item in judged):
        return None
    return frozenset(judged)


def string_set_or_none(value: Any) -> Optional[FrozenSet[str]]:
    return actions_or_none(value)


def string_items_or_none(value: Any) -> Optional[List[str]]:
    items = actions_or_none(value)
    return sorted(items) if items is not None else None


def finite_epoch_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    from .timestamp_value import judged_finite_number

    number = judged_finite_number(value)
    if number is None or not 0.0 <= number <= MAX_EPOCH:
        return None
    return number + 0.0 if number else 0.0


def ttl_or_none(value: Any, max_seconds: float) -> Optional[float]:
    """Grant TTL: finite number in (0, max]; bool/string refused."""
    if type(max_seconds) not in (int, float):
        return None
    from .timestamp_value import judged_finite_number

    cap = judged_finite_number(max_seconds)
    if cap is None or not 0 < cap <= MAX_TTL_CAP_SECONDS:
        return None
    if type(value) not in (int, float):
        return None
    number = judged_finite_number(value)
    if number is None or number <= 0 or number > cap:
        return None
    return number


def days_or_none(value: Any, max_days: int = 3650) -> Optional[int]:
    """Whole-day expiry: strict int in [1, max]; bool/float refused."""
    cap = _judged_cap(max_days, MAX_DAYS_CAP)
    if cap is None or type(value) is not int:
        return None
    return value if 1 <= value <= cap else None


def token_or_none(value: Any,
                  max_chars: int = 128) -> Optional[str]:
    """Exact-text token: subclass hooks never run (check b)."""
    cap = _judged_cap(max_chars, MAX_TOKEN_CAP_CHARS)
    if cap is None or type(value) is not str or len(value) > cap + 4096:
        return None
    import unicodedata

    # One spelling (check e): NFKC folds fullwidth and NFD
    # spellings onto the identity they read as, so a shadow
    # spelling can never register/lookup as a second capability,
    # owner, principal or action.
    judged = _shell_token_or_none(
        unicodedata.normalize("NFKC", value), cap)
    if judged is None or _bad_line_text(judged) \
            or not _has_substance(judged):
        return None
    from .principal_names import shadow_fold_text

    squashed = "".join(shadow_fold_text(judged).split()).casefold()
    if squashed.startswith(RESERVED_IDENTITY_PREFIXES) \
            or squashed in RESERVED_SPACE_IDS:
        return None
    return judged


def principal_token_or_none(value: Any,
                            max_chars: int = 128) -> Optional[str]:
    """Principal-face token: plain, or canonical ``human:<principal>``.

    ``token_or_none`` refuses reserved prefixes so a capability /
    owner / action name can never shadow a principal namespace.
    Principal faces themselves, however, legitimately carry the
    human identity id, whose canonical spelling IS
    ``human:<principal>`` -- refusing it there made every
    sovereignty grant unissuable.  Only the exact lowercase prefix
    with a plain-token remainder is accepted: nested prefixes,
    ``role:``/``principal:`` spellings and shadow folds stay
    refused (the remainder must pass ``token_or_none`` itself).
    """
    judged = token_or_none(value, max_chars)
    if judged is not None:
        return judged
    if type(value) is not str:
        return None
    import unicodedata

    text = unicodedata.normalize("NFKC", value).strip()
    if not text.startswith("human:") or len(text) > max_chars:
        return None
    rest = token_or_none(text[len("human:"):], max_chars)
    if rest is None or rest != text[len("human:"):]:
        return None
    return text


def description_text_or_none(value: Any) -> Optional[str]:
    if value is not None and type(value) is not str:
        return None
    judged = _shell_description_or_none(value)
    if judged is None:
        return None
    # Display text: secret/bidi descriptions never ride (check d).
    return audit_text_or_none(judged, MAX_TEXT_CAP_CHARS)


def metadata_or_none(value: Any) -> Optional[dict]:
    """Bounded exact metadata: secret keys drop at any depth,
    subclass hooks never run, huge text never rides (check b)."""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 64:
        return None
    from .log_value import judged_jsonable, prune_judged_none

    cleaned = judged_jsonable(value)
    if type(cleaned) is not dict:
        return None
    # ci-cluster-shard21: a split-secret/labelled value was
    # nulled by judged_jsonable before _clean below could
    # refuse it, so {"note": SPLIT} read {"note": None}
    # instead of refusing whole (capability-check-e).
    # Secret keys still drop ({SPLIT: "x"} == {}); only a
    # judged-to-None value refuses.
    if prune_judged_none(value, cleaned) != cleaned:
        return None

    def _bound(node):
        if type(node) is float and node == 0:
            return 0.0
        if type(node) is str:
            return node[:4096]
        if type(node) is list:
            return [_bound(item) for item in node]
        if type(node) is dict:
            return {k: _bound(v) for k, v in node.items()}
        return node

    bounded = _shell_metadata_or_none(_bound(cleaned))
    if bounded is None:
        return None

    def _clean(node) -> bool:
        # Bidi/invisible metadata text never rides the registry
        # presentation (check d); secret values already drop in
        # the shell judgement above.
        if type(node) is str:
            from .session_value import secret_shaped_text

            return not secret_shaped_text(node) and not any(
                _invisible(ch) or _noncharacter(ch) for ch in node)
        if type(node) is list:
            return all(_clean(item) for item in node)
        if type(node) is dict:
            return all(type(k) is str and _clean(k) and _clean(v)
                       for k, v in node.items())
        return True

    return bounded if _clean(bounded) else None
