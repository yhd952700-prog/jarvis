"""File import for the knowledge base: the single document-extraction exit.

Formats: PDF / DOCX / XLSX / PPTX / ODT·ODS·ODP / CSV / HTML / plain text /
EML / MSG (mail attachments recurse through this same exit) / images (OCR).
Every knowledge surface (``src/api/routes/knowledge``, ingest jobs, the
enterprise KB in ``src/ai/knowledge/text``) extracts through
:func:`extract_document` -- there is no second parser to drift.

Why this module exists
======================
The upload surface used to accept only ``.txt`` / ``.md`` and answered PDF with
"不会假装解析". Real libraries are mostly PDF and Word, so this module turns an
uploaded byte stream into the *same* extracted text that the chunker, the
content hash and retrieval already understand.

Hard rules (stated, not hidden)
===============================
* **A scanned / image-only PDF is never an empty success.** Since be-add2
  shard B (2026-12-20) it first goes through the render+OCR path
  (``src/common/pdf_render`` pypdfium2 page images -> RapidOCR, capped
  pages, ``ocr_needs_review`` metadata). When OCR/render is unavailable
  the caller still gets ``ScannedPdfError`` with the exact contract
  wording ``该 PDF 无文本层，需要 OCR，暂不支持``. Returning ``""`` would
  silently land an empty document in the index and make every later
  search miss look like a relevance problem.
* **PDF division of authority**: text layer = pypdf (this module);
  page-image rendering = pypdfium2 (``src/common/pdf_render``,
  BSD-3-Clause/Apache-2.0). pdfium's own text API is deliberately not
  exposed, so there is no second text authority to drift.
* **Encrypted / corrupt files get their own error**, not a generic 500.
* **Page numbers survive into chunk metadata** (``page``), so a search hit can
  say "来自第 N 页" instead of quoting an anonymous paragraph.
* **Limits are checked before the expensive work**, so an oversized upload is
  refused with a readable reason instead of failing at OOM: file size, PDF page
  count, DOCX decompressed size, extracted character count.
* **Dedup hashes the extracted text** (the service hashes the text it receives),
  so the same PDF renamed ``manual.pdf`` -> ``manual-copy.pdf`` does not create
  a second document.

Library choices (licenses verified from installed package metadata)
===================================================================
* ``pypdf`` 6.21.4 -- **BSD-3-Clause**. Chosen over ``pymupdf`` (AGPL, forbidden
  here), ``pdfminer.six`` (MIT but lower-level page plumbing) and
  ``pdfplumber`` (MIT but pulls pdfminer.six + imaging extras). pypdf is pure
  Python, has a stable per-page ``extract_text()`` API, exposes
  ``is_encrypted`` / ``decrypt`` and raises typed errors we can map to readable
  messages. No system binary (``pdftotext`` / poppler) required.
* ``python-docx`` 1.2.0 -- **MIT**. The only mainstream pure-Python OOXML
  reader that exposes paragraph **style names** (``Heading 1``...), which is
  exactly what the structure-aware chunker needs for ``heading_path``.
  ``docx2txt`` loses that hierarchy; ``mammoth`` converts to HTML and pulls
  extra dependencies for no benefit here.
* **HTML delegates to the single authority** ``src/common/web_extract``
  (Trafilatura 2.4.0, Apache-2.0, article-body markdown + author/date
  metadata; honest labelled fallback to the ``src/common/html_text``
  lxml full-text surface for short/non-article pages)
  (lxml.html, BSD-3-Clause; global-expansion batch 27 shard A replaced the
  hand-written stdlib callback state machine that lost heading levels
  on implied end tags, let svg/body ``<title>`` hijack the document title,
  and glued option/dt/dd text together).
* **Text decoding** (HTML / plain text) delegates to the single authority
  ``src/common/text_decode`` (charset-normalizer, MIT; global-expansion
  batch 10 shard B replaced the hand-written utf-8-sig->gb18030 fallback
  that silently mojibake-decoded Big5/Shift_JIS uploads).
* ``openpyxl`` 3.1.5 -- **MIT** (transitive ``et-xmlfile`` MIT). XLSX read-only
  streaming replaces the enterprise KB's hand-written zip/XML sheet parser
  (global-gaps shard A, 2026-12-19): typed cells (numbers/dates/booleans),
  shared strings and inline strings are the library's job, not ours.
* ``python-pptx`` 1.0.2 -- **MIT** (lxml/Pillow already in tree). Slide text,
  tables and speaker notes; slide numbers survive like PDF page numbers.
* ``odfpy`` 1.4.1 -- **Apache-2.0 elected** from its Apache-2.0/GPL/LGPL
  multi-license (unmodified use; transitive ``defusedxml`` PSFL, so ODF XML
  is parsed with entity expansion refused). ODT/ODS/ODP share one path.
* **EML uses the standard library** (``email``, PSF-2.0) -- headers, MIME
  bodies and attachments; attachment text recurses through this module with
  depth/count/size caps, never a second extractor.
* ``olefile`` 0.47 -- **BSD-2-Clause**. MSG is an OLE/CFB container; the
  mainstream ``extract-msg`` is GPL-3.0 (restricted here), so the mature
  container reader is olefile and only the thin, documented MAPI property
  streams (subject/body/sender/attachments) are read on top of it.
* Apache Tika (Java) stays trigger-only per the engines audit: no JVM for a
  document long tail that Python libraries cover.
"""

from __future__ import annotations

import io
import multiprocessing
import re
import threading
import time
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from queue import Empty as _QueueEmpty
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple, Union

from src.common.html_text import HtmlTextError, extract_html_text
from src.common.web_extract import WebExtractError, extract_web_article
from src.common.text_decode import TextDecodeError, decode_text_bytes
from src.common.filetype_value import (
    attachment_rows_or_empty,
    judged_limits_fields,
    source_or_none,
    suffix_or_empty,
)
from src.common.atomic_write import StorageWriteError, read_bounded_bytes
from src.common.text_value import filename_or_none
from src.common.spreadsheet_value import (
    MAX_SHEET_CELL_TEXT,
    MAX_SHEET_COLS,
    MAX_SHEET_NAMES,
    check_xlsx_zip_declared_size,
    judged_cell_value,
    judged_max_rows,
    judged_sheet_name,
    judged_xlsx_path,
)

_TEXT_SUFFIXES = frozenset({".txt", ".md"})
_PDF_SUFFIXES = frozenset({".pdf"})
_DOCX_SUFFIXES = frozenset({".docx"})
_HTML_SUFFIXES = frozenset({".html", ".htm"})
_XLSX_SUFFIXES = frozenset({".xlsx"})
_PPTX_SUFFIXES = frozenset({".pptx"})
_ODF_SUFFIXES = frozenset({".odt", ".ods", ".odp"})
_CSV_SUFFIXES = frozenset({".csv"})
_EMAIL_SUFFIXES = frozenset({".eml", ".msg"})
#: 图片后缀：走 RapidOCR 识字后入库（0.4.6 F 组，6-3）。识别结果永远带
#: ``ocr_needs_review`` 元数据，前端与检索结果里标明\"识别结果请核对\"。
#: 扫描版 PDF 自 be-add2 分片 B 起走 pypdfium2 渲染页图 + RapidOCR
#: （页数上限见 ExtractionLimits.max_pdf_ocr_pages）；OCR/渲染引擎
#: 不在位时保持原 422 精确文案，绝不空成功。
_IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp"})

SUPPORTED_SUFFIXES = (
    _TEXT_SUFFIXES | _PDF_SUFFIXES | _DOCX_SUFFIXES | _HTML_SUFFIXES
    | _XLSX_SUFFIXES | _PPTX_SUFFIXES | _ODF_SUFFIXES | _CSV_SUFFIXES
    | _EMAIL_SUFFIXES | _IMAGE_SUFFIXES
)

#: Exact wording required by the product contract for a scanned PDF.
SCANNED_PDF_MESSAGE = "该 PDF 无文本层，需要 OCR，暂不支持"


