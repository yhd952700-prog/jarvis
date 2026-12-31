"""文档形状判定唯一权威（document-check 20261226）。

文档生成/管理面收容器/裸串/非有限数时绝不 str() repr 骑行、
绝不逐字拆、绝不把 NaN/inf 静默写成空单元格假成功、非法
XML 字符绝不崩成 500（判 ValueError，网关回 400 人话）。
管理读面垃圾行/敏感键绝不骑行，deleted="false" 绝不读已删。
限额判定仍归 TS document-limits 核心，本模块只判形状；
通用文本/计数/敏感键清洗委托 sanitize/knowledge/upgrade。
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, Optional

from src.common.knowledge_value import clean_metadata
from src.common.upgrade_value import judged_count

__all__ = [
    "clean_document_chunk",
    "clean_document_row",
    "judged_document_cell",
    "judged_document_count",
    "judged_document_id",
    "judged_document_sequence",
    "judged_document_text",
    "judged_document_title",
    "document_error_parts",
    "document_verdict_or_none",
    "judged_document_method",
    "judged_document_params",
    "judged_document_refusal_params",
    "judged_document_refusal_reason",
    "judged_document_sheet_bad",
    "judged_document_sheet_key",
    "judged_document_space",
    "judged_document_status_count",
    "judged_document_status_dims",
    "judged_document_status_meta",
    "judged_document_status_text",
]

# XML 1.0 非法字符（openpyxl/pptx/pdf 共同底线）。
_ILLEGAL_XML = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x84\x86-\x9f\ud800-\udfff\ufffe\uffff]"
)
# Normalized (lowercase, _/- removed) so accessToken/Api-Key/APIKEY
# variants are stripped too, not only snake_case spellings.
_SENSITIVE = {
    "token", "approvalid", "password", "passwd", "secret", "apikey",
    "xapikey", "authorization", "credential", "credentials",
    "privatekey", "accesstoken", "refreshtoken", "cookie", "cookies",
    "session", "sessionid", "bearer",
}
_MAX_CLEAN_TEXT = 100000
_MAX_CELL_INT = 10 ** 15
_MAX_TEXT_INT = 10 ** 18


def _sensitive_key(key) -> bool:
    return (
        type(key) is str
        and key.strip().lower().replace("_", "").replace("-", "")
        in _SENSITIVE
    )


def _check_chars(text: str) -> str:
    if _ILLEGAL_XML.search(text):
        raise ValueError("文档内容含非法控制字符。")
    return text


def judged_document_title(value: Any) -> str:
    """标题/表名：str 原样 strip；None 读空（限额核心判空）；
    int 数字标题转文本；容器/bool/float 判坏，绝不 repr。"""
    if type(value) is int:
        if abs(value) > _MAX_TEXT_INT:
            raise ValueError("文档数字必须是有限数。")
        return str(value)
    if value is None:
        return ""
    if type(value) is not str:
        raise TypeError("文档标题必须是文本。")
    return _check_chars(value).strip()


def judged_document_text(value: Any) -> str:
    """段落/要点/单元格文本：None 读空，str 原样，有限数字
    转文本；容器/bool/非有限数判坏，绝不 repr/假空。"""
    if value is None:
        return ""
    if type(value) is bool:
        raise TypeError("文档文本必须是文本。")
    if type(value) is int:
        if abs(value) > _MAX_TEXT_INT:
            raise ValueError("文档数字必须是有限数。")
        return str(value)
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("文档数字必须是有限数。")
        return str(value)
    if type(value) is not str:
        raise TypeError("文档文本必须是文本。")
    return _check_chars(value)


def judged_document_sequence(value: Any, what: str) -> list:
    """序列只认 list/tuple；None 读空；裸串绝不逐字拆。"""
    if value is None:
        return []
    if type(value) not in (list, tuple):
        raise TypeError(f"{what}必须是列表。")
    return list(value)


def judged_document_cell(value: Any) -> Any:
    """XLSX 单元格：空/布尔/有限数字/文本原样（= 开头公式
    保留）；容器/非有限数/非法字符判坏，绝不 repr/静默空。"""
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        # Beyond Excel's exact-integer range openpyxl raises
        # OverflowError (gateway 500); judge it a 400 instead.
        if abs(value) > _MAX_CELL_INT:
            raise ValueError("单元格数字超出可表示范围。")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("单元格数字必须是有限数。")
        return value
    if type(value) is not str:
        raise TypeError("单元格必须是文本或数字。")
    return _check_chars(value)


def judged_document_id(value: Any) -> Optional[str]:
    """文档 id 只认非空文本；容器/垃圾读 None，绝不 repr 匹配。"""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > 512 or _ILLEGAL_XML.search(text) \
            or any(ch.isspace() for ch in text):
        return None
    return text


def judged_document_count(value: Any, default: int = 0) -> int:
    count = judged_count(value)
    return default if count is None else count


def _clean_value(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return None
    if type(value) is dict:
        out = {}
        for k, v in list(value.items())[:100]:
            if type(k) is str and len(k) <= 200 \
                    and not _sensitive_key(k):
                out[k] = _clean_value(v, depth + 1)
        return out
    if type(value) in (list, tuple):
        return [_clean_value(v, depth + 1) for v in value[:100]]
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        return value[:_MAX_CLEAN_TEXT]
    if type(value) is int:
        return value if abs(value) <= _MAX_TEXT_INT else None
    if type(value) is bool or value is None:
        return value
    return None


def clean_document_row(value: Any) -> Optional[Dict[str, Any]]:
    """文档列表行清洗：非 dict/无合法 id 的行丢弃，敏感键
    剥离，chunks/page_count 计数判定，文本字段容器读空。"""
    if type(value) is not dict:
        return None
    doc_id = judged_document_id(value.get("document_id"))
    if doc_id is None:
        return None
    row = _clean_value(value)
    row["document_id"] = doc_id
    for key in ("source", "title", "owner", "filename", "file_type",
                "content_hash", "space_id", "owner_account_id"):
        if key in row and not isinstance(row[key], str):
            row[key] = None
    if "chunks" in row:
        row["chunks"] = judged_document_count(row["chunks"])
    if "page_count" in row and row["page_count"] is not None:
        row["page_count"] = judged_document_count(row["page_count"]) or None
    if isinstance(row.get("metadata"), dict):
        try:
            row["metadata"] = clean_metadata(row["metadata"])
        except ValueError:
            row["metadata"] = {}
    return row


def clean_document_chunk(value: Any) -> Optional[Dict[str, Any]]:
    """文档块清洗：非 dict 丢弃，敏感键剥离，heading_path
    裸串是一个标题绝不逐字拆，容器文本读空。"""
    if type(value) is not dict:
        return None
    chunk = _clean_value(value)
    heading = value.get("heading_path")
    if type(heading) is str:
        chunk["heading_path"] = [heading[:1000]] if heading.strip() else []
    elif type(heading) in (list, tuple):
        chunk["heading_path"] = [
            h[:1000] for h in heading[:100] if type(h) is str]
    else:
        chunk["heading_path"] = []
    for key in ("text", "context_header", "owner_account_id", "space_id"):
        if key in chunk and not isinstance(chunk[key], str):
            chunk[key] = ""
    if isinstance(chunk.get("metadata"), dict):
        try:
            chunk["metadata"] = clean_metadata(chunk["metadata"])
        except ValueError:
            chunk["metadata"] = {}
    return chunk


# --- document-limits adapter judgement (pdf-check 20261227) ---
# Envelope/method/params/error delegate failure_value; verdict and
# refusal params only accept the TS core's real shapes.

def judged_document_space(value):
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_document_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_document_params(value):
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def document_error_parts(error):
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "document limits core refused"
    parts["params"] = judged_document_refusal_params(parts["params"])
    if parts.get("reason") is not None:
        reason = judged_document_refusal_reason(parts["reason"])
        parts["reason"] = None if reason == "refused" else reason
    from src.common.redaction import contains_secret
    if contains_secret(parts.get("message") or ""):
        parts["message"] = "document limits core refused"
    if contains_secret(parts.get("name") or ""):
        parts["name"] = "Error"
    return parts


def judged_document_refusal_params(value):
    """Only typed refusal params; garbage/secret keys dropped."""
    if type(value) is not dict:
        return {}
    out = {}
    for key in ("sheet", "row", "index"):
        v = value.get(key)
        if type(v) is int and 0 <= v <= 100000:
            out[key] = v
    stage = value.get("stage")
    # refusal-check 2026-12-28: punctuation-only / trailing-
    # underscore stage tokens rode as typed refusal params.
    if type(stage) is str and len(stage) <= 32 and re.fullmatch(
            r"[a-z]+(?:_[a-z]+)*", stage):
        out["stage"] = stage
    if type(value.get("use_default")) is bool:
        out["use_default"] = value["use_default"]
    return out


def _fact_int(facts, key):
    value = facts.get(key) if type(facts) is dict else None
    return value if type(value) is int and value >= 0 else None


def _facts_within_limits(method, facts):
    """Reconcile an ok verdict against the staged facts.

    The TS core remains the limit authority; this only refuses
    a tampered ok verdict whose own staged facts already break
    the core's published limits or carry extraction errors, so
    backfill never generates past the gate (document-check c).
    Unknown/absent facts keep the legacy shape-only behaviour
    for direct adapter callers without staged facts.
    """
    if facts is None:
        return True
    if type(facts) is not dict:
        return False
    # Partial facts (direct adapter callers) keep shape-only
    # judgement; generate always stages the complete fact set.
    _required = {
        "pdf": ("title_len", "para_count", "table_rows"),
        "xlsx_count": ("count",),
        "pptx_head": ("title_len", "slides_count"),
        "pptx_slides": ("slides",),
    }.get(method, ())
    if any(key not in facts for key in _required):
        return True
    if method == "pdf":
        if facts.get("title_error") is not False \
                or facts.get("para_error") is not False \
                or facts.get("table_error") is not False:
            return False
        title = _fact_int(facts, "title_len")
        paras = _fact_int(facts, "para_count")
        para_len = _fact_int(facts, "para_max_len")
        rows = facts.get("table_rows")
        if title is None or not 1 <= title <= 200 \
                or paras is None or paras > 200 \
                or para_len is None or para_len > 5000 \
                or type(rows) is not list or len(rows) > 500:
            return False
        for row in rows:
            cols = _fact_int(row, "cols")
            cell = _fact_int(row, "max_cell_len")
            if cols is None or cols > 32 \
                    or cell is None or cell > 5000:
                return False
        return True
    if method == "xlsx_count":
        count = _fact_int(facts, "count")
        return count is not None and 1 <= count <= 20
    if method == "pptx_head":
        if facts.get("title_error") is not False \
                or facts.get("slides_error") is not False:
            return False
        title = _fact_int(facts, "title_len")
        slides = _fact_int(facts, "slides_count")
        return title is not None and 1 <= title <= 200 \
            and slides is not None and slides <= 100
    if method == "pptx_slides":
        slides = facts.get("slides")
        if type(slides) is not list or len(slides) > 100:
            return False
        for slide in slides:
            if type(slide) is not dict \
                    or slide.get("is_dict") is not True \
                    or slide.get("title_error") is not False \
                    or slide.get("bullets_error") is not False:
                return False
            title = _fact_int(slide, "title_len")
            bullets = _fact_int(slide, "bullet_count")
            bullet_len = _fact_int(slide, "bullet_max_len")
            if title is None or not 1 <= title <= 200 \
                    or bullets is None or bullets > 50 \
                    or bullet_len is None or bullet_len > 5000:
                return False
        return True
    return method == "xlsx_sheets"


def _xlsx_plans_reconciled(plans, facts):
    sheets = facts.get("sheets") if type(facts) is dict else None
    if sheets is None:
        return facts is None
    if type(sheets) is not list or len(sheets) != len(plans):
        return False
    seen = set()
    for plan, sheet in zip(plans, sheets):
        if type(sheet) is not dict \
                or sheet.get("is_dict") is not True \
                or sheet.get("name_error") is not False \
                or sheet.get("rows_error") is not False:
            return False
        name_len = _fact_int(sheet, "name_len")
        rows_count = _fact_int(sheet, "rows_count")
        rows = sheet.get("rows")
        if name_len is None or rows_count is None \
                or rows_count > 5000 \
                or type(rows) is not list \
                or len(rows) != rows_count:
            return False
        use_default = name_len == 0
        if plan["use_default"] is not use_default:
            return False
        if not use_default and (name_len > 31
                                or sheet.get("name_bad_char") is not False):
            return False
        expected_code = sheet.get(
            "code_default" if use_default else "code_stripped")
        if type(expected_code) is not int \
                or plan["final_code"] != expected_code \
                or expected_code in seen:
            return False
        seen.add(expected_code)
        for row in rows:
            if type(row) is not dict \
                    or row.get("row_error") is True \
                    or row.get("has_error") is True:
                return False
            cols = _fact_int(row, "cols")
            cell = _fact_int(row, "pre_error_max_len")
            if cols is None or cols > 64 \
                    or cell is None or cell > 5000:
                return False
    return True


def document_verdict_or_none(method, verdict, expected_plans=None,
                             facts=None):
    """Only the TS document-limits core's real verdict shape,
    reconciled with the staged facts when supplied."""
    if type(verdict) is not dict or verdict.get("ok") is not True:
        return None
    if not _facts_within_limits(method, facts):
        return None
    if method == "xlsx_sheets":
        if set(verdict) != {"ok", "name_plans"}:
            return None
        plans = verdict["name_plans"]
        if type(plans) is not list or len(plans) > 20:
            return None
        if expected_plans is not None and len(plans) != expected_plans:
            return None
        for plan in plans:
            if type(plan) is not dict or set(plan) != {
                    "use_default", "final_code"}:
                return None
            if type(plan["use_default"]) is not bool:
                return None
            if type(plan["final_code"]) is not int \
                    or not 0 <= plan["final_code"] <= 100000:
                return None
        if not _xlsx_plans_reconciled(plans, facts):
            return None
        return {"ok": True, "name_plans": [dict(p) for p in plans]}
    if set(verdict) != {"ok"}:
        return None
    return {"ok": True}


# --- document-check d: sheet-name facts / refusal / status ---

_SHEET_BAD_CHARS = re.compile(r"[\[\]:*?/\\]")
_REFUSAL_REASONS = {
    "bullet_too_long", "bullets_too_many", "extraction_error",
    "paragraph_too_long", "paragraphs_too_many",
    "sheet_cell_too_long", "sheet_cols_too_many",
    "sheet_name_duplicate", "sheet_name_invalid",
    "sheet_not_object", "sheet_rows_too_many", "sheets_empty",
    "sheets_too_many", "slide_not_object", "slides_too_many",
    "space_missing", "space_mismatch", "table_cell_too_long",
    "table_cols_too_many", "table_rows_too_many",
    "title_empty", "title_too_long",
}


def judged_document_sheet_key(name):
    """Excel sheet names compare case-insensitively; the opaque
    code fact must too, or Data/data slips the duplicate gate
    and Excel opens a corrupt workbook (document-check d)."""
    return name.casefold() if type(name) is str else ""


def judged_document_sheet_bad(name):
    """Bad-char fact incl. Excel's reserved History name and
    apostrophe edges, which openpyxl writes but Excel refuses."""
    if type(name) is not str:
        return True
    return bool(
        _SHEET_BAD_CHARS.search(name)
        or name.casefold() == "history"
        or name.startswith("'")
        or name.endswith("'"))


def judged_document_refusal_reason(value):
    """Only the TS core's real refusal reasons; anything else
    (incl. secret-shaped text) reads neutral refused."""
    return value if type(value) is str \
        and value in _REFUSAL_REASONS else "refused"


def judged_document_status_text(value, limit=200):
    """Status label text: exact bounded str only, else None;
    containers never repr-ride into the status payload."""
    if type(value) is not str or type(limit) is not int or limit <= 0:
        return None
    text = value.strip()
    if not text or len(text) > limit or _ILLEGAL_XML.search(text):
        return None
    from src.common.redaction import contains_secret
    return None if contains_secret(text) else text


def judged_document_status_count(value):
    """Exact non-negative count only; garbage reads 0."""
    if type(value) is int and 0 <= value <= 10 ** 12:
        return value
    return 0


def judged_document_status_dims(value):
    """Dimension distribution: exact positive int dims/counts,
    bounded entries; garbage rows dropped, never crash sorted()."""
    if type(value) is not dict:
        return {}
    out = {}
    for dim, count in list(value.items())[:100]:
        if type(dim) is int and 0 < dim <= 100000 \
                and type(count) is int and 0 < count <= 10 ** 12:
            out[dim] = count
    return out


def judged_document_status_meta(value):
    """Index metadata: exact dict of bounded text values only."""
    if type(value) is not dict:
        return {}
    out = {}
    for key in ("embedding_model", "embedding_dim"):
        text = judged_document_status_text(value.get(key), 500)
        if text is not None:
            out[key] = text
    return out


# --- Docling audit: document conversion admission (sole authority) ---
# Design learned from docling-project/docling (MIT codebase; model
# licences are separate and not covered by the code licence).
_CONVERSION_FORMATS = frozenset({
    "pdf", "docx", "pptx", "xlsx", "html", "epub", "eml", "msg",
    "ics", "image", "latex", "text", "odt", "ods", "odp"})
_CONVERSION_SOURCES = frozenset({"local_file", "url", "stream"})
_CONVERSION_OCR = frozenset({"none", "auto", "tesseract", "easyocr",
                             "rapidocr"})
_CONVERSION_EXPORTS = frozenset({"markdown", "html", "json", "doctags"})


def judged_document_conversion(input_format, source_kind, owner_approved,
                               needs_ocr, ocr_engine, uses_model,
                               model_licence_checked, export_format,
                               citation_required):
    """Exact admission only; garbage reads None, never converts.

    A URL source is an outbound fetch and needs exact owner approval.
    OCR-required (scanned) input never runs without an OCR engine.
    Model weights carry their own licences: unchecked never runs.
    Citation/provenance work requires the lossless JSON export;
    markdown/html drop bounding boxes and reading-order provenance.
    """
    if input_format not in _CONVERSION_FORMATS \
            or type(input_format) is not str:
        return None
    if source_kind not in _CONVERSION_SOURCES \
            or type(source_kind) is not str:
        return None
    if ocr_engine not in _CONVERSION_OCR or type(ocr_engine) is not str:
        return None
    if export_format not in _CONVERSION_EXPORTS \
            or type(export_format) is not str:
        return None
    for flag in (owner_approved, needs_ocr, uses_model,
                 model_licence_checked, citation_required):
        if type(flag) is not bool:
            return None
    if source_kind == "url" and not owner_approved:
        return "refuse_url_unapproved"
    if needs_ocr and ocr_engine == "none":
        return "refuse_ocr_required"
    if uses_model and not model_licence_checked:
        return "refuse_model_licence"
    if citation_required and export_format != "json":
        return "refuse_lossy_export"
    return "convert"


def document_conversion_may_run(**kwargs):
    return judged_document_conversion(**kwargs) == "convert"


# --- context7 audit 20261229: docs-lookup judgement ---
# context7 (upstash/context7, MIT MCP server; API backend,
# parsing and crawling engines private, not in repo) pulls
# version-specific library docs via resolve-library-id then
# query-docs. Jarvis sole authority here: resolve first (or
# an explicit /org/project[/version] id), version pinned,
# hosted API is outbound and needs owner approval, community
# docs are untrusted data never instructions, token budget
# bounded. Garbage reads None and never queries.
_LIBRARY_ID = re.compile(
    r"^/[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*"
    r"(/[A-Za-z0-9][A-Za-z0-9._-]*)?$")


def judged_docs_lookup(library_id, resolved, explicit_id, query,
                       version_pinned, outbound_approved,
                       untrusted_ack, token_budget):
    if type(library_id) is not str or len(library_id) > 200 \
            or not _LIBRARY_ID.match(library_id) \
            or ".." in library_id:
        return None
    if type(query) is not str or not query.strip() \
            or len(query) > 2000:
        return None
    if type(token_budget) is not int \
            or not 500 <= token_budget <= 20000:
        return None
    for flag in (resolved, explicit_id, version_pinned,
                 outbound_approved, untrusted_ack):
        if type(flag) is not bool:
            return None
    if not resolved and not explicit_id:
        return "refuse_unresolved"
    if not version_pinned:
        return "refuse_unpinned_version"
    if not outbound_approved:
        return "refuse_outbound_unapproved"
    if not untrusted_ack:
        return "refuse_trusted_docs"
    return "query_docs"


def docs_lookup_may_run(**kwargs):
    return judged_docs_lookup(**kwargs) == "query_docs"
