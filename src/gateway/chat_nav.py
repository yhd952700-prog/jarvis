"""S3-A3 UI: chat-driven navigation (open_view).

Minimal additive mechanism so the owner can say in chat
"打开操作台 / 打开连接中心 / 打开治理面" and the shell opens the
matching face. There was no pre-existing chat tool for this: the wb
shell only had the theme overlay's internal navTo() for its own
panels. This module adds exactly one Owner-only endpoint and changes
no existing behaviour.

POST /v1/chat-nav/open-view  {text} -> {page_id, hash, title} | 404
The shell listens for the result and calls window.__jarvisNav(page_id),
which routes to #/p/<page_id> in the rebuilt console (console-next).
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

# page_id -> (title, trigger phrases). Phrases are matched as
# substrings of the normalised chat text; English aliases included.
PAGES: Dict[str, Dict[str, Any]] = {
    "ops": {
        "title": "操作台",
        "phrases": ("操作台", "ops console", "open ops", "ops page"),
    },
    "connections": {
        "title": "连接中心",
        "phrases": ("连接中心", "connection center", "connections page", "open connections"),
    },
    "governance": {
        "title": "治理面",
        "phrases": ("治理面", "治理", "governance page", "open governance"),
    },
}

_OPEN_HINT = re.compile(r"(打开|开启|进入|open|go to|show)", re.IGNORECASE)


def resolve_open_view(text: str) -> Optional[Dict[str, Any]]:
    """Return {page_id, hash, title} when *text* asks to open a face.

    Requires an explicit open/show intent plus a face name, so plain
    discussion of a face never navigates. Returns None otherwise.
    """
    raw = str(text or "").strip()
    if not raw or not _OPEN_HINT.search(raw):
        return None
    lowered = raw.lower()
    for page_id, info in PAGES.items():
        for phrase in info["phrases"]:
            if phrase.lower() in lowered:
                return {
                    "page_id": page_id,
                    "hash": f"#/p/{page_id}",
                    "title": info["title"],
                }
    return None


class OpenViewIn(BaseModel):
    text: str = Field(..., max_length=500)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _is_root, _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/chat-nav", tags=["chat-nav"])

    @router.post("/open-view")
    def open_view(body: OpenViewIn, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_owner", "message": "只有机主能用聊天打开页面"},
            )
        found = resolve_open_view(body.text)
        if found is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "no_matching_view", "message": "没听出要打开哪个页面"},
            )
        return found

    return router
