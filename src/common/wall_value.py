"""Space wall judgement (wall check 2026-12-26).

Single authority for what a task-wall / intro-wall item is:
the JSON payload shape inside ``space_records`` rows
(``space_task`` / ``space_intro``), judged on write and
cleaned on read.  The store row itself stays judged by
``record_value``; this module judges the wall item inside it.

Before this, the adapter judged nothing: one stored non-dict
JSON payload (``[1,2]``) crashed the whole Space view with
AttributeError; list titles/assignees were ``str()``-ified
into reprs on the wall, a list ``created_by`` landed raw,
newline titles and 100k intros landed unbounded, and stored
garbage fields (string timestamps, unknown status, foreign
``space_id``, extra keys) rode into the view and the ledger
sync verbatim.  Duplicate ``item_id`` rows showed as two
tasks while the ledger could only project one.

Write faces refuse (None): title one bounded single line,
status in the wall vocabulary, person bounded single line,
intro bounded text.  Read faces clean stored rows: non-dict
or id-less rows are not wall tasks, unknown keys drop,
``space_id`` is the row's own Space, bad fields read empty /
``todo`` / 0.0; rows are never rewritten.

Wall residual b (wall-check-b 2026-12-27): shadow/invisible/
consistency shapes -- secret and split-secret text rode into
title/person/intro, noncharacters / Zl / CGJ / variation
selectors and pure-punctuation or pure-mark names rode in,
NBSP/multi-space/NFD/fullwidth spellings were second person
and item identities beside the canonical one, reserved
spellings (``role:``/``principal:``/``global_legacy``) rode
in as person/item, a shadow status spelling read ``todo``
(hiding a done task), a giant-int epoch crashed ``float()``
and a future epoch pinned a row fresh, evil dict/key hooks
crashed the read, and megabyte padding / stored intros were
scanned whole.  Shadow folding delegates to
``principal_names.shadow_fold_text`` and secret judgement to
``session_value.secret_shaped_text``; no second copies.

Wall residual c (wall-check-c 2026-12-28): reserved
placeholders (``null``/``none``/``undefined``/``n/a``) and
namespace prefixes (``human:``/``agent:``/...) rode in as
person/item beside the bare identity, mixed-script homoglyph
spellings were a second ``alice``, joiner edge/token padding,
enclosing marks and invisible fillers split the identity, and
the read face shadow-folded every unknown key whole (20k keys
/ a 100k-char key scanned to present nine fields).  Reserved
judgement delegates to ``approval_value._reserved_identity``,
homoglyph to ``path_value.mixed_homoglyph``, fillers to
``principal_names._INVISIBLE_FILLERS``; no second copies.
"""
from __future__ import annotations

import math
import time
import unicodedata
from typing import Any, Dict, Optional
from src.common.policy_value import JOINER_CHARS, has_substance
from src.common.policy_value import CONTROL_SURROGATE_SEPARATOR_CATEGORIES

WALL_TITLE_MAX_CHARS = 500
WALL_PERSON_MAX_CHARS = 128
WALL_INTRO_MAX_CHARS = 2000
WALL_ITEM_ID_MAX_CHARS = 128
WALL_STATUSES = ("todo", "doing", "done")

_FORMAT_KEEP = frozenset(JOINER_CHARS)
_RAW_PAD = 4096
_FIELDS = frozenset({
    "item_id", "space_id", "title", "status", "assignee",
    "created_by", "created_at", "updated_at", "_record_id"})


def _unsafe(char: str, *, body: bool) -> bool:
    code = ord(char)
    if 0xD800 <= code <= 0xDFFF:
        return True
    if body is True and char in "\n\t\r":
        return False
    if 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:
        return True
    if char == "\u034f" or 0xE0000 <= code <= 0xE007F \
            or (body is not True and (0xFE00 <= code <= 0xFE0F
                                      or 0xE0100 <= code <= 0xE01EF)):
        # Variation selectors / tags / CGJ split one visual
        # wall item into a shadow spelling (wall-check-b).
        return True
    category = unicodedata.category(char)
    if category in CONTROL_SURROGATE_SEPARATOR_CATEGORIES:
        return True
    return category == "Cf" and char not in _FORMAT_KEEP


def _secret(text: str) -> bool:
    from .session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    # Separator-split spelling (sk-/ <token>) is the same
    # secret compacted (wall-check-b, grant-g shape).
    compact = "".join(ch for ch in text
                      if ch not in " \t\r\n/|:\u00a0")
    return compact != text and secret_shaped_text(compact)


_has_substance = has_substance  # sole authority (ci-other-cluster-a18)


def _reserved(text: str) -> bool:
    # One reserved-identity authority (wall-check-c): the
    # approval face already judges placeholders + namespace
    # prefixes; wall person/item must not accept beside it.
    from .approval_value import _reserved_identity
    return _reserved_identity(text)


def _identity_shadow(text: str, *, token: bool) -> bool:
    """Homoglyph / filler / enclosing / joiner shadow identity.

    Pure-script names keep; a lookalike inside an ASCII name,
    invisible filler or enclosing-mark padding is a second
    identity (wall-check-c, principal-check-j shape).  Item
    tokens refuse any joiner; person names keep inner ZWNJ/ZWJ
    (real names) but not edge padding.
    """
    from .path_value import mixed_homoglyph
    from .principal_names import _INVISIBLE_FILLERS
    if mixed_homoglyph(text):
        return True
    if any(ch in _INVISIBLE_FILLERS
           or unicodedata.category(ch) == "Me"
           or "\u20d0" <= ch <= "\u20f0" for ch in text):
        return True
    if token:
        return any(ch in _FORMAT_KEEP for ch in text)
    return text[:1] in _FORMAT_KEEP or text[-1:] in _FORMAT_KEEP


