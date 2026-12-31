"""Real job: convert a folder of documents to Markdown deliverables.

This is wiring, not a new parser. Extraction goes through the single
authority ``src.knowledge.extractors.extract_document``, which directly
uses mature libraries: python-docx (MIT), openpyxl (MIT), pypdf
(BSD-3-Clause), python-pptx (MIT), odfpy (Apache-2.0 elected),
Trafilatura (Apache-2.0). Licenses are declared in pyproject.toml and
NOTICE.md; no code is copied here.

The job writes one ``.md`` per converted file plus ``manifest.json``
with source/output SHA-256 so the owner can verify delivery byte for
byte. A file that fails extraction is recorded in the manifest with
its error; it never aborts the rest of the folder and never produces
a fake empty success.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict

from src.knowledge.extractors import ExtractionError, extract_document
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
SUPPORTED_SUFFIXES = {
    ".txt", ".md", ".pdf", ".docx", ".xlsx", ".pptx",
    ".odt", ".ods", ".odp", ".csv", ".eml", ".msg",
    ".html", ".htm",
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def convert_folder(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Convert every supported file in ``src_dir`` to Markdown in ``out_dir``.

    Returns the manifest dict (also written to ``out_dir/manifest.json``).
    Raises ValueError for a missing source folder or an output folder
    inside the source (which would re-ingest its own deliverables).
    """
    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    converted = failed = skipped = 0
    files = sorted(p for p in src.iterdir() if p.is_file())
    for path in files[:MAX_FILES]:
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
            skipped += 1
            entries.append({"source": path.name, "status": "skipped",
                            "error": "不支持的后缀"})
            continue
        if path.stat().st_size > MAX_BYTES:
            failed += 1
            entries.append({"source": path.name, "status": "failed",
                            "error": "ValueError: too large"})
            continue
        source_bytes = _read_bounded_bytes(path, MAX_BYTES)
        entry: Dict[str, Any] = {
            "source": path.name,
            "source_sha256": _sha256(source_bytes),
            "source_bytes": len(source_bytes),
        }
        try:
            doc = extract_document(source_bytes, path.name)
        except ExtractionError as exc:
            failed += 1
            entry.update(status="failed", error=str(exc))
            entries.append(entry)
            continue
        text = doc.text.strip()
        title = doc.title or path.stem
        if text.startswith("#"):
            body = f"{text}\n".encode("utf-8")
        else:
            body = f"# {title}\n\n{text}\n".encode("utf-8")
        out_name = path.stem + ".md"
        _atomic_write(out / out_name, body)
        converted += 1
        entry.update(
            status="converted",
            output=out_name,
            output_sha256=_sha256(body),
            output_bytes=len(body),
            chars=len(doc.text),
            file_type=doc.file_type,
        )
        entries.append(entry)

    manifest: Dict[str, Any] = {
        "job": "docs-convert",
        "source_dir": str(src),
        "output_dir": str(out),
        "converted": converted,
        "failed": failed,
        "skipped": skipped,
        "files": entries,
    }
    _atomic_write(
        out / "manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    return manifest
