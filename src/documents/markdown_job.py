"""Real job: folder of Markdown notes to standalone HTML deliverables.

Wiring, not a new Markdown engine: rendering goes directly through
markdown-it-py (MIT, already declared in pyproject; no code copied,
no new dependency). Raw HTML in sources is escaped by the renderer
default, so a note cannot inject script into the deliverable. Files
convert in deterministic name order, each to ``<stem>.html`` (name
collisions de-duplicated with ``_2``). A file that is not valid
UTF-8 is recorded failed; it never aborts the batch and never fakes
content. Non-Markdown files are counted skipped. The manifest
records per-file source/output sha256 for verification.
"""
from __future__ import annotations

import hashlib
import html as _html
import json
from pathlib import Path
from typing import Any, Dict
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
_MD_SUFFIXES = {".md", ".markdown"}


def convert_markdown_folder(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Convert .md/.markdown files under ``src_dir`` to HTML in ``out_dir``."""
    from markdown_it import MarkdownIt

    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    md = MarkdownIt("commonmark", {"html": False})
    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries = []
    used_names: Dict[str, int] = {}
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() not in _MD_SUFFIXES:
            skipped += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
            text = raw.decode("utf-8-sig")
            body = md.render(text)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        stem = path.stem or "untitled"
        count = used_names.get(stem, 0) + 1
        used_names[stem] = count
        out_name = f"{stem}.html" if count == 1 else f"{stem}_{count}.html"
        page = (
            "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n"
            "<meta charset=\"utf-8\">\n"
            f"<title>{_html.escape(stem)}</title>\n</head>\n<body>\n"
            f"{body}</body>\n</html>\n"
        ).encode("utf-8")
        _atomic_write(out / out_name, page)
        converted += 1
        entries.append({
            "source": rel, "status": "converted", "output": out_name,
            "chars": len(text),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "output_sha256": hashlib.sha256(page).hexdigest(),
        })

    manifest: Dict[str, Any] = {
        "job": "markdown-html", "source_dir": str(src),
        "output_dir": str(out), "converted": converted,
        "failed": failed, "skipped": skipped, "entries": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
