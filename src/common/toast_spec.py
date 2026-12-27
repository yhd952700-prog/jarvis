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

from src.common.expiry_value import epoch_or_none, finite_number_or_none

LEVELS = ("info", "success", "warning", "error")
TTL_SECONDS = {"info": 5, "success": 5, "warning": 8, "error": 12}
MAX_STACK = 5
ACTIONS = ("undo", "retry", "open", "dismiss")


def make_toast(level, title, body="", actions=None, dedupe_key=None, now=None):
    # Container shapes never str()-ride to screen (ttl-check-b):
    # title must be real text, body/dedupe garbage reads empty/None,
    # errors never echo the garbage value, and a huge clock must
    # not mint expires_at == now (never-expire toast).
    if level not in LEVELS:
        raise ValueError("unknown toast level")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("toast title required")
    title = title.strip()[:500]
    acts = []
    if isinstance(actions, str):
        actions = [actions]
    for a in actions or []:
        kind = a.get("kind") if isinstance(a, dict) else a
        if kind not in ACTIONS:
            raise ValueError("unknown toast action")
        label = a.get("label") if isinstance(a, dict) else None
        acts.append({"kind": kind,
                     "label": label[:100] if isinstance(label, str)
                     and label.strip() else kind})
    judged_now = time.time() if now is None else epoch_or_none(now)
    if judged_now is None:
        raise ValueError("toast now must be a finite epoch")
    now = judged_now
    return {
        "id": uuid.uuid4().hex,
        "level": level,
        "title": title,
        "body": body[:2000] if isinstance(body, str) else "",
        "actions": acts,
        "dedupe_key": dedupe_key[:200] if isinstance(dedupe_key, str)
        and dedupe_key.strip() else None,
        "count": 1,
        "created_at": now,
        "expires_at": now + TTL_SECONDS[level],
        "role": "alert" if level == "error" else "status",
        "read": False,
    }


def merge_stack(stack, toast):
    """入堆叠：dedupe 合并计数；超 MAX_STACK 最旧的移入通知中心（返回 overflow）。"""
    if not isinstance(stack, (list, tuple)) or not isinstance(toast, dict):
        raise ValueError("toast stack/toast shape invalid")
    stack = list(stack)
    if toast.get("dedupe_key"):
        for t in stack:
            if isinstance(t, dict) and t.get("dedupe_key") == toast["dedupe_key"]:
                count = finite_number_or_none(t.get("count", 1))
                t["count"] = int(count) + 1 if count is not None else 2
                t["expires_at"] = toast.get("expires_at")
                return stack, []
    stack.append(toast)
    overflow = stack[:-MAX_STACK] if len(stack) > MAX_STACK else []
    return stack[-MAX_STACK:], overflow


def expire(stack, now=None):
    """过期 toast 移入通知中心（未读保留），返回 (active, expired)。

    Garbage rows/expiry go to the center (expired), never vanish
    into neither bucket (NaN) and never crash the sweep.
    """
    judged_now = time.time() if now is None else finite_number_or_none(now)
    if judged_now is None:
        raise ValueError("toast now must be a finite number")
    if not isinstance(stack, (list, tuple)):
        raise ValueError("toast stack shape invalid")
    active, expired = [], []
    for t in stack:
        expires = finite_number_or_none(t.get("expires_at")) \
            if isinstance(t, dict) else None
        if expires is not None and expires > judged_now:
            active.append(t)
        else:
            expired.append(t)
    return active, expired


def center_summary(notifications):
    items = list(notifications) if isinstance(
        notifications, (list, tuple)) else []
    rows = [n for n in items if isinstance(n, dict)]
    unread = sum(1 for n in rows if not n.get("read"))
    return {"total": len(items), "unread": unread,
            "by_level": {lv: sum(1 for n in rows if n.get("level") == lv) for lv in LEVELS}}
