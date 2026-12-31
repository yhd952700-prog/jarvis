"""Feed digest shape judgement sole authority (feed-check
2026-12-27).

Residual market-intel feed digest surfaces (dual-engine
adapter envelope/build/unwrap/client/sidecar/judge, caller
entry/topic shapes, verdict backfill) took tampered shapes
straight through: a container Space/title/source/summary
stringified (secret fields included) into the digest and
its markdown, newline titles forged markdown lines, a
javascript: url rode items, bare-string topic keywords
char-split into false tags, container keywords matched
their repr, an unhashable method crashed build, secret
params rode IPC, non-mapping responses crashed unwrap,
transport exceptions echoed raw text, garbage envelopes
reached the sidecar, and verdict backfill was unjudged --
entry_index -1, kept 999, summary_limit -1 and fake
counts were trusted. Garbage now fails closed: only exact
bounded shapes cross, verdicts must be exact TS-emitted
shapes consistent with the staged facts. Envelope/params/
error judgement delegates to failure_value, display/link
judgement to rss_value; the TS core remains the judgement
authority -- this module only refuses shapes it never
emits. RSS subscription/source surfaces are not redone.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Dict, Optional

from src.common.failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
)
from src.common.rss_value import (
    rss_display_text,
    rss_link_or_empty,
    rss_space_or_none,
)
from src.common.failure_value import failure_envelope_space

__all__ = [
    "feed_display_text",
    "feed_envelope_space",
    "feed_error_parts",
    "feed_keyword_or_none",
    "feed_link_or_empty",
    "feed_markdown_text",
    "feed_method_or_none",
    "feed_params_or_none",
    "feed_space_or_none",
    "feed_verdict_or_none",
]

GLOBAL_SPACE = "global_legacy"
_PHASES = frozenset({
    "space", "entries_gate", "topics_gate", "limit_gate",
    "digest", "slice", "finish"})
_REASONS = frozenset({
    "bad_facts", "unknown_method", "space_mismatch",
    "space_missing"})
_PARAM_KEYS = frozenset({
    "phase", "space_blank", "entries_is_list", "entries_len",
    "topics_is_dict", "topics_len", "limit_is_int",
    "limit_below_one", "rows", "limit_text", "item_count",
    "total_in"})
_ROW_KEYS = frozenset({
    "is_dict", "entry_index", "owner_nonempty",
    "owner_eq_space", "title_nonempty", "title_id",
    "topic_matches", "source_nonempty", "summary_nonempty"})
_LIMIT_TEXT_RE = re.compile(r"^(?:0|-?[1-9][0-9]{0,31})$")


def feed_space_or_none(value: Any) -> Optional[str]:
    # One Space identity (rss authority): namespace/ADS/encoded/
    # Windows/reserved shadow spellings refuse (feed-check-b).
    return rss_space_or_none(value)


feed_envelope_space = failure_envelope_space


def feed_keyword_or_none(value: Any) -> Optional[str]:
    """Canonical topic keyword; shadow spellings match.

    Fullwidth / invisible-split keywords (``ｇｐｕ`` /
    ``g<ZWSP>pu``) never matched the canonical title text, so
    a shadow-spelled topic silently tagged nothing
    (feed-check-b). Folding delegates to the display
    authority, then invisible joiners drop.
    """
    if type(value) is not str or len(value) > 200:
        return None
    stripped = "".join(
        ch for ch in value
        if ch not in ("\u200b", "\u200c", "\u200d", "\ufeff"))
    text = rss_display_text(stripped, 200)
    text = " ".join(text.split()).casefold()
    return text or None


_MARKDOWN_ESCAPE_RE = re.compile(r"([\\`*_\[\]()#|~>])")


def feed_markdown_text(value: Any) -> str:
    """Display text escaped for a digest markdown line.

    A feed title ``[click](javascript:...)`` or
    ``![x](tracker)`` rendered as a live link/image in the
    digest markdown (feed-check-b); plain items keep the
    unescaped display text, only the markdown face escapes.
    """
    if type(value) is not str:
        return ""
    return _MARKDOWN_ESCAPE_RE.sub(r"\\\1", value)


def feed_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def feed_display_text(value: Any, limit: int = 500) -> str:
    if type(limit) is not int:
        return ""
    return rss_display_text(value, limit)


def feed_link_or_empty(value: Any) -> str:
    return rss_link_or_empty(value)


def _exact_int(value: Any, low: int = 0,
               high: int = 1000000) -> Optional[int]:
    if type(value) is int and type(low) is int \
            and type(high) is int and low <= value <= high:
        return value
    return None


def _row_or_none(row: Any) -> Optional[Dict[str, Any]]:
    if type(row) is not dict or not set(row) <= _ROW_KEYS:
        return None
    out = {key: dict.get(row, key) for key in dict.keys(row)}
    for key in ("is_dict", "owner_nonempty", "title_nonempty",
                "source_nonempty", "summary_nonempty"):
        if key in out and type(out[key]) is not bool:
            return None
    if "owner_eq_space" in out and out["owner_eq_space"] \
            is not None and type(out["owner_eq_space"]) is not bool:
        return None
    if "entry_index" in out \
            and _exact_int(out["entry_index"]) is None:
        return None
    if "title_id" in out and _exact_int(out["title_id"], -1) is None:
        return None
    if "topic_matches" in out:
        matches = out["topic_matches"]
        if type(matches) is not list or len(matches) > 50 \
                or any(type(hit) is not bool for hit in matches):
            return None
    return out


def feed_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Exact staged-fact params; secret keys drop, else refuse."""
    if isinstance(value, Mapping):
        # Rows run long; a container past the bound fails
        # closed instead of judging half the facts.
        stack, seen = [value], set()
        while stack:
            item = stack.pop()
            if isinstance(item, Mapping):
                if id(item) in seen or len(item) > 100000:
                    return None
                seen.add(id(item))
                stack.extend(item.values())
            elif type(item) in (list, tuple):
                if id(item) in seen or len(item) > 100000:
                    return None
                seen.add(id(item))
                stack.extend(item)
    cleaned = failure_params_or_none(
        value, max_depth=12, max_items=100000)
    if cleaned is None or not set(cleaned) <= _PARAM_KEYS:
        return None
    phase = cleaned.get("phase")
    if phase is not None and (
            type(phase) is not str or phase not in _PHASES):
        return None
    for key in ("space_blank", "entries_is_list",
                "topics_is_dict", "limit_is_int"):
        if key in cleaned and type(cleaned[key]) is not bool:
            return None
    if "limit_below_one" in cleaned \
            and cleaned["limit_below_one"] is not None \
            and type(cleaned["limit_below_one"]) is not bool:
        return None
    for key in ("entries_len", "topics_len", "item_count",
                "total_in"):
        if key in cleaned and _exact_int(cleaned[key]) is None:
            return None
    if "limit_text" in cleaned and (
            type(cleaned["limit_text"]) is not str
            or not _LIMIT_TEXT_RE.match(cleaned["limit_text"])):
        return None
    if "rows" in cleaned:
        rows = cleaned["rows"]
        if type(rows) is not list or len(rows) > 2000:
            return None
        judged = [_row_or_none(row) for row in rows]
        if any(row is None for row in judged):
            return None
        cleaned["rows"] = judged
    return cleaned


