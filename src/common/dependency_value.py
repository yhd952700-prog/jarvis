"""Dependency shape judgement sole authority
(dependency-check 2026-12-27).

Residual dependency surfaces took tampered shapes straight
through: the skill dependency adapter stringified a container
space (secret fields included) into the IPC envelope, a huge
space rode, an unhashable method crashed ``build_request``,
an unknown method echoed, bare-string params crashed,
secret-named params rode into the request, non-mapping
responses/errors crashed ``unwrap_response`` while container
error name/message rode repr into the raised error, refusal
params carried secrets, transport/sidecar exceptions echoed
their raw text, a garbage envelope touched the sidecar, a
non-mapping sidecar outcome crashed, and ``judge`` bare
``dict(params)`` crashed; the common dependency probe crashed
on a non-mapping verdict and echoed container action/source
reprs. Judgement delegates to ``failure_value``; garbage
fails closed, nothing echoes. Probe contract adapters
(probe-check) and TS cores are not redone.
"""
from __future__ import annotations

from collections.abc import Mapping

__all__ = [
    "check_verdict_or_none",
    "dependency_error_parts",
    "dependents_verdict_or_none",
    "dependency_verdict_action",
    "judged_dependency_method",
    "judged_dependency_params",
    "judged_dependency_space",
    "normalize_verdict_or_none",
]


def judged_dependency_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_dependency_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_dependency_params(value):
    """Real mapping params, secret-named keys dropped; else None.

    dependency-check-b: the generic cleaner drops ``id_token``
    as a secret pair, which silently broke the TS exclude
    judgement (the excluded record was found again; the caller
    probe masked it). An exact-int ``id_token`` is an identity
    index fact, restored after cleaning; a string one is not.
    A facts list truncated by the cleaner bound fails closed
    instead of judging a partial list.
    """
    from src.common.failure_value import failure_params_or_none
    cleaned = failure_params_or_none(value)
    if cleaned is None or type(value) is not dict:
        return cleaned
    for key in ("records", "deps", "items"):
        original = value.get(key)
        if type(original) is list:
            kept = cleaned.get(key)
            if type(kept) is not list or len(kept) != len(original):
                return None
    records = value.get("records")
    kept_records = cleaned.get("records")
    if type(records) is list and type(kept_records) is list:
        for original, kept in zip(records, kept_records):
            if type(original) is dict and type(kept) is dict:
                token = original.get("id_token")
                if type(token) is int and abs(token) <= 10 ** 18:
                    kept["id_token"] = token
    return cleaned


def dependency_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def dependency_verdict_action(verdict):
    """Bounded action label from a judged verdict; else empty.

    A non-mapping verdict or container action reads empty,
    never repr, so callers fail closed on the unknown action.
    """
    from src.common.failure_value import failure_verdict_text
    if not isinstance(verdict, Mapping):
        return ""
    return failure_verdict_text(verdict, "action")


# --- verdict backfill judgement (dependency-check-b) ---
# The three callers refilled rows/notes/dependents straight
# from the verdict: an unknown outcome or a missing keep /
# rows / indices silently dropped declared dependencies,
# truncated check rows read as no problem (a missing
# dependency installed), empty dependents allowed uninstall,
# -1 indices wrapped to the last entry, duplicates repeated,
# a container invalid code echoed its secret, and non-mapping
# verdicts crashed. Only the exact TS-core shapes consistent
# with the staged facts pass; garbage reads None and the
# caller fails closed with a neutral contract error.

def _exact_int(value):
    return type(value) is int


def _indices(value, count):
    if type(value) is not list:
        return None
    out = []
    for item in value:
        if not _exact_int(item) or item < 0 or item >= count:
            return None
        if out and item <= out[-1]:
            return None
        out.append(item)
    return out


def _refs(facts, keys):
    out = set()
    for fact in facts:
        if type(fact) is not dict:
            continue
        for key in keys:
            ref = fact.get(key)
            if _exact_int(ref) and ref >= 0:
                out.add(ref)
    return out


