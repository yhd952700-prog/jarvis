"""Skill record residual judgement (skill-check 20261227).

Single authority for the skill-store faces the TS record core
never judged: it only received typed facts (lengths, equality
tokens) extracted with ``str(value or "")``, so a container name
or capability item was stored as its repr (secret included),
``enabled="false"`` / ``has_scripts="false"`` bool()-read as
True in create and set_enabled, content/origin/version rode
unbounded, permission_manifest/import_report kept secret keys
and caller aliases, unhashable ids crashed get, and tampered
rows rode list/get verbatim.

Label judgement delegates ``draft_value``; flags delegate
``bool_value.parse_bool_or_none`` (``"false"`` is False,
garbage is None and the write refuses); dict shapes delegate
``metadata_value.metadata_or_empty`` (bounded judged copy,
secret keys stripped).  This module only judges skill shapes.
Stock bad rows are cleaned/skipped on read, never rewritten
or deleted here.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

from src.common.bool_value import parse_bool, parse_bool_or_none
from src.common.draft_value import clean_draft_body, clean_draft_label
from src.common.draft_value import draft_label_or_none
from src.common.metadata_value import metadata_or_empty
from src.common.session_value import secret_shaped_text
from src.common.policy_value import JOINER_CHARS
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_skill_method = _failure_method_or_none

__all__ = [
    "binding_verdict_or_none", "clean_skill_record",
    "judged_skill_method", "judged_skill_params",
    "judged_skill_space", "library_verdict_or_none",
    "record_verdict_or_none",
    "skill_body_or_none", "skill_error_parts",
    "skill_flag_or_none", "skill_id_or_none",
    "skill_label_or_none", "skill_source_or_none",
    "MAX_SKILL_CONTENT", "MAX_SKILL_FIELD",
]

MAX_SKILL_CONTENT = 1_000_000
MAX_SKILL_FIELD = 512
MAX_SKILL_ID = 128

_ALLOWED_SOURCES = ("user", "imported", "learned")
_FORMAT_KEEP = frozenset(JOINER_CHARS)


def skill_label_or_none(
    value: Any, limit: int = MAX_SKILL_FIELD,
) -> Optional[str]:
    """Bounded single-line label, "" unset, None invalid.

    Exact str only (evil strip/__str__ hooks forged labels),
    raw length judged before strip, secret-shaped refused.
    """
    if type(limit) is not int or not 1 <= limit <= 1_000_000:
        return None
    if value is None:
        return ""
    if type(value) is not str or len(value) > limit + 1024:
        return None
    label = draft_label_or_none(value)
    if label is None or len(label) > limit \
            or secret_shaped_text(label):
        return None
    return label


def skill_source_or_none(value: Any) -> Optional[str]:
    """Canonical skill source; evil-eq objects never pass."""
    if type(value) is str and value in _ALLOWED_SOURCES:
        return value
    return None


def skill_body_or_none(
    value: Any, limit: int = MAX_SKILL_CONTENT,
) -> Optional[str]:
    """Verbatim bounded multiline body; None unset/invalid.

    Callers distinguish unset from invalid by checking the
    input is not None.  Controls (except newline/tab), lone
    surrogates and bidi/format chars refuse; text itself is
    never stripped or rewritten.
    """
    if type(limit) is not int or not 1 <= limit <= 1_000_000:
        return None
    if value is None or type(value) is not str:
        return None
    # ci49: a skill body is a document; labelled prose about
    # tokens/accounts is its subject matter, not a credential.
    from src.common.grant_value import _split_secret
    from src.common.redaction import contains_secret
    if len(value) > limit or contains_secret(value) \
            or _split_secret(value):
        return None
    for char in value:
        if char in "\n\t\r":
            continue
        code = ord(char)
        if 0xD800 <= code <= 0xDFFF:
            return None
        category = unicodedata.category(char)
        if category == "Cc":
            return None
        if category == "Cf" and char not in _FORMAT_KEEP:
            return None
    return value


def skill_flag_or_none(value: Any) -> Optional[bool]:
    """Real flag judgement; garbage reads None (refuse)."""
    return parse_bool_or_none(value)


def skill_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token skill id, else None."""
    label = skill_label_or_none(value, MAX_SKILL_ID)
    if not label or any(char.isspace() for char in label):
        return None
    return label


def _clean_label(value: Any, limit: int) -> str:
    label = clean_draft_label(value, limit) \
        if type(value) is str else ""
    return "" if secret_shaped_text(label) else label


