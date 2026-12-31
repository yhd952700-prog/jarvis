"""PaddleOCR status single exit (Hughes 2026-12-30 batch 11).

paddleocr 3.8.0 (Apache-2.0, LICENSE read from the official PyPI
wheel; wheel 147,595 bytes, 16 declared dependencies, core path
pulls paddlex[ocr-core] whose transitive tree is heavy) is the
multilingual OCR/document-parsing toolkit. It is a pinned dev
preset, not bundled or redistributed, and not a second OCR
authority: RapidOCR stays the sole shipped OCR exit, PaddleOCR
is only the documented fallback. The paddlex transitive tree
conflicts with the locked set, so it is never installed into the
shipped environment; it only runs when Hughes approves OCR of
his own/authorised documents. No telemetry/posthog/analytics
code was found in the shipped wheel's Python sources. This exit
only reports status via find_spec and package metadata: it never
imports paddleocr (importing it would load the paddlex stack),
never runs OCR, never reads a document, and never echoes
credentials.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.policy_value import installed_version_or_none, preset_status

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "paddleocr_status"]

PINNED_VERSION = "3.8.0"

PRESET_ARGS = (
    "pip",
    "install",
    f"paddleocr=={PINNED_VERSION}",
)


def _installed_version() -> Optional[str]:
    return installed_version_or_none("paddleocr", "paddleocr")


def paddleocr_status() -> Dict[str, Any]:
    return preset_status('paddleocr', PINNED_VERSION, 'Apache-2.0',
                         _installed_version(), PRESET_ARGS,
                         'runs_ocr', 'status only; dev-time OCR preset pinned, not bundled, RapidOCR stays sole shipped OCR authority, running OCR needs Hughes approval and own/authorised documents only')
