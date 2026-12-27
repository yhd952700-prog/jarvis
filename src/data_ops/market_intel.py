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
    from src.dual_engine.market_intel_judgement import judge

    return judge("market_intel", envelope, params)


def _norm_title(title: str) -> str:
    return _NORM_RE.sub("", title.lower())


def build_digest(*, space_id: str,
                 entries: list[dict[str, Any]],
                 topics: dict[str, list[str]] | None = None,
                 limit: int = 50) -> dict[str, Any]:
    """汇编情报摘要：去重（规范化标题）+ 主题标记 + 来源保留。"""
    from src.dual_engine.market_intel_judgement import GLOBAL_SPACE

    space = str(space_id or "").strip()
    envelope = space if space else GLOBAL_SPACE
    verdict = _judge(envelope, {
        "phase": "space", "space_blank": not space})
    if verdict.get("action") == "refuse_space":
        raise MarketIntelError("必须带 space_id（Space 隔离，fail-closed）")
    entries_is_list = isinstance(entries, list)
    verdict = _judge(envelope, {
        "phase": "entries_gate",
        "entries_is_list": entries_is_list,
        "entries_len": len(entries) if entries_is_list else 0,
    })
    if verdict.get("action") == "refuse_entries":
        raise MarketIntelError("entries 须为列表且不超过上限")
    topic_map = topics or {}
    topics_is_dict = isinstance(topic_map, dict)
    verdict = _judge(envelope, {
        "phase": "topics_gate",
        "topics_is_dict": topics_is_dict,
        "topics_len": len(topic_map) if topics_is_dict else 0,
    })
    if verdict.get("action") == "refuse_topics":
        raise MarketIntelError("topics 须为 dict 且不超过上限")
    limit_is_int = isinstance(limit, int)
    verdict = _judge(envelope, {
        "phase": "limit_gate",
        "limit_is_int": limit_is_int,
        "limit_below_one": bool(limit < 1) if limit_is_int else None,
    })
    if verdict.get("action") == "refuse_limit":
        raise MarketIntelError("limit 须为正整数")

    rows: list[dict[str, Any]] = []
    refills: list[dict[str, Any]] = []
    identity: dict[str, int] = {}
    seen_staging: set[int] = set()
    for entry_index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            rows.append({"is_dict": False})
            break
        owner = str(entry.get("space_id") or "").strip()
        foreign_staging = bool(owner != space) if owner else False
        row: dict[str, Any] = {
            "is_dict": True,
            "entry_index": entry_index,
            "owner_nonempty": bool(owner),
            "owner_eq_space": (
                not foreign_staging if owner else None),
            "title_nonempty": False,
            "title_id": -1,
            "topic_matches": [],
            "source_nonempty": False,
            "summary_nonempty": False,
        }
        rows.append(row)
        if owner and foreign_staging:
            continue
        title = str(entry.get("title") or "").strip()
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
        summary = str(entry.get("summary") or "").strip()
        haystack = f"{title} {summary}".lower()
        names: list[Any] = []
        matches: list[bool] = []
        for name, keywords in topic_map.items():
            names.append(name)
            matches.append(any(
                str(kw).lower() in haystack
                for kw in (keywords or []) if str(kw).strip()))
        row["topic_matches"] = matches
        url = str(entry.get("url") or "").strip()
        source = str(entry.get("source") or "").strip()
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
    lines = [f"# 市场情报摘要（{space}）", ""]
    for item, plan in zip(items, kept_plans, strict=True):
        tag = f" [{'、'.join(item['topics'])}]" if plan["has_tag"] else ""
        src = f"（来源：{item['source']}）" if plan["has_source"] else ""
        lines.append(f"- {item['title']}{tag}{src}")
        if plan["has_summary"]:
            lines.append(f"  {item['summary']}")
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
