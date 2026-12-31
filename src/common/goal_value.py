"""Goal/task-graph shape judgement sole authority (goal-check).

Goal definitions, decomposed task rows, persisted planner state and
agent-goal entry shapes read caller/LLM/stock shapes: a container goal
id/description rode verbatim (secret repr included), a bare-string
``depends_on`` character-split on load, ``enable_observability=
"false"`` enabled observability, decomposition accepted unbounded
duplicate/garbage task rows, provider exception text rode into the
raised error, save_state persisted secret metadata and NaN, and one
bogus stock status crashed the whole load.  Single-line text
delegates to ``profile_value``, nested metadata/result cleaning to
``log_value.judged_jsonable``, flags to ``restart_value``; this
module only judges goal shapes.  Write faces refuse garbage ids/
descriptions (``None`` -> caller raises), read faces fail closed --
never str()-ified, never character-split.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, SEVERITY_WORDS as _SEVERITY_WORDS
from src.common.policy_value import clamped_int
from src.common.policy_value import CONTROL_FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES
import itertools
import math
import re
import time
import unicodedata
from typing import Any, Dict, List, Optional

from src.common.log_value import judged_jsonable, prune_judged_none
from src.common.profile_value import judge_single_line
from src.common.restart_value import judged_flag
from src.common.session_value import secret_shaped_text
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
goal_method_or_none = _failure_method_or_none
from src.common.failure_value import failure_params_or_none as _failure_params_or_none
goal_params_or_none = _failure_params_or_none

MAX_ID_CHARS = 256
MAX_DESCRIPTION_CHARS = 20000
MAX_TYPE_CHARS = 128
MAX_DEPS = 200
GOAL_PRIORITIES = _SEVERITY_WORDS
GOAL_STATUSES = ("pending", "decomposing", "decomposed", "executing",
                 "completed", "partial", "failed")
TASK_STATUSES = ("pending", "ready", "running", "completed",
                 "failed", "skipped")


def _judged_label(value: Any, max_chars: int) -> Optional[str]:
    # goal-check-d: judge_single_line alone let secret-shaped
    # ids/labels ride and NFD/NFC spellings split one identity.
    # goal-check-f: namespace/windows/ADS/encoded/traversal and
    # split-secret spellings rode beside the bare id (a cancel/
    # lookup for the bare id never reached them); judgement
    # delegates to principal/path/grant/org authorities.
    # ``llama3:8b``/café/Chinese/space names keep; colon+letter
    # is an ADS/namespace shadow (``alice:ads``).
    judged = judge_single_line(value, max_chars)
    # goal-check-g: entity/injection/edge spellings
    # (alice&ampbob, alice;bob, -alice, [alice]) and encoded
    # secrets rode beside the bare id; judgement delegates to
    # the profile identity/secret authorities.
    from src.common.profile_value import (
        _identity_shape_refused, _secret_shaped)
    if not judged or _secret_shaped(judged) \
            or _identity_shape_refused(judged):
        return None
    judged = unicodedata.normalize("NFC", judged)
    from src.common.grant_value import (
        _colon_shadow, _encoded_shadow,
        _nonascii_separator_copies)
    from src.common.org_value import _shadow_text, _split_secret
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import reserved_principal_identity
    # goal-check-h: bare-email id was refused by the split-
    # secret PII scan (principal/label定版 keeps it, labelled
    # email still refuses); non-ASCII namespace spellings
    # (human+CJK+alice) and leet reserved placeholders
    # (gl0bal_legacy/nu11) rode beside the bare id.  Judgement
    # delegates to grant/principal/retention authorities.
    bare_email = re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        judged) is not None
    if reserved_principal_identity(judged) \
            or _windows_alias_stem(judged) \
            or _colon_shadow(judged) or _encoded_shadow(judged) \
            or _shadow_text(judged) \
            or (not bare_email and _split_secret(judged)) \
            or "/" in judged or "\\" in judged \
            or judged.startswith(".") or judged.endswith(".") \
            or ".." in judged \
            or re.search(r":[A-Za-z_$]", judged):
        return None
    if any(reserved_principal_identity(copy)
           for copy in _nonascii_separator_copies(judged)):
        return None
    if _leet_reserved_word(judged):
        return None
    return judged


def _shadow_candidates(text: str):
    """Shadow-word candidates (1 folds l and i; retention)."""
    from src.common.retention_value import shadow_word
    return {shadow_word(text), shadow_word(text.replace("1", "i"))}


def _leet_reserved_word(text: str) -> bool:
    # Leet reserved placeholder (nu11/undef1ned/gl0bal_legacy)
    # is the reserved word; the reserved set delegates to the
    # principal authority, folding to retention shadow_word.
    from src.common.principal_names import (
        RESERVED_PRINCIPAL_IDENTITIES)
    from src.common.retention_value import shadow_word
    reserved = {shadow_word(word)
                for word in RESERVED_PRINCIPAL_IDENTITIES}
    return bool(_shadow_candidates(text) & reserved)


def _labelled_bad_text(text: str) -> bool:
    """Hyphen-labelled PII/secret value (goal-check-h).

    ``身份证号-<number>`` / ``magic_link-<value>`` rode
    metadata/title/error past the joined-secret scan (the
    hyphen join escapes it); separator-folded copies delegate
    to the redaction / retention authorities (tag-check-d
    shape).  Bare email and bare topic words keep.
    """
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    if not any(ch.isdigit() or ch == ":" or ch == "："
               for ch in text):
        return False
    from src.common.redaction import pii_violations
    from src.common.retention_value import _joined_secret
    for copy in {text, text.replace("-", " "),
                 text.replace("-", "：")}:
        if pii_violations(copy) or _joined_secret(copy):
            return True
    return False


def goal_id_or_none(value: Any) -> Optional[str]:
    """Judged goal/task id: bounded single-line text, or None."""
    return _judged_label(value, MAX_ID_CHARS)


MAX_DAG_TASKS = 10000
# dag-check-b: the scan cap is wider than the collect cap -- slicing
# the first MAX_DAG_TASKS raw rows let a garbage prefix hide every
# real row behind it (order/deps/load all read empty).
MAX_DAG_SCAN_ROWS = MAX_DAG_TASKS * 10


def dag_state_loads(text: Any):
    """Persisted DAG state parse (dag-check-b): duplicate keys
    reject whole (the later ledger silently swapped the first);
    NaN/Infinity constants still load so judged fields clean
    stock rows instead of bricking recovery.  Bounded text."""
    import json as _json

    if type(text) is not str or len(text) > 32 * 1024 * 1024:
        return (False, None)

    def _no_duplicates(pairs):
        # goal-check-g: shadow/encoded duplicate keys
        # (a beside fullwidth/entity a) swapped the ledger
        # beside the exact-duplicate refusal; key identity
        # delegates to the protocol decoded-fold authority.
        from src.common.protocol_value import _decoded_fold_key
        out = {}
        seen = set()
        for key, value in pairs:
            folded = _decoded_fold_key(key) \
                if type(key) is str else key
            if folded in seen:
                raise ValueError("duplicate key")
            seen.add(folded)
            out[key] = value
        return out

    try:
        return (True, _json.loads(
            text, object_pairs_hook=_no_duplicates))
    except (ValueError, RecursionError):
        return (False, None)


def dag_scan_rows(value: Any) -> List[Any]:
    """Bounded raw-row scan window: exact list/tuple only."""
    if type(value) is list:
        return list.__getitem__(value, slice(MAX_DAG_SCAN_ROWS))
    if type(value) is tuple:
        return list(tuple.__getitem__(value, slice(MAX_DAG_SCAN_ROWS)))
    return []


def dag_identity_key(value: Any) -> Optional[str]:
    """DAG identity key (dag-check): Alice/ALICE/fullwidth are
    ONE node, never three beside each other.  Judgement only;
    the first stored spelling stays canonical for display."""
    judged = goal_id_or_none(value)
    if judged is None:
        return None
    from src.common.principal_names import shadow_fold_text
    key = shadow_fold_text(judged)
    return key or None


def dag_canonical_id(value: Any, candidates: Any) -> Optional[str]:
    """Canonical stored spelling for a shadow dep/goal spelling,
    or None when no candidate is that identity.  Bounded scan."""
    key = dag_identity_key(value)
    from collections import defaultdict
    if key is None or type(candidates) not in (
            list, tuple, dict, defaultdict):
        return None
    judged = goal_id_or_none(value)
    if type(candidates) in (dict, defaultdict) \
            and judged in candidates:
        return judged
    for candidate in itertools.islice(
            iter(candidates), MAX_DAG_SCAN_ROWS):
        if dag_identity_key(candidate) == key:
            return goal_id_or_none(candidate)
    return None


MAX_TEXT_CHARS = 100000


def goal_text_or_none(value: Any,
                      max_chars: int = MAX_DESCRIPTION_CHARS) -> Optional[str]:
    """Judged bounded text (multiline allowed, controls refused).

    Exact str only (subclass hooks never run), exact bounded cap
    (garbage crashed, astronomical widened -- d), invisible
    format/surrogate/Zl/Zp/CGJ refused; ZWNJ/ZWJ and emoji
    variation selectors stay.  Owner content secret-shaped text
    is retained (description/instruction face).
    """
    if type(max_chars) is not int or not 1 <= max_chars <= MAX_TEXT_CHARS:
        return None
    if type(value) is not str or len(value) > max_chars:
        return None
    # goal-check-f: PUA/unassigned glyphs and a leading
    # combining mark rode title/description as shadow text.
    if value and unicodedata.category(value[0]).startswith("M"):
        return None
    if any(unicodedata.category(ch) in UNASSIGNED_PRIVATE_CATEGORIES for ch in value):
        return None
    # goal-check-g: blank glyphs (Hangul filler, Braille
    # blank, halfwidth filler) rode as invisible shadow text;
    # the filler set delegates to the principal authority.
    from src.common.principal_names import _INVISIBLE_FILLERS
    if any(ch in _INVISIBLE_FILLERS for ch in value):
        return None
    for index, char in enumerate(value):
        code = ord(char)
        if char in "\n\t":
            continue
        if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF \
                or char == "\u034f":
            return None
        if unicodedata.category(char) in CONTROL_FORMAT_SEPARATOR_CATEGORIES \
                and char not in JOINER_CHARS:
            return None
        if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
            neighbours = value[max(0, index - 1):index] \
                + value[index + 1:index + 2]
            if any(c.isascii() and c.isalnum() for c in neighbours):
                return None
    return value


def _folded_enum(value: Any, allowed: Any) -> Optional[str]:
    # goal-check-f: Completed/fullwidth spellings read
    # pending/medium beside the canonical word; NFKC+case
    # fold reconciles to the table candidate only.
    from src.common.enum_value import canonical_enum_folded_or_none
    if type(value) is str:
        # goal-check-g: entity/percent spellings read the
        # default beside the canonical word; decoding
        # delegates to the protocol authority.
        from src.common.protocol_value import decoded_identity_text
        value = unicodedata.normalize(
            "NFKC", decoded_identity_text(value))
    folded = canonical_enum_folded_or_none(value, allowed)
    if folded is not None or type(value) is not str:
        return folded
    # goal-check-h: wrapped/leet spellings ([completed]/
    # c0mpleted/f41led) read the default beside the canonical
    # word, reviving terminal states; shadow candidates
    # delegate to the retention authority.
    candidates = _shadow_candidates(value)
    for word in allowed:
        if word in candidates:
            return word
    return None


def goal_priority(value: Any) -> str:
    """Priority word (shadow spellings folded), else default."""
    return _folded_enum(value, GOAL_PRIORITIES) or "medium"


def goal_status_name(value: Any) -> str:
    """Exact goal status word (enum value or text), else pending."""
    return _folded_enum(value, GOAL_STATUSES) or "pending"


def task_status_name(value: Any) -> str:
    """Exact task status word (enum value or text), else pending."""
    return _folded_enum(value, TASK_STATUSES) or "pending"


def task_type_name(value: Any) -> str:
    return _judged_label(value, MAX_TYPE_CHARS) or "general"


def depends_on_list(value: Any) -> List[str]:
    """Dependency ids: valid entries only, deduped, bounded.

    A bare string is ONE dependency, never its characters.
    """
    if value is None:
        return []
    # Exact containers only: evil iter hooks forged deps and a
    # huge container was materialised whole before the cap (d).
    if type(value) is str:
        items: Any = [value]
    elif type(value) in (list, tuple, set, frozenset):
        # dag-check-b: scan wider than the collect cap, garbage
        # entries never hide a real dependency behind them.
        # goal-check-g: 10000 garbage entries hid a real dep.
        items = itertools.islice(
            list.__iter__(value) if type(value) is list else iter(value),
            MAX_DEPS * 500)
    else:
        return []
    from src.common.principal_names import shadow_fold_text
    out: List[str] = []
    seen = set()
    for item in items:
        judged = goal_id_or_none(item)
        # goal-check-f: Alice/ALICE/fullwidth were three deps.
        key = shadow_fold_text(judged) if judged else ""
        if judged and key not in seen:
            seen.add(key)
            out.append(judged)
            if len(out) >= MAX_DEPS:
                break
    return out


def task_priority(value: Any) -> int:
    """True int priority clamped to the documented 0..10."""
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, 10)


def _clean_goal_json(value: Any) -> Any:
    # goal-check-f: split-secret values and csrf/jwt synonym
    # keys rode metadata/result past exact-secret cleaning.
    from src.common.auth_value import _sensitive_key
    from src.common.org_value import _split_secret
    # goal-check-g: encoded/unicode-dash secrets rode
    # metadata/result past split-secret cleaning; judgement
    # delegates to the profile secret authority.
    from src.common.profile_value import _secret_shaped

    def _bad_text(item: Any) -> bool:
        return type(item) is str and (
            _split_secret(item) or _secret_shaped(item)
            or _labelled_bad_text(item))

    if type(value) is dict:
        # goal-check-h: leet shadow duplicate keys (4uthor
        # beside author) presented two identities; one
        # identity first-wins, folding delegates to retention.
        out: Dict[str, Any] = {}
        seen = set()
        for k, v in value.items():
            # goal-check-h: count keys (token_count) were
            # dropped as sensitive beside their true count;
            # a true-int count value keeps (privacy定版).
            count_key = type(k) is str and type(v) is int and any(
                word.endswith("count")
                for word in _shadow_candidates(k))
            if type(k) is not str \
                    or (_sensitive_key(k) and not count_key) \
                    or _bad_text(k) or _bad_text(v):
                continue
            identity = frozenset(_shadow_candidates(k))
            if identity & seen:
                continue
            seen |= identity
            out[k] = _clean_goal_json(v)
        return out
    if type(value) is list:
        return [_clean_goal_json(v) for v in value
                if not _bad_text(v)]
    if _bad_text(value):
        return None
    return value


def goal_metadata(value: Any) -> Dict[str, Any]:
    """Metadata dict cleaned of secret keys / NaN / containers."""
    if type(value) is not dict:
        return {}
    # shard22: judged_jsonable nulls labelled/split-secret
    # values before _clean_goal_json can drop the key, leaving
    # {"note": None}; prune against the original (log_value
    # sole authority), original None fields keep.
    cleaned = _clean_goal_json(
        prune_judged_none(value, judged_jsonable(value)))
    return cleaned if isinstance(cleaned, dict) else {}


def goal_result(value: Any) -> Any:
    """Persistable result: bounded JSON-safe copy, secrets dropped."""
    return _clean_goal_json(
        prune_judged_none(value, judged_jsonable(value)))


def goal_epoch(value: Any, *, default_now: bool = True) -> Optional[float]:
    """Finite epoch seconds, else now (or None when optional)."""
    # Exact numeric: subclass hooks forged epochs and a giant
    # int crashed float() conversion (d).
    if type(value) not in (int, float):
        return time.time() if default_now else None
    if type(value) is int and value.bit_length() > 63:
        return time.time() if default_now else None
    epoch = float(value)
    # goal-check-f: far-future stamps read fresh; -0.0 was
    # non-canonical.  Seven-day clock skew keeps.
    if not math.isfinite(epoch) or epoch < 0 \
            or epoch > time.time() + 7 * 86400:
        return time.time() if default_now else None
    return epoch + 0.0


def goal_flag(value: Any) -> bool:
    """Only a real True enables (``"false"`` never does)."""
    return judged_flag(value)


def goal_error_text(error: Any) -> str:
    """Owner-visible failure reason: real message, secret-redacted.

    Class-name-only errors ("DelegationRejected") hide why a task
    failed (cycle/depth/cap) from the owner; raw text may carry
    secrets. Redact via the redaction authority, bound length,
    fall back to the type name when no safe text remains.
    """
    name = type(error).__name__ if isinstance(error, BaseException) else "Error"
    try:
        text = str(error) if isinstance(error, BaseException) else ""
    except Exception:
        text = ""
    if not text.strip():
        return name
    from src.common.org_value import _split_secret
    from src.common.profile_value import _secret_shaped
    from src.common.redaction import redact_text
    # goal-check-g: ESC/BEL/C1 terminal injection and encoded
    # secrets rode the owner-visible error verbatim.
    text = "".join(
        ch for ch in text
        if ch in "\n\t" or unicodedata.category(ch) not in CONTROL_FORMAT_SEPARATOR_CATEGORIES)
    cleaned = redact_text(text[:4000]).strip()
    if _split_secret(cleaned) or _secret_shaped(cleaned) \
            or _labelled_bad_text(cleaned):
        return name
    return cleaned[:2000] if cleaned else name


def goal_count(value: Any) -> int:
    """True non-negative count, else 0 (never bool/str/NaN)."""
    return clamped_int(value, 0, 0, 10 ** 9)


# ── goal-check-b 20261227: goal-notify contract + adapter ──
# Residual faces: dual-engine goal-notify envelope/build/unwrap/
# transport echoed container reprs (secrets included), crashed on
# unhashable method / bare params / non-mapping response, sidecar
# outcome or adapter entry, and the adapter rode container goal
# text / verdict counts into the user notification body with
# unbounded task/artifact facts into IPC.  Judgement delegates to
# failure_value; no second copy.

MAX_FACT_ITEMS = 1000
MAX_FACT_TEXT_CHARS = 256


def goal_space_or_none(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    judged = failure_space_or_none(value)
    if judged is None or judged == "global_legacy":
        return judged
    # goal-check-h: wrapped/variant Space ids ([Acme]/Acme•)
    # rode beside the bare Space; judgement delegates to the
    # space authority (global_legacy sentinel keeps).
    from src.common.space_value import space_id_or_none
    return space_id_or_none(judged)


def goal_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'goal notify core refused')


def goal_count_text(value: Any) -> str:
    """Verdict failed-count as bounded decimal text, else "0".

    Container/secret/garbage counts never repr into the body;
    a real int or decimal string (optional minus) passes bounded.
    """
    # Exact types + ASCII digits only: Arabic-Indic digits rode
    # verbatim and subclass hooks ran (d); canonical form.
    if type(value) is int:
        return str(max(-10 ** 12, min(10 ** 12, value)))
    if type(value) is str and len(value) <= 64:
        # goal-check-h: fullwidth/wrapped counts (４００/
        # [400]) read 0 beside the true count.
        text = unicodedata.normalize("NFKC", value).strip()
        if len(text) >= 2 and text[0] in "[(«" \
                and text[-1] in "])»":
            text = text[1:-1].strip()
        digits = text[1:] if text.startswith("-") else text
        if digits and digits.isascii() and digits.isdigit() \
                and len(digits) <= 18:
            return str(int(text))
    return "0"


def goal_entry_or_empty(value: Any) -> Dict[str, Any]:
    """Adapter entry row: real mapping only, else empty (fail closed)."""
    # Exact dict, plain copy: subclass get hooks forged fields
    # and the caller alias could refill after judgement (d).
    # goal-check-g: the shallow copy still aliased nested
    # lists; the bounded exact-JSON copy delegates to audit.
    if type(value) is not dict:
        return {}
    from src.common.audit_value import _plain_copy_or_none
    ok, copied = _plain_copy_or_none(value)
    return copied if ok and type(copied) is dict else {}


# ── goal-check-c 20261227: owner snapshot + a3m goal faces ──
# Residual faces: owner _goals_snapshot crashed whole-table on a
# non-iterable tasks field, rode container goal/task/state/title/
# assignee reprs (secrets included) to the owner page, character-
# split bare-string assignees and was unbounded; a3m goal faces
# str()-ified container bot/goal/state ids (repr fake-matching in
# _find_bot), crashed on non-dict goal/bot rows and garbage limit,
# and rode container result + exception text into records/replies.

MAX_SNAPSHOT_GOALS = 1000
MAX_SNAPSHOT_TASKS = 1000
MAX_ASSIGNEES = 100


def goal_label(value: Any, max_chars: int = MAX_ID_CHARS) -> str:
    """Bounded single-line label, else "" (never a container repr)."""
    return _judged_label(value, max_chars) or ""


def goal_title(value: Any, max_chars: int = 200) -> str:
    """Bounded goal title text, else "" (container never reprs).

    Secret-shaped titles never ride to the owner page and a
    garbage cap crashed the slice (d).
    """
    if type(max_chars) is not int or not 1 <= max_chars <= MAX_DESCRIPTION_CHARS:
        return ""
    from src.common.org_value import _split_secret
    from src.common.profile_value import _secret_shaped
    text = goal_text_or_none(value, MAX_DESCRIPTION_CHARS)
    if not text or secret_shaped_text(text[:max_chars]) \
            or _split_secret(text[:max_chars]) \
            or _secret_shaped(text[:max_chars]) \
            or _labelled_bad_text(text[:max_chars]):
        return ""
    return text[:max_chars]


def goal_rows(value: Any, cap: int = MAX_SNAPSHOT_TASKS) -> List[Dict[str, Any]]:
    """Dict rows only, capped; bare/dict/scalar shapes read empty."""
    # Exact containers/rows + exact cap: evil iter/get hooks
    # forged rows, garbage cap crashed (d).
    if type(cap) is not int or not 1 <= cap <= 100000:
        return []
    if type(value) not in (list, tuple):
        return []
    # goal-check-g: slicing the first cap raw rows let a
    # garbage prefix hide every real row, and returned rows
    # aliased the caller's dicts.  Scan wider, collect cap
    # judged copies (audit plain-copy authority).
    from src.common.audit_value import _plain_copy_or_none
    scan = cap * 10
    rows = list.__getitem__(value, slice(scan)) if type(value) is list \
        else tuple.__getitem__(value, slice(scan))
    out: List[Dict[str, Any]] = []
    for row in rows:
        if type(row) is not dict:
            continue
        ok, copied = _plain_copy_or_none(row)
        if ok and type(copied) is dict:
            out.append(copied)
            if len(out) >= cap:
                break
    return out


def goal_assignees(task: Any) -> List[str]:
    """Judged assignee labels: bare string is ONE name, deduped."""
    if type(task) is not dict:
        return []
    from src.common.principal_names import shadow_fold_text
    names: List[str] = []
    seen = set()
    single = goal_label(dict.get(task, "assigned_employee"))
    if single:
        names.append(single)
        seen.add(shadow_fold_text(single))
    raw = dict.get(task, "assigned_employees")
    if type(raw) is str:
        items: Any = [raw]
    elif type(raw) in (list, tuple, set, frozenset):
        # goal-check-g: 400 garbage entries hid a real assignee.
        items = itertools.islice(iter(raw), MAX_ASSIGNEES * 100)
    else:
        items = []
    for item in items:
        judged = goal_label(item)
        key = shadow_fold_text(judged) if judged else ""
        if judged and key not in seen:
            seen.add(key)
            names.append(judged)
            if len(names) >= MAX_ASSIGNEES:
                break
    return sorted(names[:MAX_ASSIGNEES])


def goal_limit(value: Any, default: int = 5, cap: int = 100) -> int:
    """True-int limit clamped 0..cap; garbage reads the default."""
    # Garbage default/cap read the safe default, never crash or
    # widen; subclass comparison hooks never run (d).
    if type(default) is not int or not 0 <= default <= 100000:
        default = 5
    if type(cap) is not int or not 0 <= cap <= 100000:
        return default
    if type(value) is not int:
        return default
    return max(0, min(cap, value))


# ── goal-check-d 20261227: authority residual shapes ──
# judge_single_line alone let secret-shaped ids/labels/types
# ride and NFD/NFC split identities; goal_text accepted evil
# subclasses, invisible/surrogate text and garbage/astronomical
# caps; priority/deps/rows/assignees ran evil eq/iter/get hooks;
# epoch giant int crashed float(); count_text rode Arabic-Indic
# digits; entry aliased caller dicts; title rode secret text and
# crashed on garbage caps; limit garbage default/cap crashed.

# -- goal-check-f 20261228: residual new shapes --
# Namespace/windows/ADS/encoded/traversal goal ids rode beside
# bare ids; split-secret rode id/type/title/metadata/result/
# error; case/fullwidth shadow duplicates in deps/assignees;
# status/priority shadow spellings read pending/medium; PUA/
# leading-mark text rode; far-future epoch read fresh, -0.0
# non-canonical.  Judgement delegates principal/path/grant/org/
# auth authorities, no second copy.

# -- goal-check-g 20261228: residual new shapes --
# Entity/injection/edge goal ids, encoded secret in title/
# metadata/error, blank-glyph text, garbage-prefix rows/
# assignees/deps, shadow duplicate state keys, encoded enum
# spellings and live nested aliases rode past a-f.  Judgement
# delegates profile/principal/protocol/audit authorities.

# -- goal-check-h 20261228: residual new shapes --
# Non-ASCII namespace / leet reserved goal ids, bare-email id
# refused, wrapped/leet enums reading the default (terminal
# revival), shadow duplicate metadata keys, hyphen-labelled
# PII/secret values in metadata/title/error, fullwidth/wrapped
# verdict counts and wrapped Space ids rode past a-g.
# Judgement delegates grant/principal/retention/redaction/
# space authorities, no second copy.