def _canonical(value: Any, max_chars: int, *,
               nfkc: bool) -> Optional[str]:
    """Exact-str bounded canonical single line, None invalid.

    Raw length first (megabyte padding never scanned whole);
    NFC (or NFKC for identities) + Zs folding + whitespace
    collapse is one spelling, not shadow identities.
    """
    if type(value) is not str or len(value) > max_chars + _RAW_PAD:
        return None
    text = unicodedata.normalize(
        "NFKC" if nfkc else "NFC", value)
    if any(_unsafe(char, body=False) for char in text):
        return None
    text = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in text).split())
    if len(text) > max_chars:
        return None
    return text


def wall_title_or_none(value: Any) -> Optional[str]:
    """Bounded single-line non-empty title, None invalid."""
    title = _canonical(value, WALL_TITLE_MAX_CHARS, nfkc=False)
    if not title or not _has_substance(title) or _secret(title):
        return None
    return title


def wall_person_or_none(value: Any) -> Optional[str]:
    """Bounded single-line person; "" reads unassigned."""
    person = _canonical(value, WALL_PERSON_MAX_CHARS, nfkc=True)
    if person is None:
        return None
    if not person:
        return ""
    if not _has_substance(person) or _reserved(person) \
            or _identity_shadow(person, token=False) \
            or _secret(person):
        return None
    return person


def wall_status_or_none(value: Any) -> Optional[str]:
    """Wall status vocabulary, shadow spelling reads true."""
    if type(value) is not str or len(value) > 64 + _RAW_PAD:
        return None
    from .principal_names import shadow_fold_text
    status = shadow_fold_text(value).strip()
    return status if status in WALL_STATUSES else None


def wall_intro_or_none(value: Any) -> Optional[str]:
    """Bounded intro text; "" reads no intro."""
    if type(value) is not str \
            or len(value) > WALL_INTRO_MAX_CHARS + _RAW_PAD:
        return None
    intro = unicodedata.normalize("NFC", value).strip()
    if len(intro) > WALL_INTRO_MAX_CHARS:
        return None
    if any(_unsafe(char, body=True) for char in intro):
        return None
    if intro and _secret(intro):
        return None
    return intro


def wall_intro_out(value: Any) -> str:
    """Stored intro -> bounded view text, never crash."""
    if type(value) is not str:
        return ""
    # Bounded window only: a megabyte stored intro is never
    # scanned whole to present its first 2000 chars.
    window = value[:WALL_INTRO_MAX_CHARS + _RAW_PAD]
    intro = "".join(char for char in window.strip()
                    if not _unsafe(char, body=True))
    intro = intro[:WALL_INTRO_MAX_CHARS]
    if intro and _secret(intro):
        return ""
    return intro


def _epoch_or_zero(value: Any) -> float:
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and not 0 <= value <= 4102444800:
        # Giant int crashed float(); future pins a row fresh.
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number <= 0 \
            or number > time.time() + 300:
        return 0.0
    return number


def _item_id_or_none(value: Any) -> Optional[str]:
    item_id = _canonical(value, WALL_ITEM_ID_MAX_CHARS, nfkc=True)
    if not item_id or " " in item_id \
            or not _has_substance(item_id) \
            or _reserved(item_id) \
            or _identity_shadow(item_id, token=True) \
            or _secret(item_id):
        return None
    return item_id


def wall_task_out(item: Any, *, space_id: str,
                  record_id: str) -> Optional[Dict[str, Any]]:
    """Stored payload -> wall task shape; None is not a task."""
    if type(item) is not dict:
        return None
    # Exact-str-key view: evil dict/key hooks never run, and a
    # shadow spelling of a known field beside the exact field
    # refuses the row instead of presenting two identities.
    from .principal_names import shadow_fold_text
    row: Dict[str, Any] = {}
    shadow_checks = 0
    for key, value in dict.items(item):
        if type(key) is not str:
            return None
        if key in _FIELDS:
            row[key] = value
        elif len(key) <= 64 and shadow_checks < 128 and \
                shadow_fold_text(key).strip() in _FIELDS:
            # Bounded shadow check (wall-check-c): unknown keys
            # are never presented, so a giant key / key flood is
            # not shadow-folded whole to present nine fields.
            return None
        if key not in _FIELDS:
            shadow_checks += 1
    item_id = _item_id_or_none(row.get("item_id"))
    if not item_id:
        return None
    title = wall_title_or_none(row.get("title"))
    if title is None and type(row.get("title")) is str:
        # Stored over-long / multiline title: keep a bounded
        # single-line reading instead of dropping the task;
        # secret / no-substance titles read empty.
        raw = " ".join(
            row["title"][:WALL_TITLE_MAX_CHARS + _RAW_PAD].split())
        cleaned = "".join(char for char in raw
                          if not _unsafe(char, body=False))
        cleaned = unicodedata.normalize(
            "NFC", cleaned)[:WALL_TITLE_MAX_CHARS]
        if _has_substance(cleaned) and not _secret(cleaned):
            title = cleaned
    created = _epoch_or_zero(row.get("created_at"))
    updated = _epoch_or_zero(row.get("updated_at"))
    if updated < created:
        updated = created
    return {
        "item_id": item_id,
        "space_id": space_id,
        "title": title or "",
        "status": wall_status_or_none(row.get("status")) or "todo",
        "assignee": wall_person_or_none(row.get("assignee")) or "",
        "created_by": wall_person_or_none(row.get("created_by")) or "",
        "created_at": created,
        "updated_at": updated,
        "_record_id": record_id,
    }
