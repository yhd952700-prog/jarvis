"""市场情报薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B21）：Miniflux Apache-2.0 / FreshRSS
AGPL-3.0=F 均不建第二阅读器权威；现有 rss_monitor +
opinion_monitor 为 A 保留权威。真缺口是跨源汇编：本
模块对调用方从 rss_monitor 取得的条目做跨源去重、主题
关键词标记与摘要汇编，来源归属逐条保留（证据链口径），
不抓取、不扩源、不接付费/登录渠道（H）。混入他 Space
条目丢弃计数 fail-closed。

判定唯一权威是 TS 核心 ``data.market_intel``
（sidecar/src/market-intel-judgement.ts，双引擎 227 批 A）：
space/entries/topics/limit 门、他 Space 丢弃、空标题跳过、
规范化标题去重、主题标记、摘要截断、limit 切片与摘要
markdown 行计划全归 TS；本模块只按旧序探针并提取 typed
facts（真值/等值/子串布尔、计数、limit 十进制文本、规范化
标题不透明身份索引），条目标题/url/来源/摘要、主题名、
关键词与 Space 原文不进 IPC、本地回填。标题规范化（regex）
与关键词子串探针留 Python。信封为调用方真 Space；空 Space
主张走 global_legacy 信封由 TS 裁定旧拒绝。核心不可用抛错
fail-closed，绝不编造摘要判定。冷路径（gateway/data_api）。
"""
from __future__ import annotations

import re
from typing import Any

MAX_ENTRIES = 2000
MAX_TOPICS = 50
_NORM_RE = re.compile(r"[\s\W_]+", re.UNICODE)


class MarketIntelError(ValueError):
    """市场情报非法请求（fail-closed）。"""


