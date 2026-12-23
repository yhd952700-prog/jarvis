"""市场情报薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B21）：Miniflux Apache-2.0 / FreshRSS
AGPL-3.0=F 均不建第二阅读器权威；现有 rss_monitor +
opinion_monitor 为 A 保留权威。真缺口是跨源汇编：本
模块对调用方从 rss_monitor 取得的条目做跨源去重、主题
关键词标记与摘要汇编，来源归属逐条保留（证据链口径），
不抓取、不扩源、不接付费/登录渠道（H）。混入他 Space
条目丢弃计数 fail-closed。
"""
from __future__ import annotations

import re
from typing import Any

MAX_ENTRIES = 2000
MAX_TOPICS = 50
_NORM_RE = re.compile(r"[\s\W_]+", re.UNICODE)


class IntelError(ValueError):
    """市场情报非法请求（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise IntelError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _norm_title(title: str) -> str:
    return _NORM_RE.sub("", title.lower())


def build_digest(*, space_id: str,
                 entries: list[dict[str, Any]],
                 topics: dict[str, list[str]] | None = None,
                 limit: int = 50) -> dict[str, Any]:
    """汇编情报摘要：去重（规范化标题）+ 主题标记 + 来源保留。"""
    space = _require_space(space_id)
    if not isinstance(entries, list) or len(entries) > MAX_ENTRIES:
        raise IntelError("entries 须为列表且不超过上限")
    topic_map = topics or {}
    if not isinstance(topic_map, dict) or len(topic_map) > MAX_TOPICS:
        raise IntelError("topics 须为 dict 且不超过上限")
    if not isinstance(limit, int) or limit < 1:
        raise IntelError("limit 须为正整数")
    seen: set[str] = set()
    items: list[dict[str, Any]] = []
    duplicates = foreign = 0
    for entry in entries:
        if not isinstance(entry, dict):
            raise IntelError("entries 每条须为 dict")
        owner = str(entry.get("space_id") or "").strip()
        if owner and owner != space:
            foreign += 1
            continue
        title = str(entry.get("title") or "").strip()
        if not title:
            continue
        key = _norm_title(title)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        summary = str(entry.get("summary") or "").strip()
        haystack = f"{title} {summary}".lower()
        matched = [name for name, keywords in topic_map.items()
                   if any(str(kw).lower() in haystack
                          for kw in (keywords or []) if str(kw).strip())]
        items.append({
            "title": title,
            "url": str(entry.get("url") or "").strip(),
            "source": str(entry.get("source") or "").strip(),
            "summary": summary[:500],
            "topics": matched,
        })
    kept = items[:limit]
    lines = [f"# 市场情报摘要（{space}）", ""]
    for item in kept:
        tag = f" [{'、'.join(item['topics'])}]" if item["topics"] else ""
        src = f"（来源：{item['source']}）" if item["source"] else ""
        lines.append(f"- {item['title']}{tag}{src}")
        if item["summary"]:
            lines.append(f"  {item['summary']}")
    return {
        "space_id": space, "total_in": len(entries),
        "kept": len(kept), "duplicates_dropped": duplicates,
        "foreign_dropped": foreign, "items": kept,
        "digest_markdown": "\n".join(lines) + "\n",
    }
