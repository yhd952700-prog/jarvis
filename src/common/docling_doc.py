"""Docling single exit (Hughes 2026-12-30 voice/doc/obs/sandbox batch).

docling-slim 2.159.2 (MIT, Copyright The Docling Contributors;
LICENSE original read in wheel dist-info) is the sole authority for
Docling access in Jarvis. Callers must not import docling elsewhere.
Only the slim base is taken: no torch/OCR/model extras, no pandas
blow-up beyond what docling-core already declares. MarkItDown stays
the sole document-to-Markdown conversion authority; this exit only
validates a DoclingDocument JSON payload and renders it to Markdown,
so no second conversion authority is created. Full PDF/OCR pipeline
needs the standard extras and is not done in this batch (owed).
"""
from __future__ import annotations

from typing import Any, Dict, Optional

__all__ = ["docling_markdown"]


def docling_markdown(payload: str) -> Optional[Dict[str, Any]]:
    try:
        from importlib.metadata import version

        from docling_core.types.doc import DoclingDocument

        ver = version("docling-slim")
    except Exception:
        return None
    try:
        doc = DoclingDocument.model_validate_json(payload)
    except Exception:
        return None
    return {
        "provider": "docling-slim",
        "sdk_version": ver,
        "name": doc.name,
        "markdown": doc.export_to_markdown(),
        "note": "slim base only; PDF/OCR standard extras not taken, "
                "MarkItDown stays sole conversion authority",
    }
