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

import math as _math
import time as _time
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
    # tag-check-b: tags judged by the one tag authority, not the
    # generic entry copy (shadow/invisible tags rode in).
    from src.common.tag_value import tags_or_empty as _judged
    return set(_judged(value, cap=100, chars=MAX_ENTRY_CHARS,
                       containers=(list, tuple, set, frozenset),
                       bare_string=True))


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


# --- employee residual shapes (agent-check 20261227) ---

MAX_AGENT_COUNT = 64
MAX_TEXT_CHARS = 2000


def employee_name_or_none(value: Any) -> Optional[str]:
    return judge_single_line(value, MAX_AGENT_ID_CHARS) or None


def bounded_text(value: Any, limit: int = MAX_TEXT_CHARS) -> str:
    if not isinstance(value, str):
        return ""
    return value[:limit]


def agent_count_judged(value: Any) -> int:
    if type(value) is not int:
        return 3
    return max(1, min(MAX_AGENT_COUNT, value))


def priority_judged(value: Any) -> int:
    if type(value) is not int:
        return 0
    return max(-1000, min(1000, value))


def epoch_judged(value: Any) -> float:
    if type(value) in (int, float) and _math.isfinite(value) and 0 <= value <= 4102444800:
        return float(value)
    return _time.time()


def last_activity_clean(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    out = {}
    desc = bounded_text(value.get("description"), 500)
    outcome = judge_single_line(value.get("outcome"), 64)
    if desc:
        out["description"] = desc
    if outcome:
        out["outcome"] = outcome
    at = value.get("at")
    if type(at) in (int, float) and _math.isfinite(at) and 0 <= at <= 4102444800:
        out["at"] = float(at)
    return out


def prompts_clean(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    out = {}
    for k, v in list(value.items())[:MAX_ENTRIES]:
        key = judge_single_line(k, MAX_ENTRY_CHARS)
        if key and isinstance(v, str):
            out[key] = v[:20000]
    return out


# --- employee-check residual shapes (20261227) ---
# execute/distribute/pool/goal faces read caller/tampered shapes:
# a bare-string task list char-split into KeyError, garbage
# timeout crashed or fake-timed-out, container result secret
# rode into task records, tampered registries/counters crashed,
# a deleted task id was reused overwriting a live task, and a
# shallow probation copy aliased nested secret fields.

MAX_TIMEOUT_SECONDS = 86400.0


def task_ids_or_empty(value: Any) -> List[str]:
    """Task ids: a bare string is ONE id, never its characters."""
    return entries_or_empty(value)


def timeout_or_default(value: Any, default: Any) -> Optional[float]:
    """Finite positive timeout seconds; None stays None (no
    bound), garbage (str/bool/NaN/inf/negative) reads the
    caller's default -- never a crash or a fake instant timeout."""
    if value is None:
        return None
    if type(value) in (int, float) and _math.isfinite(value) \
            and 0 < value <= MAX_TIMEOUT_SECONDS:
        return float(value)
    return default


def counter_judged(value: Any) -> int:
    from src.common.count_value import nonneg_int
    return nonneg_int(value)


def registry_or_empty(value: Any) -> dict:
    """Real dict registry with judged text keys; a bare string
    or garbage container reads empty, never char/key-split."""
    if type(value) is not dict:
        return {}
    out = {}
    for key, item in list(value.items())[:10000]:
        judged = judge_single_line(key, MAX_AGENT_ID_CHARS)
        if judged:
            out[judged] = item
    return out


def clean_record(value: Any) -> Optional[dict]:
    """Plain-dict record copy, secret-named keys dropped at any
    depth (log_value authority); garbage reads None.  No live
    alias back into the caller's nested shapes."""
    if type(value) is not dict:
        return None
    from src.common.log_value import judged_jsonable
    cleaned = judged_jsonable(dict(list(value.items())[:1000]))
    return cleaned if isinstance(cleaned, dict) else None


def result_row_clean(value: Any, agent_id: Any, task: Any) -> dict:
    """One execution result row: plain dict only, secret keys
    dropped, status only completed/failed (else failed),
    identity fields judged text -- a subclass/container result
    never rides secret into the task record."""
    row = clean_record(value) or {}
    if row.get("status") not in ("completed", "failed"):
        row["status"] = "failed"
    row["agent_id"] = employee_name_or_none(
        row.get("agent_id")) or employee_name_or_none(agent_id) or ""
    if not isinstance(row.get("task"), str):
        row["task"] = bounded_text(task)
    return row


def id_list_or_empty(value: Any) -> List[str]:
    """Internal id list: real list/tuple only; a tampered bare
    string reads empty (it is not a caller naming one task)."""
    if not isinstance(value, (list, tuple)):
        return []
    return entries_or_empty(list(value))


# --- pool-check-b residual shapes (20261227) ---
# AgentPool read/write faces: a duplicate name overwrote the live
# employee, an evil ``name`` property crashed add with its secret,
# a tampered registry row (secret dict) read back as an employee,
# distributed task rows rode secret live, and parallel results
# rode secret/container shapes to the caller.

MAX_POOL_EMPLOYEES = 10000


def pool_employee_key(name: Any) -> Optional[str]:
    """Canonical pool identity (pool-check-c): grant identity
    authority folds fullwidth/human: spellings and refuses
    namespace/ADS/device/secret names; casefold makes
    Alice/alice one employee, never a shadow second."""
    from src.common.grant_value import grant_id_or_none

    if type(name) is str and "\u200c" in name:
        # Legitimate internal ZWNJ names stay; judge stripped.
        if grant_id_or_none(name.replace("\u200c", "")) is None:
            return None
        import unicodedata

        folded = unicodedata.normalize("NFKC", name).strip()
        if folded.casefold().startswith("human:"):
            folded = folded[6:].strip()
        return folded.casefold() or None
    judged = grant_id_or_none(name)
    return judged.casefold() if judged is not None else None


def pool_employee_name(value: Any) -> Optional[str]:
    """Judged name of a pool employee object; containers and an
    evil ``name`` property read None, never crash or echo."""
    if value is None or isinstance(
            value, (dict, list, tuple, set, str, bytes)):
        return None
    try:
        name = getattr(value, "name", None)
    except Exception:
        return None
    return pool_employee_key(name)


def pool_employee_or_none(registry: Any, name: Any) -> Any:
    """Registry employee only when its judged name matches the
    judged key; a tampered row reads None, never secret."""
    judged = pool_employee_key(name)
    if judged is None or type(registry) is not dict:
        return None
    employee = registry.get(judged)
    if pool_employee_name(employee) != judged:
        return None
    return employee


def _row_split_secret(row: Any, depth: int = 0) -> bool:
    """Split-secret text anywhere in a cleaned row (grant
    authority); exact secret already redacted by clean_record,
    separator spellings (``s.k-...``) rode live (pool-check-c)."""
    if depth > 8:
        return True
    if type(row) is str:
        from src.common.grant_value import _split_secret

        return _split_secret(row)
    if type(row) is dict:
        return any(_row_split_secret(key, depth + 1)
                   or _row_split_secret(item, depth + 1)
                   for key, item in list(row.items())[:1000])
    if type(row) is list:
        return any(_row_split_secret(item, depth + 1)
                   for item in row[:1000])
    return False


def pool_task_rows(value: Any) -> List[dict]:
    """Distributed task rows: plain-dict copies, secret keys
    dropped (clean_record); garbage rows dropped, bounded.
    Exact list/tuple only: an evil list subclass __iter__ crashed
    distribute with its secret (pool-check-c)."""
    if type(value) not in (list, tuple):
        return []
    rows = []
    for item in list(value)[:10000]:
        row = clean_record(item)
        if row is not None and not _row_split_secret(row):
            rows.append(row)
    return rows


def pool_result_clean(value: Any) -> dict:
    """Parallel result: plain-dict copy secret-stripped; a
    garbage/container result reads a neutral error row."""
    row = clean_record(value)
    if row is None or _row_split_secret(row):
        return {"error": "invalid result"}
    return row
