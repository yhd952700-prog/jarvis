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
import math
import unicodedata
from datetime import datetime
from typing import Any, Optional

from src.common.inbox_value import (_shadow_or_secret, inbox_id_or_none,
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


def _strip_invisibles(value: Any) -> Any:
    # Invisible/shadow glyphs split needles ("unsub<PUA>scribe")
    # and a single Cf emptied the whole body in inbox judgement,
    # so spam/inquiry needles evaded classification entirely
    # (triage-check-b). Strip them before judgement; the judged
    # text is what points/draft quote, never the shadow spelling.
    if type(value) is not str:
        return value
    return "".join(
        ch for ch in value
        if ch in "\n\t\r"
        or unicodedata.category(ch) not in ("Cf", "Cc", "Co", "Cn", "Me"))


def triage_haystack_or_empty(value: Any) -> str:
    """Folded matching surface: fullwidth/combining spellings of a
    needle are the same needle (triage-check-b). Judgement only;
    points/draft keep the judged original text."""
    if type(value) is not str:
        return ""
    folded = unicodedata.normalize("NFKC", _strip_invisibles(value))
    return "".join(
        ch for ch in folded
        if unicodedata.category(ch) != "Mn").casefold()


def judged_classify_input(sender: Any, title: Any, text: Any,
                          channel: Any) -> dict:
    """Exact bounded text only; containers/evil read empty."""
    return {
        "sender": inbox_label_or_empty(_strip_invisibles(sender)),
        "title": inbox_label_or_empty(_strip_invisibles(title), 998),
        "text": inbox_text_or_empty(_strip_invisibles(text)),
        "channel": inbox_label_or_empty(_strip_invisibles(channel), 64),
    }


def judged_triage_verdict(verdict: Any, *, needle_counts: Any,
                          sentence_count: Any, title_present: Any,
                          instruction_like: Any,
                          any_high: Any) -> dict:
    """Exact TS verdict shape reconciled with staged facts."""
    # Exact keys/words only: evil str subclasses forged priority/
    # reason/variant through __eq__ and rode in the returned dict,
    # and float/bool/huge needle_counts let indices past the
    # needle table crash reason fill (triage-check-b).
    if type(verdict) is not dict \
            or any(type(k) is not str for k in verdict) \
            or set(verdict) != _VERDICT_KEYS:
        raise ValueError("invalid triage verdict")
    category = verdict["category"]
    if type(category) is not str or category not in CATEGORIES \
            or type(verdict["priority"]) is not str \
            or verdict["priority"] not in PRIORITIES \
            or type(verdict["reason_kind"]) is not str \
            or type(verdict["draft_variant"]) is not str \
            or type(verdict["todo_variant"]) is not str:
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
    if type(needle_counts) not in (list, tuple) \
            or len(needle_counts) != 4 \
            or any(type(c) is not int or not 0 <= c <= 1024
                   for c in needle_counts):
        raise ValueError("invalid triage verdict")
    counts = list(needle_counts)
    rule_categories = ("spam", "system", "supplier", "inquiry")
    indices = verdict["reason_needle_indices"]
    if category == "other":
        if verdict["reason_kind"] != "other" or indices != []:
            raise ValueError("invalid triage verdict")
    else:
        limit = counts[rule_categories.index(category)]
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
    return {key: verdict[key] for key in (
        "category", "priority", "reason_kind", "reason_needle_indices",
        "instruction_reason", "needs_owner_attention",
        "point_sentence_count", "point_fallback_title", "point_max_len",
        "draft_variant", "todo_variant", "subject_max")}


def judged_receipt(receipt: Any) -> Any:
    """Send receipt read shape; secret/unbounded reads None.

    Values are judged too (triage-check-b): split-secret/shadow
    strings under benign keys, csrf/jwt synonym keys, int/bool
    keys colliding in JSON, -0.0 and giant ints all rode the old
    key-only scan. Iterative bounded copy, exact types only.
    """
    if receipt is None:
        return None
    if type(receipt) is not dict:
        return inbox_label_or_empty(receipt, 1000) or None
    from src.common.auth_value import _sensitive_key
    from src.common.redaction import _is_secret_key

    def _judged(node: Any, depth: int) -> Any:
        if depth > 8:
            raise ValueError("deep")
        if type(node) is dict:
            if len(node) > 200:
                raise ValueError("wide")
            out = {}
            for key, value in node.items():
                if type(key) is not str or len(key) > 200 \
                        or _is_secret_key(key) or _sensitive_key(key) \
                        or _shadow_or_secret(key):
                    raise ValueError("key")
                out[key] = _judged(value, depth + 1)
            return out
        if type(node) is list:
            if len(node) > 200:
                raise ValueError("wide")
            return [_judged(v, depth + 1) for v in node]
        if type(node) is str:
            if len(node) > 2000 or _shadow_or_secret(node):
                raise ValueError("text")
            return node
        if type(node) is bool or node is None:
            return node
        if type(node) is int:
            if abs(node) > 2 ** 63 - 1:
                raise ValueError("int")
            return node
        if type(node) is float:
            if not math.isfinite(node):
                raise ValueError("float")
            return node + 0.0
        raise ValueError("type")

    try:
        judged = _judged(receipt, 0)
        if len(json.dumps(judged, allow_nan=False)) > 10_000:
            return None
    except (TypeError, ValueError, RecursionError):
        return None
    return judged


def clean_calendar_event(event: Any) -> Optional[dict]:
    """Calendar row shape for conflict items; garbage reads None."""
    try:
        event_id = inbox_id_or_none(getattr(event, "id", None))
        title = inbox_label_or_empty(getattr(event, "title", None), 998)
        start = getattr(event, "start", None)
        end = getattr(event, "end", None)
    except Exception:  # noqa: BLE001 - evil property reads garbage
        return None
    # Aware/naive mix crashed the comparison (triage-check-b);
    # garbage rows read None, never raise into the list face.
    if event_id is None or type(start) is not datetime \
            or type(end) is not datetime \
            or (start.tzinfo is None) != (end.tzinfo is None) \
            or end < start:
        return None
    return {"id": event_id, "title": title, "start": start, "end": end}
