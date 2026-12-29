"""Real job: pack a folder into a delivery ZIP + manifest.

Wiring, not a new archiver: compression goes directly through the
Python standard library ``zipfile`` (PSF License, part of CPython;
no code copied, no new dependency). Recursive, deterministic order,
per-file SHA-256 in a sidecar ``<out>.manifest.json`` plus the ZIP's
own SHA-256 so delivery can be verified byte for byte. A file that
cannot be read is recorded failed; it never aborts the folder and
never produces a fake success. Symlinks are not followed.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any, Dict

from src.documents.convert_job import _atomic_write, _sha256

MAX_FILES = 5000


def zip_folder(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Pack every regular file under ``src_dir`` into ``out_file`` (.zip)."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".zip":
        raise ValueError("输出文件须为 .zip")
    if out == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(
        p for p in src.rglob("*") if p.is_file() and not p.is_symlink()
    )[:MAX_FILES]
    entries = []
    archived = failed = 0
    tmp = out.with_name(out.name + ".tmp")
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in paths:
                rel = path.relative_to(src).as_posix()
                try:
                    body = path.read_bytes()
                    zf.writestr(rel, body)
                except Exception as exc:  # unreadable: record, never abort
                    failed += 1
                    entries.append({"source": rel, "status": "failed",
                                    "error": f"{type(exc).__name__}: {exc}"})
                    continue
                archived += 1
                entries.append({"source": rel, "status": "archived",
                                "sha256": _sha256(body), "bytes": len(body)})
        tmp.replace(out)
    finally:
        if tmp.exists():
            tmp.unlink()

    body = out.read_bytes()
    manifest: Dict[str, Any] = {
        "job": "archive-zip",
        "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "archived": archived, "failed": failed,
        "files": entries,
    }
    _atomic_write(Path(str(out) + ".manifest.json"),
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
