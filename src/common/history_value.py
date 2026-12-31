"""History record/presentation judgement (history-check-b 2026-12-28).

Single authority for the residual history faces: CLI health
history entries, ReAct action history, reflection score/journal
history, shell command history lines and the authorization-path
history token count.  Before this, each face re-judged (or did
not judge) its own shapes: a secret/future/garbage timestamp and
namespace/reserved/Windows/shadow-duplicate component names rode
CLI health history verbatim, ReAct ``action_history`` re-presented
secret action/input/observation raw while ``to_dict`` was judged,
reflection scores read -0.0/nan/1e308/True as history, the token
count crashed on evil containers and scanned 200k entries for
21s on the authorization path, and shell history presented
secret command lines the terminal face already masks.

Judgement delegates: reserved/namespace identity and shadow
folding to ``principal_names``, Windows stems to ``path_value``,
secret shapes to ``session_value`` + the grant separator-split
scan, shadow glyphs to ``org_value``, action input to
``trace_value``.  No second copy of any of those tables here.
Write faces refuse (None / caller raises); read faces clean
garbage rows out and bound the scan.  Stock bad rows are read
clean, never rewritten or deleted here.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import UTC_Z_SUFFIXES

import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.policy_value import CONTROL_FORMAT_CATEGORIES
from src.common.policy_value import JOINER_NEWLINE_TAB_CHARS
from src.common.policy_value import TRAILING_DOT_OR_SPACE

from .org_value import _shadow_text
from .path_value import _windows_alias_stem
from .principal_names import reserved_principal_identity, shadow_fold_text
from .session_value import secret_shaped_text

MAX_COMPONENTS = 256
MAX_COMPONENT_CHARS = 128
MAX_HISTORY_ROWS = 1000
MAX_TEXT_CHARS = 8192
MAX_TOKEN_ENTRIES = 10000
# A history timestamp may be a little ahead (clock skew between
# writers); years ahead is a fabricated/fresh-forever row.
MAX_FUTURE_SKEW = timedelta(days=7)

_BIDI_CONTROLS = frozenset(
    "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069")


def _secret(text: str) -> bool:
    if secret_shaped_text(text):
        return True
    from .grant_value import _split_secret
    return _split_secret(text)


def _shadow_glyph(text: str) -> bool:
    if _shadow_text(text):
        return True
    return any(
        ch in _BIDI_CONTROLS
        or unicodedata.category(ch) in ("Cs", "Zl", "Zp")
        or (unicodedata.category(ch) == "Zs" and ch != " ")
        for ch in text)


def history_text_or_none(value: Any,
                         cap: int = MAX_TEXT_CHARS) -> Optional[str]:
    """One history text: exact str, bounded, no shadow/secret."""
    if type(cap) is not int:
        return None
    if type(value) is not str or len(value) > cap:
        return None
    if any(unicodedata.category(ch) in CONTROL_FORMAT_CATEGORIES
           and ch not in JOINER_NEWLINE_TAB_CHARS
           for ch in value):
        return None
    if value and (_shadow_glyph(value) or _secret(value)):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def history_timestamp_or_none(value: Any) -> Optional[str]:
    """ISO history timestamp: parseable, not future-fabricated.

    Secret/garbage/far-future spellings read None; the canonical
    ISO spelling is stored so shadow spellings are one instant.
    """
    if type(value) is not str or not value or len(value) > 64:
        return None
    if _shadow_glyph(value) or _secret(value):
        return None
    text = value.strip()
    try:
        parsed = datetime.fromisoformat(
            text[:-1] + "+00:00" if text.endswith(UTC_Z_SUFFIXES)
            else text)
    except ValueError:
        return None
    now = datetime.now(timezone.utc)
    aware = parsed if parsed.tzinfo is not None else \
        parsed.replace(tzinfo=timezone.utc)
    if aware > now + MAX_FUTURE_SKEW:
        return None
    return parsed.isoformat()


def component_name_or_none(value: Any) -> Optional[str]:
    """One health component identity in a history row.

    Namespace/reserved/Windows-alias/encoded/secret/shadow names
    are a second identity beside the bare component; café and
    Chinese component names keep.
    """
    if type(value) is not str or not value \
            or len(value) > MAX_COMPONENT_CHARS:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or len(text) > MAX_COMPONENT_CHARS:
        return None
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           and ch not in JOINER_CHARS for ch in text):
        return None
    if _shadow_glyph(text) or _secret(text):
        return None
    if reserved_principal_identity(text) \
            or _windows_alias_stem(text.split(":", 1)[0]) \
            or text.endswith(TRAILING_DOT_OR_SPACE) \
            or "/" in text or "\\" in text or ".." in text:
        return None
    lowered = text.lower()
    if any(mark in lowered for mark in
           ("%2e", "%2f", "%3a", "%5c", "%00", "%20")):
        return None
    return text


def components_or_none(value: Any,
                       allowed_statuses: Any) -> Optional[dict]:
    """Health history components: bounded name -> known status.

    Shadow duplicates (db/DB/fullwidth) refuse the whole row:
    two spellings of one component carrying different statuses
    is a fabricated history, not two components.
    """
    if type(value) is not dict or len(value) > MAX_COMPONENTS:
        return None
    allowed = {s for s in allowed_statuses if type(s) is str} \
        if type(allowed_statuses) in (list, tuple, set, frozenset) else set() \
        if type(allowed_statuses) in (
            tuple, list, set, frozenset, dict) else set()
    out: dict = {}
    folded: set = set()
    for key, item in value.items():
        name = component_name_or_none(key)
        if name is None or type(item) is not str \
                or item not in allowed:
            return None
        fold = shadow_fold_text(name)
        if fold in folded:
            return None
        folded.add(fold)
        out[name] = item
    return out


def components_clean(value: Any, allowed_statuses: Any) -> dict:
    """Read face: judged components only, shadow first-wins."""
    if type(value) is not dict:
        return {}
    allowed = {s for s in allowed_statuses if type(s) is str} \
        if type(allowed_statuses) in (list, tuple, set, frozenset) else set() \
        if type(allowed_statuses) in (
            tuple, list, set, frozenset, dict) else set()
    out: dict = {}
    folded: set = set()
    for key in list(value)[:MAX_COMPONENTS * 4]:
        name = component_name_or_none(key)
        item = value.get(key)
        if name is None or type(item) is not str \
                or item not in allowed:
            continue
        fold = shadow_fold_text(name)
        if fold in folded:
            continue
        folded.add(fold)
        out[name] = item
        if len(out) >= MAX_COMPONENTS:
            break
    return out


def history_rows(value: Any) -> list:
    """Bounded exact-list history rows; garbage reads empty.

    Evil list subclasses never iterate: exact list/tuple only,
    newest ``MAX_HISTORY_ROWS`` rows are the judged window.
    """
    if type(value) not in (list, tuple):
        return []
    return list(value[-MAX_HISTORY_ROWS:])


def score_or_none(value: Any) -> Optional[float]:
    """One history score: finite real in [0, 1], -0.0 canonical.

    Bool/nan/inf/giant/out-of-range scores are fabricated
    history, never a verdict input.
    """
    number = _finite_number_or_none(value)
    if number is None or not 0.0 <= number <= 1.0:
        return None
    return number + 0.0


def action_history_row(step: Any, action_type: Any) -> Optional[dict]:
    """One judged ReAct action-history row, or None to skip.

    Same judgement as the step ``to_dict`` face (trace
    authority for input); secret/shadow action or observation
    text reads None, never verbatim.
    """
    step_type = getattr(step, "step_type", None)
    if step_type is not action_type:
        # Exact enum only: a tampered "action" string or evil-eq
        # lookalike never fabricates an action row.
        return None
    from .trace_value import judged_action_input
    return {
        "action": history_text_or_none(
            getattr(step, "action_name", None), MAX_COMPONENT_CHARS),
        "input": judged_action_input(
            getattr(step, "action_input", None)),
        "observation": history_text_or_none(
            getattr(step, "observation", None)),
    }


def history_token_count(value: Any,
                        estimate: Callable[[Any], int]) -> int:
    """Authorization-path history token count; never raises.

    Exact list/tuple only (a bare string is not its characters,
    a dict is not its keys), bounded newest-window scan, exact
    dict entries only so evil ``get`` hooks never run.  Raw text
    entries still count: prompt material is not dropped.
    """
    if type(value) not in (list, tuple):
        return 0
    total = 0
    for entry in value[-MAX_TOKEN_ENTRIES:]:
        if type(entry) is dict:
            content = entry.get("content")
        elif isinstance(entry, str):
            content = entry
        else:
            continue
        if isinstance(content, str):
            # Unbound base access: subclass hooks never run, but
            # tampered subclass text still counts as prompt
            # material instead of undercounting the quota.
            total += estimate(str.__getitem__(content, slice(None)))
    return total
