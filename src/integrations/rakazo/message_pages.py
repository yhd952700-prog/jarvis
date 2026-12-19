"""Rakazo thread message pages, transplanted for Jarvis.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo)
Upstream commit  : 1cf4ae3
Upstream path    : apps/api/src/threads/thread-message-pages.ts
                   (loadMessagePage; ThreadMessagePage/ThreadMessage
                   contracts in @rakazo/contracts)
License          : Apache-2.0 (LICENSE.txt / NOTICE.txt beside this
                   package; attribution in THIRD_PARTY_NOTICES.md)

Transplant order (Hughes 2026-12-19): the upstream core lands first in
upstream format, then the Space/approval layer wraps it. This module
is that core, re-implemented in Python with upstream semantics:

* ``ThreadMessagePage{threadId, messages, olderCursor,
  coveredThroughSeq?}`` -- camelCase upstream keys, verbatim.
* ``before`` is an exclusive ``seq`` cursor: the page is the newest
  ``page_size`` messages with ``seq < before`` (or overall newest
  when omitted), returned oldest-first. ``page_size + 1`` rows are
  probed so ``olderCursor`` is the first returned seq exactly when an
  older page exists, else ``None``.
* ``around_seq`` centres a half-window ``[target-half, target+half]``
  (half = page_size // 2), ``coveredThroughSeq`` reports the seq the
  window provably covers, ``olderCursor`` is set when a message older
  than the window exists.
* ``ThreadMessage{id, threadId, seq, role, blocks, botId?,
  createdAt}`` with text blocks ``{kind: "text", text}`` and ISO-8601
  ``createdAt``.

Jarvis adaptation (after the transplant, not a reshape of it): rows
come from ``conversation_turns`` whose autoincrement ``seq`` is the
upstream seq; ``assistant`` maps to upstream role ``bot``; the caller
(gateway chat history) has already applied owner + Space gates, so
this core never sees another Space's rows. Peer-run/receipt filtering
has no Jarvis equivalent (no peer runs in the transcript store) and
is not faked.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Optional

MAX_PAGE_SIZE = 200

_ROLE_MAP = {"assistant": "bot", "user": "user", "bot": "bot",
             "system": "system"}


def _iso(epoch: Any) -> str:
    try:
        ts = float(epoch or 0)
    except (TypeError, ValueError):
        ts = 0.0
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def to_thread_message(row: Mapping[str, Any], thread_id: str,
                      bot_id: Optional[str] = None) -> dict:
    """One stored row -> upstream ThreadMessage shape."""
    seq = int(row["seq"])
    role = _ROLE_MAP.get(str(row.get("role") or ""), "system")
    msg: dict[str, Any] = {
        "id": str(row.get("id") or f"seq-{seq}"),
        "threadId": thread_id,
        "seq": seq,
        "role": role,
        "blocks": [{"kind": "text", "text": str(row.get("content") or "")}],
        "createdAt": _iso(row.get("created_at")),
    }
    if role == "bot" and bot_id:
        msg["botId"] = bot_id
    return msg


def _check_page_size(page_size: int) -> int:
    size = int(page_size)
    if size < 1 or size > MAX_PAGE_SIZE:
        raise ValueError(f"page_size must be 1..{MAX_PAGE_SIZE}")
    return size


def load_message_page(rows: Iterable[Mapping[str, Any]], *,
                      thread_id: str, page_size: int = 50,
                      before: Optional[int] = None,
                      around_seq: Optional[int] = None,
                      bot_id: Optional[str] = None) -> dict:
    """Upstream loadMessagePage over seq-ordered rows (any order in).

    Pure core: the store layer may pre-filter by principal/Space and
    pre-limit in SQL; semantics here are the single authority.
    """
    size = _check_page_size(page_size)
    ordered = sorted(rows, key=lambda r: int(r["seq"]))
    if around_seq is not None:
        target = int(around_seq)
        half = size // 2
        min_seq = max(0, target - half)
        max_seq = target + half
        window = [r for r in ordered
                  if min_seq <= int(r["seq"]) <= max_seq][:size]
        truncated = len(window) >= size
        covered = int(window[-1]["seq"]) if truncated and window else max_seq
        first = window[0] if window else None
        has_older = bool(first) and any(
            int(r["seq"]) < int(first["seq"]) for r in ordered)
        return {
            "threadId": thread_id,
            "messages": [to_thread_message(r, thread_id, bot_id)
                         for r in window],
            "olderCursor": int(first["seq"]) if has_older else None,
            "coveredThroughSeq": covered,
        }
    eligible = [r for r in ordered
                if before is None or int(r["seq"]) < int(before)]
    probe = eligible[-(size + 1):]  # page_size+1 probe (upstream)
    has_older = len(probe) > size
    page_rows = probe[-size:] if has_older else probe
    return {
        "threadId": thread_id,
        "messages": [to_thread_message(r, thread_id, bot_id)
                     for r in page_rows],
        "olderCursor": int(page_rows[0]["seq"])
        if has_older and page_rows else None,
    }
