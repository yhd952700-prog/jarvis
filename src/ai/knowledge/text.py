"""文本提取、中文 bigram 切词与分块。

为什么不引入分词库
==================

企业知识库必须在本机断网、零额外服务的情况下可用。中文用**重叠 bigram**：

* 不依赖词典，专有名词、缩写、新词都能命中；
* 英文/数字按词保留，``SQLite FTS5`` 的 ``unicode61`` 分词器直接可用；
* 代价是索引略大、单词级精度不如词典分词 —— 单机企业文档量下可以接受，
  且排序仍由 BM25 拉开差距，不会把无关片段顶到前面。

检索是**词法**的：页面标注「词法相关度」，不冒充语义相似度。需要语义检索时，
现有 ``src/knowledge`` 的向量链路仍然可用，本模块不重复实现。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Dict, List, Optional, Tuple

from src.common.chunking_value import excerpt_limit_or_raise, text_or_raise
from src.common.text_value import (
    error_parts_or_none,
    exact_text_or_none,
    extracted_parts_or_none,
    filetype_verdict_or_none,
    filename_or_none,
    supported_verdict_or_none,
)
from src.common.filetype_value import error_shape_or_default
from src.common.search_tokens import query_terms as _common_query_terms
from src.common.search_tokens import segment_text as _common_segment_text
from src.common.search_tokens import token_runs as _token_runs
from src.knowledge.chunker import chunk_document_structured
from src.knowledge.extractors import ExtractionError, extract_document

#: 文档提取单一出口：src/knowledge/extractors.extract_document
#: （全球新缺口分片 A：xlsx/pptx/odt/ods/odp/csv/eml/msg 全委托，
#: 本模块此前手写的 zip/XML XLSX 解析与 CSV 读取已删，不留第二解析器）。
#: 图片是唯一本地分支：企业库只索引文件名/尺寸/人工说明，不做 OCR
#: （与通用知识库的图片 OCR 入库是两种产品口径，元数据 ocr=False 明示）。
# 文件类型判定唯一权威：TS 核心
# sidecar/src/knowledge-filetype-judgement.ts（双引擎
# 192A，IPC knowledge.filetype，global_legacy 信封）。
# 后缀到 MIME 映射、支持集门与错误选取、delegated/
# image/防御分支选取、支持类型列表全在 TS；本模块只
# 做后缀探针（Path(filename).suffix.lower()）与提取
# 执行，文件名原文不进 IPC，只传后缀。核心不可用
# fail-closed，绝不编造文件类型判定。

# 分词唯一权威：src/common/search_tokens.py（regex Unicode 脚本判定，
# 全球扩展第二十三批分片 A 删手写 _CJK_RE/_WORD_RE/_TOKEN_RE）。

#: 单条查询最多展开的 bigram 数：再长的句子也不会变成几千个 OR 项。
MAX_QUERY_TERMS = 32

#: 分块大小。600 字左右在「上下文完整」与「命中精度」之间比较稳。
CHUNK_SIZE = 600
CHUNK_OVERLAP = 60


class TextExtractionError(Exception):
    """带 HTTP 语义的提取失败；路由层直接映射状态码。"""

    def __init__(self, message: str, *, code: str = "extraction_failed", status: int = 422):
        # filetype-check: judged shape, container never stringified.
        message, code, status = error_shape_or_default(message, code, status)
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass
class ExtractedContent:
    text: str
    file_type: str
    text_source: str = "extracted"
    title: Optional[str] = None
    page_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


def _filetype_verdict(suffix: str) -> dict[str, Any]:
    from src.dual_engine.knowledge_filetype_judgement import judge

    return judge(
        "knowledge_filetype_judgement",
        {"phase": "classify", "suffix": suffix},
    )


def _judged_verdict(suffix: str) -> dict[str, Any]:
    verdict = filetype_verdict_or_none(_filetype_verdict(suffix), suffix)
    if verdict is None:
        raise TextExtractionError(
            "文件类型判定不可用", code="extraction_failed", status=503)
    return verdict


def filetype_action(filename: str) -> str:
    """TS 判定动作：delegated / image / unsupported。"""
    return _judged_verdict(suffix_of(filename))["action"]


def supported_types() -> list[str]:
    from src.dual_engine.knowledge_filetype_judgement import judge

    types = supported_verdict_or_none(
        judge("knowledge_filetype_judgement", {"phase": "supported"}))
    if types is None:
        raise TextExtractionError(
            "文件类型判定不可用", code="extraction_failed", status=503)
    return types


def mime_for(filename: str) -> str:
    return _judged_verdict(suffix_of(filename))["mime"]


def suffix_of(filename: str) -> str:
    name = filename_or_none(filename)
    if name is None:
        raise TypeError("filename must be bounded exact text")
    suffix = Path(name).suffix.lower()
    # A garbage suffix (overlong/control) is simply unknown.
    if len(suffix) > 17 or any(ord(ch) < 32 for ch in suffix):
        return ""
    return suffix


def _raise_unsupported(suffix: str, verdict: dict[str, Any]) -> None:
    supported = " / ".join(verdict["supported"])
    raise TextExtractionError(
        f"不支持的文件类型：{suffix or '未知后缀'}；支持 {supported}",
        code="unsupported_file_type",
        status=415,
    )


def validate_suffix(filename: str) -> None:
    suffix = suffix_of(filename)
    verdict = _judged_verdict(suffix)
    if verdict["action"] == "unsupported":
        _raise_unsupported(suffix, verdict)


def extract_content(
    path: Path,
    filename: str,
    *,
    description: str = "",
    allow_low_quality: bool = False,
) -> ExtractedContent:
    """按后缀提取可检索文本。图片没有 OCR，只索引文件名/尺寸/人工说明。"""
    name = filename_or_none(filename)
    desc = exact_text_or_none(description, 4096)
    if name is None or desc is None or type(path) not in (Path, PosixPath, WindowsPath):
        raise TextExtractionError(
            "提取输入无效", code="extraction_failed", status=422)
    filename = name
    description = desc
    allow_low_quality = allow_low_quality is True
    suffix = suffix_of(filename)
    verdict = _judged_verdict(suffix)
    if verdict["action"] == "unsupported":
        _raise_unsupported(suffix, verdict)
    if verdict["action"] == "delegated":
        try:
            extracted = extract_document(
                path, filename, allow_low_quality=allow_low_quality
            )
        except ExtractionError as exc:
            code, status = error_parts_or_none(exc)
            raise TextExtractionError(
                "文件提取失败", code=code, status=status,
            ) from exc
        parts = extracted_parts_or_none(extracted)
        if parts is None:
            raise TextExtractionError(
                "文件提取结果无效", code="extraction_failed", status=422)
        text, file_type, title, page_count, metadata = parts
        return ExtractedContent(
            text=text,
            file_type=file_type,
            title=title,
            page_count=page_count,
            metadata=metadata,
        )
    if verdict["action"] == "image":
        # filetype-check: bounded read (20MB product cap),
        # raw OSError path never echoed.
        try:
            with path.open("rb") as handle:
                data = handle.read(20 * 1024 * 1024 + 1)
        except OSError:
            raise TextExtractionError(
                "图片读取失败", code="extraction_failed", status=422) from None
        if len(data) > 20 * 1024 * 1024:
            raise TextExtractionError(
                "图片过大（上限 20MB）", code="file_too_large", status=413)
        width, height = _image_size(data)
        lines = [f"图片文件：{filename}"]
        if width and height:
            lines.append(f"尺寸：{width}×{height}")
        if description.strip():
            lines.append(f"说明：{description.strip()}")
        else:
            lines.append("说明：未填写。图片不做 OCR，只有文件名、尺寸与人工说明可被检索。")
        return ExtractedContent(
            text="\n".join(lines),
            file_type=suffix.lstrip("."),
            text_source="image_metadata",
            metadata={"width": width, "height": height, "ocr": False},
        )
    # TS 判定已覆盖全部后缀，这里只是防御性兜底。
    raise TextExtractionError("不支持的文件类型", code="unsupported_file_type", status=415)


# ---------------------------------------------------------------------------
# 中文 bigram / 查询词
# ---------------------------------------------------------------------------


def segment_text(text: str) -> str:
    """把正文切成检索用 token 串：无空格脚本 bigram + 其余原词。"""
    return _common_segment_text(text)


def query_terms(query: str) -> List[str]:
    """把用户输入展开成去重、有上限的检索词。"""
    return _common_query_terms(query, max_terms=MAX_QUERY_TERMS)


def fts_query(query: str) -> Optional[str]:
    """FTS5 MATCH 表达式：每个 bigram/单词用 OR 连接，命中越多 BM25 越高。"""
    terms = query_terms(query)
    if not terms:
        return None
    quoted = []
    for term in terms:
        safe = term.replace('"', '""')
        quoted.append(f'"{safe}"')
    return " OR ".join(quoted)


def excerpt(text: str, query: str, limit: int = 180) -> str:
    """从原文里截一段命中窗口。只返回纯文本，前端自行安全地做高亮。"""
    limit = excerpt_limit_or_raise(limit)
    body = text_or_raise(text).strip()
    if len(body) <= limit:
        return body
    lowered = body.lower()
    positions: List[int] = []
    for token in (run.text for run in _token_runs(text_or_raise(query, "query"))):
        token = token.lower()
        if len(token) < 1:
            continue
        found = lowered.find(token)
        if found >= 0:
            positions.append(found)
    if not positions:
        return body[:limit].rstrip() + "…"
    start = max(0, min(positions) - limit // 3)
    end = min(len(body), start + limit)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(body) else ""
    return f"{prefix}{body[start:end].strip()}{suffix}"


def split_chunks(text: str) -> List[Dict[str, Any]]:
    """结构感知分块：保留标题路径，表格/代码块不拆。"""
    text = text_or_raise(text)
    chunks = chunk_document_structured(
        text, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    result: List[Dict[str, Any]] = []
    for chunk in chunks:
        body = chunk.text.strip()
        if not body:
            continue
        result.append(
            {
                "index": len(result),
                "text": body,
                "heading_path": " / ".join(chunk.heading_path),
                "page": chunk.page,
            }
        )
    return result


# ---------------------------------------------------------------------------
# 图片尺寸（Pillow 唯一权威，全球扩展第十七批分片 B）
# ---------------------------------------------------------------------------


def _image_size(data: bytes) -> Tuple[Optional[int], Optional[int]]:
    """图片尺寸：Pillow 唯一权威单出口 probe_image（common/image_format）。

    此前手写 PNG/GIF/BMP/WebP/JPEG 文件头偏移解析：VP8L 无损 WebP
    漏检、截断/伪造头编造尺寸（全零 IHDR 报 0x0）、超大尺寸头不设防。
    现在经单出口真解析（不解码像素）；截断、伪造、解压炸弹尺寸与
    不可识别内容一律 (None, None) fail-closed，调用方省略尺寸行、
    元数据记 None，绝不编造。Pillow 缺失同样 fail-closed。
    """
    from src.common.image_format import probe_image

    probe = probe_image(data)
    if probe is None:
        return None, None
    return probe.width, probe.height
