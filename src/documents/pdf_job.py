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
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024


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


def split_pdfs(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Split every PDF in ``src_dir`` into single-page PDFs in ``out_dir``.

    Name order; outputs are ``<stem>_p001.pdf`` ... beside a
    ``manifest.json`` recording per-page SHA-256. A corrupt or
    encrypted PDF is recorded failed; it never aborts the folder
    and never produces a fake page.
    """
    from pypdf import PdfReader, PdfWriter

    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    split = failed = skipped = total_pages = 0
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
        if path.suffix.lower() != ".pdf":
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
            reader = PdfReader(io.BytesIO(source_bytes))
            if reader.is_encrypted:
                raise ValueError("加密 PDF 不拆分")
            pages = len(reader.pages)
            if pages == 0:
                raise ValueError("PDF 没有页面")
            outputs = []
            for index, page in enumerate(reader.pages, start=1):
                writer = PdfWriter()
                writer.add_page(page)
                buf = io.BytesIO()
                writer.write(buf)
                body = buf.getvalue()
                name = f"{path.stem}_p{index:03d}.pdf"
                _atomic_write(out / name, body)
                outputs.append({"output": name, "page": index,
                                "output_sha256": _sha256(body),
                                "output_bytes": len(body)})
        except Exception as exc:  # corrupt PDF: record, never abort folder
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        split += 1
        total_pages += pages
        entry.update(status="split", pages=pages, outputs=outputs)
        entries.append(entry)

    if split == 0:
        raise ValueError("没有可拆分的 PDF")
    manifest: Dict[str, Any] = {
        "job": "pdf-split",
        "source_dir": str(src), "output_dir": str(out),
        "split": split, "failed": failed, "skipped": skipped,
        "total_pages": total_pages,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest


def extract_pdfs_text(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Extract the text layer of every PDF in ``src_dir`` to ``<stem>.txt``.

    Name order; per-page text joined with a blank line, ``manifest.json``
    records pages/chars/SHA-256 per file. A corrupt or encrypted PDF is
    recorded failed; it never aborts the folder and never fakes text.
    Extraction goes directly through pypdf (BSD-3-Clause, declared in
    pyproject.toml; no code copied, no self-built PDF parser).
    """
    from pypdf import PdfReader

    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    extracted = failed = skipped = total_pages = total_chars = 0
    used_names = set()
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
        if path.suffix.lower() != ".pdf":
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
            reader = PdfReader(io.BytesIO(source_bytes))
            if reader.is_encrypted:
                raise ValueError("加密 PDF 不抽文本")
            pages = len(reader.pages)
            if pages == 0:
                raise ValueError("PDF 没有页面")
            text = "\n\n".join(
                (page.extract_text() or "") for page in reader.pages)
            if text and not text.endswith("\n"):
                text += "\n"
            body = text.encode("utf-8")
            name = f"{path.stem}.txt"
            n = 2
            while name in used_names:
                name = f"{path.stem}_{n}.txt"
                n += 1
            used_names.add(name)
            _atomic_write(out / name, body)
        except Exception as exc:  # corrupt PDF: record, never abort folder
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        extracted += 1
        total_pages += pages
        total_chars += len(text)
        entry.update(status="extracted", pages=pages, chars=len(text),
                     output=name, output_sha256=_sha256(body),
                     output_bytes=len(body))
        entries.append(entry)

    if extracted == 0:
        raise ValueError("没有可抽文本的 PDF")
    manifest: Dict[str, Any] = {
        "job": "pdf-extract",
        "source_dir": str(src), "output_dir": str(out),
        "extracted": extracted, "failed": failed, "skipped": skipped,
        "total_pages": total_pages, "total_chars": total_chars,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
