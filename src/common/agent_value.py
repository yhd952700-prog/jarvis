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
from src.common.policy_value import JOINER_CHARS, int_in_range_or_none
from src.common.policy_value import finite_number_or_none

import math as _math
import time as _time
import unicodedata as _unicodedata
from typing import Any, List, Optional, Set, Tuple

from src.common.identity_value import scope_name_or_none
from src.common.principal_names import (
    identity_edge_refused,
    identity_shape_refused,
    principal_or_none,
    shadow_fold_text,
)
from src.common.profile_value import judge_single_line
from src.common.distill_value import secret_shaped
from src.common.grant_value import _named_entity_shadow
from src.common.path_value import filler_or_noncharacter
from src.common.policy_value import RISK_LEVEL_NAMES as RISK_NAMES
from src.common.policy_value import FORMAT_PRIVATE_UNASSIGNED_CATEGORIES


_secret_shaped = secret_shaped  # sole authority (ci-other-cluster-a18)


def _fold_key(text: str) -> str:
    return shadow_fold_text(text).casefold()


_entity_shadow = _named_entity_shadow  # sole authority (ci-other-cluster-a18)


def _decoded(text: str) -> str:
    """Encoded spelling reads the true text (employee-check-b):
    percent/escape entries rode beside the bare name as a
    second identity.  Entity spellings still refuse on
    identity faces (agent-check-c), so only percent/escape
    decoding normalizes here; outcome words use the full
    protocol decoder."""
    if len(text) > 512 or not any(ch in text for ch in "%\\"):
        return text
    import re
    from urllib.parse import unquote

    decoded = text
    for _ in range(3):
        nxt = unquote(decoded)
        nxt = re.sub(
            r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2}))",
            lambda m: chr(int(m.group(1) or m.group(2), 16)), nxt)
        if nxt == decoded:
            break
        decoded = nxt
    return decoded


def _decoded_word(text: str) -> str:
    if len(text) > 512:
        return text
    from src.common.protocol_value import decoded_identity_text

    return decoded_identity_text(text)


_filler = filler_or_noncharacter  # sole authority (ci-other-cluster-a18)


def _identity_refused(text: str) -> bool:
    """Entity/injection second identity (agent-check-c):
    ``alice&ampbob`` / ``alice&copybob`` / ``alice;bob`` rode
    beside the bare name on every agent identity face while
    pool/grant faces already refused them.  Entity judgement
    delegates to the grant authority; ``AT&T``/café/model
    names (``llama3:8b``) keep."""
    return _entity_shadow(text) or any(
        char in ";|?#,<>\u3002" for char in text)


def _labelled_bad(text: str) -> bool:
    """Labelled bank/pin/PII text (employee-check-c): judgement
    delegates to the mascot labelled-text authority; bare
    email and topic prose keep."""
    from src.common.mascot_value import _labelled_bad_text

    return _labelled_bad_text(text)


def _namespace_refused(text: str) -> bool:
    """Synonym/non-ASCII namespace second identity
    (employee-check-c): ``account:read`` / ``human\u5bc6read``
    rode entries/prompts/keys beside the bare name while the
    identity face already refused them.  Namespace judgement
    delegates to compliance/mascot; ``read:docs`` /
    ``llama3:8b`` keep.  A spaced phrase is judged per token
    (``teacher account:alice``)."""
    from src.common.compliance_value import _namespace_rest
    from src.common.mascot_value import _synonym_namespace_refused

    for token in text.split() or [text]:
        if _namespace_rest(token) is not None \
                or _synonym_namespace_refused(token):
            return True
    return False