def _clean_body(value: Any, limit: int) -> str:
    body = clean_draft_body(value, limit) \
        if type(value) is str else ""
    from src.common.grant_value import _split_secret
    from src.common.redaction import contains_secret
    return "" if contains_secret(body) or _split_secret(body) else body


def _clean_str_list(value: Any, limit: int = 50) -> list[str]:
    if type(value) not in (list, tuple):
        return []
    out: list[str] = []
    for item in value[:limit]:
        label = _clean_label(item, MAX_SKILL_FIELD)
        if label and label not in out:
            out.append(label)
    return out


def _clean_dependencies(value: Any) -> list[dict[str, str]]:
    if type(value) not in (list, tuple):
        return []
    out: list[dict[str, str]] = []
    for row in value[:20]:
        if type(row) is not dict:
            continue
        name = _clean_label(
            dict.get(row, "name"), MAX_SKILL_FIELD)
        if name:
            out.append({
                "name": name,
                "version": _clean_label(
                    dict.get(row, "version"), MAX_SKILL_FIELD),
            })
    return out


def clean_skill_record(record: Any) -> Optional[dict[str, Any]]:
    """Read-face cleaned skill record; None for a bad row.

    Known fields only: unknown/secret keys never ride, flags
    re-judged fail-closed, text/lists/dicts bounded copies.
    A row without a clean id+name is skipped by readers; the
    stock row itself stays on disk untouched.
    """
    if type(record) is not dict:
        return None
    skill_id = skill_id_or_none(dict.get(record, "id"))
    name = _clean_label(dict.get(record, "name"), 80)
    if skill_id is None or not name:
        return None
    source = _clean_label(dict.get(record, "source"), 32)
    content = dict.get(record, "content")
    report = dict.get(record, "import_report")
    return {
        "id": skill_id,
        "name": name,
        "description": _clean_body(
            dict.get(record, "description"), 2000),
        "source": source if source in _ALLOWED_SOURCES else "user",
        "version": _clean_label(
            dict.get(record, "version"), MAX_SKILL_FIELD),
        "author": _clean_label(dict.get(record, "author"), 80),
        "dependencies": _clean_dependencies(
            dict.get(record, "dependencies")),
        "capabilities": _clean_str_list(dict.get(record, "capabilities")),
        "declared_permissions": _clean_str_list(
            dict.get(record, "declared_permissions")),
        "permission_manifest": metadata_or_empty(
            dict.get(record, "permission_manifest")),
        "declared_risk": _clean_label(
            dict.get(record, "declared_risk"), MAX_SKILL_FIELD),
        "content": (
            skill_body_or_none(content)
            if type(content) is str else None),
        "origin": _clean_label(
            dict.get(record, "origin"), MAX_SKILL_FIELD) or None,
        "enabled": parse_bool(dict.get(record, "enabled")),
        "created_at": _clean_label(
            dict.get(record, "created_at"), 64),
        "updated_at": _clean_label(
            dict.get(record, "updated_at"), 64),
        "format": _clean_label(
            dict.get(record, "format"), 64) or "manual",
        "license": _clean_label(
            dict.get(record, "license"), MAX_SKILL_FIELD),
        "allowed_tools": _clean_str_list(
            dict.get(record, "allowed_tools")),
        "metadata": metadata_or_empty(dict.get(record, "metadata")),
        "raw_frontmatter": metadata_or_empty(
            dict.get(record, "raw_frontmatter")),
        "has_scripts": parse_bool(dict.get(record, "has_scripts")),
        "script_refs": _clean_str_list(dict.get(record, "script_refs")),
        "files": _clean_str_list(dict.get(record, "files")),
        "name_source": _clean_label(
            dict.get(record, "name_source"), MAX_SKILL_FIELD),
        "import_report": [
            metadata_or_empty(row)
            for row in report[:50] if type(row) is dict
        ] if type(report) is list else [],
        "execution_allowed": False,
        "source_tier": _clean_label(
            dict.get(record, "source_tier"), MAX_SKILL_FIELD),
        "category": _clean_label(dict.get(record, "category"), 40),
    }


