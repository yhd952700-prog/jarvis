"""Real job: convert a folder of images to WebP deliverables.

Wiring, not a new codec: encoding goes directly through Pillow
(HPND license, declared in pyproject.toml and NOTICE.md; no code
copied). One ``.webp`` per converted image plus ``manifest.json``
with source/output SHA-256, dimensions and byte counts so delivery
can be verified byte for byte. A corrupt image is recorded failed;
it never aborts the folder and never produces a fake success.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict

from src.documents.convert_job import _atomic_write, _sha256

MAX_FILES = 500
SUPPORTED_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tiff", ".tif"}


def convert_images_webp(src_dir: Any, out_dir: Any, quality: int = 85) -> Dict[str, Any]:
    """Convert every supported image in ``src_dir`` to WebP in ``out_dir``."""
    from PIL import Image

    if isinstance(quality, bool) or not isinstance(quality, int) or not 1 <= quality <= 100:
        raise ValueError("quality 须为 1-100 整数")
    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    converted = failed = skipped = 0
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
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
            with Image.open(io.BytesIO(source_bytes)) as im:
                im.load()
                width, height = im.size
                if im.mode not in ("RGB", "RGBA"):
                    im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
                buf = io.BytesIO()
                im.save(buf, format="WEBP", quality=quality)
            body = buf.getvalue()
        except Exception as exc:  # corrupt image: record, never abort folder
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        out_name = path.stem + ".webp"
        _atomic_write(out / out_name, body)
        converted += 1
        entry.update(status="converted", output=out_name,
                     output_sha256=_sha256(body), output_bytes=len(body),
                     width=width, height=height)
        entries.append(entry)

    manifest: Dict[str, Any] = {
        "job": "images-webp", "quality": quality,
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest



def resize_images(src_dir: Any, out_dir: Any, max_width: int = 1600) -> Dict[str, Any]:
    """Resize every supported image in ``src_dir`` to at most ``max_width``.

    Aspect preserved, never upscale; png/jpg keep their format, other
    supported suffixes deliver PNG. Encoding/resampling goes directly
    through Pillow (HPND, declared; no code copied). ``manifest.json``
    records source/output SHA-256 and dimensions. A corrupt image is
    recorded failed; it never aborts the folder.
    """
    from PIL import Image

    if isinstance(max_width, bool) or not isinstance(max_width, int) \
            or not 16 <= max_width <= 10000:
        raise ValueError("max_width 须为 16-10000 整数")
    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    converted = failed = skipped = 0
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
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
            with Image.open(io.BytesIO(source_bytes)) as im:
                im.load()
                width, height = im.size
                if width > max_width:
                    out_height = max(1, round(height * max_width / width))
                    im = im.resize((max_width, out_height), Image.LANCZOS)
                suffix = path.suffix.lower()
                if suffix in (".jpg", ".jpeg"):
                    fmt, out_name = "JPEG", path.stem + suffix
                    if im.mode not in ("RGB", "L"):
                        im = im.convert("RGB")
                else:
                    fmt, out_name = "PNG", path.stem + ".png"
                out_width, out_height = im.size
                buf = io.BytesIO()
                im.save(buf, format=fmt)
            body = buf.getvalue()
        except Exception as exc:  # corrupt image: record, never abort folder
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        _atomic_write(out / out_name, body)
        converted += 1
        entry.update(status="converted", output=out_name,
                     output_sha256=_sha256(body), output_bytes=len(body),
                     width=width, height=height,
                     out_width=out_width, out_height=out_height)
        entries.append(entry)

    manifest: Dict[str, Any] = {
        "job": "images-resize", "max_width": max_width,
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