def _entry_refused(text: str) -> bool:
    """Entry/key second identity (employee-check-c): wrapped,
    leet-reserved, namespace or labelled spellings refuse;
    bare email / AT&T / cafe / model names keep.  Judgement
    delegates to principal/catalog/mascot authorities."""
    from src.common.catalog_value import _leet_reserved_refused

    # Variant-separator second identity (agent-check-d):
    # alice\u2022bob / alice\uff1abob rode run/key/entries/
    # prompts beside the ASCII spelling while agent/Space/
    # backup faces already refused them.  A variant separator
    # glued between word characters refuses; spaced prose
    # (modern \u2022 calm) and ASCII separators keep.
    variant = "\u2022\u00b7\u2044\uff1a\uff0f\uff3c\uff0d" \
        "\uff3f\uff0e\u2212\u2010\u2011\u2012\u2013\u2014" \
        "\u2015\u30fb\uff65"
    if any(char in variant and 0 < index < len(text) - 1
           and text[index - 1].isalnum()
           and text[index + 1].isalnum()
           for index, char in enumerate(text)):
        return True
    if _labelled_bad(text) or _namespace_refused(text) \
            or identity_edge_refused(text):
        return True
    return any(_leet_reserved_refused(token)
               for token in text.split() or [text])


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

MEMORY_TIER_NAMES = ("short_term", "mid_term", "long_term", "persistent")
MEMORY_SCOPE_NAMES = tuple(f"L{i}" for i in range(8))


def agent_id_or_none(value: Any) -> Optional[str]:
    """Judged agent id: a bounded single-line string, or None.

    Strings only -- an object whose ``__str__`` returns ``jarvis``
    is not the jarvis agent.  Shadow/edge/secret spellings are
    the principal authority's call (agent-check-b): fullwidth
    ``alice`` is alice, ``.alice``/``(alice)``/secret ids refuse.
    """
    if type(value) is not str or len(value) > MAX_AGENT_ID_CHARS + 1024:
        return None
    judged = principal_or_none(value)
    if judged is None or len(judged) > MAX_AGENT_ID_CHARS \
            or _identity_refused(judged):
        return None
    return judged


def agent_principal_or_none(value: Any) -> Optional[str]:
    """Canonical agent principal (``principal_names`` authority)."""
    return principal_or_none(value)


def space_id_or_none(value: Any) -> Optional[str]:
    """Judged space id; ``""`` means unbound, None means invalid.

    Delegates to the Space authority (agent-check-b): a
    fullwidth spelling addressed a second Space bucket and a
    secret-shaped id rode as a Space beside the bare one.
    """
    if value is None:
        return ""
    if type(value) is str and not value.strip():
        return ""
    from src.common.space_value import space_id_or_none as _judged

    judged = _judged(value)
    if judged is None or len(judged) > MAX_SPACE_ID_CHARS \
            or identity_edge_refused(judged) \
            or identity_shape_refused(judged) \
            or _identity_refused(judged):
        return None
    return judged


def key_or_none(value: Any) -> Optional[str]:
    """Judged memory key, or None (secret-shaped keys refuse)."""
    judged = judge_single_line(value, MAX_KEY_CHARS)
    if not judged or _secret_shaped(judged) \
            or _entity_shadow(judged) or _entry_refused(judged):
        return None
    return judged


def entries_or_empty(value: Any) -> List[str]:
    """Text entries (tags/capabilities): valid entries only.

    A bare string is ONE entry, never its characters; dict/bytes
    read empty; garbage entries are dropped, order kept, deduped.
    """
    if value is None:
        return []
    if type(value) is str:
        items: List[Any] = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)
    else:
        # Exact containers only: an evil iterable's hooks must
        # never run, and a dict/bytes is not an entry list.
        return []
    out: List[str] = []
    seen: Set[str] = set()
    # Bounded scan collecting judged entries to the cap: a
    # garbage prefix used to eat the slice and hide real
    # entries; shadow spellings are one entry, secret-shaped
    # entries never ride (agent-check-b).
    for item in items[:100000]:
        if len(out) >= MAX_ENTRIES:
            break
        judged = judge_single_line(item, MAX_ENTRY_CHARS)
        if not judged or _entity_shadow(judged):
            continue
        judged = judge_single_line(_decoded(judged), MAX_ENTRY_CHARS)
        if not judged or _secret_shaped(judged) \
                or _identity_refused(judged) or _filler(judged) \
                or _entry_refused(judged):
            continue
        folded = _fold_key(judged)
        if folded not in seen:
            seen.add(folded)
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
    """Canonical ``L0``..``L7`` scope name (identity authority).
    Encoded spelling reads the true scope, never a phantom
    (agent-check-c; decoding delegates to protocol)."""
    if type(value) is str and len(value) <= 128:
        from src.common.protocol_value import decoded_identity_text

        value = decoded_identity_text(value)
    return scope_name_or_none(value)


