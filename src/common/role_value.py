"""Collaboration-role judgement (chief / lead / member).

Single authority for Bot identity role parsing.  Before this
module each surface compared raw strings: validate stripped
but did not casefold (``"Chief"`` rejected, and a stock row
with that spelling read back as the default member config),
``_is_chief_config`` bool()-ified ``is_chief`` so the string
``"false"`` granted the chief avatar to a member, and gateway
demotion / first-lead reads saw ``" Chief "`` as neither
chief nor lead.

Rules:
- Role words are strip + casefold normalized; the retired
  ``observer`` spelling reads as ``member`` (existing口径).
- Missing/blank reads the caller's default (``member`` for
  writes, ``None`` when unspecified must stay visible).
- Non-strings and unknown words are invalid (``None``),
  never str()-ified into a role.
- ``collaboration_role`` is the authority; ``is_chief`` is
  derived.  An explicit member/lead role wins over any
  ``is_chief`` flag.  Only a legacy config with no role at
  all may declare chief via a real boolean ``is_chief: true``
  (string/number flags never grant chief).

Residual shapes (role-check-b 2026-12-27):
- Shadow spellings (ZWSP/fullwidth/homoglyph/combining) are
  the same role, never a second identity beside it: a shadow
  chief was invisible to demotion, so two chiefs coexisted.
  Judgement folds via the one shadow-fold authority
  (``principal_names.shadow_fold_text``); stored text is
  never rewritten by the fold.
- Shadow keys are the same key: a shadow ``collaboration_
  role`` member key still wins over the legacy flag, and
  canonical duplicate keys conflict fail-closed.
- Exact ``str``/``dict`` only: evil subclass strip/get/eq
  hooks never fabricate a chief, and never crash judgement.
- Raw text is bounded before any fold/scan; a garbage
  ``default`` is never echoed back as a role.

Residual shapes (role-check-c 2026-12-28):
- PUA/unassigned glyphs are shadow spellings too: a PUA
  chief was invisible to demotion and a PUA owner in
  required_roles denied the owner.  Glyph stripping
  delegates to ``principal_names.strip_shadow_glyphs``.
- Separator/camelCase/PUA key spellings of the known
  identity keys are the same key; canonical + variant
  duplicates conflict fail-closed.

Residual shapes (role-check-h 2026-12-28):
- Wrapped/leet/dot-slash role words (【chief】/ch13f/c.hief)
  read unknown beside the shadow spelling that folded true
  (a wrapped chief invisible to demotion); shadow-word
  judgement delegates to the retention authority (1 folds
  to l there and to i beside it).  Namespace/wrapped/leet
  shadow keys (account:collaboration_role /
  【collaboration_role】 / c0llaboration_role) were ignored,
  so an explicit member let the legacy flag grant chief;
  namespace judgement delegates to compliance.

Residual shapes (role-check-e 2026-12-28):
- Encoded spellings are the same role/key too: an entity/
  percent/escape ``chief`` read invalid beside the shadow
  spelling that folded true (invisible to demotion), and an
  encoded ``collaboration_role`` key was ignored so an
  explicit member let the legacy flag grant chief.  Decoding
  delegates to ``protocol_value.decoded_identity_text``.
"""
from __future__ import annotations

from typing import Any, Optional

from .principal_names import shadow_fold_text, strip_shadow_glyphs
from .protocol_value import decoded_identity_text

COLLABORATION_ROLES = ("chief", "lead", "member")
_RETIRED_ROLES = {"observer": "member"}

#: Raw role text past this is garbage, not padding.
MAX_ROLE_RAW_CHARS = 4096


def _folded_word(value: Any) -> Optional[str]:
    """Shadow-folded role word, ``""`` blank, None invalid shape."""
    if type(value) is not str or len(value) > MAX_ROLE_RAW_CHARS:
        return None
    decoded = decoded_identity_text(value)
    return strip_shadow_glyphs(shadow_fold_text(decoded)).strip()


def parse_collaboration_role(
        value: Any, *, default: Optional[str] = "member",
) -> Optional[str]:
    """Normalized collaboration role, or None when invalid.

    ``None``/blank string reads ``default``; pass
    ``default=None`` to keep unspecified distinguishable
    from an explicit member.  A garbage default reads
    ``None``, never echoed as a role.
    """
    judged_default = None
    if default is not None:
        word = _folded_word(default)
        if word:
            word = _RETIRED_ROLES.get(word, word)
            judged_default = word if word in COLLABORATION_ROLES else None
    if value is None:
        return judged_default
    word = _folded_word(value)
    if word is None:
        return None
    if not word:
        # Whitespace-only is unspecified; pure-invisible text
        # (ZWSP and friends) is specified-but-invalid.
        return judged_default if not value.strip() else None
    word = _RETIRED_ROLES.get(word, word)
    if word in COLLABORATION_ROLES:
        return word
    # Role-check-h: wrapped/leet/dot-slash spellings are the
    # same role; spaced/encoded-residue text stays invalid.
    decoded = decoded_identity_text(value)
    if any(ch.isspace() for ch in decoded.strip()) \
            or any(ch in "%&" for ch in decoded):
        return None
    from .retention_value import shadow_word
    for shadow in (shadow_word(decoded),
                   shadow_word(decoded.replace("1", "i"))):
        shadow = _RETIRED_ROLES.get(shadow, shadow)
        if shadow in COLLABORATION_ROLES:
            return shadow
    return None


