"""Human-decision wait shape judgement sole authority.

Human-check 20261227: a2b human waits let a viewer with
``is_root="false"`` (truthy string) bypass the person gate and
read another person's question/context, spread tampered stock
rows verbatim (secret keys riding), crashed status/list on
non-dict rows, stringified container task/question/context/
person/owner/bot into the approval and state, and accepted
unbounded question/context. This module judges those shapes
fail-closed; stock bad rows are skipped on read, never rewritten
or deleted here.
"""
from __future__ import annotations

from typing import Any, Optional
import unicodedata

__all__ = [
    "MAX_HUMAN_WAITS", "MAX_PARTICIPANTS", "MAX_PARTICIPANT_SESSIONS",
    "clean_notice_audit", "clean_op_log", "clean_participant_rows",
    "clean_responsible_rows", "clean_wait_record", "judged_context",
    "judged_id", "judged_limit", "judged_optional_id",
    "judged_optional_participant_id", "judged_participant_id",
    "judged_question", "judged_responsible", "judged_text",
    "viewer_is_root", "viewer_principal", "viewer_subtree",
]

MAX_ID = 256
MAX_PARTICIPANTS = 100
MAX_PARTICIPANT_SESSIONS = 1000
MAX_HUMAN_WAITS = 1000
MAX_QUESTION = 4000
MAX_CONTEXT = 20000
MAX_NOTICE_VIOLATIONS = 1000

# ZWNJ/ZWJ are real name joiners (principal_or_none keeps them);
# every other format char spoofs identity/text on screen.
_FORMAT_KEEP = frozenset("\u200c\u200d")


def _unsafe_char(c: str, *, multiline: bool, identity: bool) -> bool:
    if multiline and c in "\n\t":
        return False
    if unicodedata.category(c) in ("Cc", "Cs", "Zl", "Zp"):
        return True
    if unicodedata.category(c) == "Cf" and c not in _FORMAT_KEEP:
        return True
    # Human-check-c: soft hyphen/ALM/word-joiner rode as identity;
    # CGJ/variation-selector/tag marks are invisible in a name/id
    # (variation selectors stay legal in body text: emoji).
    if identity and (ord(c) == 0x034F
                     or 0xFE00 <= ord(c) <= 0xFE0F
                     or 0xE0100 <= ord(c) <= 0xE01EF):
        return True
    return False


def _bad(value: Any, limit: int, *, multiline: bool = False,
         identity: bool = False) -> bool:
    if type(value) is not str or len(value) > limit:
        return True
    return any(_unsafe_char(c, multiline=multiline, identity=identity)
               for c in value)


def _secret(value: str) -> bool:
    from .redaction import contains_secret
    return contains_secret(value)


def judged_id(value: Any) -> Optional[str]:
    """Exact bounded single-line non-blank id, else None.

    Secret-shaped ids never ride as a participant/session name.
    """
    if _bad(value, MAX_ID, identity=True) or not value.strip():
        return None
    clean = unicodedata.normalize("NFC", value.strip())
    return None if _secret(clean) else clean


def judged_participant_id(value: Any) -> Optional[str]:
    """Participant identity: human:/NFC spellings are one person.

    Participant-check-b: "alice"/"human:alice" and NFD/NFC names
    listed (and were recorded) as two participants, and the
    reserved ``role:`` namespace could pose as a speaker/owner.
    Folding delegates to the principal_names sole authority.
    """
    if _bad(value, MAX_ID, identity=True) or not value.strip():
        return None
    from .principal_names import (
        is_reserved_role_principal, normalize_principal)
    clean = normalize_principal(value)
    # __unassigned__ is the quarantine marker, never a person
    # (chat_value shared-bot face already refuses it there).
    if not clean or clean == "__unassigned__" \
            or is_reserved_role_principal(clean) or _secret(clean):
        return None
    return clean


def judged_optional_participant_id(value: Any) -> Optional[str]:
    """None/blank reads empty; judged participant id; garbage None."""
    if value is None:
        return ""
    if _bad(value, MAX_ID, identity=True):
        return None
    if not value.strip():
        return ""
    return judged_participant_id(value)


def judged_optional_id(value: Any) -> Optional[str]:
    """None/blank reads empty; exact bounded id; garbage None."""
    if value is None:
        return ""
    if _bad(value, MAX_ID, identity=True):
        return None
    clean = unicodedata.normalize("NFC", value.strip())
    return None if clean and _secret(clean) else clean