def _enum_name_or_none(value: Any, names: Tuple[str, ...],
                       upper: bool) -> Optional[str]:
    raw = value.value if hasattr(value, "value") else value
    if type(raw) is not str or len(raw) > 128:
        return None
    # Shadow spellings fold to the one name: a fullwidth HIGH
    # read as garbage beside the exact name (agent-check-b).
    # Encoded/filler spellings read the true word, never a
    # phantom unknown (agent-check-c).
    from src.common.protocol_value import decoded_identity_text

    decoded = decoded_identity_text(raw)
    decoded = "".join(
        char for char in decoded if not _filler(char))
    folded = _unicodedata.normalize("NFKC", decoded).strip()
    name = folded.upper() if upper else folded.lower()
    if name in names:
        return name
    # Wrapped/leet/dot shadow spelling reads the true word
    # (employee-check-c): \u3010HIGH\u3011 / H1GH / h.igh read
    # phantom unknown beside the exact name; shadow judgement
    # delegates to retention.  Digit-bearing names keep their
    # digits (L1 is not the word "le").
    from src.common.retention_value import shadow_word

    squashed = {shadow_word(folded),
                shadow_word(folded.replace("1", "i"))}
    matches = [candidate for candidate in names
               if shadow_word(candidate) in squashed
               and (not any(ch.isdigit() for ch in candidate)
                    or [ch for ch in folded if ch.isdigit()]
                    == [ch for ch in candidate if ch.isdigit()])]
    return matches[0] if len(matches) == 1 else None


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
    return int_in_range_or_none(value, 0, MAX_TOKEN_COUNT)


# --- employee residual shapes (agent-check 20261227) ---

MAX_AGENT_COUNT = 64
MAX_TEXT_CHARS = 2000


def employee_name_or_none(value: Any) -> Optional[str]:
    # Same identity judgement as agent ids (agent-check-b);
    # model names (llama3:8b) and spaced names keep.
    return agent_id_or_none(value)


def bounded_text(value: Any, limit: int = MAX_TEXT_CHARS) -> str:
    if type(value) is not str or type(limit) is not int or limit <= 0:
        return ""
    text = value[:limit]
    # Secret-shaped or bidi/format-dressed text never rides
    # into records, prompts or provider calls (agent-check-b).
    # Filler glyphs posed as visible text (agent-check-c;
    # judgement delegates to the path authority).
    # Emoji ZWJ/ZWNJ keep.
    if _secret_shaped(text) or _filler(text) \
            or _labelled_bad(text):
        return ""
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        if _unicodedata.category(ch) in FORMAT_PRIVATE_UNASSIGNED_CATEGORIES \
                or ch in "\u2028\u2029":
            return ""
    return text


def agent_count_judged(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 3, 1, MAX_AGENT_COUNT)


def priority_judged(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, -1000, 1000)


def epoch_judged(value: Any) -> float:
    number = finite_number_or_none(value)
    if number is not None and 0 <= number <= 4102444800:
        return number
    return _time.time()


OUTCOME_NAMES = ("completed", "failed", "error", "cancelled")