@dataclass(frozen=True)
class ExtractionLimits:
    """Hard caps enforced **before** the expensive parse/embedding work.

    20MB compressed input is already far beyond a normal manual, and 300 pages
    keeps a full text extraction + chunking well inside a request budget. The
    uncompressed DOCX cap is a zip-bomb guard: a 20MB ``.docx`` can expand into
    gigabytes of XML.
    """

    max_file_bytes: int = 20 * 1024 * 1024
    max_pdf_pages: int = 300
    max_uncompressed_bytes: int = 150 * 1024 * 1024
    #: PDF 单条 Flate 流解压上限（pypdf 每个流各自解压，没有总量概念）。
    max_pdf_stream_uncompressed_bytes: int = 32 * 1024 * 1024
    #: PDF 全部 Flate 流累计解压上限：20MB 的输入可以塞很多条小炸弹流。
    max_pdf_total_uncompressed_bytes: int = 150 * 1024 * 1024
    #: 单页解析时间预算（秒）。PDF 的每一页在独立子进程里解析：超过预算仍在
    #: 等待回传就强杀进程并抛 ``PdfPageTimeout``；窗口内返回但耗时超预算同样
    #: 判定超时（兼容慢页刚好卡在边界的场景）。
    pdf_page_timeout_seconds: float = 10.0
    #: 扫描 PDF 渲染+OCR 页数上限：逐页渲染识别成本高，超限明确报错
    #: 请拆分，不静默只认前几页冒充全本。
    max_pdf_ocr_pages: int = 30
    max_extracted_chars: int = 2_000_000
    #: Garbled-text gate. A handful of replacement glyphs in a short note is
    #: noise; 20+ glyphs at a 15% ratio means the text layer is unusable.
    min_garbled_chars: int = 20
    max_garbled_ratio: float = 0.15
    #: Spreadsheet caps (carried over from the enterprise KB's hand-written
    #: XLSX parser): beyond them extraction truncates with a visible note
    #: line instead of silently indexing a partial table as complete.
    max_spreadsheet_rows: int = 5000
    max_spreadsheet_cols: int = 100
    #: Slide cap, same order as the PDF page cap.
    max_slides: int = 300
    #: Mail attachment recursion caps: a forwarded .eml inside a .eml is
    #: real, an unbounded nesting/attachment fan-out is a zip bomb in a suit.
    max_email_attachments: int = 20
    max_email_depth: int = 2
    max_attachment_total_bytes: int = 20 * 1024 * 1024


DEFAULT_LIMITS = ExtractionLimits()


class ExtractionError(Exception):
    """Base class: the message is user-facing and maps to ``http_status``."""

    code = "extraction_failed"
    http_status = 422


class UnsupportedFileType(ExtractionError):
    code = "unsupported_file_type"
    http_status = 415


class FileTooLarge(ExtractionError):
    code = "file_too_large"
    http_status = 413


class TooManyPages(ExtractionError):
    code = "too_many_pages"
    http_status = 413


class EmptyDocument(ExtractionError):
    code = "empty_document"
    http_status = 400


class ScannedPdfError(ExtractionError):
    code = "pdf_no_text_layer"
    http_status = 422


class EncryptedPdfError(ExtractionError):
    code = "pdf_encrypted"
    http_status = 422


class CorruptedDocument(ExtractionError):
    code = "corrupted_document"
    http_status = 422


class PdfPageTimeout(ExtractionError):
    """某页解析超过 ``pdf_page_timeout_seconds``；停止后续页面。"""

    code = "pdf_page_timeout"
    http_status = 504


class ExtractionCancelled(ExtractionError):
    """Raised between pages when an async job is cancelled during extraction.

    Nothing has been written at this point, so the job is a full rollback.
    """

    code = "extraction_cancelled"
    http_status = 409

    def __init__(self, processed: int, total: int) -> None:
        super().__init__(
            f"提取已取消（已处理 {processed}/{total} 页，未写入任何数据）"
        )
        self.processed = processed
        self.total = total


class LowQualityText(ExtractionError):
    """Text extracted with too many replacement/block glyphs to be trusted."""

    code = "low_quality_extraction"
    http_status = 422

    def __init__(self, message: str, quality: "TextQuality") -> None:
        super().__init__(message)
        self.quality = quality


class OcrUnavailableError(ExtractionError):
    """图片 OCR 引擎没装：503 + 安装提示，不编识别结果。"""

    code = "ocr_unavailable"
    http_status = 503


#: Characters that signal a broken text layer: U+FFFD replacement glyphs,
#: geometric squares/rectangles (font-missing "tofu"), and Private Use Area
#: codepoints that embedded subset fonts often leak.
_GARBLED_RE = re.compile("[\ufffd\u25a0\u25a1\u25a2\u25a3\ue000-\uf8ff]")


@dataclass(frozen=True)
class TextQuality:
    """Measured garbled-text ratio for one extracted document."""

    garbled_chars: int
    total_chars: int
    ratio: float
    low_quality: bool

    def summary(self) -> Dict[str, Any]:
        return {
            "garbled_chars": self.garbled_chars,
            "total_chars": self.total_chars,
            "garbled_ratio": round(self.ratio, 4),
            "low_quality": self.low_quality,
        }


def assess_text_quality(
    text: str, limits: Optional[ExtractionLimits] = None
) -> TextQuality:
    """Measure broken glyphs; never guesses, just counts what is there."""
    caps = _judged_caps(limits)
    total_chars = len(re.sub(r"\s+", "", text or ""))
    garbled_chars = len(_GARBLED_RE.findall(text or ""))
    ratio = (garbled_chars / total_chars) if total_chars else 0.0
    low_quality = (
        garbled_chars >= caps.min_garbled_chars
        and ratio >= caps.max_garbled_ratio
    )
    return TextQuality(
        garbled_chars=garbled_chars,
        total_chars=total_chars,
        ratio=ratio,
        low_quality=low_quality,
    )


def _quality_or_raise(
    text: str, limits: ExtractionLimits, allow_low_quality: bool
) -> TextQuality:
    quality = assess_text_quality(text, limits)
    if quality.low_quality and allow_low_quality is not True:
        raise LowQualityText(
            "该文件可能是扫描件或字体嵌入异常，提取质量差"
            f"（乱码 {quality.garbled_chars} 字符，占比 {quality.ratio:.1%}）；"
            "如确认仍需入库，请重试并设置 allow_low_quality=true",
            quality,
        )
    return quality


@dataclass
class ExtractedDocument:
    """Extracted text plus the provenance needed by chunk metadata.

    ``pages`` is non-empty only for paged formats (PDF); each item is
    ``(page_number, page_text)`` with 1-based numbers. ``text`` is the full
    extracted body and is what the service hashes for deduplication.
    """

    text: str
    file_type: str
    pages: List[Tuple[int, str]] = field(default_factory=list)
    title: Optional[str] = None
    page_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    quality: Optional[TextQuality] = None

    def summary(self) -> Dict[str, Any]:
        """Small, JSON-safe description for the upload / job response."""
        return {
            "file_type": self.file_type,
            "page_count": self.page_count,
            "text_chars": len(self.text),
            "title": self.title,
            "paged": bool(self.pages),
            "quality": self.quality.summary() if self.quality else None,
        }


#: 提取输入：内存字节，或磁盘上的临时文件路径。上传接口先把文件分块落盘，
#: 再把路径交给解析器，这样解析期间进程里不会多留一份完整文件副本
#: （``pypdf`` / ``python-docx`` / ``zipfile`` 都支持按需读盘）。
ExtractionSource = Union[bytes, bytearray, Path, str]


def _suffix_of(filename: str) -> str:
    # filetype-check: judged probe, garbage reads unknown.
    return suffix_or_empty(filename)


def _judged_caps(limits: Optional[ExtractionLimits]) -> ExtractionLimits:
    fields = judged_limits_fields(
        limits, {f: getattr(DEFAULT_LIMITS, f)
                 for f in ExtractionLimits.__dataclass_fields__})
    if fields is None:
        raise ExtractionError("提取限额无效")
    return ExtractionLimits(**fields)


def _source_size(source: ExtractionSource) -> int:
    if isinstance(source, (bytes, bytearray)):
        return len(source)
    return Path(source).stat().st_size


def _read_source_bytes(source: ExtractionSource, max_bytes: int) -> bytes:
    """只有文本类格式需要整份字节（解码后就是要入库的正文）。

    入口 ``_check_size`` 先 stat 判 ``max_file_bytes``，但整读本身无界：
    stat 后文件被换大（TOCTOU）照样整份物化。读走有界单权威，超限
    读既有 ``FileTooLarge`` 形，不漏 OSError 原形给调用方。
    """
    if isinstance(source, (bytes, bytearray)):
        if len(source) > max_bytes:
            raise FileTooLarge(
                f"文件过大：{len(source) // (1024 * 1024)}MB，上限 "
                f"{max_bytes // (1024 * 1024)}MB；请压缩或拆分后再上传"
            )
        return bytes(source)
    try:
        return read_bounded_bytes(Path(source), max_bytes)
    except StorageWriteError:
        raise FileTooLarge(
            f"文件过大，上限 {max_bytes // (1024 * 1024)}MB；"
            "请压缩或拆分后再上传"
        ) from None


def _parser_source(source: ExtractionSource):
    """给 pypdf / python-docx / zipfile 的输入：路径或二进制流。"""
    if isinstance(source, (bytes, bytearray)):
        return io.BytesIO(source)
    return str(Path(source))


def _check_size(size: int, limits: ExtractionLimits) -> None:
    if size <= 0:
        raise EmptyDocument("文件为空")
    if size > limits.max_file_bytes:
        raise FileTooLarge(
            f"文件过大：{size // (1024 * 1024)}MB，上限 "
            f"{limits.max_file_bytes // (1024 * 1024)}MB；请压缩或拆分后再上传"
        )


