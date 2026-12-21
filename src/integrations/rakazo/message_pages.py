"""Rakazo thread message pages -- adapter over the TS core.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo)
Upstream commit  : 1cf4ae3349e602973d8212eb30edb941a26698b3
Upstream path    : apps/api/src/threads/thread-message-pages.ts
                   (loadMessagePage; ThreadMessagePage/ThreadMessage
                   contracts in @rakazo/contracts)
License          : Apache-2.0 (apps/api/package.json declares
                   Apache-2.0, root LICENSE/NOTICE; LICENSE.txt /
                   NOTICE.txt beside this package; attribution in
                   THIRD_PARTY_NOTICES.md). No enterprise/ee paths.

Dual-engine eighth batch A (2026-12-19): the page judgement
(exclusive ``before`` cursor + page_size+1 probe, around
half-window + coveredThroughSeq, olderCursor, role mapping,
ThreadMessage skeleton) lives ONLY in
``sidecar/src/message-pages.ts``; the Python judgement that lived
here was deleted. This module is the adapter: it sends a row
skeleton (seq/id/role/created_at -- message content never crosses
IPC) to the core via ``src/dual_engine/message_pages.py`` and
fills each returned message's text block by seq from the caller's
own rows, a mechanical join. Core unavailable fails closed with
:class:`MessagePageError` -- never a fabricated empty page, no
Python fallback.

Caller contract unchanged: rows come from ``conversation_turns``
whose autoincrement ``seq`` is the upstream seq; the caller
(gateway chat history via conversation_store) has already applied
owner/principal isolation and SQL pre-limiting, so this core never
sees another principal's rows. ``space_id`` is optional: a caller
with a real Space passes it (envelope + payload claim must agree);
the principal-isolated history caller is unbound and travels under
the ``global_legacy`` envelope bucket, which grants nothing.
Peer-run/receipt filtering has no Jarvis equivalent (no peer runs
in the transcript store) and is not faked -- five-upstream audit
2026-12-19 (batch3 shard C): docs/peer-run-audit-20261219.md
records the paths checked and why no includePeerRuns switch is
added until a bot-to-bot transcript producer with run attribution
exists.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping, Optional

#: Contract mirror of MAX_PAGE_SIZE in sidecar/src/message-pages.ts
#: (conversation_store clamps with it before IPC); pinned equal by
#: tests/test_dual_engine_message_pages.py. The bound itself is
#: judged in the TS core.
MAX_PAGE_SIZE = 200


class MessagePageError(RuntimeError):
    """Message-pages core unavailable/refused; fail closed.

    ``status`` mirrors the member-policy adapter shape so gateway
    surfaces can report 503 honestly instead of an empty page.
    """

    status = 503
    code = "message_pages_unavailable"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _core_client():
    from src.dual_engine.message_pages import default_client

    return default_client()


def _skeleton(row: Mapping[str, Any]) -> dict:
    return {
        "seq": int(row["seq"]),
        "id": row.get("id"),
        "role": row.get("role"),
        "created_at": row.get("created_at"),
    }


def _call(method: str, space_id: Optional[str], params: dict) -> Any:
    from src.dual_engine.message_pages import (
        MessagePagesRefusalError,
        envelope_space_id,
    )

    envelope = envelope_space_id(space_id)
    payload = dict(params)
    if space_id:
        payload["space_id"] = envelope
    try:
        return _core_client().call(method, envelope, payload)
    except MessagePagesRefusalError as exc:
        if exc.reason == "invalid_page_size":
            # Preserve the pre-port ValueError contract.
            raise ValueError(str(exc)) from exc
        raise MessagePageError(
            f"message pages core refused ({exc.reason}): {exc}"
        ) from exc
    except Exception as exc:  # transport boundary: fail closed
        raise MessagePageError(
            f"message pages core unavailable: {exc}") from exc


def _fill_blocks(message: dict, row: Optional[Mapping[str, Any]]) -> dict:
    filled = dict(message)
    # Insert blocks in the upstream key position (after role).
    ordered: dict[str, Any] = {}
    for key, value in filled.items():
        ordered[key] = value
        if key == "role":
            ordered["blocks"] = [{
                "kind": "text",
                "text": str((row or {}).get("content") or ""),
            }]
    if "blocks" not in ordered:
        ordered["blocks"] = [{"kind": "text", "text": ""}]
    return ordered


def to_thread_message(row: Mapping[str, Any], thread_id: str,
                      bot_id: Optional[str] = None,
                      space_id: Optional[str] = None) -> dict:
    """One stored row -> upstream ThreadMessage shape (TS-judged)."""
    skeleton = _call("to_thread_message", space_id, {
        "row": _skeleton(row),
        "thread_id": thread_id,
        "bot_id": bot_id,
    })
    return _fill_blocks(skeleton, row)


def load_message_page(rows: Iterable[Mapping[str, Any]], *,
                      thread_id: str, page_size: int = 50,
                      before: Optional[int] = None,
                      around_seq: Optional[int] = None,
                      bot_id: Optional[str] = None,
                      space_id: Optional[str] = None) -> dict:
    """Upstream loadMessagePage over seq-ordered rows (any order in).

    Pure judgement in the TS core; the store layer may pre-filter
    by principal/Space and pre-limit in SQL.
    """
    materialised = list(rows)
    page = _call("load_message_page", space_id, {
        "rows": [_skeleton(r) for r in materialised],
        "thread_id": thread_id,
        "page_size": page_size,
        "before": before,
        "around_seq": around_seq,
        "bot_id": bot_id,
    })
    by_seq = {int(r["seq"]): r for r in materialised}
    page = dict(page)
    page["messages"] = [
        _fill_blocks(m, by_seq.get(int(m["seq"])))
        for m in page.get("messages") or []
    ]
    return page