def outcome_judged(value: Any) -> str:
    """Judged last-activity outcome; an encoded spelling reads
    the true word, garbage reads "" (employee-check-b: a
    percent outcome rode the record and read phantom idle)."""
    judged = judge_single_line(value, 64)
    if not judged:
        return ""
    name = _decoded_word(judged).strip().lower()
    if name in OUTCOME_NAMES:
        return name
    # Wrapped/leet/dot outcome reads the true word
    # (employee-check-c), shadow delegates to retention.
    from src.common.retention_value import shadow_word

    # 1-as-i leet reads the true word too (agent-check-d):
    # fa1led read phantom idle while risk h1gh already read
    # HIGH; shadow judgement delegates to retention.
    squashed = {shadow_word(name),
                shadow_word(name.replace("1", "i"))}
    matches = [candidate for candidate in OUTCOME_NAMES
               if shadow_word(candidate) in squashed]
    return matches[0] if len(matches) == 1 else ""


def last_activity_clean(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    out = {}
    desc = bounded_text(value.get("description"), 500)
    outcome = outcome_judged(value.get("outcome")) or None
    if desc:
        out["description"] = desc
    if outcome:
        out["outcome"] = outcome
    at = value.get("at")
    if type(at) in (int, float) and _math.isfinite(at) and 0 <= at <= 4102444800:
        out["at"] = float(at)
    return out


def prompts_clean(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    out = {}
    seen: Set[str] = set()
    for k, v in list(value.items())[:1000000]:
        if len(out) >= MAX_ENTRIES:
            break
        # Cheap pre-screen + wider bounded scan: 100001 invalid
        # rows hid the real prompt past the old slice
        # (employee-check-b).
        if type(k) is str and any(
                ch in ";|?#,<>" for ch in k):
            continue
        key = judge_single_line(k, MAX_ENTRY_CHARS)
        if not key or _entity_shadow(key):
            continue
        key = judge_single_line(_decoded(key), MAX_ENTRY_CHARS)
        if not key or _secret_shaped(key) \
                or _identity_refused(key) or _entry_refused(key):
            continue
        folded = _fold_key(key)
        if folded in seen:
            continue
        text = bounded_text(v, 20000)
        if text:
            seen.add(folded)
            out[key] = text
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
    number = finite_number_or_none(value)
    if number is not None and 0 < number <= MAX_TIMEOUT_SECONDS:
        return number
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
    seen: Set[str] = set()
    # Bounded scan to the cap (garbage prefix hid real rows);
    # shadow spellings are one identity, first row wins
    # (agent-check-b).
    for key, item in list(value.items())[:100000]:
        if len(out) >= 10000:
            break
        judged = employee_name_or_none(key)
        if not judged:
            continue
        folded = _fold_key(judged)
        if folded not in seen:
            seen.add(folded)
            out[judged] = item
    return out


_MAX_SAFE_INT = 9007199254740991


def _record_value_clean(value: Any, depth: int = 0) -> Any:
    """Drop filler text / unsafe ints / shadow duplicate keys
    from a cleaned record (agent-check-c): filler posed as a
    visible note, ``9007199254740993`` read back as another
    number across the JS sidecar, and ``Name``/``name`` rode
    as two identities for one field.  Dict fields drop, list
    slots read None (count preserved), first spelling wins."""
    if depth > 8:
        return None
    if type(value) is str:
        # Labelled bank/pin/PII values rode the cleaned record
        # (agent-check-d) while bounded/activity/prompt text
        # already refused them; judgement delegates to the
        # mascot labelled authority, prose keeps.
        return None if _filler(value) or _labelled_bad(value) \
            else value
    if type(value) is int:
        return value if abs(value) <= _MAX_SAFE_INT else None
    if type(value) is dict:
        out = {}
        seen: Set[str] = set()
        for key, item in list(value.items())[:1000]:
            if type(key) is not str:
                continue
            # Secret/namespace keys and shadow duplicate keys
            # drop (employee-check-c): bank_account/pin_code
            # and 4uthor beside author rode the cleaned record
            # while params faces already dropped them; secret
            # judgement delegates to mascot, shadow to
            # retention, first spelling wins.
            from src.common.privacy_value import _is_plaintext_field
            from src.common.retention_value import shadow_word

            if _is_plaintext_field(key) \
                    or _namespace_refused(key):
                continue
            folded = shadow_word(key) or _fold_key(key)
            if folded in seen:
                continue
            cleaned = _record_value_clean(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            seen.add(folded)
            out[key] = cleaned
        return out
    if type(value) is list:
        return [_record_value_clean(item, depth + 1)
                for item in value[:1000]]
    return value


def clean_record(value: Any) -> Optional[dict]:
    """Plain-dict record copy, secret-named keys dropped at any
    depth (log_value authority); garbage reads None.  No live
    alias back into the caller's nested shapes."""
    if type(value) is not dict:
        return None
    from src.common.log_value import (
        judged_jsonable, prune_judged_none)
    # Whole dict to the log authority: truncating to the first
    # 1000 raw rows let a secret-key prefix hide the real row
    # (agent-check-c); judged_jsonable scans past dropped rows.
    cleaned = judged_jsonable(value)
    if not isinstance(cleaned, dict) or _row_split_secret(cleaned) \
            or _surviving_split_secret(value, cleaned):
        # Separator/entity-split secret rode the cleaned copy
        # live (agent-check-b); the whole record refuses.
        # judged_jsonable now turns secret text into None first
        # (ci-cluster shard25), so the cleaned copy alone no
        # longer shows it -- check surviving keys in the original.
        return None
    return prune_judged_none(
        value, _record_value_clean(cleaned))


def result_row_clean(value: Any, agent_id: Any, task: Any) -> dict:
    """One execution result row: plain dict only, secret keys
    dropped, status only completed/failed (else failed),
    identity fields judged text -- a subclass/container result
    never rides secret into the task record."""
    row = clean_record(value) or {}
    status = _enum_name_or_none(row.get("status"),
                                ("completed", "failed"), upper=False)
    row["status"] = status or "failed"
    row["agent_id"] = employee_name_or_none(
        row.get("agent_id")) or employee_name_or_none(agent_id) or ""
    if not isinstance(row.get("task"), str) \
            or not bounded_text(row.get("task")):
        row["task"] = bounded_text(task)
    return row


def id_list_or_empty(value: Any) -> List[str]:
    """Internal id list: real list/tuple only; a tampered bare
    string reads empty (it is not a caller naming one task)."""
    if type(value) not in (list, tuple):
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

    if type(name) is str:
        # pool-check-d: NBSP/ideographic-space wrap read the
        # true employee (only OWS may wrap, other faces refuse)
        # and the ideographic full stop was a second identity
        # beside the dotted name; fold it to one.
        if name.strip(" \t") != name.strip():
            return None
        # Space-token namespace/leet second identity
        # (agent-check-d): teacher account:alice / team nu11
        # rode the pool key beside the bare name while the
        # agent identity face already refused them; spaced
        # names (Alice Smith) keep.
        if " " in name.strip() and _entry_refused(name.strip()):
            return None
        name = name.replace("\u3002", ".").replace("\uff61", ".")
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
    if value is None or type(value) in (dict, list, tuple, set, str, bytes):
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
        return _secret_shaped(row)
    if type(row) is dict:
        return any(_row_split_secret(key, depth + 1)
                   or _row_split_secret(item, depth + 1)
                   for key, item in list(row.items())[:1000])
    if type(row) is list:
        return any(_row_split_secret(item, depth + 1)
                   for item in row[:1000])
    return False


def _surviving_split_secret(original: Any, cleaned: Any,
                            depth: int = 0) -> bool:
    """Split-secret in original values whose key survived judging.

    judged_jsonable replaces secret text with None, hiding it from
    _row_split_secret(cleaned) (ci-cluster shard25).  Keys judged
    dropped (secret-named) do not refuse their siblings.
    """
    if depth > 8:
        return True
    if type(original) is str:
        return _secret_shaped(original)
    if type(original) is dict and type(cleaned) is dict:
        return any(
            _row_split_secret(key, depth + 1)
            or _surviving_split_secret(original.get(key), sub,
                                       depth + 1)
            for key, sub in list(cleaned.items())[:1000])
    if type(original) is list and type(cleaned) is list \
            and len(original) == len(cleaned):
        return any(
            _surviving_split_secret(item, sub, depth + 1)
            for item, sub in zip(original[:1000], cleaned[:1000]))
    return False


def pool_task_rows(value: Any) -> List[dict]:
    """Distributed task rows: plain-dict copies, secret keys
    dropped (clean_record); garbage rows dropped, bounded.
    Exact list/tuple only: an evil list subclass __iter__ crashed
    distribute with its secret (pool-check-c)."""
    if type(value) not in (list, tuple):
        return []
    rows = []
    # pool-check-d: garbage/empty rows ate the raw cap and hid
    # the real task behind them; bounded wide scan collecting
    # judged non-empty rows to the cap.
    for item in list(value)[:100000]:
        if len(rows) >= 10000:
            break
        row = clean_record(item)
        if row and not _row_split_secret(row):
            rows.append(row)
    return rows


def pool_result_clean(value: Any) -> dict:
    """Parallel result: plain-dict copy secret-stripped; a
    garbage/container result reads a neutral error row."""
    row = clean_record(value)
    if row is None or _row_split_secret(row):
        return {"error": "invalid result"}
    return row


# --- agent runtime residual shapes (agent-check-b 20261228) ---
# AgentRuntime read caller/tampered shapes raw: a container
# space_id str()-ified into a repr Space, enable_model_planning
# "false" read on, garbage max_replans crashed replan or
# unbounded it, a list goal_id crashed the caller, secret
# goal/error text rode trace and memory, and a "false"
# replan flag read as replan-required.

MAX_REPLANS = 10
MAX_GOAL_CHARS = 200000


def replan_bound(value: Any, default: int = 2) -> int:
    """Judged replan bound: exact int clamped 0..MAX_REPLANS;
    garbage/bool reads the default, never a crash or an
    unbounded autonomous loop."""
    if type(value) is not int:
        return default
    return max(0, min(MAX_REPLANS, value))


def goal_text_or_none(value: Any) -> Optional[str]:
    """Judged goal text: exact non-empty bounded string;
    container/empty/secret-shaped goals refuse, never
    str()-ified into execution or memory."""
    if type(value) is not str or len(value) > MAX_GOAL_CHARS:
        return None
    if not value.strip() or _secret_shaped(value) \
            or _filler(value) or _labelled_bad(value):
        return None
    for ch in value:
        if ch in JOINER_CHARS:
            continue
        if _unicodedata.category(ch) in FORMAT_PRIVATE_UNASSIGNED_CATEGORIES:
            return None
    return value


def run_id_or_none(value: Any) -> Optional[str]:
    """Judged goal/correlation id (single-line, no secret)."""
    judged = judge_single_line(value, MAX_AGENT_ID_CHARS)
    if not judged or _secret_shaped(judged) \
            or identity_edge_refused(judged) \
            or _identity_refused(judged) \
            or _entry_refused(judged):
        return None
    return judged


def trace_text_or_none(value: Any, limit: int = 500) -> Optional[str]:
    """Judged trace text; secret/bidi text reads None."""
    judged = bounded_text(value, limit)
    return judged or None


# --- employee-check-b residual shapes (20261228) ---
# Agent.execute returned the provider response raw: a container
# result rode its secret keys to the caller and secret text
# rode verbatim, while execute_tasks already cleaned its row.
# add_tasks read evil list/dict subclasses (hooks crashed with
# their secret) and unbounded rows.

MAX_TASK_ROWS = 10000


def response_clean(value: Any) -> Any:
    """Judged provider response: text secret/filler/bidi
    refuses to None, containers clean like a result record,
    garbage objects never repr-ride."""
    if type(value) is str:
        return goal_text_or_none(value)
    if type(value) is dict:
        return clean_record(value)
    if type(value) is list:
        from src.common.log_value import (
            judged_jsonable, prune_judged_none)

        cleaned = judged_jsonable(value)
        if type(cleaned) is not list \
                or _row_split_secret(cleaned) \
                or _surviving_split_secret(value, cleaned):
            return None
        return prune_judged_none(
            value, _record_value_clean(cleaned))
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        return value if abs(value) <= _MAX_SAFE_INT else None
    if type(value) is float:
        return value if _math.isfinite(value) else None
    return None


def judged_task_rows(value: Any) -> List[dict]:
    """Task rows for add_tasks: exact list/tuple of exact
    dicts only, bounded scan collecting judged rows to the
    cap; garbage/evil rows drop, never crash or hide real
    rows behind a garbage prefix."""
    if type(value) not in (list, tuple):
        return []
    rows = []
    for item in list(value)[:100000]:
        if len(rows) >= MAX_TASK_ROWS:
            break
        if type(item) is dict:
            rows.append(item)
    return rows


# --- T3 Code audit (queue 133, MIT design learned) ---
# External coding-agent control plane drives official harnesses
# the owner already signed into and never resells tokens;
# sessions/worktrees/approvals in one interface. Jarvis
# stricter: registered harness only, named Space+worktree,
# owner subscription, no token resale or credential borrowing,
# sandbox required, approvals owner-visible, spend bounded.

EXTERNAL_HARNESSES = frozenset({
    "claude-code", "codex", "cursor", "opencode", "acp",
})


def judged_external_agent_session(
        space_id, harness, worktree, owner_subscription,
        token_resale, credential_borrowing, sandbox,
        approvals_visible, spend_cap_usd, remote_approval):
    """External agent session admission; garbage reads None."""
    flags = (owner_subscription, token_resale,
             credential_borrowing, sandbox,
             approvals_visible, remote_approval)
    if any(type(f) is not bool for f in flags):
        return None
    if type(space_id) is not str or type(harness) is not str \
            or type(worktree) is not str:
        return None
    if type(spend_cap_usd) not in (int, float) \
            or isinstance(spend_cap_usd, bool) \
            or not _math.isfinite(spend_cap_usd):
        return None
    if space_id == "*":
        return "refuse_wildcard_space"
    if not space_id.strip():
        return None
    if harness not in EXTERNAL_HARNESSES:
        return "refuse_unregistered_harness"
    if not worktree.strip():
        return "refuse_no_worktree"
    if token_resale:
        return "refuse_token_resale"
    if credential_borrowing:
        return "refuse_credential_borrowing"
    if not owner_subscription:
        return "refuse_no_owner_subscription"
    if not sandbox:
        return "refuse_no_sandbox"
    if not approvals_visible:
        return "refuse_approvals_hidden"
    if not 0 < spend_cap_usd <= 100:
        return "refuse_spend_unbounded"
    return "start"


def external_agent_may_start(**kwargs) -> bool:
    return judged_external_agent_session(**kwargs) == "start"


# --- Karpathy-skills audit (queue 136, design learned) ---
# One short guidelines file, four rules: think before coding,
# simplicity first, surgical changes, goal-driven execution.
# Jarvis stricter: assumptions stated, major ambiguity asked,
# no unrequested features/speculative abstraction, surgical
# bounded scope, verifiable goal + verification plan.


AMBIGUITY_LEVELS = frozenset({"none", "minor", "major"})


def judged_coding_discipline(
        space_id, assumptions_stated, ambiguity,
        owner_asked_when_unclear, scope_files,
        unrequested_features, new_abstractions, surgical,
        success_criteria, verification_planned, trivial):
    """Coding-task discipline admission; garbage reads None."""
    flags = (assumptions_stated, owner_asked_when_unclear,
             unrequested_features, surgical,
             verification_planned, trivial)
    if any(type(f) is not bool for f in flags):
        return None
    if type(space_id) is not str or type(ambiguity) is not str \
            or type(success_criteria) is not str:
        return None
    if type(scope_files) is not int \
            or type(new_abstractions) is not int:
        return None
    if ambiguity not in AMBIGUITY_LEVELS:
        return None
    if space_id == "*":
        return "refuse_wildcard_space"
    if not space_id.strip():
        return None
    if not assumptions_stated:
        return "refuse_assumptions_silent"
    if ambiguity == "major" and not owner_asked_when_unclear:
        return "refuse_unclear_not_asked"
    if unrequested_features:
        return "refuse_unrequested_features"
    if new_abstractions < 0 or new_abstractions > 2:
        return "refuse_speculative_abstraction"
    if not surgical:
        return "refuse_collateral_edits"
    if not 1 <= scope_files <= 200:
        return "refuse_scope_unbounded"
    if trivial and scope_files > 5:
        return "refuse_scope_unbounded"
    if not success_criteria.strip():
        return "refuse_no_verifiable_goal"
    if not verification_planned:
        return "refuse_no_verification_plan"
    return "start"


def coding_task_may_start(**kwargs) -> bool:
    return judged_coding_discipline(**kwargs) == "start"


# --- Open Code Review audit (queue 143, design learned) ---
# Alibaba hybrid review: deterministic pipeline decides file
# selection/bundling/rules, LLM agent only judges; external
# positioning + reflection modules; native vs delegation mode.
# Jarvis stricter: coverage complete, repo rule files never
# trusted to pull host files, secrets excluded, native-mode
# LLM egress owner-approved, spend/files bounded.

REVIEW_MODES = frozenset({"native", "delegation"})


def judged_code_review_run(
        space_id, mode, deterministic_file_selection,
        coverage_complete, rules_registered, repo_rules_trusted,
        line_anchored, reflection_checked, secrets_excluded,
        llm_egress_approved, spend_cap_usd, files_count):
    """Code-review run admission; garbage reads None."""
    flags = (deterministic_file_selection, coverage_complete,
             rules_registered, repo_rules_trusted, line_anchored,
             reflection_checked, secrets_excluded,
             llm_egress_approved)
    if any(type(f) is not bool for f in flags):
        return None
    if type(space_id) is not str or type(mode) is not str:
        return None
    if type(files_count) is not int:
        return None
    if type(spend_cap_usd) not in (int, float) \
            or isinstance(spend_cap_usd, bool):
        return None
    if mode not in REVIEW_MODES:
        return None
    if space_id == "*":
        return "refuse_wildcard_space"
    if not space_id.strip():
        return None
    if not deterministic_file_selection:
        return "refuse_llm_file_selection"
    if not coverage_complete:
        return "refuse_incomplete_coverage"
    if not rules_registered:
        return "refuse_unregistered_rules"
    if repo_rules_trusted:
        return "refuse_repo_rules_trusted"
    if not line_anchored:
        return "refuse_position_drift"
    if not reflection_checked:
        return "refuse_unreflected_comments"
    if not secrets_excluded:
        return "refuse_secrets_in_diff"
    if mode == "native" and not llm_egress_approved:
        return "refuse_llm_egress_unapproved"
    if not 0 < spend_cap_usd <= 50:
        return "refuse_spend_unbounded"
    if not 1 <= files_count <= 500:
        return "refuse_unbounded"
    return "run"


def code_review_may_run(**kwargs) -> bool:
    return judged_code_review_run(**kwargs) == "run"
