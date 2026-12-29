"""Reach channel read-only judgement sole authority.

Design learned from Agent-Reach (MIT, Copyright (c) 2025 Agent Eyes;
audit 2026-12-29, design only, no code copied): one entry point that
reads and searches many platforms, read-only by default, with
login-walled channels riding the owner's own account. Jarvis had no
authority judging that a reach request stays read-only, nor that a
login-walled channel needs the owner's explicit consent.

Judgement only, no fetching: fetching stays behind egress/net_guard,
approval gates and Space isolation. Write actions (post/like/follow/
dm/comment/delete) are never reach actions. Garbage never widens:
channel and action must be exact allowlisted spellings, flags must be
exact bools, consent must be exact True.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple

__all__ = [
    "REACH_ACTIONS",
    "REACH_CHANNELS",
    "judged_reach_request",
    "reach_may_read",
]

REACH_CHANNELS = frozenset({
    "web", "github", "youtube", "bilibili", "reddit", "x",
    "xiaohongshu", "v2ex", "rss", "linkedin",
})
REACH_ACTIONS = frozenset({"read", "search"})


def judged_reach_request(
    channel: Any,
    action: Any,
    login_required: Any,
    owner_consent: Any,
) -> Optional[Tuple[str, str]]:
    """(channel, action) if the reach request may proceed, else None.

    Only exact allowlisted channel/action spellings; only read/search.
    A login-walled channel requires exact True owner consent (the
    owner's own account, never a borrowed or scraped session).
    """
    if type(channel) is not str or channel not in REACH_CHANNELS:
        return None
    if type(action) is not str or action not in REACH_ACTIONS:
        return None
    if type(login_required) is not bool:
        return None
    if type(owner_consent) is not bool:
        return None
    if login_required and owner_consent is not True:
        return None
    return (channel, action)


def reach_may_read(
    channel: Any,
    action: Any,
    login_required: Any,
    owner_consent: Any,
) -> bool:
    return judged_reach_request(
        channel, action, login_required, owner_consent
    ) is not None