# --- skill binding/library adapter + verdict judgement ---
# (skill-check-b 20261227)
# Both dual adapters stringified a container space into IPC,
# a huge space rode, unhashable method crashed, unknown
# method echoed, bare params crashed, secret params rode,
# non-mapping response/error crashed unwrap while container
# error reprs rode, transport/sidecar exceptions echoed raw,
# a garbage envelope touched the sidecar, and judge bare
# dict(params) crashed. Caller verdict backfill was unjudged:
# indices=[-1] wrapped (rename renamed the wrong employee),
# removed=999 faked, empty="false" read empty,
# include=["false"] included, category count 999 and cmp=999
# faked. Envelope judgement delegates failure_value; verdict
# judgement only accepts the exact TS-core shape consistent
# with the staged facts, garbage reads None and the caller
# fails closed -- this never becomes a second decision path.


def judged_skill_space(value):
    """Bounded single-token envelope Space; garbage reads None.

    skill-check-c: a secret-shaped space rode the envelope;
    a real Space id is never secret-shaped.
    """
    from src.common.failure_value import failure_space_or_none
    space = failure_space_or_none(value)
    if space is None or secret_shaped_text(space):
        return None
    return space


def judged_skill_params(value):
    """Real mapping params, secret keys dropped; else None.

    Wider bounds than the log default (binding/library fact
    lists scale with the table), but anything the cleaner
    would truncate, cycle, or over-nest fails closed instead
    of judging a partial fact list.
    """
    from src.common.failure_value import failure_params_or_none
    if value is None:
        return {}
    if type(value) is not dict:
        # Mapping subclasses: failure cleaner reads them via
        # unbound access; exact dicts take the bound scan.
        cleaned = failure_params_or_none(
            value, max_depth=8, max_items=100000)
        return cleaned
    stack = [(value, 0)]
    seen = set()
    nodes = 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > 2000000 or depth > 8:
            return None
        if type(item) is dict:
            if id(item) in seen or len(item) > 100000:
                return None
            seen.add(id(item))
            stack.extend((v, depth + 1) for v in dict.values(item))
        elif type(item) in (list, tuple):
            if id(item) in seen or len(item) > 100000:
                return None
            seen.add(id(item))
            stack.extend((v, depth + 1) for v in item)
        elif type(item) is str and len(item) > 20000:
            return None
    return failure_params_or_none(
        value, max_depth=8, max_items=100000)


