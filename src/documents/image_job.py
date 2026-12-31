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
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
# 像素上限（与 image_batch/screen_privacy/barcode 同口径）：
# 文件字节封顶挡不住小文件声明巨尺寸，解码前先判像素。
MAX_PIXELS = 40_000_000


def _load_bounded(im: Any) -> None:
    """解码前像素封顶：超限抛 ValueError 由各作业记 failed。"""
    if im.width * im.height > MAX_PIXELS:
        raise ValueError(
            f"图片像素超上限（{im.width}x{im.height}），拒绝处理")
    im.load()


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
            with Image.open(io.BytesIO(source_bytes)) as im:
                _load_bounded(im)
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
            with Image.open(io.BytesIO(source_bytes)) as im:
                _load_bounded(im)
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


def contact_sheet_images(src_dir: Any, out_file: Any, cols: int = 4,
                         thumb: int = 320) -> Dict[str, Any]:
    """Tile a folder of images into one contact-sheet PNG + manifest.

    Wiring, not a new codec/renderer: decoding, centre-crop fitting
    (``ImageOps.fit``) and PNG encoding go directly through Pillow
    (HPND, declared in pyproject.toml and NOTICE.md; no code copied).
    Cells are square ``thumb`` x ``thumb`` in deterministic name order;
    a corrupt image is recorded failed, never aborts the folder and
    never leaves a fake tile. Non-images are counted skipped. The
    sidecar manifest records per-file SHA-256/dimensions/cell and the
    output SHA-256 for verification.
    """
    from PIL import Image, ImageOps

    if isinstance(cols, bool) or not isinstance(cols, int) \
            or not 1 <= cols <= 20:
        raise ValueError("cols 须为 1-20 整数")
    if isinstance(thumb, bool) or not isinstance(thumb, int) \
            or not 16 <= thumb <= 2000:
        raise ValueError("thumb 须为 16-2000 整数")
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".png":
        raise ValueError("输出文件须为 .png")
    if out == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    entries = []
    tiles = []
    failed = skipped = 0
    for path in sorted(p for p in src.iterdir()
                       if p.is_file() and not p.is_symlink())[:MAX_FILES]:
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
            with Image.open(io.BytesIO(source_bytes)) as im:
                _load_bounded(im)
                width, height = im.size
                tile = ImageOps.fit(im.convert("RGB"), (thumb, thumb),
                                    Image.LANCZOS)
        except Exception as exc:  # corrupt image: record, never abort
            failed += 1
            entry.update(status="failed",
                         error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        entry.update(status="placed", width=width, height=height,
                     cell=len(tiles))
        entries.append(entry)
        tiles.append(tile)

    rows = (len(tiles) + cols - 1) // cols if tiles else 0
    sheet = Image.new("RGB", (cols * thumb, max(rows, 1) * thumb),
                      (255, 255, 255))
    for index, tile in enumerate(tiles):
        sheet.paste(tile, ((index % cols) * thumb,
                           (index // cols) * thumb))
    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    body = buf.getvalue()
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "images-contact-sheet", "cols": cols, "thumb": thumb,
        "rows": rows, "source_dir": str(src), "output": str(out),
        "placed": len(tiles), "failed": failed, "skipped": skipped,
        "output_width": sheet.width, "output_height": sheet.height,
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "files": entries,
    }
    _atomic_write(Path(str(out) + ".manifest.json"),
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest


def images_to_pdf(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Combine a folder of images into one multi-page PDF deliverable.

    Encoding goes directly through Pillow (HPND, declared in
    pyproject.toml and NOTICE.md; no code copied, no self-built PDF
    encoder). Pages follow deterministic name order, one image per
    page at native size; alpha is flattened on white. A corrupt image
    is recorded failed and never becomes a fake page; non-images are
    counted skipped. Refuses when no image can be placed, so an empty
    PDF is never delivered as success. Sidecar manifest records
    per-file SHA-256/dimensions/page and the output SHA-256.
    """
    from PIL import Image

    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".pdf":
        raise ValueError("输出文件须为 .pdf")
    if out == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    entries = []
    pages = []
    failed = skipped = 0
    for path in sorted(p for p in src.iterdir()
                       if p.is_file() and not p.is_symlink())[:MAX_FILES]:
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
            with Image.open(io.BytesIO(source_bytes)) as im:
                _load_bounded(im)
                width, height = im.size
                if im.mode in ("RGBA", "LA", "P"):
                    rgba = im.convert("RGBA")
                    page = Image.new("RGB", rgba.size, (255, 255, 255))
                    page.paste(rgba, mask=rgba.split()[3])
                else:
                    page = im.convert("RGB")
        except Exception as exc:  # corrupt image: record, never abort
            failed += 1
            entry.update(status="failed",
                         error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        entry.update(status="placed", width=width, height=height,
                     page=len(pages))
        entries.append(entry)
        pages.append(page)

    if not pages:
        raise ValueError("没有可合成的图片，不交付空 PDF")
    buf = io.BytesIO()
    pages[0].save(buf, format="PDF", save_all=True,
                  append_images=pages[1:])
    body = buf.getvalue()
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "images-to-pdf",
        "source_dir": str(src), "output": str(out),
        "pages": len(pages), "failed": failed, "skipped": skipped,
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "files": entries,
    }
    _atomic_write(Path(str(out) + ".manifest.json"),
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest


def strip_images_metadata(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Deliver copies of a folder of images with privacy metadata removed.

    Pixels only: EXIF (incl. GPS/camera/artist) and PNG text/ICC chunks
    are never passed to the encoder. Orientation is applied to the
    pixels first (Pillow ``ImageOps.exif_transpose``) so stripping the
    tag does not rotate the picture. Encoding goes directly through
    Pillow (HPND, declared; no code copied). jpg keeps JPEG, everything
    else delivers PNG. ``manifest.json`` records source/output SHA-256
    and whether EXIF was present. A corrupt image is recorded failed;
    it never aborts the folder and never produces a fake clean copy.
    """
    from PIL import Image, ImageOps

    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    converted = failed = skipped = stripped_exif = 0
    used_names = set()
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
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
            with Image.open(io.BytesIO(source_bytes)) as im:
                _load_bounded(im)
                had_exif = len(im.getexif()) > 0
                im = ImageOps.exif_transpose(im)
                im.info.clear()
                suffix = path.suffix.lower()
                if suffix in (".jpg", ".jpeg"):
                    fmt, out_name = "JPEG", path.stem + suffix
                    if im.mode not in ("RGB", "L"):
                        im = im.convert("RGB")
                else:
                    fmt, out_name = "PNG", path.stem + ".png"
                width, height = im.size
                buf = io.BytesIO()
                im.save(buf, format=fmt)  # no exif/pnginfo passed: stripped
            body = buf.getvalue()
        except Exception as exc:  # corrupt image: record, never abort folder
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        if out_name in used_names:
            stem, dot, ext = out_name.rpartition(".")
            n = 2
            while f"{stem}_{n}.{ext}" in used_names:
                n += 1
            out_name = f"{stem}_{n}.{ext}"
        used_names.add(out_name)
        _atomic_write(out / out_name, body)
        converted += 1
        stripped_exif += 1 if had_exif else 0
        entry.update(status="converted", output=out_name, had_exif=had_exif,
                     output_sha256=_sha256(body), output_bytes=len(body),
                     width=width, height=height)
        entries.append(entry)

    manifest: Dict[str, Any] = {
        "job": "images-strip-metadata",
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "stripped_exif": stripped_exif,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