def judged_question(value: Any) -> Optional[str]:
    if _bad(value, MAX_QUESTION, multiline=True) or not value.strip():
        return None
    clean = value.strip()
    return None if _secret(clean) else clean


def judged_context(value: Any) -> Optional[str]:
    if value is None:
        return ""
    if _bad(value, MAX_CONTEXT, multiline=True) or _secret(value):
        return None
    return value


def _safe_attr(viewer: Any, name: str) -> Any:
    """Property hooks on a forged viewer must not crash/throw."""
    try:
        return getattr(viewer, name, None)
    except Exception:  # noqa: BLE001 - fail-closed judgement
        return None


def viewer_is_root(viewer: Any) -> bool:
    """Only a real True is root; "false"/1/containers are not."""
    return _safe_attr(viewer, "is_root") is True


def viewer_principal(viewer: Any) -> str:
    principal = judged_optional_participant_id(
        _safe_attr(viewer, "principal"))
    return principal or ""


def viewer_subtree(viewer: Any) -> frozenset:
    """Judged subtree principals; property hooks never throw."""
    from .principal_names import principals_or_empty
    return principals_or_empty(_safe_attr(viewer, "subtree"))


def judged_text(value: Any, limit: int) -> Optional[str]:
    """Exact bounded multiline text (blank ok), else None.

    Secret-shaped text is refused, never stored or echoed.
    Garbage/astronomical caps refuse instead of crashing the
    comparison or silently widening the bound (human-check-c).
    """
    if type(limit) is not int or not 1 <= limit <= MAX_CONTEXT:
        return None
    if _bad(value, limit, multiline=True) or _secret(value):
        return None
    return value


def judged_limit(value: Any, default: int = 50) -> int:
    """Exact int limit clamped 1..1000; garbage reads default.

    A garbage default itself reads 50, never rides out verbatim
    into a comparison (human-check-c).
    """
    if type(default) is not int:
        default = 50
    default = max(1, min(1000, default))
    if type(value) is not int:
        return default
    return max(1, min(1000, value))


def judged_responsible(value: Any) -> Optional[list]:
    """None reads empty; exact list of bounded ids, else None.

    A bare string is garbage, never split into characters.
    """
    if value is None:
        return []
    if type(value) is not list or len(value) > 50:
        return None
    out = []
    for item in value:
        clean = judged_participant_id(item)
        if clean is None:
            return None
        if clean not in out:
            out.append(clean)
    return out


def clean_responsible_rows(value: Any) -> list:
    """Stock responsible list -> first 50 judged participant ids.

    Participant-check-b: a stock list past the write cap judged
    None as a whole and the next record_turn wiped it to [].
    """
    if type(value) is not list:
        return []
    out = []
    # Scan past a garbage head (bounded): first-50 slicing let 50
    # junk rows wipe every later valid id on the next record_turn.
    for item in list.__getitem__(value, slice(1000)):
        clean = judged_participant_id(item)
        if clean and clean not in out:
            out.append(clean)
            if len(out) >= 50:
                break
    return out


def clean_participant_rows(record: Any) -> list:
    """Whitelist participant rows; garbage people/rows skipped.

    Said entries count only when exact dicts with bounded text;
    responsible only exact judged lists. Extra keys never ride.
    Names that clean to the same participant merge into one row
    (stock "alice"/" alice " must not list one person twice).
    """
    if type(record) is not dict:
        return []
    people = dict.get(record, "participants")
    if type(people) is not dict:
        return []
    from itertools import islice
    merged: dict = {}
    for name in islice(people, 1000):
        clean_name = judged_participant_id(name)
        person = dict.get(people, name)
        if clean_name is None or type(person) is not dict:
            continue
        said = dict.get(person, "said")
        texts = []
        if type(said) is list:
            for entry in list.__getitem__(said, slice(-50, None)):
                if type(entry) is dict:
                    text = judged_text(dict.get(entry, "text"), 4000)
                    if text:
                        texts.append(text)
        responsible = clean_responsible_rows(
            dict.get(person, "responsible"))
        row = merged.get(clean_name)
        if row is None:
            merged[clean_name] = {
                "name": clean_name, "said_count": len(texts),
                "last_said": texts[-1] if texts else "",
                "responsible": list(dict.fromkeys(responsible)),
            }
        else:
            row["said_count"] += len(texts)
            if texts:
                row["last_said"] = texts[-1]
            for part in responsible:
                if part not in row["responsible"]:
                    row["responsible"].append(part)
            row["responsible"] = row["responsible"][:50]
    rows = list(merged.values())
    rows.sort(key=lambda r: r["said_count"], reverse=True)
    # Read face obeys the same participant cap as the write face;
    # stock rows past it never present as extra participants.
    return rows[:MAX_PARTICIPANTS]


