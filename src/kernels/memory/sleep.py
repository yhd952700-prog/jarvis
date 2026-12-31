"""记忆睡眠整理判定单出口（V3-V10 前五项之二，2026-12-19）。

成熟核心（已锁、零新依赖，不自研判定）：
- 分词：``src.common.search_tokens.segment_tokens``（regex 库，
  全球扩展第二十三批唯一权威）；
- 相似度：``src.common.cosine.cosine_similarity``（numpy，
  全球扩展第十八批唯一权威）。

本模块只做判定（文本抽取 / TF 向量 / 偏好决定识别 /
无损打包；近重复聚类判定归 TS 双引擎核心 memory-sleep.ts
唯一权威，本模块只提取分词/余弦 outcome facts），
不落盘、不造第二记忆真相；落盘与 Space 守门归
``MemoryKernel.sleep_consolidate``（kernels/memory 唯一权威）。
Mem0/Graphiti 类整套记忆系统不引：会与 kernels/memory 双真相。
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Sequence

from src.common.cosine import cosine_similarity
from src.common.memory_value import judged_str_list, judged_text_or_none
from src.common.search_tokens import segment_tokens

__all__ = [
    "SleepJudgementError",
    "entry_text",
    "is_preference_or_decision",
    "pack_items",
    "duplicate_clusters",
    "DEFAULT_SIMILARITY_THRESHOLD",
]

DEFAULT_SIMILARITY_THRESHOLD = 0.92

_TEXT_FIELDS = ("text", "content", "value", "preference", "decision", "summary")
_PREFERENCE_TAGS = {"preference", "decision", "profile", "identity"}
_PREFERENCE_KEY_PREFIXES = ("profile:", "preference:", "decision:", "identity:")


class SleepJudgementError(ValueError):
    """睡眠整理判定输入不合规（fail-closed，绝不猜）。"""


def entry_text(value: Any, _depth: int = 0) -> str:
    """从记忆值抽可比文本；抽不到返回空串（不参与聚类，不编造）。"""
    if _depth > 6:
        return ""
    text = judged_text_or_none(value)
    if text is not None:
        return text
    if isinstance(value, dict):
        parts: List[str] = []
        for field_name in _TEXT_FIELDS:
            item = judged_text_or_none(value.get(field_name))
            if item:
                parts.append(item)
        items = value.get("items")
        if isinstance(items, (list, tuple)):
            for item in items[:1000]:
                if isinstance(item, dict):
                    nested = entry_text(item.get("value"), _depth + 1)
                    if nested:
                        parts.append(nested)
        return " ".join(parts)[:100000]
    return ""


def is_preference_or_decision(key: str, tags: Sequence[str]) -> bool:
    """偏好/决定条目识别：标签或 key 前缀任一命中。"""
    if _PREFERENCE_TAGS.intersection(
            {t.lower() for t in judged_str_list(tags)}):
        return True
    text = judged_text_or_none(key)
    return bool(text) and text.lower().startswith(_PREFERENCE_KEY_PREFIXES)


def pack_items(items: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """无损打包（compress 与睡眠整理共用单出口，删旧手写打包）。"""
    if not isinstance(items, (list, tuple)) or len(items) > 10000:
        raise SleepJudgementError("invalid consolidation items")
    packed = []
    for item in items:
        if not isinstance(item, dict):
            raise SleepJudgementError("invalid consolidation item")
        key = judged_text_or_none(item.get("key"))
        scope = judged_text_or_none(item.get("scope"), cap=128)
        if key is None or scope is None or "value" not in item:
            raise SleepJudgementError("invalid consolidation item")
        packed.append({
            "key": key,
            "value": item["value"],
            "scope": scope,
            "tags": sorted(judged_str_list(item.get("tags"))),
        })
    return {"kind": "consolidation", "count": len(packed), "items": packed}


def _tf_vector(tokens: Sequence[str], vocab: List[str]) -> List[float]:
    counts = Counter(tokens)
    return [float(counts.get(term, 0)) for term in vocab]


def duplicate_clusters(
    texts: Sequence[str],
    *,
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> List[List[int]]:
    """近重复聚类：返回下标簇（每簇 >=2，簇内下标升序）。

    聚类判定唯一权威 TS 核心（memory-sleep.ts，IPC
    memory.sleep）；TF 向量 + 余弦（numpy 唯一权威）与
    分词（regex 唯一权威）在本地提取 outcome facts，
    记忆原文/token 不进 IPC。空文本不参与；阈值非法
    fail-closed 抛错，绝不静默改阈值；核心不可用
    fail-closed 上抛，绝不本地猜簇。"""
    from src.dual_engine.memory_sleep import judge_clusters

    return judge_clusters(
        texts, threshold, segment_tokens,
        cosine_similarity, _tf_vector, SleepJudgementError)
