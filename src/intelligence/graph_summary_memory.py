"""图谱路径时序校验 / 抽取式摘要 / 记忆整理计划（智能20 之 13/19/20）。

存量权威保留：kernels/memory/graph（Graphiti Apache-2.0 后端，图谱只
作记忆投影不作第二权威）、context_compression（headroom Apache-2.0
压缩层）、kernels/memory/sleep+记忆核（整理落盘唯一权威）。
成熟开源触发位：NetworkX BSD-3 / rdflib BSD-3（轻量图推理）、
sumy Apache-2.0（抽取式摘要离线档 F）、Mem0/Graphiti/Cognee
Apache-2.0 整理机制 D 借范式。本切片零新依赖：路径带时序证据、
摘要抽取式带出处且数字不漂移、整理只出 dry-run 计划绝不删。

判定唯一权威是 TS 核心 ``intel.graph_summary``
（sidecar/src/graph-summary-judgement.ts，双引擎 228 批 A）：
space 门、跨 Space 丢弃、三元组字段与时效窗分类、句子评分与
上限切片、重复分组与过期清单全归 TS；本模块只按旧序探针并
提取 typed facts（真值/等值/比较布尔、计数、上限十进制文本、
词与规范化文本不透明身份索引），主体/谓词/客体、句子文本、
出处、条目 id/文本与 Space 原文不进 IPC、本地回填。日期解析、
词/数字 regex 与文本规范化留 Python 探针。信封为调用方真
Space；无效 Space 主张走 global_legacy 信封由 TS 裁定旧拒绝。
核心不可用抛错 fail-closed，绝不编造判定。冷路径
（gateway/intelligence_api）。
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any

from ._common import IntelError

_NUMBER = re.compile(r"\d+(?:\.\d+)?%?")
_WORD = re.compile(r"[a-z0-9]+|[一-鿿]")
_FIELDS = ("subject", "predicate", "object", "valid_from")


def _judge(envelope: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.common.graph_value import summary_verdict_or_none
    from src.dual_engine.graph_summary_judgement import judge

    verdict = judge("graph_summary", envelope, params)
    # graph-check: tampered verdict never backfills
    # (negative field index wrapped, fake dropped count,
    # foreign indices crashed); garbage fails closed.
    judged = summary_verdict_or_none(verdict, params)
    if judged is None:
        raise IntelError("graph summary judgement unavailable")
    return judged


def _parse_time(value: Any, name: str) -> datetime:
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise IntelError(f"{name} must be ISO datetime") from exc
    return out if out.tzinfo else out.replace(tzinfo=UTC)


def _probe_time(value: Any, name: str) -> tuple[bool, datetime | None]:
    try:
        return True, _parse_time(value, name)
    except IntelError:
        return False, None


def _space_phase(space_id: Any) -> tuple[str, str]:
    """Probe space in legacy order; TS decides the refusal."""
    from src.dual_engine.graph_summary_judgement import GLOBAL_SPACE

    is_str = isinstance(space_id, str)
    blank = not bool(space_id.strip()) if is_str else True
    envelope = space_id if is_str and not blank else GLOBAL_SPACE
    verdict = _judge(envelope, {
        "phase": "space", "space_is_str": is_str,
        "space_blank": blank})
    if verdict.get("action") == "refuse_space":
        raise IntelError("space_id required")
    return space_id, envelope


def _scan_items(space: str, items: Any) -> tuple[
        bool, list[dict[str, Any]], list[tuple[int, Any]], bool]:
    """Probe same-Space scan in legacy order.

    Returns (is_list, rows, kept (index, item) staging, scan_ok).
    Staging only decides whether probing may continue; the
    drop/refusal verdict itself is the TS core's.
    """
    if not isinstance(items, list):
        return False, [], [], False
    rows: list[dict[str, Any]] = []
    kept: list[tuple[int, Any]] = []
    scan_ok = True
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            rows.append({"is_dict": False, "tag_present": False,
                         "tag_eq_space": None, "entry_index": index})
            scan_ok = False
            break
        tag = item.get("space_id")
        tag_present = tag is not None
        tag_eq = not bool(tag != space) if tag_present else None
        rows.append({"is_dict": True, "tag_present": tag_present,
                     "tag_eq_space": tag_eq, "entry_index": index})
        if tag_present and not tag_eq:
            continue
        kept.append((index, item))
    return True, rows, kept, scan_ok


def _items_refusal(verdict: dict[str, Any], name: str) -> None:
    action = verdict.get("action")
    if action == "refuse_items_list":
        raise IntelError(f"{name} must be a list")
    if action == "refuse_items_entry":
        raise IntelError(f"{name} entries must be objects")


def graph_path_check(space_id: str, *, triples: Any, at_time: Any) -> dict:
    space, envelope = _space_phase(space_id)
    at_ok, moment = _probe_time(at_time, "at_time")
    verdict = _judge(envelope, {"phase": "graph_gate", "at_ok": at_ok})
    if verdict.get("action") == "refuse_at":
        raise IntelError("at_time must be ISO datetime")
    is_list, rows, kept, scan_ok = _scan_items(space, triples)
    refills: dict[int, dict[str, Any]] = {}
    if scan_ok:
        by_index = {row["entry_index"]: row for row in rows}
        for index, tri in kept:
            row = by_index[index]
            row.update({"missing_field": -1, "from_ok": False,
                        "to_present": False, "to_ok": False,
                        "end_lt_start": False,
                        "start_le_moment": False,
                        "moment_lt_end": None})
            values: dict[str, Any] = {}
            missing = -1
            for field_index, field in enumerate(_FIELDS):
                value = tri.get(field)
                values[field] = value
                if not bool(value):
                    missing = field_index
                    break
            row["missing_field"] = missing
            if missing >= 0:
                break
            from_ok, start = _probe_time(values["valid_from"],
                                         "valid_from")
            row["from_ok"] = from_ok
            if not from_ok:
                break
            to_present = bool(tri.get("valid_to"))
            row["to_present"] = to_present
            end = None
            if to_present:
                to_ok, end = _probe_time(tri["valid_to"], "valid_to")
                row["to_ok"] = to_ok
                if not to_ok:
                    break
                row["end_lt_start"] = bool(end < start)
                if row["end_lt_start"]:
                    break
            row["start_le_moment"] = bool(start <= moment)
            row["moment_lt_end"] = (
                bool(moment < end) if end is not None else None)
            refills[index] = {
                "subject": values["subject"],
                "predicate": values["predicate"],
                "object": values["object"],
                "valid_from": start.isoformat(),
                "valid_to": end.isoformat() if end else None,
            }
    verdict = _judge(envelope, {
        "phase": "graph", "items_is_list": is_list, "rows": rows})
    _items_refusal(verdict, "triples")
    action = verdict.get("action")
    if action == "refuse_field":
        raise IntelError(
            f"triple {_FIELDS[verdict['field_index']]} required")
    if action == "refuse_from":
        raise IntelError("valid_from must be ISO datetime")
    if action == "refuse_to":
        raise IntelError("valid_to must be ISO datetime")
    if action == "refuse_window":
        raise IntelError("valid_to before valid_from")
    return {"space_id": space,
            "active": [refills[i] for i in verdict["active"]],
            "expired": [refills[i] for i in verdict["expired"]],
            "dropped_cross_space": verdict["dropped_cross_space"],
            "second_authority": False}


def extractive_summary(space_id: str, *, sentences: Any,
                       max_sentences: Any = 3) -> dict:
    space, envelope = _space_phase(space_id)
    cap = max_sentences
    cap_is_bool = isinstance(cap, bool)
    cap_is_int = isinstance(cap, int)
    cap_lt_zero = (
        bool(cap < 0) if cap_is_int and not cap_is_bool else None)
    cap_eq_zero = (
        bool(cap == 0)
        if cap_lt_zero is False else None)
    verdict = _judge(envelope, {
        "phase": "summary_gate", "cap_is_bool": cap_is_bool,
        "cap_is_int": cap_is_int, "cap_lt_zero": cap_lt_zero,
        "cap_eq_zero": cap_eq_zero})
    if verdict.get("action") == "refuse_cap":
        raise IntelError(
            "max_sentences must be a non-negative integer")
    if verdict.get("action") == "refuse_cap_positive":
        raise IntelError("max_sentences must be positive")
    is_list, rows, kept, scan_ok = _scan_items(space, sentences)
    texts: list[tuple[str, Any]] = []
    if scan_ok and kept:
        by_index = {row["entry_index"]: row for row in rows}
        all_valid = True
        for index, sent in kept:
            text, ref = sent.get("text"), sent.get("source_ref")
            valid = bool(
                isinstance(text, str) and text.strip()
                and isinstance(ref, str) and ref.strip())
            by_index[index].update(
                {"valid": valid, "word_count": 0, "word_counts": []})
            if not valid:
                all_valid = False
                break
            texts.append((text.strip(), ref))
        if all_valid:
            identity: dict[str, int] = {}

            def word_id(word: str) -> int:
                if word not in identity:
                    identity[word] = len(identity)
                return identity[word]

            for text, _ref in texts:
                for word in _WORD.findall(text.lower()):
                    word_id(word)
            for (index, _sent), (text, _ref) in zip(
                    kept, texts, strict=True):
                words = _WORD.findall(text.lower())
                counts = Counter(word_id(word) for word in words)
                by_index[index].update({
                    "word_count": len(words),
                    "word_counts": [[wid, counts[wid]]
                                    for wid in counts],
                })
    elif scan_ok:
        for row in rows:
            row.update({"valid": False, "word_count": 0,
                        "word_counts": []})
    verdict = _judge(envelope, {
        "phase": "summary", "items_is_list": is_list, "rows": rows})
    _items_refusal(verdict, "sentences")
    if verdict.get("action") == "refuse_sentences_required":
        raise IntelError("sentences required")
    if verdict.get("action") == "refuse_sentence":
        raise IntelError("each sentence needs text and source_ref")
    index_value = cap.__index__()
    if not isinstance(index_value, int):
        raise TypeError(
            "slice indices must be integers or None or have "
            "an __index__ method")
    slice_verdict = _judge(envelope, {
        "phase": "summary_slice",
        "cap_index_text": str(int.__int__(index_value)),
        "ranked": verdict["ranked"]})
    chosen = [texts[position]
              for position in slice_verdict["chosen"]]
    summary = " ".join(text for text, _ref in chosen)
    return {"space_id": space, "summary": summary,
            "source_refs": [ref for _text, ref in chosen],
            "numbers_in_summary": _NUMBER.findall(summary),
            "mode": "extractive_deterministic", "model_used": False,
            "dropped_cross_space": verdict["dropped_cross_space"]}


def memory_consolidation_plan(space_id: str, *, entries: Any,
                              now: Any = None) -> dict:
    """Dry-run plan only: dedupe candidates + expired list, no deletion."""
    space, envelope = _space_phase(space_id)
    now_present = bool(now)
    now_ok: bool | None = None
    moment = None
    if now_present:
        now_ok, moment = _probe_time(now, "now")
    else:
        moment = datetime.now(UTC)
    verdict = _judge(envelope, {
        "phase": "plan_gate", "now_present": now_present,
        "now_ok": now_ok})
    if verdict.get("action") == "refuse_now":
        raise IntelError("now must be ISO datetime")
    is_list, rows, kept, scan_ok = _scan_items(space, entries)
    ids: dict[int, Any] = {}
    if scan_ok:
        by_index = {row["entry_index"]: row for row in rows}
        identity: dict[str, int] = {}
        for index, entry in kept:
            eid, text = entry.get("id"), entry.get("text")
            valid = bool(
                isinstance(eid, str) and eid.strip()
                and isinstance(text, str) and text.strip())
            row = by_index[index]
            row.update({"valid": valid, "norm_id": -1,
                        "expires_present": False, "expires_ok": False,
                        "expires_le_moment": None})
            if not valid:
                break
            ids[index] = eid
            norm = re.sub(r"\s+", " ", text.strip().lower())
            if norm not in identity:
                identity[norm] = len(identity)
            row["norm_id"] = identity[norm]
            expires_present = bool(entry.get("expires_at"))
            row["expires_present"] = expires_present
            if expires_present:
                expires_ok, expires = _probe_time(
                    entry["expires_at"], "expires_at")
                row["expires_ok"] = expires_ok
                if not expires_ok:
                    break
                row["expires_le_moment"] = bool(expires <= moment)
    verdict = _judge(envelope, {
        "phase": "plan", "items_is_list": is_list, "rows": rows})
    _items_refusal(verdict, "entries")
    if verdict.get("action") == "refuse_entry":
        raise IntelError("entry id and text required")
    if verdict.get("action") == "refuse_expires":
        raise IntelError("expires_at must be ISO datetime")
    return {"space_id": space,
            "duplicate_groups": [
                [ids[i] for i in group]
                for group in verdict["duplicate_groups"]],
            "expired_ids": [ids[i] for i in verdict["expired"]],
            "deletes_performed": False,
            "approval_required": True,
            "dropped_cross_space": verdict["dropped_cross_space"]}
