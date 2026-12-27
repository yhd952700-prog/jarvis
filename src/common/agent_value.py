"""Agent binding/registry shape judgement sole authority (agent-check).

Agent-scoped bindings and the authoritative agent registry read
caller/mutated shapes: a container principal used to become the
memory tag ``agent:['alice']`` (repr identity, isolation by repr),
a bare-string capability list character-split into one-letter
capabilities, a list ``risk_level`` rode past the HIGH/CRITICAL
sovereignty condition, ``is_allowed`` returned the truthy string
``"false"``, garbage token counts were ``int()``-coerced into the
quota estimate, and the registry ``str()``-ified any object whose
``__str__`` said ``jarvis`` while a checker returning ``"false"``
let a ghost agent through.  Principal naming delegates to
``principal_names``, scope names to ``identity_value``, single-line
text to ``profile_value``; this module only judges agent shapes.
Write faces refuse (``None`` -> caller raises), read faces fail
closed -- never str()-ified, never character-split.
"""
from __future__ import annotations

from typing import Any, List, Optional, Set, Tuple

from src.common.identity_value import scope_name_or_none
from src.common.principal_names import principal_or_none
from src.common.profile_value import judge_single_line

#: Bot ids are ``bot-<12hex>`` / ``jarvis``; migrated legacy ids are
#: short too.  The bound only refuses abuse/garbage.
MAX_AGENT_ID_CHARS = 256
MAX_SPACE_ID_CHARS = 256
MAX_KEY_CHARS = 512
MAX_ENTRY_CHARS = 256
MAX_ENTRIES = 256
#: A real turn is far below this; above it the count is garbage and
#: the cost side is omitted (unknown), never fabricated.
MAX_TOKEN_COUNT = 100_000_000

RISK_NAMES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
MEMORY_TIER_NAMES = ("short_term", "mid_term", "long_term", "persistent")
MEMORY_SCOPE_NAMES = tuple(f"L{i}" for i in range(8))


def agent_id_or_none(value: Any) -> Optional[str]:
    """Judged agent id: a bounded single-line string, or None.

    Strings only -- an object whose ``__str__`` returns ``jarvis``
    is not the jarvis agent.
    """
    judged = judge_single_line(value, MAX_AGENT_ID_CHARS)
    return judged or None


def agent_principal_or_none(value: Any) -> Optional[str]:
    """Canonical agent principal (``principal_names`` authority)."""
    return principal_or_none(value)


def space_id_or_none(value: Any) -> Optional[str]:
    """Judged space id; ``""`` means unbound, None means invalid."""
    if value is None:
        return ""
    return judge_single_line(value, MAX_SPACE_ID_CHARS)


def key_or_none(value: Any) -> Optional[str]:
    """Judged memory key, or None."""
    judged = judge_single_line(value, MAX_KEY_CHARS)
    return judged or None


def entries_or_empty(value: Any) -> List[str]:
    """Text entries (tags/capabilities): valid entries only.

    A bare string is ONE entry, never its characters; dict/bytes
    read empty; garbage entries are dropped, order kept, deduped.
    """
    if value is None:
        return []
    if isinstance(value, str):
        items: List[Any] = [value]
    elif isinstance(value, (bytes, dict)):
        return []
    else:
        try:
            items = list(value)
        except TypeError:
            return []
    out: List[str] = []
    for item in items[:MAX_ENTRIES]:
        judged = judge_single_line(item, MAX_ENTRY_CHARS)
        if judged and judged not in out:
            out.append(judged)
    return out


def tags_or_empty(value: Any) -> Set[str]:
    return set(entries_or_empty(value))


def scope_or_none(value: Any) -> Optional[str]:
    """Canonical ``L0``..``L7`` scope name (identity authority)."""
    return scope_name_or_none(value)


def _enum_name_or_none(value: Any, names: Tuple[str, ...],
                       upper: bool) -> Optional[str]:
    raw = value.value if hasattr(value, "value") else value
    if not isinstance(raw, str):
        return None
    name = raw.strip().upper() if upper else raw.strip().lower()
    return name if name in names else None


def risk_or_none(value: Any) -> Optional[str]:
    """Canonical risk name; garbage is None (caller refuses, never
    downgrades a list ``["HIGH"]`` past the sovereignty gate)."""
    return _enum_name_or_none(value, RISK_NAMES, upper=True)


def tier_name_or_none(value: Any) -> Optional[str]:
    return _enum_name_or_none(value, MEMORY_TIER_NAMES, upper=False)


def memory_scope_or_none(value: Any) -> Optional[str]:
    return _enum_name_or_none(value, MEMORY_SCOPE_NAMES, upper=True)


def token_count_or_none(value: Any) -> Optional[int]:
    """True token count: a real int in range, else None (unknown).

    ``int()`` coercion turned ``"5"``/``True`` into counts and
    crashed on NaN, omitting the cost side of the quota guard.
    """
    if type(value) is not int:
        return None
    if value < 0 or value > MAX_TOKEN_COUNT:
        return None
    return value
