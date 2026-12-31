"""SVG summary single exit, backed by svgelements + lxml gate.

svgelements (MIT, already declared) is the SVG parsing authority
(``src/documents/svg_job.py``); the existing single exit
``src.common.xml_parse`` (lxml, BSD-3-Clause, hardened:
DOCTYPE/entity rejected fail-closed) gates first so entity
attacks never reach the domain parser. This module only exposes
that parse as a daily entry (wiring91): paste SVG, learn its
shape/text/image/link counts and viewBox presence. Titles, text
content and hrefs never echo, so a pasted graphic cannot leak
its contents back. Empty SVG, non-svg root, non-str/oversized
-> None.
"""
from __future__ import annotations

import io
from typing import Any, Optional

from src.common.xml_parse import XmlParseError, parse_xml

__all__ = ["summarize_svg"]

MAX_CHARS = 1_000_000


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def summarize_svg(value: object) -> Optional[dict[str, Any]]:
    """Shape/text/image/link counts of pasted SVG, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        root = parse_xml(value)
    except XmlParseError:
        return None
    if _local(root.tag) != "svg":
        return None
    from svgelements import SVG, Image, Shape, Text

    shapes = texts = images = links = 0
    try:
        elements = SVG.parse(io.BytesIO(value.encode("utf-8")))
        for elem in elements.elements():
            if isinstance(elem, Shape):
                shapes += 1
            elif isinstance(elem, Text):
                texts += 1
            elif isinstance(elem, Image):
                images += 1
            if elem.values.get("tag") == "a":
                links += 1
    except Exception:
        return None
    if not (shapes or texts or images):
        return None
    return {
        "shape_count": shapes,
        "text_count": texts,
        "image_count": images,
        "link_count": links,
        "has_viewbox": bool(root.get("viewBox")),
    }
