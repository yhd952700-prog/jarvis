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

import io
import json
import zipfile
from pathlib import Path
from typing import Any, Dict

from src.documents.convert_job import _atomic_write, _sha256
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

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
    archived = failed = total = 0
    # Build in memory, then land through the sole atomic authority
    # (convert_job._atomic_write): fsync + directory fsync, Windows
    # sharing-conflict replace retry, existing permissions preserved.
    # The hand-rolled temp+replace copy skipped fsync and silently
    # tightened an existing 0644 output to 0600.
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in paths:
            rel = path.relative_to(src).as_posix()
            try:
                size = path.stat().st_size
                if total + size > MAX_TOTAL_BYTES:
                    raise ValueError("total size limit")
                body = _read_bounded_bytes(path, MAX_TOTAL_BYTES - total)
                zf.writestr(rel, body)
            except Exception as exc:  # unreadable: record, never abort
                failed += 1
                entries.append({"source": rel, "status": "failed",
                                "error": f"{type(exc).__name__}: {exc}"})
                continue
            total += len(body)
            archived += 1
            entries.append({"source": rel, "status": "archived",
                            "sha256": _sha256(body), "bytes": len(body)})
    data = buffer.getvalue()
    _atomic_write(out, data)

    manifest: Dict[str, Any] = {
        "job": "archive-zip",
        "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(data), "output_bytes": len(data),
        "archived": archived, "failed": failed,
        "files": entries,
    }
    _atomic_write(Path(str(out) + ".manifest.json"),
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest


MAX_ENTRIES = 5000
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024


def unzip_archive(src_file: Any, out_dir: Any) -> Dict[str, Any]:
    """Safely extract ``src_file`` (.zip) into ``out_dir`` + manifest.

    Entries that would escape ``out_dir`` (``..`` / absolute paths) are
    blocked and recorded, never written. Directories are created;
    symlinks inside the archive are not recreated. Per-file SHA-256
    lands in ``out_dir/manifest.json``.
    """
    src = Path(src_file).resolve()
    out = Path(out_dir).resolve()
    if not src.is_file():
        raise ValueError(f"源压缩包不存在：{src}")
    if src.suffix.lower() != ".zip":
        raise ValueError("源文件须为 .zip")
    if out == src:
        raise ValueError("输出文件夹不能是压缩包本身")
    if not zipfile.is_zipfile(src):
        raise ValueError("源文件不是有效的 ZIP")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    extracted = blocked = failed = 0
    total = 0
    with zipfile.ZipFile(src) as zf:
        infos = zf.infolist()[:MAX_ENTRIES]
        for info in infos:
            name = info.filename
            if name.endswith("/"):
                continue
            target = (out / name).resolve()
            if out not in target.parents:
                blocked += 1
                entries.append({"source": name, "status": "blocked",
                                "error": "path escapes output folder"})
                continue
            if total + info.file_size > MAX_TOTAL_BYTES:
                blocked += 1
                entries.append({"source": name, "status": "blocked",
                                "error": "total size limit"})
                continue
            try:
                body = zf.read(info)
                target.parent.mkdir(parents=True, exist_ok=True)
                _atomic_write(target, body)
            except Exception as exc:  # corrupt entry: record, never abort
                failed += 1
                entries.append({"source": name, "status": "failed",
                                "error": f"{type(exc).__name__}: {exc}"})
                continue
            total += len(body)
            extracted += 1
            entries.append({"source": name, "status": "extracted",
                            "output": str(target.relative_to(out)),
                            "sha256": _sha256(body), "bytes": len(body)})

    manifest: Dict[str, Any] = {
        "job": "archive-unzip",
        "source": str(src), "output_dir": str(out),
        "extracted": extracted, "blocked": blocked, "failed": failed,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
