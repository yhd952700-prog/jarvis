"""Actor judgement (actor check 2026-12-27, residuals b/c 2026-12-28).

Single authority for actor identity on residual faces beyond the
principal surfaces: protected-path human bypass, world-interface
actor kind, dual-engine gate identity, usage grouping names.
Delegates token judgement to ``shell_value``, identity shape to
``principal_names``, split-secret to ``grant_value`` and identity
text to ``identity_value``; never str()-ifies garbage (a
``__str__`` returning "human" must not bypass, a container repr
must not echo or ride into reports/IPC).

Residual b: an evil ``str`` subclass whose ``__eq__`` answers
True posed as a world actor, secret/bidi identity text rode
usage grouping, and edge/traversal/namespace actor spellings
rode beside the bare actor.  A request-claimed actor is never
trusted here -- callers judge their own construction-time actor.

Residual c: filler/format glyphs, ideographic-dot/unicode-dash/
fullwidth spellings, quoted-printable secret/identity, named
entity and injection separators, unicode-space wrapping and
the replacement character rode judged actor, usage identity
text and the cloud actor beside the bare actor.  Filler
judgement delegates to ``path_value``, named-entity judgement
to ``grant_value`` and QP-secret judgement to
``distill_value``; no second copy of those tables here.

Residual d: variant-punctuation/wrapped/namespace-synonym
spellings, IPA/small-caps/Cyrillic homoglyphs mixed with
ASCII, combining overlay marks and synonym/leet secret
labels rode judged actor and usage identity text beside the
bare actor while principal/catalog/compliance faces already
refused them.  Judgement delegates to those authorities
(catalog variant, path homoglyph, principal edge/overlay/
reserved, compliance joined-secret, privacy plaintext
field); no second copy of those tables here.

Residual f (takeover of stopped e): synonym/non-ASCII
namespace and leet-reserved spellings posed as second
actors, bank/pin/PII labelled values rode judged actor and
usage identity text, and a bare email identity was refused
as secret-shaped while mascot/grant/principal faces already
judged all three.  Judgement delegates to the mascot
labelled/namespace/leet-reserved, grant identity-shape and
approval bare-email authorities; no second copy here.
"""
from __future__ import annotations

import html
import re
import unicodedata
from typing import Any, Optional
from urllib.parse import unquote

from .shell_value import actor_or_none, is_human_actor

WORLD_ACTORS = ("human", "autonomous")


def _decoded_copies(text: str) -> list:
    copies = []
    current = text
    for _ in range(3):
        decoded = unquote(html.unescape(current))
        if decoded == current:
            break
        copies.append(decoded)
        current = decoded
    return copies


def _secret_shaped(text: str) -> bool:
    from .approval_value import _bare_email
    from .compliance_value import _contains_secret_joined
    from .distill_value import secret_shaped
    from .grant_value import _split_secret
    from .mascot_value import _labelled_bad_text
    from .privacy_value import _is_plaintext_field
    from .redaction import contains_secret

    # Bare email is an identity, not a credential
    # (actor-check-f; principal keep list, mascot parity);
    # labelled email still judges below.
    if _bare_email(text):
        return False
    # Bank/pin/PII labelled values and dot/slash/leet label
    # spellings (bank_account-<digits> / my pin is 1234 /
    # magic.link.<value> / passw0rd) rode judged actor and
    # usage identity text while the mascot face already
    # refused them; judgement delegates to that authority.
    # Spaced leet labels (magic_1ink <value> / credit sc0re
    # 750) fold only the label tokens, the value token keeps
    # its digits (member-check-l shape); numbered identities
    # (key1) and prose (pin count is 3) keep.
    if not re.fullmatch(r"[A-Za-z]+[0-9]", text):
        if _labelled_bad_text(text):
            return True
        tokens = text.split()
        if len(tokens) >= 2:
            from .retention_value import _LEET_WORD
            for one in ("l", "i"):
                folded = [
                    token.translate(_LEET_WORD).replace("l", one, 1)
                    if one == "i" else token.translate(_LEET_WORD)
                    for token in tokens[:-1]]
                copy = " ".join(folded + [tokens[-1]])
                if copy != text and _labelled_bad_text(copy):
                    return True

    # distill authority also judges the quoted-printable
    # spelling (=73k-... / sk=2D...) that rode actor faces
    # beside the entity/percent spellings (actor-check-c).
    # Synonym/leet labels (magic_link / p@ssword <value>,
    # actor-check-d) judge via the compliance joined-secret
    # authority; hyphen/spaced label spellings (magic-link /
    # magic link <value>) via the privacy plaintext-field
    # authority, as on the principal face.  password manager
    # / token count is 3 keep.
    if secret_shaped(text) or _contains_secret_joined(text) or any(
            contains_secret(copy) or _split_secret(copy)
            for copy in [text, *_decoded_copies(text)]):
        return True
    words = [word.strip(":=,;[]()<>\"'`") for word in text.split()]
    for i in range(len(words) - 1):
        # A labelled value carries a digit; topic prose
        # (bank account explained / credit score explained)
        # is not a credential (actor-check-f).
        if len(words[i + 1]) < 4 or not any(
                ch.isdigit() for ch in words[i + 1]) and not (
                i + 2 < len(words)
                and any(ch.isdigit() for ch in words[i + 2])):
            continue
        joined = words[i].replace("-", "_")
        if ("_" in joined and _is_plaintext_field(joined)) \
                or (i + 2 < len(words)
                    and len(words[i + 2]) >= 4
                    and _is_plaintext_field(
                        words[i] + "_" + words[i + 1])):
            return True
    return False


