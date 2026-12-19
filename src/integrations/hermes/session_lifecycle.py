"""Hermes session lifecycle model, ported for Jarvis (core fusion 2026-12-19).

Upstream: NousResearch/hermes-agent f475d8c (MIT)
``agent/runtime_session_lifecycle.py`` (lifecycle ops: create / title /
title_source / next_title / activity / end / lifecycle statuses),
``agent/runtime_session_store.py`` (assignment-bound worker RPC facade;
explicitly NOT a complete SessionDB substitute) and
``agent/session_persistence.py`` (AIAgent transcript-flush mixin).

Jarvis is a single process with no worker/owner split, so the RPC facade
and the AIAgent mixin are not transplanted -- that would create a second
session truth. What is ported is the lifecycle *model and semantics* as a
pure core; ``src/ai/conversation_store.py`` (chat_sessions) is the sole
persistence authority implementing it, and ``src/gateway/chat.py`` wires
it with Space binding. Space isolation and approval invariants are added
in that layer, never by weakening this model.

Flag: JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED, default ON; explicit
0/false/no/off rolls back the gateway lifecycle wiring (ended-session
send refusal + activity touch). The title single-authority convergence
does not roll back to dual-write; that is a data-format convergence
reverted only by reverting the commit.
"""
from __future__ import annotations

import hashlib
import os
import re

TITLE_SOURCES = ("user", "derived", "llm")
AUTO_TITLE_SOURCES = ("derived", "llm")
LIFECYCLE_STATUSES = ("active", "ended")
ACTIVITY_LABEL_MAX = 120
END_REASON_MAX = 120


def session_lifecycle_enabled() -> bool:
    raw = (os.environ.get("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED") or "")
    return raw.strip().lower() not in ("0", "false", "no", "off")


def validate_title_source(source: str) -> str:
    if source not in TITLE_SOURCES:
        raise ValueError(f"invalid title source: {source!r}")
    return source


def validate_auto_title_source(source: str) -> str:
    # Upstream set_auto_title: automatic titles are derived/llm only;
    # 'user' is reserved for explicit renames.
    if source not in AUTO_TITLE_SOURCES:
        raise ValueError(f"invalid automatic title source: {source!r}")
    return source


def auto_title_allowed(current_title: str, current_source: str | None) -> bool:
    """An automatic title may fill/replace only a non-user title."""
    if current_source == "user" and (current_title or "").strip():
        return False
    return True


def next_title_in_lineage(base_title: str, existing_titles) -> str:
    """Upstream get_next_title_in_lineage: first free 'Base (n)' name."""
    base = (base_title or "").strip()
    if not base:
        raise ValueError("base_title must not be empty")
    taken = {str(t or "").strip() for t in existing_titles}
    if base not in taken:
        return base
    n = 2
    while f"{base} ({n})" in taken:
        n += 1
    return f"{base} ({n})"


def clean_activity_label(description) -> str:
    """Bounded single-line activity label; never stores transcript text."""
    text = re.sub(r"\s+", " ", str(description or "")).strip()
    return text[:ACTIVITY_LABEL_MAX]


def clean_end_reason(end_reason) -> str:
    text = re.sub(r"\s+", " ", str(end_reason or "")).strip()
    return (text or "ended")[:END_REASON_MAX]


def safe_session_filename_component(session_id: str) -> str:
    """Ported from upstream session_persistence._safe_session_filename_component.

    Path-safe component for a possibly untrusted session id: non
    [A-Za-z0-9_-] becomes '_', capped, plus a content hash when changed
    so distinct ids cannot collide.
    """
    raw = str(session_id or "").strip()
    sanitized = re.sub(r"[^\w-]", "_", raw).strip("._")[:96] or "session"
    if raw and sanitized == raw:
        return sanitized
    digest = hashlib.sha256(
        raw.encode("utf-8", errors="surrogatepass")).hexdigest()[:12]
    return f"{sanitized}_{digest}"
