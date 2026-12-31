"""Document-to-Markdown single exit, backed by Microsoft MarkItDown.

markitdown (MIT, Microsoft) is the sole authority for converting
caller-supplied documents (PDF/Word/PPT/HTML/CSV/JSON/text) to
Markdown in Jarvis. Callers must not hand-roll document parsing or
import markitdown elsewhere. Ingest route judgement stays in
src.common.ingest_value; this module is the real conversion it
judged. XLSX is not in this batch (pandas-heavy extra, owed).

Fail-closed shell around upstream pitfalls (probed 2026-12-30,
markitdown 0.1.10): without an explicit extension the sniffer
returns HTML unconverted, and garbage bytes named .pdf come back
as plain text instead of failing. So: bytes only (never a path or
URL), explicit format allowlist, magic bytes checked for
pdf/docx/pptx before the parser, plugins disabled, no cloud/Azure
route, size and output caps. Any failure returns None, never a
guessed conversion.
"""
from __future__ import annotations

import io
from typing import Optional

__all__ = ["convert_to_markdown", "MARKDOWN_FORMATS"]

MARKDOWN_FORMATS = ("pdf", "docx", "pptx", "html", "csv", "json",
                    "xml", "txt", "md")
_MAX_BYTES = 25_000_000
_MAX_OUTPUT = 2_000_000
_MAGIC = {
    "pdf": (b"%PDF-",),
    "docx": (b"PK\x03\x04",),
    "pptx": (b"PK\x03\x04",),
}


def convert_to_markdown(raw: object, fmt: object) -> Optional[str]:
    if type(raw) not in (bytes, bytearray) or not raw:
        return None
    if type(fmt) is not str or fmt not in MARKDOWN_FORMATS:
        return None
    data = bytes(raw)
    if len(data) > _MAX_BYTES:
        return None
    magic = _MAGIC.get(fmt)  # type: ignore[arg-type]
    if magic and not data.startswith(magic):
        return None
    from markitdown import MarkItDown

    try:
        result = MarkItDown(enable_plugins=False).convert_stream(
            io.BytesIO(data), file_extension="." + str(fmt))
    except Exception:
        return None
    text = getattr(result, "markdown", None)
    if type(text) is not str or not text.strip():
        return None
    return text[:_MAX_OUTPUT]