def clean_op_log(log: Any, kind: Any, limit: Any) -> list:
    """Whitelist op-log rows newest-first; garbage skipped.

    Only the writer's fields (at/kind/label/attempt/ok/detail)
    ride out, each exact bounded; a garbage kind filter reads
    empty, a garbage limit reads the default.
    """
    # Exact type first: an evil-eq kind must not bypass the filter.
    if kind is None or (type(kind) is str and kind == ""):
        kind_clean = ""
    else:
        kind_clean = judged_id(kind)
        if kind_clean is None:
            return []
    if type(log) is not list:
        return []
    rows = []
    cap = judged_limit(limit)
    for entry in reversed(log[-10000:]):
        if type(entry) is not dict:
            continue
        entry_kind = judged_id(dict.get(entry, "kind"))
        if entry_kind is None:
            continue
        if kind_clean and entry_kind != kind_clean:
            continue
        label = judged_text(dict.get(entry, "label", ""), 200)
        detail = judged_text(dict.get(entry, "detail", ""), 500)
        if label is None or detail is None:
            continue
        row = {"kind": entry_kind, "label": label, "detail": detail}
        at = judged_optional_id(dict.get(entry, "at", ""))
        if at:
            row["at"] = at
        attempt = dict.get(entry, "attempt")
        if type(attempt) is int and 0 <= attempt <= 1000:
            row["attempt"] = attempt
        if type(dict.get(entry, "ok")) is bool:
            row["ok"] = entry["ok"]
        rows.append(row)
        if len(rows) >= cap:
            break
    return rows


def clean_notice_audit(items: Any, allowed: Any) -> tuple:
    """Judge notice rows: (total, by_kind, violations).

    Garbage containers read empty; garbage rows are skipped,
    never crash; violation titles bounded, extra keys dropped.
    """
    if type(items) is not list:
        return 0, {}, []
    allowed_set = {k for k in allowed if type(k) is str} \
        if type(allowed) in (list, tuple, set, frozenset) else set()
    total = 0
    by_kind: dict = {}
    violations = []
    for notice in items[:10000]:
        if type(notice) is not dict:
            continue
        kind = judged_id(dict.get(notice, "kind")) or ""
        total += 1
        by_kind[kind] = by_kind.get(kind, 0) + 1
        if kind not in allowed_set \
                and len(violations) < MAX_NOTICE_VIOLATIONS:
            title = judged_text(dict.get(notice, "title", ""), 200)
            violations.append({
                "id": judged_optional_id(dict.get(notice, "id", "")) or "",
                "kind": kind,
                "title": title or "",
            })
    return total, by_kind, violations


def _judged_created_at(value: Any) -> str:
    """Real past ISO timestamp text, else empty (banana/future drop)."""
    if type(value) is not str or not value or len(value) > 64:
        return ""
    text = value.strip()
    from datetime import datetime, timedelta, timezone
    try:
        parsed = datetime.fromisoformat(
            text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text)
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed > datetime.now(timezone.utc) + timedelta(seconds=300):
        return ""
    return text


def clean_wait_record(record: Any, task_id: str) -> Optional[dict]:
    """Whitelist a stock wait row; garbage reads missing.

    The row must belong to ``task_id`` and carry a judged
    question/person; extra keys (secret shapes included) never
    ride out. Approval/run ids and timestamps are kept only
    when exact bounded text.
    """
    if type(record) is not dict:
        return None
    if judged_id(dict.get(record, "task_id")) != task_id:
        return None
    question = judged_question(dict.get(record, "question"))
    context = judged_context(dict.get(record, "context", ""))
    # Human-check-c: an empty/role:/quarantine person is a tampered
    # row, never an unowned wait any viewer may read; human:
    # spellings fold to the one person being waited on.
    person = judged_participant_id(dict.get(record, "person", ""))
    if question is None or context is None or person is None:
        return None
    clean = {"task_id": task_id, "question": question,
             "context": context, "person": person}
    for key in ("approval_id", "run_id"):
        value = judged_optional_id(dict.get(record, key, ""))
        if value:
            clean[key] = value
    created = _judged_created_at(dict.get(record, "created_at", ""))
    if created:
        clean["created_at"] = created
    clean["status"] = "等你确认"
    return clean
