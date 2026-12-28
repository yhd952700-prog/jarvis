"""分诊形状判定唯一权威（triage-check 20261227）。

inbox-check 已判 _item/clean_triage 读面；残留面是分类输入
强转（容器 repr 含 secret 进要点/草稿）、TS verdict 回填未
判定（篡改 indices -1 回绕、spam 照生成草稿、假值串旗标）、
双引擎信封垃圾崩/回吐、日历冲突垃圾行崩列表、发送 receipt
原样回吐。判定同走本模块：exact 类型钩子不跑、有界、旗标
只认真 bool、verdict 与 staged facts 精确对账（TS 核心仍是
判定权威，对账只拒自相矛盾的 verdict）。存量坏行不回写不删。
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Optional

from src.common.inbox_value import (inbox_id_or_none,
                                    inbox_label_or_empty,
                                    inbox_text_or_empty)

CATEGORIES = ("inquiry", "supplier", "system", "spam", "other")
PRIORITIES = ("high", "normal", "low")
_VERDICT_KEYS = {
    "category", "priority", "reason_kind", "reason_needle_indices",
    "instruction_reason", "needs_owner_attention",
    "point_sentence_count", "point_fallback_title", "point_max_len",
    "draft_variant", "todo_variant", "subject_max",
}


def judged_classify_input(sender: Any, title: Any, text: Any,
                          channel: Any) -> dict:
    """Exact bounded text only; containers/evil read empty."""
    return {
        "sender": inbox_label_or_empty(sender),
        "title": inbox_label_or_empty(title, 998),
        "text": inbox_text_or_empty(text),
        "channel": inbox_label_or_empty(channel, 64),
    }


def judged_triage_verdict(verdict: Any, *, needle_counts: Any,
                          sentence_count: Any, title_present: Any,
                          instruction_like: Any,
                          any_high: Any) -> dict:
    """Exact TS verdict shape reconciled with staged facts."""
    if type(verdict) is not dict or set(verdict) != _VERDICT_KEYS:
        raise ValueError("invalid triage verdict")
    category = verdict["category"]
    if category not in CATEGORIES \
            or verdict["priority"] not in PRIORITIES:
        raise ValueError("invalid triage verdict")
    instruction = instruction_like is True
    if instruction:
        priority = "high"
    elif category == "inquiry" or any_high is True:
        priority = "high"
    elif category == "spam":
        priority = "low"
    else:
        priority = "normal"
    if verdict["priority"] != priority:
        raise ValueError("invalid triage verdict")
    counts = list(needle_counts) if type(needle_counts) in (
        list, tuple) else []
    rule_categories = ("spam", "system", "supplier", "inquiry")
    indices = verdict["reason_needle_indices"]
    if category == "other":
        if verdict["reason_kind"] != "other" or indices != []:
            raise ValueError("invalid triage verdict")
    else:
        limit = counts[rule_categories.index(category)] \
            if len(counts) == 4 else 0
        if verdict["reason_kind"] != "hits" \
                or type(indices) is not list or not 1 <= len(indices) <= 4 \
                or any(type(i) is not int or not 0 <= i < limit
                       for i in indices) \
                or indices != sorted(set(indices)):
            raise ValueError("invalid triage verdict")
    if verdict["instruction_reason"] is not instruction \
            or verdict["needs_owner_attention"] is not instruction:
        raise ValueError("invalid triage verdict")
    sentences = sentence_count if type(sentence_count) is int \
        and sentence_count >= 0 else -1
    point_count = min(sentences, 5)
    if verdict["point_sentence_count"] != point_count \
            or type(verdict["point_sentence_count"]) is not int \
            or verdict["point_fallback_title"] is not (
                point_count == 0 and title_present is True) \
            or verdict["point_max_len"] != 160 \
            or type(verdict["point_max_len"]) is not int \
            or verdict["subject_max"] != 80 \
            or type(verdict["subject_max"]) is not int:
        raise ValueError("invalid triage verdict")
    draft = category if category in ("inquiry", "supplier", "other") \
        else ""
    todo = "" if category == "spam" else category
    if verdict["draft_variant"] != draft \
            or verdict["todo_variant"] != todo:
        raise ValueError("invalid triage verdict")
    return dict(verdict)


def judged_receipt(receipt: Any) -> Any:
    """Send receipt read shape; secret/unbounded reads None."""
    if type(receipt) is dict:
        try:
            encoded = json.dumps(receipt, allow_nan=False)
        except (TypeError, ValueError):
            return None
        from src.common.redaction import _is_secret_key

        def _has_secret(node):
            if type(node) is dict:
                return any((type(k) is str and _is_secret_key(k))
                           or _has_secret(v) for k, v in node.items())
            if type(node) is list:
                return any(_has_secret(v) for v in node)
            return False

        if len(encoded) > 10_000 or _has_secret(receipt):
            return None
        return json.loads(encoded)
    if receipt is None:
        return None
    return inbox_label_or_empty(receipt, 1000) or None


def clean_calendar_event(event: Any) -> Optional[dict]:
    """Calendar row shape for conflict items; garbage reads None."""
    try:
        event_id = inbox_id_or_none(getattr(event, "id", None))
        title = inbox_label_or_empty(getattr(event, "title", None), 998)
        start = getattr(event, "start", None)
        end = getattr(event, "end", None)
    except Exception:  # noqa: BLE001 - evil property reads garbage
        return None
    if event_id is None or type(start) is not datetime \
            or type(end) is not datetime or end < start:
        return None
    return {"id": event_id, "title": title, "start": start, "end": end}
