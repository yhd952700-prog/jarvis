"""Real job: merge a folder of .txt/.md notes into one Markdown file.

Wiring, not a new text engine: decoding/encoding goes directly through
the Python standard library (PSF License, part of CPython; no code
copied, no new dependency). Files merge in deterministic name order,
each under a heading naming its source file, so nothing is silently
reordered or anonymised. A file that is not valid UTF-8 is recorded
failed; it never aborts the merge and never fakes content. Non-text
files are counted skipped. The manifest records per-file sha256 and
the output sha256 for verification.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict


from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes


MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
_TEXT_SUFFIXES = {".txt", ".md", ".markdown"}


def merge_texts(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Merge .txt/.md files under ``src_dir`` into ``out_file`` (.md)."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() not in {".md", ".markdown", ".txt"}:
        raise ValueError("输出文件须为 .md/.txt")
    if out == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    sections = []
    entries = []
    merged = failed = skipped = total_chars = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() not in _TEXT_SUFFIXES:
            skipped += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
            text = raw.decode("utf-8-sig")
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        merged += 1
        total_chars += len(text)
        sections.append(f"## {rel}\n\n{text.rstrip()}\n")
        entries.append({"source": rel, "status": "merged",
                        "chars": len(text),
                        "sha256": hashlib.sha256(raw).hexdigest()})

    body = "\n".join(sections).encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "text-merge", "source_dir": str(src), "output": str(out),
        "merged": merged, "failed": failed, "skipped": skipped,
        "total_chars": total_chars,
        "output_sha256": hashlib.sha256(body).hexdigest(),
        "files": entries,
    }
    _atomic_write(Path(str(out) + ".manifest.json"),
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
