"""Actor judgement (actor check 2026-12-27, residual b 2026-12-28).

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
"""
from __future__ import annotations

import html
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
    from .grant_value import _split_secret
    from .redaction import contains_secret

    return any(
        contains_secret(copy) or _split_secret(copy)
        for copy in [text, *_decoded_copies(text)])


def judged_actor_or_none(value: Any) -> Optional[str]:
    """Bounded single-token actor, or None for garbage.

    Edge-punctuation / traversal / entity / encoded / $-device /
    wrapped-reserved and namespace spellings address beside the
    bare actor and refuse (principal identity-shape authority);
    secret-shaped actors never ride audit/IPC.
    """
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
    if not judged or _secret_shaped(judged):
        return ""
    return judged
