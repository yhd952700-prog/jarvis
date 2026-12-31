"""Real job: export a folder of EPUB books' metadata to one CSV.

Wiring, not a new parser: the EPUB container is opened directly via
the Python standard library ``zipfile`` (PSF License, CPython
bundled) and ``META-INF/container.xml`` plus the OPF package document
are parsed via the existing single exit
``src.common.xml_parse.parse_xml`` (lxml, BSD-3-Clause, already
declared, hardened: DOCTYPE/entities refused). No code copied, no
new dependency, no self-built EPUB/XML parser. Every book becomes
one CSV row (title/creator/language/identifier/publisher/date/
chapters/source); multiple creators join with ``; ``, chapters is
the spine itemref count. ``manifest.json`` beside the output records
per-file status and SHA-256. A bad zip or a book without a container
or OPF is recorded failed; it never aborts the folder and never
produces a fake row. Book body text is never exported. Local files
only, no network.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List

from src.common.xml_parse import parse_xml, local_name
from src.common.atomic_write import atomic_write_bytes as _atomic_write

MAX_FILES = 500
MAX_BOOKS = 100000
MAX_MEMBER_BYTES = 10 * 1024 * 1024
FIELDS = ["title", "creator", "language", "identifier", "publisher",
          "date", "chapters", "source"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path):
    """Stream-hash a source archive; never load it whole into memory."""
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size




def _texts(root: Any, name: str) -> List[str]:
    return [(el.text or "").strip() for el in root.iter()
            if local_name(el.tag) == name and (el.text or "").strip()]


def _member(zf: zipfile.ZipFile, name: str) -> bytes:
    """Read one container/OPF member, capped: a tiny EPUB must not
    decompress into an unbounded XML document (zip-bomb member)."""
    if zf.getinfo(name).file_size > MAX_MEMBER_BYTES:
        raise ValueError(f"epub member too large: {name}")
    return zf.read(name)


def _book(path: Path) -> Dict[str, Any]:
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        if "META-INF/container.xml" not in names:
            raise ValueError("epub has no META-INF/container.xml")
        container = parse_xml(_member(zf, "META-INF/container.xml"))
        opf_path = ""
        for el in container.iter():
            if local_name(el.tag) == "rootfile" and el.get("full-path"):
                opf_path = el.get("full-path")
                break
        if not opf_path or opf_path not in names:
            raise ValueError("epub container names no readable OPF")
        opf = parse_xml(_member(zf, opf_path))
    titles = _texts(opf, "title")
    if not titles:
        raise ValueError("epub OPF has no title")
    chapters = sum(1 for el in opf.iter() if local_name(el.tag) == "itemref")

    def first(name):
        return (_texts(opf, name) or [""])[0]
    return {
        "title": titles[0],
        "creator": "; ".join(_texts(opf, "creator")),
        "language": first("language"),
        "identifier": first("identifier"),
        "publisher": first("publisher"),
        "date": first("date"),
        "chapters": chapters,
    }


def export_epub_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every EPUB book in ``src_dir`` metadata to ``out_file``."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []
    records: List[Dict[str, Any]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".epub":
            skipped += 1
            continue
        source_sha256, source_bytes = _sha256_file(path)
        try:
            book = _book(path)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        if len(records) >= MAX_BOOKS:
            break
        converted += 1
        book["source"] = rel
        records.append(book)
        entries.append({"source": rel, "status": "converted",
                        "title": book["title"],
                        "source_sha256": source_sha256,
                        "source_bytes": source_bytes})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "epub-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "books": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
