"""Real job: merge a folder of PDFs into one deliverable PDF.

Wiring, not a new parser: merging goes directly through pypdf
(BSD-3-Clause, declared in pyproject.toml and NOTICE.md; no code
copied). Files merge in name order; ``manifest.json`` beside the
output records per-file pages and SHA-256 so delivery can be
verified byte for byte. A corrupt or encrypted PDF is recorded
failed; it never aborts the folder and never produces a fake page.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict

from src.documents.convert_job import _atomic_write, _sha256

MAX_FILES = 500


def merge_pdfs(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Merge every PDF in ``src_dir`` (name order) into ``out_file``."""
    from pypdf import PdfReader, PdfWriter

    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".pdf":
        raise ValueError("输出文件须为 .pdf")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    writer = PdfWriter()
    entries = []
    merged = failed = skipped = total_pages = 0
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
        if path.suffix.lower() != ".pdf":
            skipped += 1
            entries.append({"source": path.name, "status": "skipped",
                            "error": "不支持的后缀"})
            continue
        source_bytes = path.read_bytes()
        entry: Dict[str, Any] = {
            "source": path.name,
            "source_sha256": _sha256(source_bytes),
            "source_bytes": len(source_bytes),
        }
        try:
            reader = PdfReader(io.BytesIO(source_bytes))
            if reader.is_encrypted:
                raise ValueError("加密 PDF 不合并")
            pages = len(reader.pages)
            for page in reader.pages:
                writer.add_page(page)
        except Exception as exc:  # corrupt PDF: record, never abort folder
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        merged += 1
        total_pages += pages
        entry.update(status="merged", pages=pages)
        entries.append(entry)

    if merged == 0:
        raise ValueError("没有可合并的 PDF")
    buf = io.BytesIO()
    writer.write(buf)
    body = buf.getvalue()
    _atomic_write(out, body)

    manifest: Dict[str, Any] = {
        "job": "pdf-merge",
        "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "merged": merged, "failed": failed, "skipped": skipped,
        "total_pages": total_pages,
        "files": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
