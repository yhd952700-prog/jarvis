"""File-type dispatch shape judgement sole authority
(filetype-check 20261227).

Residual file-type surfaces trusted tampered shapes: the
extractor dispatch in ``knowledge/extractors.py`` crashed raw
on a container/evil filename or source, echoed an unbounded
unsupported suffix, trusted tampered ``ExtractionLimits``
(``max_file_bytes=inf`` opened the size cap, a string cap
crashed), passed ``allow_low_quality="false"`` through as
truthy, and mail-attachment rows crashed on a container name,
rode a 100k name into sections/records and echoed raw parse
errors; the knowledge image branch read the whole file
unbounded and echoed raw ``OSError`` paths, and
``TextExtractionError`` stringified a container message
(secret included) with garbage code/status riding to HTTP.
Garbage now fails closed: exact bounded filename/source,
factory-default caps for garbage limit fields, flags only
true ``True``, judged attachment rows, bounded image read.
Filename/exact-text judgement delegates to ``text_value``;
the TS file-type verdict core and the knowledge-d adapter
envelope are not redone.
"""
from __future__ import annotations

import math
import re
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Dict, List, Optional, Tuple

from .text_value import exact_text_or_none, filename_or_none

__all__ = [
    "attachment_rows_or_empty",
    "error_shape_or_default",
    "judged_limits_fields",
    "source_or_none",
    "suffix_or_empty",
]

_SUFFIX_RE = re.compile(r"^\.[a-z0-9]{1,16}$")
_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_PATH_TYPES = (Path, PosixPath, WindowsPath)

# field -> (kind, low, high); garbage reads the factory default
_LIMIT_FIELDS: Dict[str, Tuple[str, float, float]] = {
    "max_file_bytes": ("int", 1, 10 ** 12),
    "max_pdf_pages": ("int", 0, 10 ** 6),
    "max_uncompressed_bytes": ("int", 1, 10 ** 12),
    "max_pdf_stream_uncompressed_bytes": ("int", 1, 10 ** 12),
    "max_pdf_total_uncompressed_bytes": ("int", 1, 10 ** 12),
    "pdf_page_timeout_seconds": ("float", 0, 3600),
    "max_pdf_ocr_pages": ("int", 0, 10 ** 6),
    "max_extracted_chars": ("int", 1, 10 ** 12),
    "min_garbled_chars": ("int", 0, 10 ** 9),
    "max_garbled_ratio": ("float", 0, 1),
    "max_spreadsheet_rows": ("int", 0, 10 ** 9),
    "max_spreadsheet_cols": ("int", 0, 10 ** 6),
    "max_slides": ("int", 0, 10 ** 6),
    "max_email_attachments": ("int", 0, 10 ** 6),
    "max_email_depth": ("int", 0, 100),
    "max_attachment_total_bytes": ("int", 0, 10 ** 12),
}


def suffix_or_empty(filename: Any) -> str:
    """Judged suffix probe; garbage reads unknown, never echoes."""
    name = filename_or_none(filename)
    if name is None:
        return ""
    suffix = Path(name).suffix.lower()
    return suffix if _SUFFIX_RE.match(suffix) else ""


def source_or_none(source: Any) -> Any:
    """Exact extraction source: bytes/bytearray or a real path."""
    if type(source) in (bytes, bytearray):
        return bytes(source)
    if type(source) in _PATH_TYPES:
        text = exact_text_or_none(str(source), 4096)
        if text and not any(ord(ch) < 32 or ord(ch) == 127
                             for ch in text):
            return source
        return None
    text = exact_text_or_none(source, 4096)
    if text and not any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return Path(text)
    return None


def judged_limits_fields(
    limits: Any, defaults: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Judged limit fields, or None for a non-limits object.

    ``None`` limits read the defaults.  A limits-shaped object
    (exact field dict) keeps in-bounds exact values; a garbage
    field (inf/NaN/bool/string/negative) reads its factory
    default, so a tampered cap never opens or crashes.
    """
    if limits is None:
        return dict(defaults)
    try:
        raw = object.__getattribute__(limits, "__dict__")
    except Exception:  # noqa: BLE001 - garbage limits, fail closed
        return None
    if type(raw) is not dict or not set(_LIMIT_FIELDS) <= set(
            dict.keys(raw)):
        return None
    out: Dict[str, Any] = {}
    for field, (kind, low, high) in _LIMIT_FIELDS.items():
        value = dict.get(raw, field)
        if kind == "int":
            ok = type(value) is int and low <= value <= high
        else:
            ok = (type(value) in (int, float)
                  and math.isfinite(value) and low <= value <= high)
        out[field] = value if ok else defaults[field]
    return out


def attachment_rows_or_empty(
    attachments: Any,
) -> List[Tuple[Optional[str], Optional[bytes]]]:
    """Judged (name, data) rows; garbage parts read None."""
    if type(attachments) is not list:
        return []
    rows: List[Tuple[Optional[str], Optional[bytes]]] = []
    for row in list.__getitem__(attachments, slice(0, 10000)):
        if type(row) not in (tuple, list) or len(row) != 2:
            rows.append((None, None))
            continue
        name = filename_or_none(row[0])
        data = row[1]
        rows.append((name, bytes(data)
                     if type(data) in (bytes, bytearray) else None))
    return rows


def error_shape_or_default(
    message: Any, code: Any, status: Any
) -> Tuple[str, str, int]:
    """Judged extraction-error message/code/status."""
    text = exact_text_or_none(message, 4096)
    judged_code = exact_text_or_none(code, 64)
    if judged_code is None or not _CODE_RE.match(judged_code):
        judged_code = "extraction_failed"
    if type(status) is not int or not (400 <= status <= 599):
        status = 422
    return (text if text else "文件提取失败"), judged_code, status