def feed_error_parts(error: Any) -> Dict[str, Any]:
    parts = failure_error_parts(error)
    parts["message"] = "market intel core refused"
    if parts["reason"] not in _REASONS:
        parts["reason"] = None
    parts["params"] = {}
    return parts


def _plain(value: Any) -> Optional[Dict[str, Any]]:
    if type(value) is not dict:
        return None
    return {key: dict.get(value, key) for key in dict.keys(value)}


def feed_verdict_or_none(verdict: Any,
                         params: Any) -> Optional[Dict[str, Any]]:
    """Exact TS verdict for these staged facts, else None."""
    v = _plain(verdict)
    p = feed_params_or_none(params) \
        if type(params) is dict else None
    if v is None or p is None:
        return None
    phase = p.get("phase")
    action = v.get("action")
    if type(action) is not str:
        return None
    if phase == "space":
        if type(p.get("space_blank")) is not bool:
            return None
        expect = "refuse_space" if p["space_blank"] else "space_ok"
        return v if v == {"action": expect} else None
    if phase == "entries_gate":
        if type(p.get("entries_is_list")) is not bool:
            return None
        if not p["entries_is_list"]:
            return v if v == {"action": "refuse_entries"} else None
        if _exact_int(p.get("entries_len")) is None:
            return None
        expect = "refuse_entries" if p["entries_len"] > 2000 \
            else "entries_ok"
        return v if v == {"action": expect} else None
    if phase == "topics_gate":
        if type(p.get("topics_is_dict")) is not bool:
            return None
        if not p["topics_is_dict"]:
            return v if v == {"action": "refuse_topics"} else None
        if _exact_int(p.get("topics_len")) is None:
            return None
        expect = "refuse_topics" if p["topics_len"] > 50 \
            else "topics_ok"
        return v if v == {"action": expect} else None
    if phase == "limit_gate":
        if type(p.get("limit_is_int")) is not bool:
            return None
        if not p["limit_is_int"]:
            return v if v == {"action": "refuse_limit"} else None
        if type(p.get("limit_below_one")) is not bool:
            return None
        expect = "refuse_limit" if p["limit_below_one"] \
            else "limit_ok"
        return v if v == {"action": expect} else None
    if phase == "digest":
        rows = p.get("rows")
        if type(rows) is not list:
            return None
        items, seen, duplicates, foreign = [], set(), 0, 0
        seen_entries = set()
        for row in rows:
            if type(row.get("is_dict")) is not bool:
                return None
            if not row["is_dict"]:
                return v if v == {"action": "refuse_entry"} \
                    else None
            if type(row.get("owner_nonempty")) is not bool:
                return None
            if row["owner_nonempty"]:
                if type(row.get("owner_eq_space")) is not bool:
                    return None
                if not row["owner_eq_space"]:
                    foreign += 1
                    continue
            if type(row.get("title_nonempty")) is not bool:
                return None
            if not row["title_nonempty"]:
                continue
            # A titled row carries a real title identity and
            # each entry stages once: title_id -1 / a repeated
            # entry_index fabricated digest items (feed-check-b).
            title_id = _exact_int(row.get("title_id"))
            entry_index = _exact_int(row.get("entry_index"))
            matches = row.get("topic_matches")
            if title_id is None or entry_index is None \
                    or entry_index in seen_entries \
                    or type(matches) is not list \
                    or type(row.get("source_nonempty")) is not bool \
                    or type(row.get("summary_nonempty")) is not bool:
                return None
            seen_entries.add(entry_index)
            if title_id in seen:
                duplicates += 1
                continue
            seen.add(title_id)
            matched = [i for i, hit in enumerate(matches) if hit]
            items.append({
                "entry_index": entry_index,
                "topics": matched,
                "has_tag": bool(matched),
                "has_source": row["source_nonempty"],
                "has_summary": row["summary_nonempty"]})
        expect = {"action": "digest",
                  "duplicates_dropped": duplicates,
                  "foreign_dropped": foreign,
                  "summary_limit": 500, "items": items}
        return v if v == expect else None
    if phase == "slice":
        limit_text = p.get("limit_text")
        item_count = _exact_int(p.get("item_count"))
        if type(limit_text) is not str \
                or not _LIMIT_TEXT_RE.match(limit_text) \
                or item_count is None:
            return None
        limit = int(limit_text)
        kept = max(item_count + limit, 0) if limit < 0 \
            else min(limit, item_count)
        return v if v == {"action": "slice", "kept": kept} \
            else None
    if phase == "finish":
        total = _exact_int(p.get("total_in"))
        if total is None:
            return None
        return v if v == {"action": "finish", "total_in": total} \
            else None
    return None
