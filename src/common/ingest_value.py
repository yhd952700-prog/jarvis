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
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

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
    "judged_ingest_text", "judged_ingest_vectors", "judged_page_window", "judged_parse_tier", "parse_tier_may_run",
    "document_ingest_may_run", "judged_document_ingest",
    "judged_markdown_conversion", "markdown_conversion_may_run",
    "judged_partition_strategy", "partition_may_run",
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
    if type(value) in (bytes, bytearray):
        return bytes(value)
    if (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        try:
            value = os.fspath(value)
        except (TypeError, ValueError):
            return None
    if type(value) is str and value.strip():
        return value.strip()[:4096]
    return None


def judged_ingest_pages(
        value: Any) -> Optional[List[Tuple[int, str]]]:
    """页表只认 [(正整数页码, 文本)]；垃圾行丢弃，全垃圾读 None。"""
    if type(value) not in (list, tuple):
        return None
    pages: List[Tuple[int, str]] = []
    for row in value[:100000]:
        if type(row) not in (list, tuple) or len(row) != 2:
            continue
        page = judged_page(row[0])
        if page is None or not isinstance(row[1], str):
            continue
        pages.append((page, row[1]))
    return pages or None


def judged_ingest_vectors(value: Any, expected: int) -> List[List[float]]:
    """向量表判定：条数须与分块一致、同维、有限数；坏表显性拒绝。"""
    if type(value) not in (list, tuple) or len(value) != expected:
        raise ValueError("invalid ingest vectors")
    vectors: List[List[float]] = []
    dimension: Optional[int] = None
    for row in value:
        if type(row) not in (list, tuple) or not row:
            raise ValueError("invalid ingest vectors")
        if dimension is None:
            dimension = len(row)
        elif len(row) != dimension:
            raise ValueError("invalid ingest vectors")
        vector: List[float] = []
        for item in row:
            if type(item) not in (int, float):
                raise ValueError("invalid ingest vectors")
            number = float(item)
            if not math.isfinite(number):
                raise ValueError("invalid ingest vectors")
            vector.append(number)
        vectors.append(vector)
    return vectors


# --- MinerU audit (20261229): parse tier + page window judgement ---
# Design learned from opendatalab/MinerU four-tier parsing (flash reads
# the text layer, basic adds small OCR models, standard/advanced need
# a vision model on GPU; office/web native formats flash only) and its
# bounded page-window reading with continuation cursor. MinerU licence
# is Apache-2.0 plus thresholds/attribution terms: design only, no
# code copied. Judgement lives here, the ingest sole authority.
_PARSE_TIERS = ("flash", "basic", "standard", "advanced")
_PARSE_KINDS = ("pdf", "image", "office", "web")
_PAGE_WINDOW_CAP = 100


def judged_parse_tier(tier: Any, kind: Any, scanned: Any,
                      gpu_available: Any) -> Optional[str]:
    """Exact tier/kind/flags or None; mismatch refused, never downgraded.

    Office/web native formats parse on flash only. Scanned PDFs and
    images never run on the text-layer-only flash tier (that would
    silently return empty text). Standard/advanced need exact GPU
    availability; unknown GPU state refuses instead of assuming.
    Garbage tier/kind/flags read None, never a default tier.
    """
    if type(tier) is not str or tier not in _PARSE_TIERS \
            or type(kind) is not str or kind not in _PARSE_KINDS:
        return None
    if type(scanned) is not bool or type(gpu_available) is not bool:
        return None
    if kind in ("office", "web") and tier != "flash":
        return None
    if tier == "flash" and (kind == "image" or scanned):
        return None
    if tier in ("standard", "advanced") and not gpu_available:
        return None
    return tier


def parse_tier_may_run(tier: Any, kind: Any, scanned: Any,
                       gpu_available: Any) -> bool:
    return judged_parse_tier(tier, kind, scanned, gpu_available) is not None


def judged_page_window(start: Any, count: Any,
                       total: Any) -> Optional[Tuple[int, int, Optional[int]]]:
    """Bounded page window (start, end, next_start|None) or None.

    Exact ints only, window capped; garbage/out-of-range reads None,
    never defaults to parsing the whole document. Continuation cursor
    is exact: next_start is end+1 while pages remain, else None.
    """
    if type(start) is not int or type(count) is not int \
            or type(total) is not int:
        return None
    if total < 1 or start < 1 or start > total:
        return None
    if count < 1 or count > _PAGE_WINDOW_CAP:
        return None
    end = min(start + count - 1, total)
    return (start, end, end + 1 if end < total else None)


# --- MarkItDown audit (20261229): markdown conversion route judgement ---
# Design learned from microsoft/markitdown (MIT, design only, no code
# copied): per-format converters to Markdown, third-party plugins
# disabled by default, narrowest convert_* entry preferred, and
# image captioning / speech transcription / Azure routes are
# web-hosted. Judgement lives here, the ingest sole authority.
_MARKDOWN_FORMATS = (
    "pdf", "docx", "pptx", "xlsx", "xls", "html", "csv", "json",
    "xml", "epub", "ipynb", "txt", "zip", "image", "audio",
    "outlook", "youtube",
)
_MARKDOWN_SOURCES = ("local", "stream", "url")


def judged_markdown_conversion(fmt: Any, source: Any,
                               plugins_enabled: Any,
                               plugin_trusted: Any,
                               cloud_route: Any,
                               egress_consent: Any) -> Optional[str]:
    """Exact format/source/flags or None; refusal never downgrades.

    Local/stream conversion of a known format runs locally. A url
    source fetches out and a cloud route (Azure, captioning,
    transcription) sends the document out: both need exact egress
    consent, refused as refuse_no_egress, never silently local.
    Plugins are off by default; enabling an untrusted plugin is
    refused. Garbage reads None, never a default route.
    """
    if type(fmt) is not str or fmt not in _MARKDOWN_FORMATS \
            or type(source) is not str or source not in _MARKDOWN_SOURCES:
        return None
    for flag in (plugins_enabled, plugin_trusted, cloud_route,
                 egress_consent):
        if type(flag) is not bool:
            return None
    if plugins_enabled and not plugin_trusted:
        return "refuse_untrusted_plugin"
    if (cloud_route or source == "url") and not egress_consent:
        return "refuse_no_egress"
    return "cloud" if cloud_route else "local"


def markdown_conversion_may_run(fmt: Any, source: Any,
                                plugins_enabled: Any,
                                plugin_trusted: Any,
                                cloud_route: Any,
                                egress_consent: Any) -> bool:
    return judged_markdown_conversion(
        fmt, source, plugins_enabled, plugin_trusted, cloud_route,
        egress_consent) in ("local", "cloud")


# --- Unstructured audit (20261229): partition strategy judgement ---
# Design learned from Unstructured-IO/unstructured (Apache-2.0,
# design only, no code copied): partition into typed elements with
# strategies auto/fast/hi_res/ocr_only; fast reads the text layer
# only (a scan returns empty), table structure only from hi_res.
# Their telemetry is ON by default (import + per-partition ping,
# opt out by env before import); Jarvis refuses unless exact
# disabled. Judgement lives here, the ingest sole authority.
_PARTITION_STRATEGIES = ("auto", "fast", "hi_res", "ocr_only")
_PARTITION_KINDS = ("pdf", "image", "office", "web", "email")


def judged_partition_strategy(strategy: Any, kind: Any,
                              has_text_layer: Any,
                              needs_tables: Any,
                              telemetry_disabled: Any) -> Optional[str]:
    """Resolved strategy, refusal string, or None for garbage.

    Telemetry must be exact-disabled or refuse_telemetry, never
    assumed off. Fast on no text layer / image reads
    refuse_no_text_layer (silently empty is not a result). Table
    structure needs hi_res; fast/ocr_only read
    refuse_table_needs_hi_res. Auto resolves deterministically:
    no text layer -> ocr_only (hi_res if tables needed), tables
    needed -> hi_res, else fast. Garbage reads None.
    """
    if type(strategy) is not str or strategy not in _PARTITION_STRATEGIES \
            or type(kind) is not str or kind not in _PARTITION_KINDS:
        return None
    for flag in (has_text_layer, needs_tables, telemetry_disabled):
        if type(flag) is not bool:
            return None
    if not telemetry_disabled:
        return "refuse_telemetry"
    if strategy == "auto":
        if needs_tables:
            return "hi_res"
        return "fast" if has_text_layer else "ocr_only"
    if strategy == "fast" and not has_text_layer:
        return "refuse_no_text_layer"
    if needs_tables and strategy != "hi_res":
        return "refuse_table_needs_hi_res"
    return strategy


def partition_may_run(strategy: Any, kind: Any, has_text_layer: Any,
                      needs_tables: Any,
                      telemetry_disabled: Any) -> bool:
    return judged_partition_strategy(
        strategy, kind, has_text_layer, needs_tables,
        telemetry_disabled) in ("fast", "hi_res", "ocr_only")


# --- LlamaIndex audit (20261229): document ingest dedup judgement ---
# Design learned from run-llama/llama_index (MIT, Copyright Jerry
# Liu, design only, no code copied): its ingestion pipeline keeps a
# docstore of document hashes, skipping unchanged documents and
# re-ingesting changed ones instead of re-embedding everything or
# duplicating nodes. Judgement lives here, the ingest authority.
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _judged_sha256(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not _SHA256_RE.match(value):
        return None
    return value.lower()


def judged_document_ingest(doc_id: Any, content_hash: Any,
                           stored_hash: Any) -> Optional[str]:
    """Exact doc id + sha256 hashes or None; never guess a skip.

    No stored hash reads ingest_new, an identical stored hash
    reads skip_unchanged (re-embedding wastes cost and duplicates
    nodes), a different stored hash reads reingest_changed (the
    caller must replace the old nodes, never append beside them).
    A garbage stored hash reads None: unknown state is never
    treated as unchanged, which would silently drop new content.
    """
    if type(doc_id) is not str or not doc_id \
            or len(doc_id) > 512 \
            or any(ch.isspace() or ord(ch) < 0x20 for ch in doc_id):
        return None
    current = _judged_sha256(content_hash)
    if current is None:
        return None
    if stored_hash is None:
        return "ingest_new"
    stored = _judged_sha256(stored_hash)
    if stored is None:
        return None
    return "skip_unchanged" if stored == current else "reingest_changed"


def document_ingest_may_run(doc_id: Any, content_hash: Any,
                            stored_hash: Any) -> bool:
    return judged_document_ingest(
        doc_id, content_hash, stored_hash) in (
            "ingest_new", "reingest_changed")
