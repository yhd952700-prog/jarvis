"""KML summary single exit, backed by lxml via xml_parse.

lxml (BSD-3-Clause, already declared) is the sole XML parsing
authority (``src.common.xml_parse``, hardened: DOCTYPE/entity
rejected fail-closed; see ``src/documents/kml_job.py``); this
module only exposes that parse as a daily entry (wiring87):
paste KML, learn its placemark/folder/coordinate counts. Only
counts and document presence return -- names, descriptions and
coordinates never echo, so a pasted map cannot leak its places
back. No placemarks, non-KML root, non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.xml_parse import XmlParseError, parse_xml

__all__ = ["summarize_kml"]

MAX_CHARS = 1_000_000
MAX_PLACEMARKS = 100_000


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def summarize_kml(value: object) -> Optional[dict[str, Any]]:
    """Placemark/folder/coordinate counts of pasted KML, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        root = parse_xml(value)
    except XmlParseError:
        return None
    if _local(root.tag) != "kml":
        return None
    placemarks = folders = coords = 0
    has_document = False
    for el in root.iter():
        name = _local(el.tag)
        if name == "Placemark":
            placemarks += 1
        elif name == "Folder":
            folders += 1
        elif name == "Document":
            has_document = True
        elif name == "coordinates":
            coords += len((el.text or "").split())
    if not placemarks or placemarks > MAX_PLACEMARKS:
        return None
    return {
        "placemark_count": placemarks,
        "coordinate_count": coords,
        "folder_count": folders,
        "has_document": has_document,
    }