def skill_error_parts(error, label):
    """Judged error parts; neutral message carries the label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label if type(label) is str else type(label).__name__} core refused"
    return parts


def _exact_shape(value, expected):
    """Exact type-and-value match (True never equals 1)."""
    if type(value) is not type(expected):
        return False
    if type(expected) is dict:
        return set(value) == set(expected) and all(
            _exact_shape(value[key], expected[key])
            for key in expected)
    if type(expected) is list:
        return len(value) == len(expected) and all(
            _exact_shape(item, want)
            for item, want in zip(value, expected))
    return value == expected


def _fact_bool(fact, key):
    value = fact.get(key) if type(fact) is dict else None
    return value if type(value) is bool else None


def _fact_nullable_bool(fact, key):
    if type(fact) is not dict:
        return "bad"
    value = fact.get(key)
    if value is None:
        return None
    return value if type(value) is bool else "bad"


def _fact_int(fact, key, minimum=0):
    value = fact.get(key) if type(fact) is dict else None
    if type(value) is not int or value < minimum:
        return None
    return value


def _bool_list(params, key):
    value = params.get(key)
    if type(value) is not list or any(
            type(item) is not bool for item in value):
        return None
    return value


def _int_list(params, key, minimum=0):
    if type(minimum) is not int:
        return None
    value = params.get(key)
    if type(value) is not list or any(
            type(item) is not int or item < minimum
            for item in value):
        return None
    return value


def _same_len(*lists):
    return all(lst is not None for lst in lists) and len(
        {len(lst) for lst in lists}) <= 1


def _binding_matches(params):
    target_id = _fact_bool(params, "target_id_nonempty")
    target_name = _fact_bool(params, "target_name_nonempty")
    has_id = _bool_list(params, "row_id_nonempty")
    id_eq = _bool_list(params, "id_eq")
    name_eq = _bool_list(params, "name_eq")
    id_eq_name = _bool_list(params, "row_id_eq_name")
    if target_id is None or target_name is None or not _same_len(
            has_id, id_eq, name_eq, id_eq_name):
        return None
    out = []
    for index, row_has_id in enumerate(has_id):
        if target_id and row_has_id:
            out.append(id_eq[index])
        elif target_name and name_eq[index]:
            out.append(True)
        else:
            out.append(bool(target_name and id_eq_name[index]))
    return out


def _binding_expected(params):
    phase = params.get("phase")
    if phase == "target_gate":
        name = _fact_bool(params, "target_name_nonempty")
        ident = _fact_bool(params, "target_id_nonempty")
        if name is None or ident is None:
            return None
        return {"action": "ok", "empty": not name and not ident}
    if phase == "rename_gate":
        old = _fact_bool(params, "old_nonempty")
        new = _fact_bool(params, "new_nonempty")
        eq = _fact_bool(params, "old_eq_new")
        if old is None or new is None or eq is None:
            return None
        return {"action": "ok", "proceed": old and new and not eq}
    if phase == "list_all":
        is_dict = _bool_list(params, "is_dict")
        ranks = _int_list(params, "created_rank")
        if not _same_len(is_dict, ranks):
            return None
        indices = sorted(
            (i for i, ok in enumerate(is_dict) if ok),
            key=lambda i: (ranks[i], i))
        return {"action": "ok", "indices": indices}
    if phase == "employees_for_skill":
        skill_eq = _bool_list(params, "skill_eq")
        nonempty = _bool_list(params, "name_nonempty")
        codes = _int_list(params, "name_code")
        ranks = _int_list(params, "name_rank")
        if not _same_len(skill_eq, nonempty, codes, ranks):
            return None
        seen, picked = set(), []
        for i, eq in enumerate(skill_eq):
            if eq and nonempty[i] and codes[i] not in seen:
                seen.add(codes[i])
                picked.append(i)
        picked.sort(key=lambda i: (ranks[i], i))
        return {"action": "ok", "indices": picked}
    if phase == "skills_for_employee":
        name = _fact_bool(params, "target_name_nonempty")
        ident = _fact_bool(params, "target_id_nonempty")
        if name is None or ident is None:
            return None
        if not name and not ident:
            return {"action": "ok", "indices": []}
        matches = _binding_matches(params)
        nonempty = _bool_list(params, "skill_nonempty")
        codes = _int_list(params, "skill_code")
        if not _same_len(matches, nonempty, codes):
            return None
        seen, indices = set(), []
        for i, hit in enumerate(matches):
            if hit and nonempty[i] and codes[i] not in seen:
                seen.add(codes[i])
                indices.append(i)
        return {"action": "ok", "indices": indices}
    if phase == "binding":
        skill_eq = _bool_list(params, "skill_eq")
        matches = _binding_matches(params)
        if not _same_len(skill_eq, matches):
            return None
        index = next(
            (i for i, eq in enumerate(skill_eq)
             if eq and matches[i]), -1)
        return {"action": "ok", "index": index}
    if phase == "bind_gate":
        id_len = _fact_int(params, "employee_id_length")
        actor_len = _fact_int(params, "actor_length")
        if id_len is None or actor_len is None:
            return None
        return {"action": "ok",
                "employee_id_keep": min(id_len, 128),
                "actor_keep": min(actor_len, 120),
                "actor_unknown": actor_len == 0}
    if phase == "bind_match":
        is_dict = _bool_list(params, "is_dict")
        skill_eq = _bool_list(params, "skill_eq")
        matches = _binding_matches(params)
        row_empty = _bool_list(params, "row_id_empty")
        clean = _fact_bool(params, "clean_id_nonempty")
        if clean is None or not _same_len(
                is_dict, skill_eq, matches, row_empty):
            return None
        index = next(
            (i for i, ok in enumerate(is_dict)
             if ok and skill_eq[i] and matches[i]), -1)
        return {"action": "ok", "index": index,
                "backfill_id": bool(
                    index >= 0 and clean and row_empty[index])}
    if phase == "unbind":
        name = _fact_bool(params, "target_name_nonempty")
        ident = _fact_bool(params, "target_id_nonempty")
        if name is None or ident is None:
            return None
        if not name and not ident:
            return {"action": "empty"}
        is_dict = _bool_list(params, "is_dict")
        skill_eq = _bool_list(params, "skill_eq")
        matches = _binding_matches(params)
        if not _same_len(is_dict, skill_eq, matches):
            return None
        keep, removed = [], -1
        for i, ok in enumerate(is_dict):
            if not ok:
                continue
            if skill_eq[i] and matches[i]:
                removed = i
            else:
                keep.append(i)
        return {"action": "ok", "keep": keep, "removed": removed}
    if phase == "remove_skill":
        is_dict = _bool_list(params, "is_dict")
        skill_eq = _bool_list(params, "skill_eq")
        if not _same_len(is_dict, skill_eq):
            return None
        keep = [i for i, ok in enumerate(is_dict)
                if ok and not skill_eq[i]]
        return {"action": "ok", "keep": keep,
                "removed": len(is_dict) - len(keep)}
    if phase == "rename":
        old = _fact_bool(params, "old_nonempty")
        new = _fact_bool(params, "new_nonempty")
        eq = _fact_bool(params, "old_eq_new")
        if old is None or new is None or eq is None:
            return None
        if not old or not new or eq:
            return {"action": "ok", "indices": []}
        is_dict = _bool_list(params, "is_dict")
        name_eq = _bool_list(params, "name_eq")
        if not _same_len(is_dict, name_eq):
            return None
        return {"action": "ok", "indices": [
            i for i, ok in enumerate(is_dict)
            if ok and name_eq[i]]}
    return None


def binding_verdict_or_none(verdict, params):
    """Exact TS binding verdict consistent with staged facts."""
    if type(verdict) is not dict or type(params) is not dict:
        return None
    source = params.get("error_source")
    if source is not None:
        if type(source) is not str or not source:
            return None
        expected = {"action": "raise", "source": source}
    else:
        expected = _binding_expected(params)
    if expected is None or not _exact_shape(verdict, expected):
        return None
    return verdict


def _display_slot(fact):
    category = _fact_bool(fact, "category_nonempty")
    caps = _fact_nullable_bool(fact, "caps_present")
    if category is None or caps == "bad":
        return None
    if category:
        return "category"
    if caps is None:
        return None
    return "capability" if caps else "general"


def _segments(value):
    if value is None:
        return None
    if type(value) is not list or any(
            type(item) is not str or not item.isdigit()
            or not item.isascii() for item in value):
        return "bad"
    return value


def _compare_segments(left, right):
    if left is None or right is None:
        return None
    for i in range(max(len(left), len(right))):
        a = (left[i] if i < len(left) else "0").lstrip("0")
        b = (right[i] if i < len(right) else "0").lstrip("0")
        if len(a) != len(b):
            return -1 if len(a) < len(b) else 1
        if a != b:
            return -1 if a < b else 1
    return 0


def _library_expected(params):
    phase = params.get("phase")
    if phase == "display_category":
        slot = _display_slot(params)
        if slot is None:
            return None
        return {"action": "display_category", "slot": slot}
    if phase == "filter":
        want_tier = _fact_bool(params, "want_tier")
        want_cat = _fact_bool(params, "want_cat")
        needle = _fact_bool(params, "needle")
        rows = params.get("rows")
        if want_tier is None or want_cat is None \
                or needle is None or type(rows) is not list:
            return None
        include = []
        for row in rows:
            if type(row) is not dict:
                return None
            keep = True
            if want_tier:
                tier = _fact_nullable_bool(row, "tier_match")
                if tier is None or tier == "bad":
                    return None
                keep = tier
            if keep and want_cat:
                slot = _display_slot(row)
                if slot is None:
                    return None
                key = {"category": "category_eq",
                       "capability": "cap_eq",
                       "general": "general_eq"}[slot]
                eq = _fact_nullable_bool(row, key)
                if eq is None or eq == "bad":
                    return None
                keep = eq
            if keep and needle:
                hit = _fact_nullable_bool(row, "needle_match")
                if hit is None or hit == "bad":
                    return None
                keep = hit
            include.append(keep)
        return {"action": "filter", "include": include}
    if phase == "categories":
        rows = params.get("rows")
        ranks = params.get("ranks")
        if type(rows) is not list or type(ranks) is not list \
                or any(type(r) is not int for r in ranks):
            return None
        counts = {}
        for row in rows:
            if type(row) is not dict:
                return None
            ids = []
            for side in ("first", "second"):
                fact = row.get(side)
                slot = _display_slot(fact) \
                    if type(fact) is dict else None
                if slot is None:
                    return None
                key = {"category": "category_id",
                       "capability": "cap_id",
                       "general": "general_id"}[slot]
                ident = _fact_int(fact, key)
                if ident is None:
                    return None
                ids.append(ident)
            get_id, key_id = ids
            counts[key_id] = counts.get(get_id, 0) + 1
        if any(ident >= len(ranks) for ident in counts):
            return None
        categories = [
            {"id": ident, "count": count}
            for ident, count in sorted(
                counts.items(), key=lambda kv: ranks[kv[0]])]
        return {"action": "categories", "categories": categories}
    if phase == "compare_versions":
        left = _segments(params.get("left"))
        right = _segments(params.get("right"))
        if left == "bad" or right == "bad":
            return None
        return {"action": "compare_versions",
                "cmp": _compare_segments(left, right)}
    if phase == "catalog":
        record_ids = params.get("record_name_ids")
        rows = params.get("rows")
        if type(record_ids) is not list or type(rows) is not list \
                or any(type(i) is not int for i in record_ids):
            return None
        by_name = {}
        for index, name_id in enumerate(record_ids):
            by_name[name_id] = index
        out = []
        for row in rows:
            if type(row) is not dict:
                return None
            name_id = _fact_int(row, "name_id", minimum=-10**18)
            if name_id is None:
                return None
            record_index = by_name.get(name_id)
            if record_index is None:
                out.append({"record_index": -1,
                            "update_status": "not_installed"})
                continue
            left = _segments(row.get("left"))
            right = _segments(row.get("right"))
            if left == "bad" or right == "bad":
                return None
            cmp_value = _compare_segments(left, right)
            out.append({
                "record_index": record_index,
                "update_status": (
                    "unknown" if cmp_value is None
                    else "update_available" if cmp_value < 0
                    else "current")})
        return {"action": "catalog", "rows": out}
    return None


def library_verdict_or_none(verdict, params):
    """Exact TS library verdict consistent with staged facts."""
    if type(verdict) is not dict or type(params) is not dict:
        return None
    expected = _library_expected(params)
    if expected is None or not _exact_shape(verdict, expected):
        return None
    return verdict


# --- skill record verdict judgement (skill-check-c 20261227) ---
# The record adapter was the one skill dual seam left
# unjudged after skill-check-b: caller backfill trusted the
# verdict verbatim (keep=[-1] wrapped to the last item,
# keep=[999] crashed, a garbage outcome read ok, replay
# ref=999 crashed, a non-mapping verdict crashed). Only the
# exact TS shape consistent with the staged facts passes;
# garbage facts or verdicts read None and the caller fails
# closed -- this never becomes a second decision path.


def _ref_or_bad(fact, key="conv_ref"):
    """Replay ref: None unset, exact int, else "bad"."""
    if type(fact) is not dict:
        return "bad"
    value = fact.get(key)
    if value is None:
        return None
    if type(value) is int and 0 <= value <= 100000:
        return value
    return "bad"


def _replay(fact, key="conv_ref"):
    ref = _ref_or_bad(fact, key)
    if ref == "bad":
        return "bad"
    if ref is None:
        return None
    return {"outcome": "replay", "ref": ref}


def _record_list_expected(fact, cap):
    if type(fact) is not dict:
        return None
    kind = fact.get("kind")
    if kind not in ("none", "str", "list", "other") \
            or type(kind) is not str:
        return None
    if _ref_or_bad(fact, "iter_ref") == "bad":
        return None
    if kind == "none":
        return {"outcome": "ok", "keep": []}
    if kind == "other":
        return ({"outcome": "ok", "keep": []} if cap is None
                else {"outcome": "invalid", "code": "not_list"})
    items = fact.get("items")
    if type(items) is not list or len(items) > 100000:
        return None
    keep, seen = [], set()
    for index, item in enumerate(items):
        if type(item) is not dict:
            return None
        replay = _replay(item)
        if replay == "bad":
            return None
        if replay:
            return replay
        empty = _fact_bool(item, "empty")
        token = _fact_int(item, "code", minimum=-1)
        if empty is None or token is None:
            return None
        if empty or token in seen:
            continue
        seen.add(token)
        keep.append(index)
    iter_replay = _replay(fact, "iter_ref")
    if iter_replay:
        return iter_replay
    if cap is not None and len(keep) > cap:
        return {"outcome": "invalid", "code": "too_many"}
    return {"outcome": "ok", "keep": keep}


def _record_deps_expected(fact):
    if type(fact) is not dict:
        return None
    kind = fact.get("kind")
    if kind not in ("list", "other") or type(kind) is not str:
        return None
    if _ref_or_bad(fact, "iter_ref") == "bad":
        return None
    if kind != "list":
        return {"outcome": "ok", "keep": []}
    items = fact.get("items")
    if type(items) is not list or len(items) > 100000:
        return None
    keep, seen = [], set()
    for index, item in enumerate(items):
        if type(item) is not dict:
            return None
        is_dict = _fact_bool(item, "is_dict")
        if is_dict is None:
            return None
        if not is_dict:
            continue
        replay = _replay(item)
        if replay == "bad":
            return None
        if replay:
            return replay
        empty = _fact_bool(item, "empty")
        token = _fact_int(item, "code", minimum=-1)
        if empty is None or token is None:
            return None
        if empty or token in seen:
            continue
        version_replay = _replay(item, "version_ref")
        if version_replay == "bad":
            return None
        if version_replay:
            return version_replay
        seen.add(token)
        keep.append(index)
    iter_replay = _replay(fact, "iter_ref")
    if iter_replay:
        return iter_replay
    return {"outcome": "ok", "keep": keep[:20]}


def _record_field(plan, key, fact):
    replay = _replay(fact)
    if replay == "bad":
        return "bad"
    if replay:
        return replay
    plan[key] = True
    return None


def _record_shape(plan, key, kind, fact, package=False):
    """One create/package shaping field; verdict or None."""
    if type(fact) is not dict:
        return "bad"
    if kind in ("list", "deps"):
        verdict = (_record_deps_expected(fact) if kind == "deps"
                   else _record_list_expected(fact, None))
        if verdict is None:
            return "bad"
        if verdict["outcome"] != "ok":
            return verdict
        plan[key] = verdict["keep"]
        return None
    if kind in ("author", "category"):
        verdict = _record_field(plan, key, fact)
        if verdict:
            return verdict
        length = _fact_int(fact, "length")
        if length is None or length > 1000000:
            return "bad"
        plan[f"{key}_keep"] = min(
            length, 80 if kind == "author" else 40)
        return None
    if kind == "manifest":
        verdict = _record_field(plan, key, fact)
        if verdict:
            return verdict
        is_dict = _fact_bool(fact, "is_dict")
        if is_dict is None:
            return "bad"
        plan[key] = ("copy" if is_dict
                     else "skip" if package else "empty")
        return None
    if kind == "dict":
        is_dict = _fact_bool(fact, "is_dict")
        if is_dict is None:
            return "bad"
        plan[key] = "passthrough" if is_dict else "empty"
        return None
    if kind == "fmt":
        verdict = _record_field(plan, key, fact)
        if verdict:
            return verdict
        present = _fact_bool(fact, "present")
        if present is None:
            return "bad"
        plan[key] = "use" if present else "default"
        return None
    if kind == "report":
        is_list = _fact_bool(fact, "is_list")
        rows = fact.get("rows")
        if is_list is None or type(rows) is not list \
                or len(rows) > 100000 or any(
                    type(row) is not bool for row in rows):
            return "bad"
        plan[key] = [i for i, row in enumerate(rows[:50])
                     if is_list and row]
        return None
    if kind == "description":
        verdict = _record_expected("description", fact)
        if verdict is None:
            return "bad"
        if verdict["outcome"] == "ok":
            plan[key] = True
            return None
        return verdict
    return _record_field(plan, key, fact)


_CREATE_ORDER = [
    ("version", "field"), ("author", "author"),
    ("dependencies", "deps"),
    ("declared_permissions", "list"),
    ("permission_manifest", "manifest"),
    ("declared_risk", "field"), ("enabled", "field"),
    ("fmt", "fmt"), ("license", "field"),
    ("allowed_tools", "list"), ("metadata", "dict"),
    ("raw_frontmatter", "dict"), ("has_scripts", "field"),
    ("script_refs", "list"), ("files", "list"),
    ("name_source", "field"), ("import_report", "report"),
    ("source_tier", "field"), ("category", "category"),
]
_PACKAGE_ORDER = [
    ("version", "field"), ("author", "author"),
    ("dependencies", "deps"), ("description", "description"),
    ("source_tier", "field"), ("category", "category"),
    ("declared_permissions", "list"),
    ("permission_manifest", "manifest"),
]


def _record_expected(op, params):
    if type(params) is not dict:
        return None
    if op == "source":
        replay = _replay(params)
        if replay == "bad":
            return None
        if replay:
            return replay
        eq = params.get("eq")
        if type(eq) is not list or len(eq) > 100 or any(
                type(item) is not bool for item in eq):
            return None
        return ({"outcome": "ok"} if any(eq)
                else {"outcome": "invalid",
                      "code": "unknown_source"})
    if op in ("name", "description"):
        replay = _replay(params)
        if replay == "bad":
            return None
        if replay:
            return replay
        length = _fact_int(params, "length")
        if length is None or length > 1000000:
            return None
        if op == "name":
            empty = _fact_bool(params, "empty")
            if empty is None:
                return None
            if empty:
                return {"outcome": "invalid", "code": "empty"}
            if length > 80:
                return {"outcome": "invalid",
                        "code": "too_long"}
        elif length > 2000:
            return {"outcome": "invalid", "code": "too_long"}
        return {"outcome": "ok"}
    if op == "capabilities":
        return _record_list_expected(params, 50)
    if op == "str_list":
        return _record_list_expected(params, None)
    if op == "dependencies":
        return _record_deps_expected(params)
    if op in ("conflict", "find"):
        target = _fact_int(params, "target_code", minimum=-1)
        rows = params.get(
            "existing" if op == "conflict" else "records")
        if target is None or type(rows) is not list \
                or len(rows) > 100000:
            return None
        for index, row in enumerate(rows):
            if type(row) is not dict:
                return None
            if op == "conflict":
                is_dict = _fact_bool(row, "is_dict")
                skip = _fact_bool(row, "skip")
                if is_dict is None or skip is None:
                    return None
                if not is_dict or skip:
                    continue
            replay = _replay(row)
            if replay == "bad":
                return None
            if replay:
                return replay
            token = _fact_int(row, "code", minimum=-1)
            if token is None:
                return None
            if token == target:
                return ({"outcome": "conflict", "index": index}
                        if op == "conflict"
                        else {"outcome": "ok", "index": index})
        return ({"outcome": "ok"} if op == "conflict"
                else {"outcome": "ok", "index": -1})
    if op in ("create_fields", "package_fields"):
        package = op == "package_fields"
        plan = {}
        for key, kind in (_PACKAGE_ORDER if package
                          else _CREATE_ORDER):
            fact = params.get(key)
            if type(fact) is not dict:
                return None
            if package:
                present = _fact_bool(fact, "present")
                if present is None:
                    return None
                if not present:
                    continue
            verdict = _record_shape(
                plan, key, kind, fact, package=package)
            if verdict == "bad":
                return None
            if verdict:
                return verdict
        return {"outcome": "ok", "plan": plan}
    return None


def record_verdict_or_none(op, verdict, params):
    """Exact TS record verdict consistent with staged facts."""
    if type(op) is not str or type(verdict) is not dict:
        return None
    expected = _record_expected(op, params)
    if expected is None or not _exact_shape(verdict, expected):
        return None
    return verdict


_PERMISSIVE_SKILL_LICENSES = frozenset({
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC"})


def judged_skill_pack_admission(source, pinned_version, bucket,
                                skill_name, description_present,
                                license_name, owner_approved,
                                scripts_present, scripts_reviewed,
                                install_count):
    """mattpocock/skills audit (queue 134): external SKILL.md packs
    install one pinned, promoted, described skill at a time; the
    upstream defaults (floating main, whole pack) never enter."""
    if type(source) is not str or not source.strip():
        return None
    if type(pinned_version) is not str:
        return None
    if type(bucket) is not str or type(skill_name) is not str \
            or not skill_name.strip() or skill_name == "*":
        return None
    if type(description_present) is not bool \
            or type(owner_approved) is not bool \
            or type(scripts_present) is not bool \
            or type(scripts_reviewed) is not bool:
        return None
    if type(license_name) is not str:
        return None
    if type(install_count) is not int or install_count < 1:
        return None
    if not pinned_version.strip() \
            or pinned_version.strip().lower() in (
                "latest", "main", "master", "head"):
        return "refuse_unpinned_version"
    if install_count > 1:
        return "refuse_whole_pack_install"
    if bucket != "promoted":
        return "refuse_unpromoted_bucket"
    if not description_present:
        return "refuse_no_trigger_description"
    if license_name not in _PERMISSIVE_SKILL_LICENSES:
        return "refuse_restricted_license"
    if scripts_present and not scripts_reviewed:
        return "refuse_unreviewed_scripts"
    if not owner_approved:
        return "refuse_owner_not_approved"
    return "install_skill"


def skill_pack_may_install(**kwargs):
    return judged_skill_pack_admission(**kwargs) == "install_skill"
