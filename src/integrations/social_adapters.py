"""Social platform adapters, code-ready (Hughes approved 2026-12-26).

Order: Meta (Facebook/Instagram/Threads) -> TikTok -> YouTube ->
LinkedIn/Pinterest/Reddit -> Bluesky/Mastodon -> X (paid, Hughes
approves spend before any top-up) -> Xiaohongshu last (no official
API; browser route, honestly labelled).

Official APIs + mature open-source clients only. Nothing is connected
until Hughes authorizes his own account and fills the token; posting
and replying always require an approval first. No fake success:
without token or approval, publish refuses with zero network calls.
"""
from __future__ import annotations

import copy
import os
from typing import Any, Dict, List

from src.common.social_value import (
    soc_approval_id_value, soc_platform_id, soc_platform_row,
    soc_text_value, soc_token_value)

_REGISTRY: List[Dict[str, Any]] = [
    {"id": "facebook", "order": 1, "official": True, "paid": False,
     "client": "Meta Graph API", "licence": "official API",
     "token_env": "JARVIS_META_ACCESS_TOKEN"},
    {"id": "instagram", "order": 1, "official": True, "paid": False,
     "client": "Meta Graph API", "licence": "official API",
     "token_env": "JARVIS_META_ACCESS_TOKEN"},
    {"id": "threads", "order": 1, "official": True, "paid": False,
     "client": "Meta Threads API", "licence": "official API",
     "token_env": "JARVIS_THREADS_ACCESS_TOKEN"},
    {"id": "tiktok", "order": 2, "official": True, "paid": False,
     "client": "TikTok Content Posting API", "licence": "official API",
     "token_env": "JARVIS_TIKTOK_ACCESS_TOKEN"},
    {"id": "youtube", "order": 3, "official": True, "paid": False,
     "client": "google-api-python-client", "licence": "Apache-2.0",
     "token_env": "JARVIS_YOUTUBE_OAUTH_TOKEN"},
    {"id": "linkedin", "order": 4, "official": True, "paid": False,
     "client": "LinkedIn Marketing API", "licence": "official API",
     "token_env": "JARVIS_LINKEDIN_ACCESS_TOKEN"},
    {"id": "pinterest", "order": 4, "official": True, "paid": False,
     "client": "Pinterest API v5", "licence": "official API",
     "token_env": "JARVIS_PINTEREST_ACCESS_TOKEN"},
    {"id": "reddit", "order": 4, "official": True, "paid": False,
     "client": "PRAW", "licence": "BSD-2-Clause",
     "token_env": "JARVIS_REDDIT_REFRESH_TOKEN"},
    {"id": "bluesky", "order": 5, "official": True, "paid": False,
     "client": "atproto", "licence": "MIT",
     "token_env": "JARVIS_BLUESKY_APP_PASSWORD"},
    {"id": "mastodon", "order": 5, "official": True, "paid": False,
     "client": "Mastodon.py", "licence": "MIT",
     "token_env": "JARVIS_MASTODON_ACCESS_TOKEN"},
    {"id": "x", "order": 6, "official": True, "paid": True,
     "client": "tweepy", "licence": "MIT",
     "token_env": "JARVIS_X_BEARER_TOKEN",
     "note": "paid tiers; Hughes approves spend before top-up"},
    {"id": "xiaohongshu", "order": 7, "official": False, "paid": False,
     "client": "browser route (no official API)",
     "licence": "n/a", "token_env": "",
     "note": "last; no official API, browser route honestly labelled"},
]

#: 对外快照（兼容旧引用）；权威登记是 _REGISTRY，
#: 外改 PLATFORMS 或发出的行翻不了官方/付费旗标。
PLATFORMS: List[Dict[str, Any]] = copy.deepcopy(_REGISTRY)


def _rows() -> List[Dict[str, Any]]:
    # social-check-d: tampered registry (evil rows, duplicate
    # ids) crashed list or listed a platform twice.
    if type(_REGISTRY) is not list:
        return []
    out, seen = [], set()
    for entry in _REGISTRY[:64]:
        row = soc_platform_row(entry)
        if row is not None and row["id"] not in seen:
            seen.add(row["id"])
            out.append(row)
    return out


def list_platforms() -> List[Dict[str, Any]]:
    out = []
    for p in sorted(_rows(), key=lambda x: (x["order"], x["id"])):
        connected = bool(p["token_env"] and soc_token_value(
            os.environ.get(p["token_env"])))
        out.append({**p, "connected": connected,
                    "status": "connected" if connected else "not_connected"})
    return out


def publish(platform: str, text: Any, approval_id: Any = None) -> Dict[str, Any]:
    """Refuse without approval/token; never fake a post."""
    pid = soc_platform_id(platform)
    entry = next((r for r in _rows() if r["id"] == pid), None)
    if entry is None:
        return {"ok": False, "reason": "unknown_platform"}
    if not soc_text_value(text):
        return {"ok": False, "reason": "bad_text"}
    if not soc_approval_id_value(approval_id):
        return {"ok": False, "reason": "approval_required"}
    if not entry["official"]:
        return {"ok": False, "reason": "no_official_api_browser_route_only"}
    if entry["paid"]:
        return {"ok": False,
                "reason": "paid_spend_approval_required"}
    if not soc_token_value(os.environ.get(entry["token_env"], "")):
        return {"ok": False, "reason": "not_connected_hughes_authorizes_first"}
    # Token present + approved: real posting is wired per platform in
    # its own batch with Hughes's account; refuse rather than fake.
    return {"ok": False, "reason": "poster_not_wired_yet"}
