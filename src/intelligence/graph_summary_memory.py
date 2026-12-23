"""图谱路径时序校验 / 抽取式摘要 / 记忆整理计划（智能20 之 13/19/20）。

存量权威保留：kernels/memory/graph（Graphiti Apache-2.0 后端，图谱只
作记忆投影不作第二权威）、context_compression（headroom Apache-2.0
压缩层）、kernels/memory/sleep+记忆核（整理落盘唯一权威）。
成熟开源触发位：NetworkX BSD-3 / rdflib BSD-3（轻量图推理）、
sumy Apache-2.0（抽取式摘要离线档 F）、Mem0/Graphiti/Cognee
Apache-2.0 整理机制 D 借范式。本切片零新依赖：路径带时序证据、
摘要抽取式带出处且数字不漂移、整理只出 dry-run 计划绝不删。
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any

from ._common import IntelError, nonneg_int, require_space, same_space_items

_NUMBER = re.compile(r"\d+(?:\.\d+)?%?")
_WORD = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]")


def _parse_time(value: Any, name: str) -> datetime:
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise IntelError(f"{name} must be ISO datetime") from exc
    return out if out.tzinfo else out.replace(tzinfo=UTC)


def graph_path_check(space_id: str, *, triples: Any, at_time: Any) -> dict:
    space = require_space(space_id)
    moment = _parse_time(at_time, "at_time")
    kept, dropped = same_space_items(space, triples, "triples")
    active, expired = [], []
    for tri in kept:
        for field in ("subject", "predicate", "object", "valid_from"):
            if not tri.get(field):
                raise IntelError(f"triple {field} required")
        start = _parse_time(tri["valid_from"], "valid_from")
        end = _parse_time(tri["valid_to"], "valid_to") if tri.get("valid_to") else None
        if end and end < start:
            raise IntelError("valid_to before valid_from")
        row = {"subject": tri["subject"], "predicate": tri["predicate"],
               "object": tri["object"], "valid_from": start.isoformat(),
               "valid_to": end.isoformat() if end else None}
        (active if start <= moment and (end is None or moment < end)
         else expired).append(row)
    return {"space_id": space, "active": active, "expired": expired,
            "dropped_cross_space": dropped, "second_authority": False}


def extractive_summary(space_id: str, *, sentences: Any,
                       max_sentences: Any = 3) -> dict:
    space = require_space(space_id)
    cap = nonneg_int(max_sentences, "max_sentences")
    if cap == 0:
        raise IntelError("max_sentences must be positive")
    kept, dropped = same_space_items(space, sentences, "sentences")
    if not kept:
        raise IntelError("sentences required")
    texts = []
    for sent in kept:
        text, ref = sent.get("text"), sent.get("source_ref")
        if not (isinstance(text, str) and text.strip()
                and isinstance(ref, str) and ref.strip()):
            raise IntelError("each sentence needs text and source_ref")
        texts.append((text.strip(), ref))
    freq = Counter(w for text, _ in texts for w in _WORD.findall(text.lower()))
    scored = []
    for idx, (text, ref) in enumerate(texts):
        words = _WORD.findall(text.lower())
        score = sum(freq[w] for w in set(words)) / max(len(words), 1)
        scored.append((idx, score, text, ref))
    chosen = sorted(sorted(scored, key=lambda r: -r[1])[:cap])
    summary = " ".join(c[2] for c in chosen)
    return {"space_id": space, "summary": summary,
            "source_refs": [c[3] for c in chosen],
            "numbers_in_summary": _NUMBER.findall(summary),
            "mode": "extractive_deterministic", "model_used": False,
            "dropped_cross_space": dropped}


def memory_consolidation_plan(space_id: str, *, entries: Any,
                              now: Any = None) -> dict:
    """Dry-run plan only: dedupe candidates + expired list, no deletion."""
    space = require_space(space_id)
    moment = _parse_time(now, "now") if now else datetime.now(UTC)
    kept, dropped = same_space_items(space, entries, "entries")
    groups: dict[str, list[str]] = {}
    expired: list[str] = []
    for entry in kept:
        eid, text = entry.get("id"), entry.get("text")
        if not (isinstance(eid, str) and eid.strip()
                and isinstance(text, str) and text.strip()):
            raise IntelError("entry id and text required")
        norm = re.sub(r"\s+", " ", text.strip().lower())
        groups.setdefault(norm, []).append(eid)
        if entry.get("expires_at") and _parse_time(
                entry["expires_at"], "expires_at") <= moment:
            expired.append(eid)
    duplicates = [ids for ids in groups.values() if len(ids) > 1]
    return {"space_id": space, "duplicate_groups": duplicates,
            "expired_ids": expired, "deletes_performed": False,
            "approval_required": True, "dropped_cross_space": dropped}
