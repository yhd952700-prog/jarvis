"""记忆睡眠整理判定单出口（V3-V10 前五项之二，2026-12-19）。

成熟核心（已锁、零新依赖，不自研判定）：
- 分词：``src.common.search_tokens.segment_tokens``（regex 库，
  全球扩展第二十三批唯一权威）；
- 相似度：``src.common.cosine.cosine_similarity``（numpy，
  全球扩展第十八批唯一权威）。

本模块只做判定（文本抽取 / TF 向量 / 近重复聚类 / 偏好决定识别 /
无损打包），不落盘、不造第二记忆真相；落盘与 Space 守门归
``MemoryKernel.sleep_consolidate``（kernels/memory 唯一权威）。
Mem0/Graphiti 类整套记忆系统不引：会与 kernels/memory 双真相。
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Sequence

from src.common.cosine import cosine_similarity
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


def entry_text(value: Any) -> str:
    """从记忆值抽可比文本；抽不到返回空串（不参与聚类，不编造）。"""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        parts: List[str] = []
        for field_name in _TEXT_FIELDS:
            item = value.get(field_name)
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
        items = value.get("items")
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    nested = entry_text(item.get("value"))
                    if nested:
                        parts.append(nested)
        return " ".join(parts)
    return ""


def is_preference_or_decision(key: str, tags: Sequence[str]) -> bool:
    """偏好/决定条目识别：标签或 key 前缀任一命中。"""
    if _PREFERENCE_TAGS.intersection({str(t).lower() for t in tags or []}):
        return True
    lowered = str(key or "").lower()
    return lowered.startswith(_PREFERENCE_KEY_PREFIXES)


def pack_items(items: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """无损打包（compress 与睡眠整理共用单出口，删旧手写打包）。"""
    return {
        "kind": "consolidation",
        "count": len(items),
        "items": [
            {
                "key": item["key"],
                "value": item["value"],
                "scope": item["scope"],
                "tags": sorted(item["tags"]),
            }
            for item in items
        ],
    }


def _tf_vector(tokens: Sequence[str], vocab: List[str]) -> List[float]:
    counts = Counter(tokens)
    return [float(counts.get(term, 0)) for term in vocab]


def duplicate_clusters(
    texts: Sequence[str],
    *,
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> List[List[int]]:
    """近重复聚类：返回下标簇（每簇 >=2，簇内下标升序）。

    TF 向量 + 余弦（numpy 唯一权威）；空文本不参与；阈值非法
    fail-closed 抛错，绝不静默改阈值。
    """
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise SleepJudgementError(f"threshold 必须是数值，实际 {threshold!r}")
    if not (0.0 < float(threshold) <= 1.0):
        raise SleepJudgementError(f"threshold 须在 (0,1]，实际 {threshold!r}")
    token_lists = [segment_tokens(text) if text else [] for text in texts]
    vocab = sorted({tok for tokens in token_lists for tok in tokens})
    if not vocab:
        return []
    vectors = [_tf_vector(tokens, vocab) for tokens in token_lists]
    parent = list(range(len(texts)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(texts)):
        if not token_lists[i]:
            continue
        for j in range(i + 1, len(texts)):
            if not token_lists[j]:
                continue
            if cosine_similarity(vectors[i], vectors[j]) >= float(threshold):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)
    groups: Dict[int, List[int]] = {}
    for i in range(len(texts)):
        if token_lists[i]:
            groups.setdefault(find(i), []).append(i)
    return [sorted(g) for g in groups.values() if len(g) >= 2]
