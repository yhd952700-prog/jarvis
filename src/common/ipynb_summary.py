"""Jupyter notebook summary single exit, backed by nbformat.

nbformat (BSD-3-Clause, locked 5.11.1) is the sole notebook
parsing/validation authority (see ``src/documents/ipynb_job.py``);
this module only exposes that parse as a daily entry
(patrol-entry-wiring17): paste .ipynb JSON, learn its shape.
Counts and flags only -- cell source, output text and metadata
values never echo, so a pasted notebook cannot leak them back.
Non-str/empty/oversized/invalid/zero-cell -> None fail-closed.
Missing library raises ImportError upstream (honest 503).
"""
from __future__ import annotations

import warnings
from typing import Any, Optional

__all__ = ["summarize_ipynb"]

MAX_CHARS = 100_000
MAX_CELLS = 5000
_TYPE_FIELD = {
    "code": "code_cell_count",
    "markdown": "markdown_cell_count",
    "raw": "raw_cell_count",
}


def summarize_ipynb(value: object) -> Optional[dict[str, Any]]:
    """Cell/output counts and flags of pasted .ipynb, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    import nbformat

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            nb = nbformat.reads(value, as_version=4)
            nbformat.validate(nb)
    except Exception:
        return None
    cells = list(nb.cells)
    if not cells or len(cells) > MAX_CELLS:
        return None
    result: dict[str, Any] = {
        "cell_count": len(cells),
        "code_cell_count": 0,
        "markdown_cell_count": 0,
        "raw_cell_count": 0,
        "other_cell_count": 0,
        "output_count": 0,
        "executed_code_count": 0,
    }
    for cell in cells:
        field = _TYPE_FIELD.get(cell.get("cell_type"),
                                "other_cell_count")
        result[field] += 1
        outputs = cell.get("outputs")
        if isinstance(outputs, list):
            result["output_count"] += len(outputs)
        if cell.get("cell_type") == "code" and isinstance(
                cell.get("execution_count"), int):
            result["executed_code_count"] += 1
    meta = nb.metadata
    result["has_kernelspec"] = isinstance(
        meta.get("kernelspec"), dict)
    result["has_language_info"] = isinstance(
        meta.get("language_info"), dict)
    result["nbformat"] = int(nb.nbformat)
    result["nbformat_minor"] = int(nb.nbformat_minor)
    return result
