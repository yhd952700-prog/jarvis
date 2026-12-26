"""Chunk record shape sole authority (chunk-check 20261226).

Chunking judgement itself stays in the TS cores
(knowledge-chunk / batch.chunked); this module only judges
the shape of stored chunk records and store inputs:
ids, index, owner/space, embedding, metadata text fields.
Garbage is never str()-ified into a valid identity.
"""
from __future__ import annotations

import math
from typing import Any, Optional

MAX_CHUNK_ID = 1024
MAX_CHUNK_INDEX = 10_000_000
MAX_TOP_K = 1000
MAX_EMBED_DIM = 65536


def chunk_id_or_none(value: Any) -> Optional[str]:
    if isinstance(value, str) and value.strip() and len(value) <= MAX_CHUNK_ID:
        return value
    return None


def chunk_index_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if 0 <= value <= MAX_CHUNK_INDEX:
        return value
    return None


def sanitized_chunk_index(chunk_id: Any, metadata: Any) -> int:
    meta = metadata if isinstance(metadata, dict) else {}
    index = chunk_index_or_none(meta.get("chunk_index"))
    if index is not None:
        return index
    if isinstance(chunk_id, str):
        suffix = chunk_id.rsplit("#", 1)[-1]
        if suffix.isdigit():
            parsed = chunk_index_or_none(int(suffix))
            if parsed is not None:
                return parsed
    return 0


def identity_or_empty(value: Any) -> str:
    """Owner/space identity: string only, never repr of garbage."""
    return value.strip() if isinstance(value, str) else ""


def owners_or_none(owners: Any) -> Optional[set]:
    """Bare string is ONE owner, never a substring/char set."""
    if owners is None:
        return None
    if isinstance(owners, str):
        return {owners.strip()} if owners.strip() else set()
    try:
        items = list(owners)
    except TypeError:
        return set()
    return {i.strip() for i in items if isinstance(i, str) and i.strip()}


def validated_embedding(value: Any) -> list:
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise ValueError("embedding must be a list of finite numbers")
    if len(value) > MAX_EMBED_DIM:
        raise ValueError("embedding dimension too large")
    out = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ValueError("embedding must be a list of finite numbers")
        number = float(item)
        if not math.isfinite(number):
            raise ValueError("embedding must be finite")
        out.append(number)
    return out


def validated_chunk_item(item: Any) -> tuple:
    try:
        doc_id, embedding, metadata = item
    except (TypeError, ValueError):
        raise ValueError("chunk item must be (id, embedding, metadata)") from None
    clean_id = chunk_id_or_none(doc_id)
    if clean_id is None:
        raise ValueError("chunk id must be a non-empty string")
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        raise ValueError("chunk metadata must be a dict")
    return clean_id, validated_embedding(embedding), dict(metadata)


def validated_chunk_items(items: Any) -> list:
    if isinstance(items, (str, bytes)) or items is None:
        raise ValueError("chunk items must be a sequence")
    try:
        raw = list(items)
    except TypeError:
        raise ValueError("chunk items must be a sequence") from None
    validated = [validated_chunk_item(item) for item in raw]
    seen = set()
    for doc_id, _emb, _meta in validated:
        if doc_id in seen:
            raise ValueError(f"duplicate chunk id: {doc_id}")
        seen.add(doc_id)
    return validated


def top_k_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("top_k must be a non-negative integer")
    return min(value, MAX_TOP_K)


def text_or_empty(value: Any) -> str:
    return value if isinstance(value, str) else ""


def heading_path_or_empty(value: Any) -> list:
    if not isinstance(value, (list, tuple)):
        return []
    return [item for item in value if isinstance(item, str)]


def page_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= MAX_CHUNK_INDEX else None


def pages_or_empty(value: Any, page: Any) -> list:
    if isinstance(value, (list, tuple)):
        pages = [p for p in (page_or_none(v) for v in value) if p is not None]
        if pages:
            return pages
    single = page_or_none(page)
    return [single] if single is not None else []