# Ideographic dot / middle dots / unicode dashes and injection
# separators address beside the bare actor (actor-check-c):
# alice\u3002bob, alice\u2010bob and alice;bob grouped and
# audited as second actors while alice.bob / mary-ann keep.
# The replacement character is never an actor glyph.
_SHADOW_SEPARATORS = frozenset(
    "\u3002\u00b7\u30fb\u2010\u2011\u2012\u2013\u2014\u2015"
    "\u2212\ufe58\ufe63;|,?#\ufffd")

_QP_SHADOW = re.compile(r"=[0-9A-Fa-f]{2}")


def _shadow_text(text: str) -> bool:
    """Filler/entity/QP/separator shadow spelling of an actor."""
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _named_entity_shadow
    from .path_value import filler_or_noncharacter, mixed_homoglyph
    from .principal_names import (
        identity_edge_refused, overlay_mark_refused,
        reserved_principal_identity)

    # Variant punctuation / wrapped / namespace-synonym /
    # homoglyph / overlay spellings (actor-check-d:
    # alice\u2022bob, [alice], subject:alice, \u0251lice,
    # a\u0336lice) are second actors beside the bare name;
    # judgement delegates to the catalog/path/principal
    # authorities.  Spaced display text keeps its typography
    # (edge/reserved judge single tokens only).
    if filler_or_noncharacter(text) or _named_entity_shadow(text) \
            or _encoded_variant_refused(text) \
            or mixed_homoglyph(text) or overlay_mark_refused(text):
        return True
    # Synonym namespace (account:/worker:/4ccount:alice),
    # non-ASCII namespace (human/role + CJK/emoji + alice)
    # and leet reserved (nu11/gl0bal_legacy) spellings posed
    # beside the bare actor while mascot/grant faces already
    # refused them (actor-check-f); judgement delegates to
    # those authorities.  read:docs/llama3:8b/café and
    # ordinary non-ASCII names (alice + CJK + bob) keep.
    from .mascot_value import (
        _leet_reserved, _synonym_namespace_refused)
    if _synonym_namespace_refused(text) or _leet_reserved(text):
        return True
    if not text.isascii():
        from .grant_value import _identity_shape_refused
        if _identity_shape_refused(text):
            return True
    if " " not in text and (identity_edge_refused(text)
                            or reserved_principal_identity(text)):
        return True
    if _QP_SHADOW.search(text):
        # Quoted-printable identity (=61lice / alice=26bob) is
        # a second spelling; a bare equals (a=b) keeps.
        return True
    for ch in text:
        if ch in _SHADOW_SEPARATORS:
            return True
        # Format/control/surrogate/private-use/unassigned and
        # variation-selector glyphs are invisible padding
        # beside the bare actor (Cf already refused on the
        # identity-text face; judged actor missed them).
        if unicodedata.category(ch) in (
                "Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") \
                or ch == "\u034f" \
                or 0xFE00 <= ord(ch) <= 0xFE0F \
                or 0xE0100 <= ord(ch) <= 0xE01EF:
            return True
    return False


def judged_actor_or_none(value: Any) -> Optional[str]:
    """Bounded single-token actor, or None for garbage.

    Edge-punctuation / traversal / entity / encoded / $-device /
    wrapped-reserved and namespace spellings address beside the
    bare actor and refuse (principal identity-shape authority);
    secret-shaped actors never ride audit/IPC.
    """
    if type(value) is str:
        # Only OWS (space/tab) wrapping reads the bare actor;
        # NBSP/ideographic-space wrapping was a shadow spelling
        # reading the true actor (actor-check-c).
        core = str.__str__(value).strip(" \t")
        if core[:1].isspace() or core[-1:].isspace():
            return None
    actor = actor_or_none(value)
    if actor is None:
        return None
    from .principal_names import (
        identity_shape_refused, reserved_principal_identity)

    if identity_shape_refused(actor) \
            or reserved_principal_identity(actor) \
            or actor.casefold() in ("null", "none", "undefined") \
            or actor[0] in "._-(!" or actor[-1] in ".,;:!)" \
            or ".." in actor or "::" in actor \
            or unicodedata.normalize("NFKC", actor) != actor \
            or _shadow_text(actor) \
            or _secret_shaped(actor):
        return None
    return actor


def actor_is_human(value: Any) -> bool:
    """Only a real "human" string bypasses; fake __str__ never does."""
    return judged_actor_or_none(value) is not None \
        and is_human_actor(value)


def world_actor_or_none(value: Any) -> Optional[str]:
    """World-interface actor kind: exact human/autonomous only.

    Exact type: an evil ``str`` subclass whose ``__eq__``
    answers True is not a world actor (actor-check-b).
    """
    if type(value) is str and value in WORLD_ACTORS:
        return value
    return None


def identity_text_or_empty(value: Any, max_chars: int = 256) -> str:
    """Bounded single-line identity text; garbage reads empty.

    Delegates folding/secret judgement to ``identity_value``
    (fullwidth is the same identity, café/CJK keep); split or
    encoded secret and bidi/format glyphs read empty instead of
    riding usage grouping (actor-check-b).
    """
    if type(max_chars) is not int or not 1 <= max_chars <= 4096:
        max_chars = 256
    if type(value) is not str or len(value) > max_chars * 8 + 4096:
        return ""
    raw = str.__str__(value)
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
           and ch not in ("\u200c", "\u200d") for ch in raw):
        return ""
    from .identity_value import _judged_folded

    judged = _judged_folded(raw, max_chars)
    if not judged or _shadow_text(judged) or _secret_shaped(judged):
        return ""
    return judged
