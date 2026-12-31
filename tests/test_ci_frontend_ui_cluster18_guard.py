"""Maskable PWA icon must keep the mascot inside the safe circle.

Both shipped trees declared the same full-bleed icon-512.png for
purpose "any" and purpose "maskable". Android masks maskable icons
to a circle of 80% diameter; the mascot's content reaches past that
circle, so the installed icon gets its head/feet cropped. Pin: the
maskable entry points at its own file, byte-identical in both
trees, whose non-background pixels all lie inside the safe circle,
and the service-worker precache (source config and built sw.js)
covers it with a fresh manifest revision.
"""

import hashlib
import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("ui2-clean", "ui2-workbench")


def _png_rgb(path):
    """Decode an 8-bit non-interlaced RGB/RGBA PNG to (w, h, rows)."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path} is not a PNG"
    pos, idat, ihdr = 8, b"", None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"IDAT":
            idat += chunk
        pos += 12 + length
    width, height, depth, color, _comp, _filt, interlace = ihdr
    assert depth == 8 and color in (2, 6) and interlace == 0, (
        f"{path}: unsupported PNG depth={depth} color={color} "
        f"interlace={interlace}")
    channels = 3 if color == 2 else 4
    raw = zlib.decompress(idat)
    stride = width * channels
    rows, prev, offset = [], bytearray(stride), 0
    for _y in range(height):
        ftype = raw[offset]
        line = bytearray(raw[offset + 1:offset + 1 + stride])
        offset += 1 + stride
        for i in range(stride):
            left = line[i - channels] if i >= channels else 0
            up = prev[i]
            up_left = prev[i - channels] if i >= channels else 0
            if ftype == 1:
                line[i] = (line[i] + left) & 0xFF
            elif ftype == 2:
                line[i] = (line[i] + up) & 0xFF
            elif ftype == 3:
                line[i] = (line[i] + (left + up) // 2) & 0xFF
            elif ftype == 4:
                p = left + up - up_left
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - up_left)
                pred = left if pa <= pb and pa <= pc else (
                    up if pb <= pc else up_left)
                line[i] = (line[i] + pred) & 0xFF
        rows.append(bytes(line))
        prev = line
    return width, height, channels, rows


def _maskable_src(tree):
    manifest = json.loads(
        (ROOT / tree / "manifest.webmanifest").read_text(encoding="utf-8"))
    entries = [i for i in manifest["icons"]
               if i.get("purpose") == "maskable"]
    assert len(entries) == 1, f"{tree}: maskable entries {entries}"
    return entries[0]["src"]


def test_maskable_icon_is_its_own_file_in_both_trees():
    srcs = {_maskable_src(tree) for tree in TREES}
    assert len(srcs) == 1, f"maskable src drifted between trees: {srcs}"
    src = srcs.pop()
    assert src != "icons/icon-512.png", (
        "maskable reuses the full-bleed any icon; Android circle "
        "mask crops the mascot")
    blobs = [(ROOT / tree / src).read_bytes() for tree in TREES]
    assert blobs[0] == blobs[1], f"{src} drifted between trees"


def test_maskable_content_inside_safe_circle():
    src = _maskable_src("ui2-clean")
    width, height, channels, rows = _png_rgb(ROOT / "ui2-clean" / src)
    assert (width, height) == (512, 512), (width, height)
    bg = rows[0][:3]
    centre, radius = width / 2, width * 0.4
    outside = 0
    for y, row in enumerate(rows):
        for x in range(width):
            px = row[x * channels:x * channels + 3]
            if sum(abs(px[i] - bg[i]) for i in range(3)) > 40:
                dx, dy = x + 0.5 - centre, y + 0.5 - centre
                if dx * dx + dy * dy > radius * radius:
                    outside += 1
    assert outside == 0, (
        f"{outside} mascot pixels outside the maskable safe circle")


def test_sw_precache_covers_maskable_with_fresh_manifest_revision():
    src = _maskable_src("ui2-clean")
    url = "/ui2/" + src
    config = (ROOT / "frontend" / "vite.sw.config.ts").read_text(
        encoding="utf-8")
    assert url in config, f"vite.sw.config.ts precache lacks {url}"
    sw = (ROOT / "ui2-workbench" / "sw.js").read_text(encoding="utf-8")
    blob = (ROOT / "ui2-workbench" / src).read_bytes()
    revision = hashlib.sha256(blob).hexdigest()[:16]
    assert f'{{url:"{url}",revision:"{revision}"}}' in sw, (
        "built sw.js precache lacks maskable icon at fresh revision")
    manifest = (ROOT / "ui2-workbench" / "manifest.webmanifest").read_bytes()
    mrev = hashlib.sha256(manifest).hexdigest()[:16]
    assert f'{{url:"/ui2/manifest.webmanifest",revision:"{mrev}"}}' in sw, (
        "built sw.js manifest revision stale")