def _check_chars(text: str, limits: ExtractionLimits) -> None:
    if len(text) > limits.max_extracted_chars:
        raise FileTooLarge(
            f"提取出的正文过长：{len(text)} 字符，上限 "
            f"{limits.max_extracted_chars} 字符；请拆分后再上传"
        )


def extract_document(
    source: ExtractionSource,
    filename: str,
    *,
    limits: Optional[ExtractionLimits] = None,
    allow_low_quality: bool = False,
    on_page: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExtractedDocument:
    """Extract ``source`` according to the filename suffix.

    ``source`` is either raw ``bytes`` or a filesystem path to a temporary
    upload; a path is preferred by the HTTP layer so the whole file is never
    copied into the process heap. ``allow_low_quality=False`` (default) refuses
    a text layer full of replacement/block glyphs with a readable 422; passing
    ``True`` is the user explicitly saying "I know it is bad, store it anyway".
    ``on_page`` and ``cancel_event`` exist for async jobs: progress is reported
    per extracted page and cancellation is checked at the same boundary, before
    anything is written.

    Raises :class:`ExtractionError` subclasses with a readable message; the
    caller maps ``http_status`` directly onto its response. Never returns an
    empty document for a format that had content but no readable text.
    """
    # filetype-check: dispatch shapes judged fail-closed --
    # garbage filename/source/caps/callbacks never crash raw,
    # echo, or open a cap; flag only true True.
    if filename_or_none(filename) is None:
        raise UnsupportedFileType("不支持的文件类型：未知后缀")
    judged_source = source_or_none(source)
    if judged_source is None:
        raise ExtractionError("提取来源无效")
    source = judged_source
    caps = _judged_caps(limits)
    allow_low_quality = allow_low_quality is True
    if not callable(on_page):
        on_page = None
    if cancel_event is not None and not callable(
            getattr(cancel_event, "is_set", None)):
        cancel_event = None
    suffix = _suffix_of(filename)
    _check_size(_source_size(source), caps)

    if suffix in _TEXT_SUFFIXES:
        return _extract_plain_text(source, suffix, caps, allow_low_quality)
    if suffix in _PDF_SUFFIXES:
        return _extract_pdf(
            source,
            caps,
            allow_low_quality=allow_low_quality,
            on_page=on_page,
            cancel_event=cancel_event,
        )
    if suffix in _DOCX_SUFFIXES:
        return _extract_docx(source, caps, allow_low_quality)
    if suffix in _HTML_SUFFIXES:
        return _extract_html(source, caps, allow_low_quality)
    if suffix in _XLSX_SUFFIXES:
        return _extract_xlsx(source, caps, allow_low_quality)
    if suffix in _PPTX_SUFFIXES:
        return _extract_pptx(source, caps, allow_low_quality)
    if suffix in _ODF_SUFFIXES:
        return _extract_odf(source, suffix, caps, allow_low_quality)
    if suffix in _CSV_SUFFIXES:
        return _extract_csv(source, caps, allow_low_quality)
    if suffix in _EMAIL_SUFFIXES:
        return _extract_email(source, suffix, caps, allow_low_quality, depth=0)
    if suffix in _IMAGE_SUFFIXES:
        return _extract_image_ocr(source, caps)

    raise UnsupportedFileType(
        f"不支持的文件类型：{suffix or '未知后缀'}；"
        "支持 .txt / .md / .pdf / .docx / .xlsx / .pptx / .odt / .ods / .odp"
        " / .csv / .eml / .msg / .html / .htm"
        " / .png / .jpg / .jpeg / .webp / .bmp"
        "（旧版 .doc / .xls / .ppt 请先另存为新版格式）"
    )


# ---------------------------------------------------------------------------
# Plain text
# ---------------------------------------------------------------------------


def _extract_image_ocr(
    source: ExtractionSource, limits: ExtractionLimits
) -> ExtractedDocument:
    """图片 -> RapidOCR 识字 -> 可入库的文本（0.4.6 F 组，6-3）。

    识别结果永远带 ``ocr_needs_review=True`` 元数据：OCR 会错字，入库的
    是\"识别结果\"不是原文，检索结果页必须标明\"识别结果请核对\"。
    图片里一个字都没认出来时按空文档拒绝，不存空条目。
    """
    from src.common.engines import EngineUnavailableError
    from src.ocr import ocr_image_bytes

    data = _read_source_bytes(source, limits.max_file_bytes)
    if len(data) > 20 * 1024 * 1024:
        raise FileTooLarge("图片太大（上限 20MB），请压缩后再上传")
    try:
        result = ocr_image_bytes(data, "image.png")
    except EngineUnavailableError as exc:
        raise OcrUnavailableError(
            f"{exc.detail} {exc.install_hint}".strip()
        ) from exc
    except ValueError as exc:
        raise EmptyDocument(str(exc)) from exc
    if not result.text.strip():
        raise EmptyDocument("图片里没认出任何文字（可能是空白图或手写体太潦草）")
    _check_chars(result.text, limits)
    return ExtractedDocument(
        text=result.text,
        file_type="image",
        metadata={
            "ocr_engine": result.engine,
            "ocr_needs_review": True,
            "ocr_note": "识别结果请核对",
        },
    )


def _extract_plain_text(
    source: ExtractionSource,
    suffix: str,
    limits: ExtractionLimits,
    allow_low_quality: bool,
) -> ExtractedDocument:
    try:
        text = decode_text_bytes(_read_source_bytes(source, limits.max_file_bytes))
    except TextDecodeError as exc:
        raise EmptyDocument(
            f"文件编码无法识别：{exc}；请另存为 UTF-8 后重新上传"
        ) from exc
    if not text.strip():
        raise EmptyDocument("文件未包含任何正文文本")
    _check_chars(text, limits)
    quality = _quality_or_raise(text, limits, allow_low_quality)
    return ExtractedDocument(
        text=text,
        file_type=suffix.lstrip("."),
        metadata={},
        quality=quality,
    )


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------


_PDF_STREAM_START_RE = re.compile(rb"stream\r?\n")


def _guard_pdf_decompression(
    source: ExtractionSource, limits: ExtractionLimits
) -> None:
    """在 pypdf 解析前，对每条 ``/FlateDecode`` 流做有界解压。

    pypdf 单个流有自己的输出上限，但没有“全文件累计”上限；一个 20MB 的
    PDF 可以塞上千条小流，每条膨胀几十 MB，最终把内存打爆。这里按
    ``max_pdf_stream_uncompressed_bytes`` / ``max_pdf_total_uncompressed_bytes``
    逐条有界解压并累计，超限即 ``FileTooLarge``，且不会把完整解压结果留在内存。

    只处理 Flate（PDF 解压炸弹的主流编码）；LZW/ASCII85 等仍由 pypdf 自身上限
    约束。这里只做边界检查，不修改源文件。
    """
    raw = _read_source_bytes(source, limits.max_file_bytes)
    per_stream = limits.max_pdf_stream_uncompressed_bytes
    total_limit = limits.max_pdf_total_uncompressed_bytes
    total = 0
    for match in _PDF_STREAM_START_RE.finditer(raw):
        start = match.end()
        end = raw.find(b"endstream", start)
        if end <= start:
            continue
        header = raw[max(0, match.start() - 512):match.start()]
        if b"/FlateDecode" not in header:
            continue
        data = raw[start:end]
        decompressor = zlib.decompressobj()
        emitted = 0
        chunk = data
        try:
            while chunk:
                # 多留 1 字节，能拿到就说明已超过本流上限。
                piece = decompressor.decompress(chunk, per_stream - emitted + 1)
                emitted += len(piece)
                total += len(piece)
                if emitted > per_stream:
                    raise FileTooLarge(
                        f"PDF 单条流解压后超过上限 {per_stream // (1024 * 1024)}MB，"
                        "疑似解压炸弹，已拒绝解析"
                    )
                if total > total_limit:
                    raise FileTooLarge(
                        f"PDF 解压后累计体积超过上限 "
                        f"{total_limit // (1024 * 1024)}MB，疑似解压炸弹，已拒绝解析"
                    )
                if decompressor.unconsumed_tail:
                    chunk = decompressor.unconsumed_tail
                else:
                    break
        except zlib.error:
            # 不是有效 Flate 流：交给 pypdf 报它自己的损坏错误。
            continue


#: 子进程启动方式。Windows / macOS 只有 ``spawn`` 可用；``fork`` 会复制父进程的
#: 线程与锁状态，对 FastAPI 工作线程不安全。
_PDF_WORKER_START_METHOD = "spawn"

#: 子进程只回传错误类名与文案，父进程按名字重建异常，避免跨进程 pickle 自定义
#: 异常对象时的兼容问题。这里列出子进程可能抛出的全部提取错误。
_PDF_WORKER_ERRORS = {
    cls.__name__: cls
    for cls in (
        UnsupportedFileType,
        FileTooLarge,
        TooManyPages,
        EmptyDocument,
        ScannedPdfError,
        EncryptedPdfError,
        CorruptedDocument,
        PdfPageTimeout,
    )
}


def _collect_pdf_pages(
    source: ExtractionSource,
    limits: ExtractionLimits,
    *,
    on_meta: Callable[[int], None],
    on_page: Callable[[int, int, str], None],
) -> None:
    """真正解析 PDF 的部分；只在子进程里跑（父进程才能强杀它）。

    ``on_meta`` 先报总页数，``on_page`` 每解析完一页回传一页正文。异常原样抛出，
    由子进程入口序列化回父进程——父进程不做任何解析，只计时与收页。
    """
    # Imported lazily so the knowledge module still imports (and reports a
    # clear error) in an environment where the optional parser is missing.
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - declaration is mandatory
        raise CorruptedDocument(
            f"PDF 解析器未安装（pypdf）：{exc}；请执行 pip install pypdf"
        ) from exc

    # 必须在 PdfReader 读取 xref/内容流之前拦截，否则炸弹已经膨胀完了。
    _guard_pdf_decompression(source, limits)

    try:
        reader = PdfReader(_parser_source(source), strict=False)
    except Exception as exc:
        raise CorruptedDocument(f"PDF 文件损坏或格式不合法，无法解析：{exc}") from exc

    if reader.is_encrypted:
        # Owner-password-only PDFs (very common) open with the empty password;
        # a real user password returns 0 and must be reported, not guessed.
        try:
            unlocked = reader.decrypt("")
        except Exception:
            unlocked = 0
        if not unlocked:
            raise EncryptedPdfError(
                "PDF 已加密，无法读取文本层；请上传未加密的 PDF 或先解除加密"
            )

    try:
        page_count = len(reader.pages)
    except Exception as exc:
        raise CorruptedDocument(f"PDF 页目录损坏，无法读取：{exc}") from exc

    if page_count == 0:
        raise EmptyDocument("PDF 没有任何页面")
    if page_count > limits.max_pdf_pages:
        raise TooManyPages(
            f"PDF 页数超过上限：{page_count} 页，最多 {limits.max_pdf_pages} 页；"
            "请拆分后再上传"
        )

    # 先把总页数交给父进程：取消请求与进度条都要在解析第一页之前拿到分母。
    on_meta(page_count)
    for index in range(page_count):
        try:
            page_text = reader.pages[index].extract_text() or ""
        except Exception as exc:
            raise CorruptedDocument(
                f"PDF 第 {index + 1} 页解析失败：{exc}"
            ) from exc
        on_page(index + 1, page_count, page_text)


def _pdf_worker(
    source: ExtractionSource, limits: ExtractionLimits, sink: Any
) -> None:
    """子进程入口：只解析、只回传，不做超时判断。

    ``pypdf`` 是纯 Python，卡在某页的 ``extract_text()`` 里没有任何协作式中断点；
    Windows 上唯一能真正停下它的手段是 ``Process.kill()``（``TerminateProcess``）。
    因此超时判定必须留在父进程。
    """
    try:
        _collect_pdf_pages(
            source,
            limits,
            on_meta=lambda total: sink.put(("meta", total)),
            on_page=lambda index, total, text: sink.put(
                ("page", index, total, text)
            ),
        )
    except ExtractionError as exc:
        sink.put(("error", type(exc).__name__, str(exc)))
    except BaseException as exc:  # noqa: BLE001 - 子进程必须把失败交回父进程
        sink.put(("crash", f"{type(exc).__name__}: {exc}"))
    else:
        sink.put(("done",))


def _release_pdf_worker(process: Any, sink: Any) -> None:
    """超时、取消、异常、成功四条路径都必须回收进程与队列句柄。"""
    try:
        if process.is_alive():
            process.kill()
    except Exception:  # noqa: BLE001 - 进程可能尚未启动或已退出
        pass
    try:
        process.join(timeout=3)
    except Exception:  # noqa: BLE001
        pass
    if process.is_alive():
        try:
            process.terminate()
            process.join(timeout=2)
        except Exception:  # noqa: BLE001
            pass
    try:
        sink.close()
    except Exception:  # noqa: BLE001
        pass
    try:
        # 父进程侧没有 feeder 线程需要 join，明确取消可避免退出时卡住。
        sink.cancel_join_thread()
    except Exception:  # noqa: BLE001
        pass
    try:
        if not process.is_alive():
            # 释放 Windows 进程句柄；进程还活着时 close() 会报错，故先判活。
            process.close()
    except Exception:  # noqa: BLE001
        pass


def _extract_pdf(
    source: ExtractionSource,
    limits: ExtractionLimits,
    *,
    allow_low_quality: bool = False,
    on_page: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExtractedDocument:
    pages, page_count = _extract_pdf_isolated(
        source,
        limits,
        on_page=on_page,
        cancel_event=cancel_event,
    )

    text = "\n\n".join(page_text for _, page_text in pages).strip()
    if not text:
        # Scanned PDF: render pages (pypdfium2) + OCR when both engines
        # are present; otherwise the exact contract error below keeps
        # "success with an empty string" impossible.
        return _extract_scanned_pdf_ocr(
            source, limits, page_count,
            on_page=on_page, cancel_event=cancel_event)
    _check_chars(text, limits)
    quality = _quality_or_raise(text, limits, allow_low_quality)

    text_pages = sum(1 for _, page_text in pages if page_text.strip())
    return ExtractedDocument(
        text=text,
        file_type="pdf",
        pages=pages,
        page_count=page_count,
        metadata={
            "page_count": page_count,
            "pages_with_text": text_pages,
            "parser": "pypdf",
        },
        quality=quality,
    )


def _extract_scanned_pdf_ocr(
    source: ExtractionSource,
    limits: ExtractionLimits,
    page_count: int,
    *,
    on_page: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExtractedDocument:
    """扫描 PDF：pypdfium2 渲染页图 -> RapidOCR 识字入库。

    引擎任一不在位、页数超 OCR 上限、或一页都没认出字时，抛
    ScannedPdfError（不在位时用合同精确文案）；识别结果永远带
    ocr_needs_review 元数据，页码逐页保留。
    """
    from src.common.engines import EngineUnavailableError
    from src.common.pdf_render import (
        PdfRenderError,
        PdfRenderUnavailableError,
        render_pdf_page,
    )
    from src.ocr import ocr_available, ocr_image_bytes

    if page_count > limits.max_pdf_ocr_pages:
        raise ScannedPdfError(
            f"该 PDF 无文本层且共 {page_count} 页，扫描 OCR 单次最多 "
            f"{limits.max_pdf_ocr_pages} 页，请拆分后再上传")
    if not ocr_available():
        raise ScannedPdfError(SCANNED_PDF_MESSAGE)
    data = _read_source_bytes(source, limits.max_file_bytes)
    ocr_pages: List[Tuple[int, str]] = []
    for index in range(page_count):
        if cancel_event is not None and cancel_event.is_set():
            raise ExtractionCancelled(len(ocr_pages), page_count)
        try:
            rendered = render_pdf_page(data, index, scale=2.0)
        except PdfRenderUnavailableError:
            raise ScannedPdfError(SCANNED_PDF_MESSAGE) from None
        except PdfRenderError as exc:
            raise CorruptedDocument(str(exc)) from exc
        try:
            result = ocr_image_bytes(rendered.png, "page.png")
        except EngineUnavailableError:
            raise ScannedPdfError(SCANNED_PDF_MESSAGE) from None
        except ValueError as exc:
            raise CorruptedDocument(str(exc)) from exc
        ocr_pages.append((index + 1, result.text))
        if on_page is not None:
            on_page(index + 1, page_count)
    text = "\n\n".join(page_text for _, page_text in ocr_pages).strip()
    if not text:
        raise ScannedPdfError(SCANNED_PDF_MESSAGE)
    _check_chars(text, limits)
    return ExtractedDocument(
        text=text,
        file_type="pdf",
        pages=ocr_pages,
        page_count=page_count,
        metadata={
            "page_count": page_count,
            "pages_with_text": sum(
                1 for _, page_text in ocr_pages if page_text.strip()),
            "parser": "pypdfium2-render+rapidocr",
            "ocr_engine": "rapidocr",
            "ocr_needs_review": True,
            "ocr_note": "识别结果请核对",
        },
    )


def _extract_pdf_isolated(
    source: ExtractionSource,
    limits: ExtractionLimits,
    *,
    on_page: Optional[Callable[[int, int], None]],
    cancel_event: Optional[threading.Event],
) -> Tuple[List[Tuple[int, str]], int]:
    """在可强杀的子进程里解析 PDF；超时/取消即杀进程并返回中文错误。

    为什么必须是进程而不是线程：Windows 不能中断一个正在运行的 Python 线程，
    而 ``pypdf`` 的 ``extract_text()`` 是纯 Python 死循环级别的 CPU 占用时，线程
    只能等它自己跑完。子进程用 ``spawn`` 启动，父进程在 ``sink.get`` 上计时，
    超过 ``pdf_page_timeout_seconds`` 就 ``kill()``，进程、队列、临时状态在
    ``finally`` 里全部释放；父进程本身只做等待与组装，不会被拖住。
    """
    context = multiprocessing.get_context(_PDF_WORKER_START_METHOD)
    sink = context.Queue()
    process = context.Process(
        target=_pdf_worker,
        args=(source, limits, sink),
        daemon=True,
    )
    pages: List[Tuple[int, str]] = []
    page_count = 0
    budget = float(limits.pdf_page_timeout_seconds)

    try:
        process.start()
    except Exception as exc:  # noqa: BLE001 - 启动失败要给出可读原因
        _release_pdf_worker(process, sink)
        raise CorruptedDocument(f"PDF 解析子进程启动失败：{exc}") from exc

    try:
        # 第一页的计时从“启动 + 打开 + 解析”整体算起：xref 畸形时卡在打开阶段
        # 同样要能被掐掉。之后每页独立计时。
        page_started = time.monotonic()
        while True:
            try:
                item = sink.get(timeout=budget)
            except _QueueEmpty:
                raise PdfPageTimeout(
                    f"PDF 第 {len(pages) + 1} 页解析超过 {budget:.0f}s 上限，"
                    "解析进程已被强制终止；该页可能已损坏或异常复杂，"
                    "请拆分后再上传"
                ) from None
            except (EOFError, OSError) as exc:
                # 子进程在回传前异常死亡（管道已关闭）：同样按损坏处理，
                # 不能把裸 EOFError 抛到接口层。
                raise CorruptedDocument(f"PDF 解析进程异常退出：{exc}") from exc

            kind = item[0]
            if kind == "done":
                return pages, page_count or len(pages)
            if kind == "error":
                _, error_name, message = item
                raise _PDF_WORKER_ERRORS.get(error_name, CorruptedDocument)(
                    message
                )
            if kind == "crash":
                raise CorruptedDocument(f"PDF 解析进程异常退出：{item[1]}")

            if kind == "meta":
                page_count = int(item[1])
                # 拿到总页数后立即响应取消：此时一页都还没读，处理数为 0。
                if cancel_event is not None and cancel_event.is_set():
                    raise ExtractionCancelled(0, page_count)
                continue

            _, index, total, page_text = item
            page_count = int(total)
            elapsed = time.monotonic() - page_started
            if elapsed > budget:
                # 窗口内返回但耗时超预算：与硬超时同样拒绝，文案保留真实耗时。
                raise PdfPageTimeout(
                    f"PDF 第 {index} 页解析耗时 {elapsed:.1f}s，超过 "
                    f"{budget:.0f}s 上限；解析进程已被强制终止，请拆分后再上传"
                )
            pages.append((int(index), page_text))
            if on_page is not None:
                # Progress is counted in real pages, blank ones included: they
                # were genuinely parsed and skipping them fakes the percentage.
                on_page(int(index), page_count)
            if cancel_event is not None and cancel_event.is_set():
                raise ExtractionCancelled(len(pages), page_count)
            page_started = time.monotonic()
    finally:
        _release_pdf_worker(process, sink)


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------


def _heading_level(style_name: str) -> Optional[int]:
    """Map a Word style name to a markdown heading level (1-6)."""
    name = (style_name or "").strip().lower()
    match = re.match(r"(?:heading|标题)\s*([1-6])", name)
    if match:
        return int(match.group(1))
    if name in {"title", "标题"}:
        return 1
    return None


def _zip_is_safe(
    source: ExtractionSource, limits: ExtractionLimits, label: str = "DOCX"
) -> None:
    """Refuse a zip bomb before a parser expands it into memory.

    Shared by every zip-container format (DOCX/XLSX/PPTX/ODF): the declared
    uncompressed sizes in the central directory are summed *before* any
    member is inflated, so a bomb is refused on metadata alone.
    """
    try:
        with zipfile.ZipFile(_parser_source(source)) as archive:
            total = sum(info.file_size for info in archive.infolist())
    except zipfile.BadZipFile as exc:
        raise CorruptedDocument(f"{label} 文件损坏（不是有效的 zip 包）：{exc}")
    if total > limits.max_uncompressed_bytes:
        raise FileTooLarge(
            f"{label} 解压后体积过大：{total // (1024 * 1024)}MB，上限 "
            f"{limits.max_uncompressed_bytes // (1024 * 1024)}MB"
        )


def _iter_docx_blocks(document) -> Iterator[Any]:
    """Yield paragraphs and tables in document order (python-docx API)."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    body = document.element.body
    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, document)
        elif child.tag.endswith("}tbl"):
            yield Table(child, document)


def _extract_docx(
    source: ExtractionSource, limits: ExtractionLimits, allow_low_quality: bool = False
) -> ExtractedDocument:
    _zip_is_safe(source, limits)
    try:
        from docx import Document
    except ImportError as exc:  # pragma: no cover - declaration is mandatory
        raise CorruptedDocument(
            f"DOCX 解析器未安装（python-docx）：{exc}；请执行 pip install python-docx"
        )

    try:
        document = Document(_parser_source(source))
    except Exception as exc:
        raise CorruptedDocument(f"DOCX 文件损坏或格式不合法，无法解析：{exc}")

    from docx.table import Table

    blocks: List[str] = []
    title: Optional[str] = None
    for block in _iter_docx_blocks(document):
        if isinstance(block, Table):
            rows: List[str] = []
            for row in block.rows:
                cells = [
                    " ".join(cell.text.split()) for cell in row.cells
                ]
                if any(cells):
                    rows.append("| " + " | ".join(cells) + " |")
            if rows:
                blocks.append("\n".join(rows))
            continue

        text = " ".join(block.text.split())
        if not text:
            continue
        level = _heading_level(getattr(getattr(block, "style", None), "name", ""))
        if level is not None:
            blocks.append(f"{'#' * level} {text}")
            if title is None:
                title = text
        else:
            blocks.append(text)

    body = "\n\n".join(blocks).strip()
    if not body:
        raise EmptyDocument("DOCX 文件未提取到任何正文文本")
    _check_chars(body, limits)
    quality = _quality_or_raise(body, limits, allow_low_quality)

    core_title = getattr(document.core_properties, "title", None)
    if not (core_title or "").strip():
        core_title = None
    return ExtractedDocument(
        text=body,
        file_type="docx",
        title=core_title or title,
        metadata={"parser": "python-docx"},
        quality=quality,
    )


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

def _extract_html(
    source: ExtractionSource, limits: ExtractionLimits, allow_low_quality: bool = False
) -> ExtractedDocument:
    raw_bytes = _read_source_bytes(source, limits.max_file_bytes)
    try:
        raw = decode_text_bytes(raw_bytes)
    except TextDecodeError as exc:
        raise EmptyDocument(
            f"HTML 文件编码无法识别（既不是 UTF-8 也不是 GB18030）：{exc}"
        ) from exc

    # 网页正文提取单出口（Trafilatura，后端新增分片 C）：文章页去
    # 导航/广告噪声并带作者/日期元数据；短文档/提取失败诚实回落
    # lxml 全文面，metadata 标注 extraction_method 与回落原因。
    try:
        extracted = extract_web_article(raw)
    except (WebExtractError, HtmlTextError) as exc:
        raise CorruptedDocument(f"HTML 文件解析失败：{exc}") from exc

    body = extracted.text
    if not body:
        raise EmptyDocument("HTML 文件未提取到任何正文文本")
    _check_chars(body, limits)
    quality = _quality_or_raise(body, limits, allow_low_quality)
    metadata: Dict[str, Any] = {
        "parser": (
            "trafilatura" if extracted.method == "trafilatura"
            else "lxml-html"
        ),
        "extraction_method": extracted.method,
    }
    if extracted.fallback_reason:
        metadata["fallback_reason"] = extracted.fallback_reason
    if extracted.author:
        metadata["author"] = extracted.author
    if extracted.date:
        metadata["date"] = extracted.date
    return ExtractedDocument(
        text=body,
        file_type="html",
        title=extracted.title,
        metadata=metadata,
        quality=quality,
    )


# ---------------------------------------------------------------------------
# XLSX (openpyxl) / PPTX (python-pptx) / ODF (odfpy) / CSV
# ---------------------------------------------------------------------------


def _cell_text(value: Any) -> str:
    """One spreadsheet/table cell as indexable text (typed values, not XML)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if hasattr(value, "isoformat"):  # date / datetime / time
        return value.isoformat()
    # One huge cell must not blow the joined body before the
    # char cap runs; same 5000 cap as the generation surface.
    return str(value).strip()[:MAX_SHEET_CELL_TEXT]


def _extract_xlsx(
    source: ExtractionSource, limits: ExtractionLimits, allow_low_quality: bool = False
) -> ExtractedDocument:
    _zip_is_safe(source, limits, "XLSX")
    try:
        from openpyxl import load_workbook
    except ImportError as exc:  # pragma: no cover - declaration is mandatory
        raise CorruptedDocument(
            f"XLSX 解析器未安装（openpyxl）：{exc}；请执行 pip install openpyxl"
        ) from exc
    try:
        workbook = load_workbook(
            _parser_source(source), read_only=True, data_only=True
        )
    except Exception as exc:
        raise CorruptedDocument(
            f"XLSX 文件损坏或格式不合法，无法解析：{exc}；"
            "旧版 .xls 请先另存为 .xlsx"
        ) from exc

    lines: List[str] = []
    total_rows = 0
    truncated = False
    try:
        sheet_names = list(workbook.sheetnames)
        if len(sheet_names) > MAX_SHEET_NAMES:
            truncated = True
            sheet_names = sheet_names[:MAX_SHEET_NAMES]
        for sheet_name in sheet_names:
            sheet = workbook[sheet_name]
            lines.append(f"# 工作表：{sheet_name}")
            for row in sheet.iter_rows(values_only=True):
                cells = [_cell_text(v) for v in row[: limits.max_spreadsheet_cols]]
                while cells and not cells[-1]:
                    cells.pop()
                if not any(cells):
                    continue
                total_rows += 1
                if total_rows > limits.max_spreadsheet_rows:
                    truncated = True
                    break
                lines.append(" | ".join(cells))
            if truncated:
                lines.append("…（行数超过上限，后续行未索引）")
                break
    except ExtractionError:
        raise
    except Exception as exc:
        raise CorruptedDocument(f"XLSX 工作表解析失败：{exc}") from exc
    finally:
        workbook.close()

    if truncated and not any("后续行未索引" in line for line in lines):
        lines.append("…（工作表超过上限，后续表未索引）")
    body = "\n".join(lines).strip()
    # A workbook whose sheets hold no cell text is empty, not a heading-only
    # document that would pollute the index.
    if total_rows == 0:
        raise EmptyDocument("表格中没有可索引的文本内容")
    _check_chars(body, limits)
    quality = _quality_or_raise(body, limits, allow_low_quality)
    return ExtractedDocument(
        text=body,
        file_type="xlsx",
        title=sheet_names[0] if sheet_names else None,
        metadata={
            "parser": "openpyxl",
            "sheets": len(sheet_names),
            "rows": total_rows,
            "truncated": truncated,
        },
        quality=quality,
    )


class XlsxReadUnavailable(RuntimeError):
    """openpyxl not installed (caller renders honest unavailable)."""


def read_xlsx_rows(path, sheet: str = "", max_rows: int = 50) -> dict:
    """Read-only XLSX rows for tool surfaces (single openpyxl authority).

    Raises XlsxReadUnavailable when openpyxl is missing, KeyError for
    an unknown sheet, ValueError for garbage shapes / zip bombs
    (spreadsheet_value is the judging authority), and propagates
    parse errors for the caller to render as a failed read. Cols,
    cell text and sheet names are capped; ``truncated`` says so
    honestly instead of posing as a complete read. Never writes
    the workbook.
    """
    path = judged_xlsx_path(path)
    sheet = judged_sheet_name(sheet)
    max_rows = judged_max_rows(max_rows)
    check_xlsx_zip_declared_size(path)
    try:
        import openpyxl
    except Exception as exc:
        raise XlsxReadUnavailable("openpyxl not installed") from exc
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet and sheet not in wb.sheetnames:
            raise KeyError("没有这个 sheet。")
        ws = wb[sheet] if sheet else wb.active
        rows = []
        truncated = len(wb.sheetnames) > MAX_SHEET_NAMES
        for row in ws.iter_rows(values_only=True):
            if len(rows) >= max_rows:
                break
            if len(row) > MAX_SHEET_COLS:
                truncated = True
            cells = []
            for value in row[:MAX_SHEET_COLS]:
                cell, cut = judged_cell_value(value)
                truncated = truncated or cut
                cells.append(cell)
            rows.append(cells)
        return {"sheet": ws.title,
                "sheets": list(wb.sheetnames)[:MAX_SHEET_NAMES],
                "rows": rows, "truncated": truncated}
    finally:
        wb.close()


def read_xlsx_sheets(body: bytes) -> dict:
    """Raw XLSX sheets for job surfaces (single openpyxl parse authority).

    Returns ``{"active_index": int, "sheets": [(title, rows), ...]}``
    with cell values unconverted and no row/col caps (the calling job
    caps file count); parse errors propagate for the caller to record
    per file. Never writes the workbook.
    """
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(body), read_only=True, data_only=True)
    try:
        return {
            "active_index": wb.index(wb.active) if wb.active else 0,
            "sheets": [
                (ws.title,
                 [list(row) for row in ws.iter_rows(values_only=True)])
                for ws in wb.worksheets
            ],
        }
    finally:
        wb.close()


def _pptx_shape_text(shape: Any, blocks: List[str]) -> None:
    """Collect text-frame paragraphs and table rows, recursing into groups."""
    if getattr(shape, "shape_type", None) is not None and hasattr(shape, "shapes"):
        try:
            for child in shape.shapes:
                _pptx_shape_text(child, blocks)
            return
        except Exception:
            pass
    if getattr(shape, "has_table", False):
        for row in shape.table.rows:
            cells = [" ".join(cell.text.split()) for cell in row.cells]
            if any(cells):
                blocks.append("| " + " | ".join(cells) + " |")
        return
    if getattr(shape, "has_text_frame", False):
        for paragraph in shape.text_frame.paragraphs:
            text = "".join(run.text for run in paragraph.runs).strip()
            if text:
                blocks.append(text)


def _extract_pptx(
    source: ExtractionSource, limits: ExtractionLimits, allow_low_quality: bool = False
) -> ExtractedDocument:
    _zip_is_safe(source, limits, "PPTX")
    try:
        from pptx import Presentation
    except ImportError as exc:  # pragma: no cover - declaration is mandatory
        raise CorruptedDocument(
            f"PPTX 解析器未安装（python-pptx）：{exc}；"
            "请执行 pip install python-pptx"
        ) from exc
    try:
        presentation = Presentation(_parser_source(source))
        slides = list(presentation.slides)
    except Exception as exc:
        raise CorruptedDocument(
            f"PPTX 文件损坏或格式不合法，无法解析：{exc}；"
            "旧版 .ppt 请先另存为 .pptx"
        ) from exc
    if not slides:
        raise EmptyDocument("PPTX 没有任何幻灯片")
    if len(slides) > limits.max_slides:
        raise TooManyPages(
            f"PPTX 页数超过上限：{len(slides)} 页，最多 {limits.max_slides} 页；"
            "请拆分后再上传"
        )

    pages: List[Tuple[int, str]] = []
    title: Optional[str] = None
    for index, slide in enumerate(slides, start=1):
        blocks: List[str] = []
        for shape in slide.shapes:
            _pptx_shape_text(shape, blocks)
        if title is None:
            slide_title = getattr(slide.shapes, "title", None)
            if slide_title is not None and slide_title.has_text_frame:
                title = slide_title.text.strip() or None
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                blocks.append(f"讲者备注：{notes}")
        pages.append((index, "\n".join(blocks)))

    body = "\n\n".join(
        f"# 第 {index} 页\n{text}" if text.strip() else f"# 第 {index} 页"
        for index, text in pages
    ).strip()
    if not any(text.strip() for _, text in pages):
        raise EmptyDocument("PPTX 文件未提取到任何正文文本")
    _check_chars(body, limits)
    quality = _quality_or_raise(body, limits, allow_low_quality)
    return ExtractedDocument(
        text=body,
        file_type="pptx",
        pages=pages,
        title=title,
        page_count=len(slides),
        metadata={"parser": "python-pptx", "slides": len(slides)},
        quality=quality,
    )


def _odf_local(element: Any) -> str:
    qname = getattr(element, "qname", (None, ""))
    return qname[1] or ""


def _odf_attr(element: Any, local_name: str) -> Optional[str]:
    """odfpy attributes is a dict keyed by (namespace-uri, local) tuples."""
    attrs = getattr(element, "attributes", None) or {}
    for attr_name, attr_value in attrs.items():
        if isinstance(attr_name, tuple) and attr_name[1] == local_name:
            return str(attr_value)
    return None


def _odf_table_lines(table: Any, limits: ExtractionLimits) -> List[str]:
    lines: List[str] = []
    rows = 0
    for row in table.childNodes:
        if _odf_local(row) != "table-row":
            continue
        cells: List[str] = []
        for cell in row.childNodes:
            if _odf_local(cell) not in {"table-cell", "covered-table-cell"}:
                continue
            text = " ".join(str(cell).split())
            repeat = 1
            repeated = _odf_attr(cell, "number-columns-repeated")
            if repeated is not None:
                try:
                    repeat = max(1, min(int(repeated), 10))
                except (TypeError, ValueError):
                    repeat = 1
            cells.extend([text] * repeat)
            if len(cells) >= limits.max_spreadsheet_cols:
                break
        cells = cells[: limits.max_spreadsheet_cols]
        while cells and not cells[-1]:
            cells.pop()
        if not any(cells):
            continue
        rows += 1
        if rows > limits.max_spreadsheet_rows:
            lines.append("…（行数超过上限，后续行未索引）")
            break
        lines.append(" | ".join(cells))
    return lines


def _odf_walk(element: Any, blocks: List[str], limits: ExtractionLimits) -> None:
    for child in element.childNodes:
        local = _odf_local(child)
        if local == "h":
            text = " ".join(str(child).split())
            if text:
                level = 1
                outline = _odf_attr(child, "outline-level")
                if outline is not None:
                    try:
                        level = max(1, min(int(outline), 6))
                    except (TypeError, ValueError):
                        level = 1
                blocks.append(f"{'#' * level} {text}")
        elif local == "p":
            text = " ".join(str(child).split())
            if text:
                blocks.append(text)
        elif local == "list":
            for item in child.childNodes:
                if _odf_local(item) == "list-item":
                    text = " ".join(str(item).split())
                    if text:
                        blocks.append(f"- {text}")
        elif local == "table":
            name = _odf_attr(child, "name") or ""
            if name:
                blocks.append(f"# 工作表：{name}")
            table_lines = _odf_table_lines(child, limits)
            if table_lines:
                blocks.append("\n".join(table_lines))
        elif local == "page":  # ODP slide
            page_blocks: List[str] = []
            _odf_walk(child, page_blocks, limits)
            blocks.extend(page_blocks)
        elif getattr(child, "childNodes", None):
            _odf_walk(child, blocks, limits)


def _extract_odf(
    source: ExtractionSource,
    suffix: str,
    limits: ExtractionLimits,
    allow_low_quality: bool = False,
) -> ExtractedDocument:
    label = suffix.lstrip(".").upper()
    _zip_is_safe(source, limits, label)
    try:
        from odf.opendocument import load as odf_load
    except ImportError as exc:  # pragma: no cover - declaration is mandatory
        raise CorruptedDocument(
            f"ODF 解析器未安装（odfpy）：{exc}；请执行 pip install odfpy"
        ) from exc
    try:
        document = odf_load(_parser_source(source))
    except Exception as exc:
        raise CorruptedDocument(
            f"{label} 文件损坏或格式不合法，无法解析：{exc}"
        ) from exc

    blocks: List[str] = []
    # body holds office:text / office:spreadsheet / office:presentation
    # depending on flavour; the walker recurses through the wrapper.
    _odf_walk(document.body, blocks, limits)
    body = "\n\n".join(blocks).strip()
    if not body:
        raise EmptyDocument(f"{label} 文件未提取到任何正文文本")
    _check_chars(body, limits)
    quality = _quality_or_raise(body, limits, allow_low_quality)
    title = next(
        (b.lstrip("# ").strip() for b in blocks if b.startswith("# ")), None
    )
    return ExtractedDocument(
        text=body,
        file_type=suffix.lstrip("."),
        title=title,
        metadata={"parser": "odfpy"},
        quality=quality,
    )


def _extract_csv(
    source: ExtractionSource, limits: ExtractionLimits, allow_low_quality: bool = False
) -> ExtractedDocument:
    try:
        text = decode_text_bytes(_read_source_bytes(source, limits.max_file_bytes))
    except TextDecodeError as exc:
        raise EmptyDocument(
            f"CSV 编码无法识别：{exc}；请另存为 UTF-8 后重新上传"
        ) from exc
    if not text.strip():
        raise EmptyDocument("文件未包含任何正文文本")
    _check_chars(text, limits)
    quality = _quality_or_raise(text, limits, allow_low_quality)
    return ExtractedDocument(
        text=text, file_type="csv", metadata={"parser": "text-decode"},
        quality=quality,
    )


# ---------------------------------------------------------------------------
# Mail (.eml stdlib email / .msg olefile) with attachment recursion
# ---------------------------------------------------------------------------


def _attachment_sections(
    attachments: List[Tuple[str, bytes]],
    limits: ExtractionLimits,
    allow_low_quality: bool,
    depth: int,
) -> Tuple[List[str], List[Dict[str, Any]]]:
    """Extract attachment text through this same exit, with hard caps.

    A failed/unsupported/over-cap attachment is a visible note line plus a
    metadata record -- never silently dropped, never fatal to the mail body
    that did parse (fail-closed about *claiming* it was indexed).
    """
    sections: List[str] = []
    records: List[Dict[str, Any]] = []
    total_bytes = 0
    limits = _judged_caps(limits)
    allow_low_quality = allow_low_quality is True
    if type(depth) is not int or depth < 0:
        depth = 0
    # filetype-check: judged rows; garbage name/data is a
    # visible failed record, never a crash or secret ride.
    for index, (judged_name, judged_data) in enumerate(
            attachment_rows_or_empty(attachments)):
        name = judged_name if judged_name is not None else "附件"
        data = judged_data if judged_data is not None else b""
        record: Dict[str, Any] = {"name": name, "bytes": len(data)}
        records.append(record)
        if judged_name is None or judged_data is None:
            record["status"] = "extraction_failed"
            record["error"] = "附件形状无效"
            sections.append(f"# 附件：{name}\n（附件形状无效，未索引）")
            continue
        if index >= limits.max_email_attachments:
            record["status"] = "skipped_attachment_cap"
            sections.append(
                f"# 附件：{name}\n（附件数超过上限 "
                f"{limits.max_email_attachments}，未索引）"
            )
            continue
        total_bytes += len(data)
        if total_bytes > limits.max_attachment_total_bytes:
            record["status"] = "skipped_total_size_cap"
            sections.append(f"# 附件：{name}\n（附件总量超过上限，未索引）")
            continue
        suffix = _suffix_of(name)
        if not data:
            record["status"] = "listed_empty_or_oversized"
            sections.append(
                f"# 附件：{name}\n（附件为空或超过总量上限，未索引正文）"
            )
            continue
        if suffix in _IMAGE_SUFFIXES:
            record["status"] = "listed_image_no_ocr"
            sections.append(
                f"# 附件：{name}\n（图片附件 {len(data)} 字节，未做 OCR，未索引正文）"
            )
            continue
        if suffix not in SUPPORTED_SUFFIXES:
            record["status"] = "listed_unsupported"
            sections.append(
                f"# 附件：{name}\n（不支持的附件类型 {suffix or '未知后缀'}，"
                f"{len(data)} 字节，未索引正文）"
            )
            continue
        if suffix in _EMAIL_SUFFIXES and depth >= limits.max_email_depth:
            record["status"] = "skipped_depth_cap"
            sections.append(
                f"# 附件：{name}\n（嵌套邮件深度超过上限 "
                f"{limits.max_email_depth}，未索引）"
            )
            continue
        try:
            if suffix in _EMAIL_SUFFIXES:
                extracted = _extract_email(
                    data, suffix, limits, allow_low_quality, depth=depth + 1
                )
            else:
                extracted = extract_document(
                    data, name, limits=limits,
                    allow_low_quality=allow_low_quality,
                )
        except ExtractionError as exc:
            # filetype-check: bounded judged message only.
            from src.common.filetype_value import error_shape_or_default
            message = error_shape_or_default(str(exc), exc.code,
                                             exc.http_status)[0]
            record["status"] = "extraction_failed"
            record["error"] = message
            sections.append(f"# 附件：{name}\n（附件解析失败，未索引：{message}）")
            continue
        except Exception as exc:  # noqa: BLE001 - visible note, not a 500
            record["status"] = "extraction_failed"
            record["error"] = type(exc).__name__
            sections.append(f"# 附件：{name}\n（附件解析失败，未索引）")
            continue
        record["status"] = "extracted"
        record["file_type"] = extracted.file_type
        sections.append(f"# 附件：{name}\n{extracted.text}")
    return sections, records


def _mail_document(
    *,
    file_type: str,
    parser: str,
    headers: List[Tuple[str, str]],
    body_text: str,
    attachments: List[Tuple[str, bytes]],
    limits: ExtractionLimits,
    allow_low_quality: bool,
    depth: int,
) -> ExtractedDocument:
    subject = next((v for k, v in headers if k == "主题"), None)
    blocks: List[str] = []
    header_lines = [f"{key}：{value}" for key, value in headers if value]
    if header_lines:
        blocks.append("\n".join(header_lines))
    if body_text.strip():
        blocks.append(body_text.strip())
    sections, records = _attachment_sections(
        attachments, limits, allow_low_quality, depth
    )
    blocks.extend(sections)
    body = "\n\n".join(blocks).strip()
    if not body:
        raise EmptyDocument("邮件未提取到任何正文文本")
    _check_chars(body, limits)
    quality = _quality_or_raise(body, limits, allow_low_quality)
    return ExtractedDocument(
        text=body,
        file_type=file_type,
        title=subject,
        metadata={
            "parser": parser,
            "attachments": records,
            "attachment_count": len(records),
        },
        quality=quality,
    )


def _html_to_text(raw: str) -> str:
    # 邮件 HTML 正文先经 nh3 单出口清洗（html_sanitize，be-add2
    # 分片 A：script/style/iframe 子树、事件属性、javascript: URI
    # 先剥），再收敛到 html_text 单出口提取文本。清洗/提取失败
    # 返回空（邮件面既有契约：无正文走 EmptyDocument），不回落
    # 未清洗原文。
    from src.common.html_sanitize import (
        HtmlSanitizeError,
        clean_html_document,
    )

    try:
        return extract_html_text(clean_html_document(raw)).text
    except (HtmlTextError, HtmlSanitizeError):
        return ""


def _extract_eml(
    source: ExtractionSource,
    limits: ExtractionLimits,
    allow_low_quality: bool,
    depth: int,
) -> ExtractedDocument:
    import email
    from email import policy

    raw = _read_source_bytes(source, limits.max_file_bytes)
    try:
        message = email.message_from_bytes(raw, policy=policy.default)
    except Exception as exc:
        raise CorruptedDocument(f"EML 文件损坏或格式不合法，无法解析：{exc}") from exc

    def header(name: str) -> str:
        value = message.get(name)
        return " ".join(str(value).split()) if value is not None else ""

    headers = [
        ("主题", header("Subject")),
        ("发件人", header("From")),
        ("收件人", header("To")),
        ("抄送", header("Cc")),
        ("日期", header("Date")),
    ]
    body_text = ""
    body_part = message.get_body(preferencelist=("plain", "html"))
    if body_part is not None:
        try:
            content = body_part.get_content()
        except Exception:
            content = ""
        if isinstance(content, str):
            body_text = (
                _html_to_text(content)
                if body_part.get_content_type() == "text/html"
                else content
            )
    if not any(value for _, value in headers) and not body_text.strip():
        raise CorruptedDocument("EML 文件缺少邮件头与正文，无法解析")

    attachments: List[Tuple[str, bytes]] = []
    for part in message.iter_attachments():
        name = part.get_filename() or "attachment"
        if part.get_content_type() == "message/rfc822":
            nested = part.get_content()
            data = nested.as_bytes() if hasattr(nested, "as_bytes") else b""
            if not name.lower().endswith(".eml"):
                name = f"{name}.eml"
            attachments.append((name, data))
            continue
        try:
            data = part.get_payload(decode=True) or b""
        except Exception:
            data = b""
        attachments.append((name, data))

    return _mail_document(
        file_type="eml",
        parser="stdlib-email",
        headers=headers,
        body_text=body_text,
        attachments=attachments,
        limits=limits,
        allow_low_quality=allow_low_quality,
        depth=depth,
    )


#: MAPI property ids read from a .msg container (MS-OXMSG): subject, plain
#: body, sender name/address, display to/cc, submit time, HTML body.
_MSG_TEXT_PROPS = {
    "0037": "主题",
    "0C1A": "发件人",
    "0C1F": "发件人邮箱",
    "0E04": "收件人",
    "0E03": "抄送",
}


def _msg_stream_text(data: bytes, type_code: str) -> str:
    if type_code == "001F":  # PT_UNICODE, NUL-terminated
        text = data.decode("utf-16-le", errors="replace")
        return text.split("\x00", 1)[0].strip()
    # PT_STRING8: codepage is message-defined; the shared decode authority
    # (charset-normalizer) beats guessing cp1252 for Chinese Outlook mail.
    try:
        return decode_text_bytes(data).strip("\x00").strip()
    except TextDecodeError:
        return data.decode("cp1252", errors="replace").strip("\x00").strip()


def _extract_msg(
    source: ExtractionSource,
    limits: ExtractionLimits,
    allow_low_quality: bool,
    depth: int,
) -> ExtractedDocument:
    try:
        import olefile
    except ImportError as exc:  # pragma: no cover - declaration is mandatory
        raise CorruptedDocument(
            f"MSG 解析器未安装（olefile）：{exc}；请执行 pip install olefile"
        ) from exc
    data = _read_source_bytes(source, limits.max_file_bytes)
    if not olefile.isOleFile(io.BytesIO(data)):
        raise CorruptedDocument("MSG 文件损坏（不是有效的 Outlook OLE 容器）")
    try:
        ole = olefile.OleFileIO(io.BytesIO(data))
    except Exception as exc:
        raise CorruptedDocument(f"MSG 文件损坏或格式不合法，无法解析：{exc}") from exc

    try:
        stream_paths = [tuple(p) for p in ole.listdir(streams=True, storages=True)]

        def read_stream(path: Tuple[str, ...], cap: int) -> Optional[bytes]:
            if not ole.exists(list(path)):
                return None
            if ole.get_size(list(path)) > cap:
                raise FileTooLarge(
                    f"MSG 内嵌流 {'/'.join(path)} 过大，已拒绝解析"
                )
            data = ole.openstream(list(path)).read(cap + 1)
            if len(data) > cap:
                raise FileTooLarge(
                    f"MSG 内嵌流 {'/'.join(path)} 过大，已拒绝解析"
                )
            return data

        headers: Dict[str, str] = {}
        body_text = ""
        html_body = ""
        for path in stream_paths:
            if len(path) != 1:
                continue
            match = re.fullmatch(
                r"__substg1\.0_([0-9A-Fa-f]{4})([0-9A-Fa-f]{4})", path[0]
            )
            if not match:
                continue
            prop_id, type_code = match.group(1).upper(), match.group(2).upper()
            if prop_id in _MSG_TEXT_PROPS and type_code in {"001F", "001E"}:
                raw = read_stream(path, 1024 * 1024) or b""
                value = _msg_stream_text(raw, type_code)
                if value:
                    headers[_MSG_TEXT_PROPS[prop_id]] = value
            elif prop_id == "1000" and type_code in {"001F", "001E"}:
                raw = read_stream(path, limits.max_extracted_chars * 4) or b""
                body_text = _msg_stream_text(raw, type_code)
            elif prop_id == "1013" and type_code == "0102":
                raw = read_stream(path, limits.max_extracted_chars * 4) or b""
                try:
                    html_body = decode_text_bytes(raw)
                except TextDecodeError:
                    html_body = raw.decode("utf-8", errors="replace")
        if not body_text.strip() and html_body.strip():
            body_text = _html_to_text(html_body)
        if not headers and not body_text.strip():
            raise CorruptedDocument("MSG 文件缺少主题/发件人与正文，无法解析")

        attachments: List[Tuple[str, bytes]] = []
        attach_storages = sorted(
            {p[0] for p in stream_paths
             if len(p) > 1 and p[0].startswith("__attach_version1.0_")}
        )
        for storage in attach_storages:
            name = ""
            payload: Optional[bytes] = None
            for path in stream_paths:
                if len(path) != 2 or path[0] != storage:
                    continue
                match = re.fullmatch(
                    r"__substg1\.0_([0-9A-Fa-f]{4})([0-9A-Fa-f]{4})", path[1]
                )
                if not match:
                    continue
                prop_id, type_code = match.group(1).upper(), match.group(2).upper()
                if prop_id in {"3704", "3707"} and type_code in {"001F", "001E"}:
                    raw = read_stream(path, 64 * 1024) or b""
                    name = _msg_stream_text(raw, type_code) or name
                elif prop_id == "3701" and type_code == "0102":
                    # Over-cap attachment payloads are listed, not inflated:
                    # read at most cap+1 via the size check in read_stream is
                    # fatal, so gate on declared size here instead.
                    if ole.get_size(list(path)) > limits.max_attachment_total_bytes:
                        payload = b""
                        name = name or "attachment"
                        attachments.append((name, payload))
                        payload = None
                        break
                    payload = ole.openstream(list(path)).read(
                        limits.max_attachment_total_bytes + 1)
                    if len(payload) > limits.max_attachment_total_bytes:
                        payload = b""
                        name = name or "attachment"
            else:
                if payload is not None:
                    attachments.append((name or "attachment", payload))
    finally:
        ole.close()

    ordered_headers = [
        (key, headers.get(key, ""))
        for key in ("主题", "发件人", "发件人邮箱", "收件人", "抄送")
    ]
    return _mail_document(
        file_type="msg",
        parser="olefile",
        headers=ordered_headers,
        body_text=body_text,
        attachments=attachments,
        limits=limits,
        allow_low_quality=allow_low_quality,
        depth=depth,
    )


def _extract_email(
    source: ExtractionSource,
    suffix: str,
    limits: ExtractionLimits,
    allow_low_quality: bool = False,
    *,
    depth: int = 0,
) -> ExtractedDocument:
    if suffix == ".eml":
        return _extract_eml(source, limits, allow_low_quality, depth)
    return _extract_msg(source, limits, allow_low_quality, depth)