def collaboration_role_specified(value: Any) -> bool:
    """Whether a raw role value counts as explicitly specified.

    ``None`` and whitespace-only text are unspecified; anything
    else (containers, numbers, pure-invisible text, garbage
    words) is specified, so an invalid explicit role is never
    silently washed into a default chief.  Exact-type checks
    only -- evil ``__eq__`` hooks never run.
    """
    if value is None:
        return False
    return not (type(value) is str and not value.strip())


#: Known identity keys: separator/camelCase/PUA spellings are
#: the same key (role-check-c: an explicit member under
#: ``collaboration-role`` was ignored and the legacy flag
#: granted chief).  Unknown keys keep their folded spelling,
#: so unrelated separator keys never collide.
_KNOWN_KEYS = {
    "collaborationrole": "collaboration_role",
    "ischief": "is_chief",
    "identity": "identity",
    "advancedconfig": "advanced_config",
}


def _canonical_key(key: str) -> str:
    decoded = decoded_identity_text(key)
    folded = shadow_fold_text(decoded).strip()
    squashed = "".join(
        ch for ch in strip_shadow_glyphs(folded)
        if ch not in "-._/\\ \t@")
    known = _KNOWN_KEYS.get(squashed)
    if known is not None:
        return known
    # Role-check-h: namespace/wrapped/leet shadow spellings
    # of a known key are the same key (an explicit member
    # under account:collaboration_role was ignored and the
    # legacy flag granted chief).  Unknown keys keep their
    # folded spelling, so unrelated keys never collide.
    from .compliance_value import _namespace_rest
    rest = _namespace_rest(decoded.strip())
    if rest is not None and rest.strip():
        return _canonical_key(rest.strip())
    from .retention_value import shadow_word
    for shadow in (shadow_word(decoded),
                   shadow_word(decoded.replace("1", "i"))):
        known = _KNOWN_KEYS.get(shadow)
        if known is not None:
            return known
    return folded


def _canonical_fields(mapping: Any) -> Optional[dict]:
    """Exact-dict view keyed by shadow-folded exact-str keys.

    Returns None on canonical duplicate keys (conflicting
    spellings of one key fail closed) or non-exact shapes.
    """
    if type(mapping) is not dict:
        return None
    out = {}
    for key, item in dict.items(mapping):
        if type(key) is not str or len(key) > MAX_ROLE_RAW_CHARS:
            continue
        folded = _canonical_key(key)
        if not folded:
            continue
        if folded in out:
            return None
        out[folded] = item
    return out


def _identity_fields(config: Any) -> Optional[dict]:
    """Canonical identity fields, ``{}`` none, None conflict."""
    fields = _canonical_fields(config)
    if fields is None:
        return None
    if "identity" not in fields:
        return {}
    return _canonical_fields(fields["identity"])


def config_role_specified(config: Any) -> bool:
    """Whether a config explicitly specifies a collaboration
    role (shadow keys count; conflict counts as specified so
    it is never washed into a default chief)."""
    if config is None:
        return False  # no config at all: role unspecified
    identity = _identity_fields(config)
    if identity is None:
        return True
    return "collaboration_role" in identity and \
        collaboration_role_specified(identity["collaboration_role"])


def config_collaboration_role(config: Any) -> str:
    """Role declared by an advanced_config, ``""`` if none/invalid."""
    identity = _identity_fields(config)
    if not identity:
        return ""
    role = parse_collaboration_role(
        identity.get("collaboration_role"), default=None)
    return role or ""


def is_chief_config(config: Any) -> bool:
    """Whether an advanced_config declares the chief (CEO).

    Explicit role wins; the derived ``is_chief`` flag only
    counts for legacy configs carrying no role, and only as
    a real boolean True.
    """
    identity = _identity_fields(config)
    if identity is None:
        return False
    role = parse_collaboration_role(
        identity.get("collaboration_role"), default=None)
    if role is not None:
        return role == "chief"
    if "collaboration_role" in identity:
        return False  # explicit but invalid role: fail closed
    return identity.get("is_chief") is True


def bot_collaboration_role(bot: Any) -> str:
    """Role of a Bot row dict, ``""`` if none/invalid."""
    fields = _canonical_fields(bot)
    if not fields:
        return ""
    return config_collaboration_role(fields.get("advanced_config"))
