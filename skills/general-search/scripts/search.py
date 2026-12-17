"""general-search entrypoint: search.

Chain: normalize the query -> dedupe candidates by normalized URL ->
score by query-term hits in title+snippet -> sort by score, then by
published date (undated last).

Contract (same as the Windows skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

Honesty boundary: this script only ranks the candidates it is given.
It never fetches the network, never reads or writes files, and never
invents search results. ``live_fetch`` is always False.

Pure stdlib. No network, no file writes.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime

SKILL = "general-search"
VERSION = "1.0.0"

_WS = re.compile(r"\s+")
_DATE_PREFIX = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def normalize_query(query: str) -> str:
    """Strip, collapse runs of whitespace to one space, lowercase."""
    return _WS.sub(" ", query.strip()).lower()


def normalize_url(url: str) -> str:
    """Strip, lowercase, drop trailing slashes (keeps first occurrence)."""
    return url.strip().lower().rstrip("/")


def _parse_date(value):
    """Parse an ISO-ish date string to a naive datetime, or None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        parsed = None
    if parsed is None:
        match = _DATE_PREFIX.match(text)
        if not match:
            return None
        try:
            parsed = datetime(int(match.group(1)), int(match.group(2)),
                              int(match.group(3)))
        except ValueError:
            return None
    return parsed.replace(tzinfo=None)


def search_results(query: str, candidates) -> dict:
    normalized = normalize_query(query)
    terms = normalized.split(" ") if normalized else []
    seen_urls = set()
    ranked = []
    duplicates_removed = 0
    for candidate in candidates:
        title = str(candidate.get("title") or "")
        url = str(candidate.get("url") or "")
        snippet = str(candidate.get("snippet") or "")
        source = str(candidate.get("source") or "")
        published = candidate.get("published")
        if not isinstance(published, str) or not published.strip():
            published = None
        key = normalize_url(url)
        if key and key in seen_urls:
            duplicates_removed += 1
            continue
        if key:
            seen_urls.add(key)
        haystack = f"{title} {snippet}".lower()
        matched_terms = [term for term in terms if term in haystack]
        ranked.append({
            "title": title,
            "url": url,
            "snippet": snippet,
            "source": source,
            "published": published,
            "score": len(matched_terms),
            "matched_terms": matched_terms,
            "_published_dt": _parse_date(published),
        })
    ranked.sort(key=lambda r: (
        -r["score"],
        0 if r["_published_dt"] is not None else 1,
        -(r["_published_dt"].timestamp() if r["_published_dt"] else 0.0),
    ))
    results = []
    for item in ranked:
        results.append({
            "title": item["title"],
            "url": item["url"],
            "snippet": item["snippet"],
            "source": item["source"],
            "published": item["published"],
            "score": item["score"],
            "matched_terms": item["matched_terms"],
        })
    return {
        "skill": SKILL,
        "version": VERSION,
        "query": normalized,
        "normalized_query": normalized,
        "live_fetch": False,
        "note": "本脚本只排序给定的候选结果，不联网抓取；"
                "live_fetch 为 false，未产生任何新搜索结果。",
        "total": len(results),
        "input_count": len(candidates),
        "duplicates_removed": duplicates_removed,
        "results": results,
    }


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        print(json.dumps({"status": "failed", "error": f"参数不是合法 JSON：{exc}"},
                         ensure_ascii=False))
        return 1
    query = params.get("query")
    candidates = params.get("candidates")
    if not isinstance(query, str) or not query.strip():
        print(json.dumps({"status": "failed", "error": "query 为空。"},
                         ensure_ascii=False))
        return 1
    if not isinstance(candidates, list):
        print(json.dumps({"status": "failed", "error": "candidates 须为列表。"},
                         ensure_ascii=False))
        return 1
    for candidate in candidates:
        if not isinstance(candidate, dict):
            print(json.dumps(
                {"status": "failed",
                 "error": "candidates 的每条须为对象。"},
                ensure_ascii=False))
            return 1
    result = search_results(query, candidates)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
