"""入库执行形状判定唯一权威（ingest-check 20261226）。

queue-check 已覆盖入库队列声明形状；本批查执行残留面：
snapshot 时间/错误字段变异垃圾绝不骑行、容器 source 绝不
崩清理、容器 payload 绝不假成功、服务 outcome/progress
垃圾绝不假计数、提取结果垃圾绝不永挂 running、文档入库
容器 owner/space 绝不 repr 成身份、metadata 敏感键绝不
入店、坏向量绝不写入。通用判定委托 queue_value /
knowledge_value，不另立副本。
"""
from __future__ import annotations

import math
import os
import re
from typing import Any, Dict, List, Optional, Tuple, Union

from src.common.knowledge_value import judged_page
from src.common.queue_value import (
    clean_queue_mapping, judged_queue_count, judged_queue_text)

__all__ = [
    "clean_ingest_mapping", "clean_ingest_outcome",
    "judged_ingest_count", "judged_ingest_error_code",
    "judged_ingest_pages", "judged_ingest_source",
    "judged_ingest_text", "judged_ingest_vectors",
]

_CODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]{0,127}$")


def judged_ingest_count(value: Any) -> int:
    return judged_queue_count(value)


def judged_ingest_text(value: Any, cap: int = 512) -> Optional[str]:
    """有界文本或 None；容器/空绝不 repr 骑行。"""
    text = judged_queue_text(value, cap)
    return text or None


def judged_ingest_error_code(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    code = value.strip()
    return code if _CODE_RE.match(code) else None


def clean_ingest_mapping(value: Any) -> Dict[str, Any]:
    return clean_queue_mapping(value) or {}


def clean_ingest_outcome(value: Any) -> Dict[str, Any]:
    """服务 outcome 清洗：非 dict 读空、敏感键剥离、chunks 判定计数。"""
    outcome = clean_ingest_mapping(value)
    outcome["chunks"] = judged_ingest_count(outcome.get("chunks"))
    return outcome


def judged_ingest_source(
        value: Any) -> Optional[Union[bytes, str]]:
    """文件源只认 bytes 或有界路径文本；容器读 None。"""
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except (TypeError, ValueError):
            return None
    if isinstance(value, str) and value.strip():
        return value.strip()[:4096]
    return None


def judged_ingest_pages(
        value: Any) -> Optional[List[Tuple[int, str]]]:
    """页表只认 [(正整数页码, 文本)]；垃圾行丢弃，全垃圾读 None。"""
    if not isinstance(value, (list, tuple)):
        return None
    pages: List[Tuple[int, str]] = []
    for row in value[:100000]:
        if not isinstance(row, (list, tuple)) or len(row) != 2:
            continue
        page = judged_page(row[0])
        if page is None or not isinstance(row[1], str):
            continue
        pages.append((page, row[1]))
    return pages or None


def judged_ingest_vectors(value: Any, expected: int) -> List[List[float]]:
    """向量表判定：条数须与分块一致、同维、有限数；坏表显性拒绝。"""
    if not isinstance(value, (list, tuple)) or len(value) != expected:
        raise ValueError("invalid ingest vectors")
    vectors: List[List[float]] = []
    dimension: Optional[int] = None
    for row in value:
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError("invalid ingest vectors")
        if dimension is None:
            dimension = len(row)
        elif len(row) != dimension:
            raise ValueError("invalid ingest vectors")
        vector: List[float] = []
        for item in row:
            if isinstance(item, bool) or not isinstance(item, (int, float)):
                raise ValueError("invalid ingest vectors")
            number = float(item)
            if not math.isfinite(number):
                raise ValueError("invalid ingest vectors")
            vector.append(number)
        vectors.append(vector)
    return vectors
