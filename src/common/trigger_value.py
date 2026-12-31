"""Trigger config/poll shape judgement (trigger-check 2026-12-26).

Trigger-config *content* judgement (email keyword at-least-one,
calendar mode vocabulary, minutes 0-10080) lives in the TS
routine-config core; workflow triggers in ``workflow_value``;
cron/timing in ``cron_value``.  This module judges the shapes
around them that had no judgement at all:

* ``validate_trigger_config`` str()-ified keywords, so a list
  keyword was stored as its repr ``"['boss']"`` and then matched
  literally in the poll;
* the email/calendar polls trusted stored ``trigger_config``
  verbatim -- a legacy list config crashed the whole poll with
  AttributeError, ``minutes_before="abc"`` crashed int(), a huge
  minutes value widened the due window without bound, and an
  unknown calendar mode fell into the ``else`` branch and fired
  as ``on_create``;
* poll inputs (message rows, calendar events) were str()-ified
  or trusted, so junk rows crashed the poll or fired on reprs.

Continuation j (2026-12-28): shadow spellings read phantom or
rode as second identities -- ``【on_create】``/``on_cre4te``
mode and ``【sender_contains】``/``【minutes_before】`` config
keys were silently ignored (minutes fell back to the 15
default), labelled/space-token keywords were stored and
matched, space-token/wrapped/namespace message and event ids
posed beside the bare dedupe identity, labelled sender/
subject/title rode the run reason, evil dict/property hooks
crashed the poll, and 500 garbage rows ate the scan slice
hiding the true message/event.  Shadow keys/vocabulary now
judge as the same field/word (conflicting duplicates fail
closed), identity/text judgement delegates to the mascot
authority, containers are exact, and cheap garbage does not
eat the judged-row budget (bounded examined scan).

Canonical shape only: non-strings, control/format characters
and over-cap text read None/empty, never str()-ified into
validity.  Stored garbage reads as "no valid config" and the
routine simply does not fire this poll -- fail-closed, never
crash the whole poll for one bad row.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from src.common.draft_value import draft_body_or_none, draft_label_or_none
from src.common.mascot_value import (
    _labelled_bad_text,
    _space_token_identity_refused,
    _synonym_namespace_refused,
    mascot_id_or_none,
)
from src.common.retention_value import shadow_word
from src.common.policy_value import mapping_or_empty as _mapping_or_empty
stored_config_or_empty = _mapping_or_empty  # sole authority: policy_value.mapping_or_empty (ci-other-cluster-a21)

MAX_KEYWORD_CHARS = 200
MAX_MESSAGE_ID_CHARS = 190
MAX_SENDER_CHARS = 1000
MAX_SUBJECT_CHARS = 500
MAX_MESSAGE_BODY_CHARS = 50_000
MAX_EVENT_ID_CHARS = 150
MAX_EVENT_TITLE_CHARS = 500
#: Mirrors the TS routine-config minutes bound (0-10080).
MAX_MINUTES_BEFORE = 10080
CALENDAR_MODES = ("before_start", "on_create")
EMAIL_KEYWORD_FIELDS = (
    "sender_contains", "subject_contains", "body_contains")
#: Judged rows per poll; cheap garbage is examined (bounded)
#: without eating this budget (continuation j).
MAX_POLL_ROWS = 500
MAX_POLL_EXAMINED = 10_000

_CONFLICT = object()
_MISSING = object()


def _bad_text(text: str) -> bool:
    """Labelled/space-token text (mascot authority)."""
    return _labelled_bad_text(text) \
        or _space_token_identity_refused(text)


def _field_value(cfg: Any, *fields: str) -> Any:
    """One config/row field under any shadow spelling.

    ``【sender_contains】``/``sender_cont4ins``/``Sender_Contains``
    are the same field (retention ``shadow_word`` fold); exact
    and shadow spellings carrying different values are a second
    dataset and read _CONFLICT (fail closed), never silently
    ignored.  Non-exact dicts (evil subclasses) read _MISSING.
    """
    if type(cfg) is not dict:
        return _MISSING
    wanted = {shadow_word(field) for field in fields}
    values = []
    for key in dict.keys(cfg):
        if type(key) is str and len(key) <= 512 \
                and shadow_word(key) in wanted:
            value = dict.get(cfg, key)
            if value is None or (type(value) is str and value == ""):
                continue
            try:
                duplicate = any(
                    type(value) is type(seen) and value == seen
                    for seen in values)
            except BaseException:  # noqa: BLE001 - evil __eq__
                return _CONFLICT
            if not duplicate:
                values.append(value)
    if not values:
        return _MISSING
    return values[0] if len(values) == 1 else _CONFLICT


def keyword_or_none(value: Any) -> Optional[str]:
    """Email match keyword: bounded single-line, "" unset.

    Labelled/space-token keywords (``my pin is 1234`` /
    ``teacher account:alice``) refuse: they were stored and
    matched beside plain keywords (continuation j); prose
    (``token count 5`` / ``bank account explained``) keeps.
    """
    if value is None:
        return ""
    label = draft_label_or_none(value)
    if label is None or len(label) > MAX_KEYWORD_CHARS:
        return None
    if label and _bad_text(label):
        return None
    return label




def email_rule_keywords(cfg: Any) -> Optional[dict]:
    """Stored email keywords, or None when none is valid.

    A legacy list/int keyword is not a keyword; with no valid
    keyword the rule must not fire (an all-empty rule would
    otherwise match everything or crash the poll).  Shadow
    spellings judge as the same field; a conflicting shadow
    duplicate is a second dataset and the rule does not fire.
    """
    if type(cfg) is not dict:
        return None
    out = {}
    for field in EMAIL_KEYWORD_FIELDS:
        value = _field_value(cfg, field)
        if value is _CONFLICT:
            return None
        keyword = keyword_or_none(
            None if value is _MISSING else value)
        out[field] = keyword or ""
    return out if any(out.values()) else None


def calendar_mode_or_none(cfg: Any) -> Optional[str]:
    """Stored calendar mode: vocabulary or None (no fire).

    Missing mode is stock garbage / no config: the poller
    skips, never fires on a historical default (creation
    validation supplies ``before_start`` for new routines).
    An unknown mode is never silently ``on_create``; shadow
    spellings (``【on_create】``/``on_cre4te``/``on.create``/
    ``account:on_create``) read the true word instead of
    silently never firing (continuation j).
    """
    value = _field_value(cfg, "mode")
    if value is _MISSING or value is _CONFLICT \
            or type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > 512:
        return None
    folded = shadow_word(text)
    for mode in CALENDAR_MODES:
        if folded == shadow_word(mode):
            return mode
    if ":" in text and _synonym_namespace_refused(text):
        tail = shadow_word(text.rsplit(":", 1)[1])
        for mode in CALENDAR_MODES:
            if tail == shadow_word(mode):
                return mode
    return None


def minutes_before_or_none(cfg: Any) -> Optional[int]:
    """Stored minutes_before: strict int in the TS bound.

    Shadow spellings judge as the same field (a shadow-only
    ``【minutes_before】: 30`` used to fall back to the 15
    default and fire on the wrong window); conflicting
    duplicates fail closed instead of the exact spelling
    silently winning.
    """
    if type(cfg) is not dict:
        return None
    value = _field_value(cfg, "minutes_before")
    if value is _CONFLICT:
        return None
    minutes = 15 if value is _MISSING else value
    if type(minutes) is not int:
        return None
    return minutes if 0 <= minutes <= MAX_MINUTES_BEFORE else None


def _label(value: Any, cap: int) -> Optional[str]:
    label = draft_label_or_none(value)
    if label is None or not label or len(label) > cap:
        return None
    if _bad_text(label):
        return None
    return label


def message_fields_or_none(raw: Any) -> Optional[dict]:
    """One polled message row, or None to skip the row.

    The id judges as an identity (space-token/wrapped/
    namespace/leet-reserved spellings posed beside the bare
    dedupe key); sender/subject/received ride the run reason,
    so labelled/space-token text refuses the row; shadow keys
    judge as the same field and conflicting duplicates refuse
    instead of a second dataset being ignored.  Body/snippet
    are match content only and keep the body judgement.
    """
    if type(raw) is not dict:
        return None
    raw_id = _field_value(raw, "id", "message_id")
    if raw_id is _MISSING or raw_id is _CONFLICT:
        return None
    message_id = mascot_id_or_none(
        raw_id, cap=MAX_MESSAGE_ID_CHARS)
    if message_id is None:
        return None

    def text(*keys, cap, body=False):
        value = _field_value(raw, *keys)
        if value is _CONFLICT:
            return None
        if value is _MISSING:
            return ""
        judged = (draft_body_or_none(value) if body is True
                  else draft_label_or_none(value))
        if judged is None:
            return None
        if body is not True and judged and _bad_text(judged):
            return None
        return judged[:cap]

    sender = text("from", "sender", cap=MAX_SENDER_CHARS)
    subject = text("subject", cap=MAX_SUBJECT_CHARS)
    snippet = text("snippet", cap=MAX_MESSAGE_BODY_CHARS, body=True)
    body_text = text("body", cap=MAX_MESSAGE_BODY_CHARS, body=True)
    received = text("date", "received_at", cap=200)
    if None in (sender, subject, snippet, body_text, received):
        return None
    return {
        "message_id": message_id, "sender": sender,
        "subject": subject, "snippet": snippet, "body": body_text,
        "received_at": received,
    }


def event_fields_or_none(event: Any) -> Optional[dict]:
    """One calendar event, or None to skip it.

    Evil property hooks refuse instead of crashing the poll;
    the id judges as an identity and the title (which rides
    the run reason) refuses labelled/space-token text.
    """
    try:
        raw_id = getattr(event, "id", None)
        raw_title = getattr(event, "title", None)
        start = getattr(event, "start", None)
    except BaseException:  # noqa: BLE001 - evil property hook
        return None
    event_id = mascot_id_or_none(raw_id, cap=MAX_EVENT_ID_CHARS)
    title = _label(raw_title, MAX_EVENT_TITLE_CHARS)
    if event_id is None or title is None \
            or not isinstance(start, datetime):
        return None
    return {"id": event_id, "title": title, "start": start}


def _judged_rows(rows: Any, judge) -> list:
    """Judged poll rows: garbage does not eat the budget."""
    if type(rows) not in (list, tuple):
        return []
    out = []
    for raw in list(rows)[:MAX_POLL_EXAMINED]:
        fields = judge(raw)
        if fields is None:
            continue
        out.append(fields)
        if len(out) >= MAX_POLL_ROWS:
            break
    return out


def message_rows_or_empty(messages: Any) -> list:
    """Judged message rows for one poll (bounded scan)."""
    return _judged_rows(messages, message_fields_or_none)


def event_rows_or_empty(events: Any) -> list:
    """Judged calendar events for one poll (bounded scan)."""
    return _judged_rows(events, event_fields_or_none)