def _judge(envelope: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.common.feed_value import feed_verdict_or_none
    from src.dual_engine.market_intel_judgement import judge

    verdict = judge("market_intel", envelope, params)
    if feed_verdict_or_none(verdict, params) is None:
        raise MarketIntelError(
            "市场情报判定形状非法，已停止操作（fail-closed）。")
    return verdict


def _norm_title(title: str) -> str:
    return _NORM_RE.sub("", title.lower())


def build_digest(*, space_id: str,
                 entries: list[dict[str, Any]],
                 topics: dict[str, list[str]] | None = None,
                 limit: int = 50) -> dict[str, Any]:
    """汇编情报摘要：去重（规范化标题）+ 主题标记 + 来源保留。"""
    from src.dual_engine.market_intel_judgement import GLOBAL_SPACE

    from src.common.feed_value import (
        feed_display_text, feed_keyword_or_none, feed_link_or_empty,
        feed_markdown_text, feed_space_or_none)

    space = feed_space_or_none(space_id) or ""
    envelope = space if space else GLOBAL_SPACE
    verdict = _judge(envelope, {
        "phase": "space", "space_blank": not space})
    if verdict.get("action") == "refuse_space":
        raise MarketIntelError("必须带 space_id（Space 隔离，fail-closed）")
    entries_is_list = type(entries) is list
    verdict = _judge(envelope, {
        "phase": "entries_gate",
        "entries_is_list": entries_is_list,
        "entries_len": len(entries) if entries_is_list else 0,
    })
    if verdict.get("action") == "refuse_entries":
        raise MarketIntelError("entries 须为列表且不超过上限")
    topic_map = {} if topics is None else topics
    topics_is_dict = type(topic_map) is dict
    verdict = _judge(envelope, {
        "phase": "topics_gate",
        "topics_is_dict": topics_is_dict,
        "topics_len": len(topic_map) if topics_is_dict else 0,
    })
    if verdict.get("action") == "refuse_topics":
        raise MarketIntelError("topics 须为 dict 且不超过上限")
    limit_is_int = isinstance(limit, int)
    try:
        limit_below_one = bool(limit < 1) if limit_is_int else None
    except Exception:  # noqa: BLE001 - garbage limit, refuse
        limit_is_int, limit_below_one = False, None
    verdict = _judge(envelope, {
        "phase": "limit_gate",
        "limit_is_int": limit_is_int,
        "limit_below_one": limit_below_one,
    })
    if verdict.get("action") == "refuse_limit":
        raise MarketIntelError("limit 须为正整数")

    # Judge topics once: shadow-duplicate topic names are one
    # topic (first wins) and shadow keywords fold to the
    # canonical spelling that matches (feed-check-b).
    judged_topics: list[tuple[str, list[str]]] = []
    if topics_is_dict:
        seen_topic_names: set[str] = set()
        for raw_name, keywords in dict.items(topic_map):
            name = feed_display_text(raw_name, 100)
            if not name or name.casefold() in seen_topic_names:
                continue
            seen_topic_names.add(name.casefold())
            judged_keywords = []
            if type(keywords) is list:
                for kw in keywords[:200]:
                    cleaned = feed_keyword_or_none(kw)
                    if cleaned:
                        judged_keywords.append(cleaned)
            judged_topics.append((name, judged_keywords))
    rows: list[dict[str, Any]] = []
    refills: list[dict[str, Any]] = []
    identity: dict[str, int] = {}
    seen_staging: set[int] = set()
    for entry_index, entry in enumerate(entries):
        if type(entry) is not dict:
            rows.append({"is_dict": False})
            break
        raw_owner = dict.get(entry, "space_id")
        owner = feed_space_or_none(raw_owner) or ""
        owner_garbage = raw_owner not in (None, "") and not owner
        foreign_staging = owner_garbage or (
            bool(owner != space) if owner else False)
        row: dict[str, Any] = {
            "is_dict": True,
            "entry_index": entry_index,
            "owner_nonempty": bool(owner) or owner_garbage,
            "owner_eq_space": (
                not foreign_staging
                if owner or owner_garbage else None),
            "title_nonempty": False,
            "title_id": -1,
            "topic_matches": [],
            "source_nonempty": False,
            "summary_nonempty": False,
        }
        rows.append(row)
        if (owner or owner_garbage) and foreign_staging:
            continue
        title = feed_display_text(dict.get(entry, "title"), 500)
        if not title:
            continue
        row["title_nonempty"] = True
        key = _norm_title(title)
        if key not in identity:
            identity[key] = len(identity)
        row["title_id"] = identity[key]
        if row["title_id"] in seen_staging:
            continue
        seen_staging.add(row["title_id"])
        summary = feed_display_text(
            dict.get(entry, "summary"), 5000)
        haystack = f"{title} {summary}".casefold()
        names = [name for name, _ in judged_topics]
        matches = [any(kw in haystack for kw in keywords)
                   for _, keywords in judged_topics]
        row["topic_matches"] = matches
        url = feed_link_or_empty(dict.get(entry, "url"))
        source = feed_display_text(dict.get(entry, "source"), 200)
        row["source_nonempty"] = bool(source)
        row["summary_nonempty"] = bool(summary)
        refills.append({
            "entry_index": entry_index,
            "title": title,
            "url": url,
            "source": source,
            "summary": summary,
            "names": names,
        })
    by_index = {item["entry_index"]: item for item in refills}
    verdict = _judge(envelope, {
        "phase": "digest",
        "rows": rows,
    })
    if verdict.get("action") == "refuse_entry":
        raise MarketIntelError("entries 每条须为 dict")
    slice_verdict = _judge(envelope, {
        "phase": "slice",
        "limit_text": str(int.__int__(limit)),
        "item_count": len(verdict["items"]),
    })
    kept_plans = verdict["items"][:slice_verdict["kept"]]
    summary_limit = verdict["summary_limit"]
    items: list[dict[str, Any]] = []
    for plan in kept_plans:
        refill = by_index[plan["entry_index"]]
        items.append({
            "title": refill["title"],
            "url": refill["url"],
            "source": refill["source"],
            "summary": refill["summary"][:summary_limit],
            "topics": [refill["names"][index]
                       for index in plan["topics"]],
        })
    lines = [f"# 市场情报摘要（{feed_markdown_text(space)}）", ""]
    for item, plan in zip(items, kept_plans, strict=True):
        tag = (f" [{'、'.join(feed_markdown_text(t) for t in item['topics'])}]"
               if plan["has_tag"] else "")
        src = (f"（来源：{feed_markdown_text(item['source'])}）"
               if plan["has_source"] else "")
        lines.append(
            f"- {feed_markdown_text(item['title'])}{tag}{src}")
        if plan["has_summary"]:
            lines.append(f"  {feed_markdown_text(item['summary'])}")
    finish = _judge(envelope, {
        "phase": "finish", "total_in": len(entries)})
    return {
        "space_id": space, "total_in": finish["total_in"],
        "kept": slice_verdict["kept"],
        "duplicates_dropped": verdict["duplicates_dropped"],
        "foreign_dropped": verdict["foreign_dropped"],
        "items": items,
        "digest_markdown": "\n".join(lines) + "\n",
    }
