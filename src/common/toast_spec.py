"""Toast + 通知中心后端规格（产品升级剩余项）。

界面规格：toast 堆叠最多5条、error 停留更久且 role=alert、
可撤销/重试动作、过期进通知中心可回看。
后端契约：任何 toast/通知必须带 id/level/title/created_at/expires_at/
actions/dedupe_key/read，绝不静默丢弃——超堆叠上限的进通知中心，
dedupe_key 相同合并计数不刷屏。存储权威仍为既有 inbox/a2a
notifications，本模块只定形状与判定，不建第二套存储。
"""
from __future__ import annotations

import time
import uuid

LEVELS = ("info", "success", "warning", "error")
TTL_SECONDS = {"info": 5, "success": 5, "warning": 8, "error": 12}
MAX_STACK = 5
ACTIONS = ("undo", "retry", "open", "dismiss")


def make_toast(level, title, body="", actions=None, dedupe_key=None, now=None):
    if level not in LEVELS:
        raise ValueError(f"unknown toast level: {level!r}")
    title = str(title or "").strip()
    if not title:
        raise ValueError("toast title required")
    acts = []
    for a in actions or []:
        kind = a.get("kind") if isinstance(a, dict) else a
        if kind not in ACTIONS:
            raise ValueError(f"unknown toast action: {kind!r}")
        acts.append({"kind": kind, "label": (a.get("label") if isinstance(a, dict) else None) or kind})
    now = time.time() if now is None else float(now)
    return {
        "id": uuid.uuid4().hex,
        "level": level,
        "title": title,
        "body": str(body or ""),
        "actions": acts,
        "dedupe_key": dedupe_key or None,
        "count": 1,
        "created_at": now,
        "expires_at": now + TTL_SECONDS[level],
        "role": "alert" if level == "error" else "status",
        "read": False,
    }


def merge_stack(stack, toast):
    """入堆叠：dedupe 合并计数；超 MAX_STACK 最旧的移入通知中心（返回 overflow）。"""
    stack = list(stack)
    if toast.get("dedupe_key"):
        for t in stack:
            if t.get("dedupe_key") == toast["dedupe_key"]:
                t["count"] = t.get("count", 1) + 1
                t["expires_at"] = toast["expires_at"]
                return stack, []
    stack.append(toast)
    overflow = stack[:-MAX_STACK] if len(stack) > MAX_STACK else []
    return stack[-MAX_STACK:], overflow


def expire(stack, now=None):
    """过期 toast 移入通知中心（未读保留），返回 (active, expired)。"""
    now = time.time() if now is None else float(now)
    active = [t for t in stack if t["expires_at"] > now]
    expired = [t for t in stack if t["expires_at"] <= now]
    return active, expired


def center_summary(notifications):
    items = list(notifications)
    unread = sum(1 for n in items if not n.get("read"))
    return {"total": len(items), "unread": unread,
            "by_level": {lv: sum(1 for n in items if n.get("level") == lv) for lv in LEVELS}}