def _replay(verdict, valid_refs, index_count, dep_counts=None):
    keys = set(verdict)
    if not {"outcome", "ref"} <= keys:
        return None
    if not keys <= {"outcome", "ref", "index", "dep_index"}:
        return None
    ref = verdict.get("ref")
    if not _exact_int(ref) or ref not in valid_refs:
        return None
    if "index" in verdict:
        index = verdict["index"]
        if not _exact_int(index) or index < 0 \
                or index >= index_count:
            return None
        if "dep_index" in verdict:
            dep_index = verdict["dep_index"]
            bound = dep_counts[index] if dep_counts else 0
            if not _exact_int(dep_index) or dep_index < 0 \
                    or dep_index >= bound:
                return None
    elif "dep_index" in verdict:
        return None
    return verdict


def _normalize_item_valid(fact):
    if type(fact) is not dict:
        return False
    if fact.get("kind") not in ("str", "dict"):
        return False
    if fact.get("sep_error") is True \
            or fact.get("version_error") is True:
        return False
    if fact.get("name_present") is not True:
        return False
    if fact.get("constraint_present") is True \
            and fact.get("constraint_ok") is not True:
        return False
    token = fact.get("name_token")
    return _exact_int(token) and token >= 0


def _normalize_refs(items, iter_ref):
    refs = _refs(items, ("conv_ref", "constraint_ref", "casefold_ref"))
    if _exact_int(iter_ref) and iter_ref >= 0:
        refs.add(iter_ref)
    return refs


def normalize_verdict_or_none(verdict, raw_kind, items, iter_ref,
                              max_keep=20):
    """Judged normalize verdict consistent with staged facts."""
    if type(verdict) is not dict or type(items) is not list:
        return None
    outcome = verdict.get("outcome")
    if outcome == "replay":
        return _replay(
            verdict, _normalize_refs(items, iter_ref), len(items))
    if raw_kind == "none":
        if verdict == {"outcome": "ok", "keep": []}:
            return verdict
        return None
    if raw_kind != "list":
        if verdict == {"outcome": "invalid", "code": "not_list"}:
            return verdict
        return None
    refs = _normalize_refs(items, iter_ref)
    if outcome == "ok":
        if set(verdict) != {"outcome", "keep"} or refs:
            return None
        keep = _indices(verdict.get("keep"), len(items))
        if keep is None or len(keep) > max_keep:
            return None
        if not all(_normalize_item_valid(f) for f in items):
            return None
        seen = set()
        expected = []
        for index, fact in enumerate(items):
            if fact["name_token"] in seen:
                continue
            seen.add(fact["name_token"])
            expected.append(index)
        return verdict if keep == expected else None
    if outcome != "invalid":
        return None
    code = verdict.get("code")
    if code == "too_many":
        if set(verdict) != {"outcome", "code", "count"} or refs:
            return None
        count = verdict.get("count")
        if not _exact_int(count) or count <= max_keep \
                or count > len(items):
            return None
        if not all(_normalize_item_valid(f) for f in items):
            return None
        distinct = {f["name_token"] for f in items}
        return verdict if count == len(distinct) else None
    if code not in ("unparsable_other", "unparsable_item",
                    "version_unparsable", "missing_name",
                    "constraint_unparsable"):
        return None
    if set(verdict) != {"outcome", "code", "index"}:
        return None
    index = verdict.get("index")
    if not _exact_int(index) or index < 0 or index >= len(items):
        return None
    # Prior items must have passed, else TS judged earlier.
    if not all(_normalize_item_valid(f) for f in items[:index]):
        return None
    if _normalize_refs(items[:index], None):
        return None
    fact = items[index]
    if type(fact) is not dict or _exact_int(fact.get("conv_ref")):
        return None
    if code == "unparsable_other":
        ok = fact.get("kind") == "other"
    elif code == "unparsable_item":
        ok = fact.get("kind") == "str" \
            and fact.get("sep_error") is True
    elif code == "version_unparsable":
        ok = fact.get("kind") == "dict" \
            and fact.get("version_error") is True
    elif code == "missing_name":
        ok = fact.get("kind") in ("str", "dict") \
            and fact.get("sep_error") is not True \
            and fact.get("version_error") is not True \
            and fact.get("name_present") is not True
    else:
        ok = fact.get("kind") in ("str", "dict") \
            and fact.get("sep_error") is not True \
            and fact.get("version_error") is not True \
            and fact.get("name_present") is True \
            and not _exact_int(fact.get("constraint_ref")) \
            and fact.get("constraint_present") is True \
            and fact.get("constraint_ok") is not True
    return verdict if ok else None


