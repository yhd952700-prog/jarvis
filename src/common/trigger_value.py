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


def keyword_or_none(value: Any) -> Optional[str]:
    """Email match keyword: bounded single-line, "" unset."""
    if value is None:
        return ""
    label = draft_label_or_none(value)
    if label is None or len(label) > MAX_KEYWORD_CHARS:
        return None
    return label


def stored_config_or_empty(value: Any) -> dict:
    """Stored trigger_config: only a dict is a config."""
    return value if isinstance(value, dict) else {}


def email_rule_keywords(cfg: Any) -> Optional[dict]:
    """Stored email keywords, or None when none is valid.

    A legacy list/int keyword is not a keyword; with no valid
    keyword the rule must not fire (an all-empty rule would
    otherwise match everything or crash the poll).
    """
    cfg = stored_config_or_empty(cfg)
    out = {}
    for field in EMAIL_KEYWORD_FIELDS:
        keyword = keyword_or_none(cfg.get(field))
        out[field] = keyword or ""
    return out if any(out.values()) else None


def calendar_mode_or_none(cfg: Any) -> Optional[str]:
    """Stored calendar mode: exact vocabulary or None (no fire).

    Missing mode is stock garbage / no config: the poller
    skips, never fires on a historical default (creation
    validation supplies ``before_start`` for new routines).
    An unknown mode is never silently ``on_create``.
    """
    if not isinstance(cfg, dict):
        return None
    mode = cfg.get("mode")
    if mode is None or mode == "":
        return None
    if isinstance(mode, str) and mode.strip() in CALENDAR_MODES:
        return mode.strip()
    return None


def minutes_before_or_none(cfg: Any) -> Optional[int]:
    """Stored minutes_before: strict int in the TS bound."""
    cfg = stored_config_or_empty(cfg)
    minutes = cfg.get("minutes_before", 15)
    if isinstance(minutes, bool) or not isinstance(minutes, int):
        return None
    return minutes if 0 <= minutes <= MAX_MINUTES_BEFORE else None


def _label(value: Any, cap: int) -> Optional[str]:
    label = draft_label_or_none(value)
    if label is None or not label or len(label) > cap:
        return None
    return label


def message_fields_or_none(raw: Any) -> Optional[dict]:
    """One polled message row, or None to skip the row."""
    if not isinstance(raw, dict):
        return None
    message_id = _label(
        raw.get("id") or raw.get("message_id"), MAX_MESSAGE_ID_CHARS)
    if message_id is None:
        return None

    def text(*keys, cap, body=False):
        for key in keys:
            value = raw.get(key)
            if value is None or value == "":
                continue
            judged = (draft_body_or_none(value) if body
                      else draft_label_or_none(value))
            if judged is None:
                return None
            return judged[:cap]
        return ""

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
    """One calendar event, or None to skip it."""
    event_id = _label(getattr(event, "id", None), MAX_EVENT_ID_CHARS)
    title = _label(getattr(event, "title", None), MAX_EVENT_TITLE_CHARS)
    start = getattr(event, "start", None)
    if event_id is None or title is None \
            or not isinstance(start, datetime):
        return None
    return {"id": event_id, "title": title, "start": start}
