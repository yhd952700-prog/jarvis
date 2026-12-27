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

Dual-engine split (122nd A): the navigation *judgement* (explicit
open/show intent gate, then first page in catalogue order whose
phrases hit) lives ONLY in the TS core ``sidecar/src/chat-nav.ts``
(IPC ``chat.nav``, global_legacy envelope, fail-closed). This
module is a thin adapter: it extracts typed facts (has_text /
open_hint booleans, per-page phrase-hit booleans) and refills
page_id/hash/title locally. The user's chat text, phrases and
titles never cross IPC. Core unavailable raises; no navigation
verdict is fabricated.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException

from ..common.open_value import judged_text, phrases_tuple
from pydantic import BaseModel, Field

# page_id -> (title, trigger phrases). Phrases are matched as
# substrings of the normalised chat text; English aliases included.
# Fix-A (R4): PAGES 扩到注册表全页，与面板同一落点（G1/G4 待办审批与
# 审批签发无独立页，落点为工作台；G5 用量与成本落点为设置页；G7 首页
# 即工作台）。无页目标仍 404，绝不凭空造映射。顺序有讲究：Operations
# 须在 Overview 之前，否则「总览」会先吞掉「企业总览」。
PAGES: Dict[str, Dict[str, Any]] = {
    "workbench": {
        "title": "工作台",
        # Fix-A (R4, G1/G4): 待办审批与审批签发无独立页，面板落点即
        # 工作台（待批卡由工作台自动拉取），聊天与面板同一落点。
        "phrases": ("工作台", "首页", "待办审批", "审批授权", "审批签发",
                    "审批", "待办", "workbench", "open workbench",
                    "回工作台", "回首页", "approvals",
                    "pending approvals"),
    },
    "ops": {
        "title": "操作台",
        "phrases": ("操作台", "ops console", "open ops", "ops page"),
    },
    "TasksAudit": {
        "title": "全部任务与审计",
        "phrases": ("任务中心", "全部任务与审计", "任务",
                    "task center", "tasks audit"),
    },
    "Reminders": {
        "title": "提醒",
        "phrases": ("提醒", "reminders", "open reminders"),
    },
    "Files": {
        "title": "文件",
        "phrases": ("我的文件", "工作区文件", "文件", "files page",
                    "open files"),
    },
    "Office": {
        "title": "办公室",
        "phrases": ("办公室", "office"),
    },
    "CapabilityCenter": {
        "title": "能力中心",
        "phrases": ("能力中心", "capability center"),
    },
    "Knowledge": {
        "title": "知识中心",
        "phrases": ("知识中心", "knowledge"),
    },
    "Operations": {
        "title": "运行概况",
        "phrases": ("企业总览", "运行总览", "运行概况", "operations"),
    },
    "Overview": {
        "title": "总览",
        "phrases": ("总览", "overview"),
    },
    "settings": {
        "title": "设置",
        "phrases": ("系统设置", "用量与成本", "用量", "成本",
                    "设置", "settings"),
    },
    "MyAccountSecurity": {
        "title": "我的账号与安全",
        "phrases": ("我的账号与安全", "账号与安全", "my account",
                    "account security"),
    },
    "Backup": {
        "title": "备份与恢复",
        "phrases": ("数据与备份", "备份与迁移", "备份",
                    "backup", "open backup"),
    },
    "About": {
        "title": "关于与隐私",
        "phrases": ("关于与隐私", "关于", "about"),
    },
    "SystemDiagnostics": {
        "title": "系统状态",
        "phrases": ("系统状态与诊断", "系统状态", "诊断",
                    "system diagnostics"),
    },
    "MembersPermissions": {
        "title": "成员与权限",
        "phrases": ("成员与权限", "成员", "members permissions"),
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
    The judgement itself is the TS core's (122nd A); Python only
    extracts typed facts and refills the page locally. Core
    unavailable fails closed (raises).
    """
    from src.common.chat_value import chat_nav_verdict_or_none
    from src.dual_engine.chat_nav import (
        GLOBAL_SPACE,
        ChatNavContractError,
        judge,
    )

    raw = judged_text(text, 500)
    lowered = raw.lower()
    facts = {
        "has_text": bool(raw),
        "open_hint": bool(raw and _OPEN_HINT.search(raw)),
        "page_hits": [
            any(phrase.lower() in lowered
                for phrase in phrases_tuple(
                    info.get("phrases") if isinstance(info, dict) else None))
            for info in PAGES.values()
        ],
    }
    plan = chat_nav_verdict_or_none(
        judge("resolve", GLOBAL_SPACE, facts),
        facts, list(PAGES))
    if plan is None:
        # Tampered/garbage verdict: fail closed, never
        # navigate and never fabricate a no-match.
        raise ChatNavContractError("chat nav verdict malformed")
    if plan["matched"] is not True:
        return None
    page_id = plan["page_id"]
    info = PAGES.get(page_id) if isinstance(page_id, str) else None
    if not isinstance(info, dict):
        return None
    title = judged_text(info.get("title"), 200)
    if not title:
        return None
    return {
        "page_id": page_id,
        "hash": f"#/p/{page_id}",
        "title": title,
    }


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