_CHECK_ROWS = {
    ("missing", "missing", True),
    ("satisfied", "satisfied_no_constraint", False),
    ("satisfied", "satisfied", False),
    ("version_unmet", "unmet", True),
    ("version_unmet", "uncomparable", True),
}


def check_verdict_or_none(verdict, deps, records,
                          exclude_present, exclude_token, extra_refs):
    """Judged check verdict consistent with staged facts."""
    if type(verdict) is not dict or type(deps) is not list \
            or type(records) is not list:
        return None
    refs = _refs(records, ("id_ref", "name_ref"))
    refs |= _refs(deps, ("conv_ref", "casefold_ref", "version_ref"))
    for ref in extra_refs or []:
        if _exact_int(ref) and ref >= 0:
            refs.add(ref)
    outcome = verdict.get("outcome")
    if outcome == "replay":
        return _replay(verdict, refs,
                       max(len(records), len(deps)))
    if outcome != "ok" or set(verdict) != {"outcome", "rows"}:
        return None
    if refs:
        return None
    rows = verdict.get("rows")
    if type(rows) is not list or len(rows) != len(deps):
        return None
    for dep, row in zip(deps, rows):
        if type(dep) is not dict or type(row) is not dict:
            return None
        if set(row) != {"status", "note_kind", "problem",
                        "found_index"}:
            return None
        combo = (row.get("status"), row.get("note_kind"),
                 row.get("problem"))
        if combo not in _CHECK_ROWS \
                or type(row.get("problem")) is not bool:
            return None
        token = dep.get("name_token")
        if not _exact_int(token):
            return None
        found = -1
        for index, record in enumerate(records):
            if type(record) is not dict:
                return None
            if exclude_present is True \
                    and record.get("id_token") == exclude_token:
                continue
            if record.get("name_token") == token:
                found = index
        if row.get("found_index") != found \
                or not _exact_int(row.get("found_index")):
            return None
        if found < 0:
            expected = ("missing", "missing", True)
        elif dep.get("constraint_present") is not True:
            expected = ("satisfied", "satisfied_no_constraint", False)
        elif dep.get("version_ok") is True:
            expected = ("satisfied", "satisfied", False)
        elif dep.get("version_ok") is False:
            expected = ("version_unmet", "unmet", True)
        else:
            expected = ("version_unmet", "uncomparable", True)
        if combo != expected:
            return None
    return verdict


def dependents_verdict_or_none(verdict, records, target_token,
                               exclude_present, exclude_token,
                               extra_refs):
    """Judged dependents verdict consistent with staged facts."""
    if type(verdict) is not dict or type(records) is not list:
        return None
    refs = _refs(
        records, ("id_ref", "deps_ref", "deps_iter_ref", "refill_ref"))
    dep_counts = []
    for record in records:
        deps = record.get("deps") if type(record) is dict else None
        dep_counts.append(len(deps) if type(deps) is list else 0)
        if type(deps) is list:
            refs |= _refs(deps, ("conv_ref",))
    for ref in extra_refs or []:
        if _exact_int(ref) and ref >= 0:
            refs.add(ref)
    outcome = verdict.get("outcome")
    if outcome == "replay":
        return _replay(verdict, refs, len(records), dep_counts)
    if outcome != "ok" or set(verdict) != {"outcome", "indices"}:
        return None
    if any(_exact_int(r) and r >= 0 for r in (extra_refs or [])):
        return None
    indices = _indices(verdict.get("indices"), len(records))
    if indices is None or not _exact_int(target_token):
        return None
    expected = []
    for index, record in enumerate(records):
        if type(record) is not dict \
                or _exact_int(record.get("id_ref")):
            return None
        if exclude_present is True \
                and record.get("id_token") == exclude_token:
            continue
        if _exact_int(record.get("deps_ref")):
            return None
        deps = record.get("deps")
        if type(deps) is not list:
            return None
        matched = False
        for dep in deps:
            if type(dep) is not dict \
                    or _exact_int(dep.get("conv_ref")):
                return None
            if dep.get("name_token") == target_token:
                matched = True
                break
        if matched:
            if _exact_int(record.get("refill_ref")):
                return None
            expected.append(index)
        elif _exact_int(record.get("deps_iter_ref")):
            return None
    return verdict if indices == expected else None
