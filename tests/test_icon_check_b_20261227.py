"""Icon check b: corrupt shortcut icon must fall back, not ship broken."""
from __future__ import annotations

import struct

from src.common.icon_value import ico_bytes_valid, ico_file_valid
from src.desktop import desktop_shortcut as ds

def _valid_png() -> bytes:
    # icon-check-c: selection judges real bytes, fake b"x" /
    # truncated PNG no longer counts as a hit.
    import binascii, struct, zlib
    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", binascii.crc32(kind + body) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x00\x00\x00\xff" * 16 for _ in range(16))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _valid_ico() -> bytes:
    import struct
    png = _valid_png()
    entry = struct.pack("<BBBBHHII", 16, 16, 0, 0, 1, 32, len(png), 22)
    return struct.pack("<HHH", 0, 1, 1) + entry + png



def _ico(payload: bytes = None) -> bytes:
    if payload is None:
        payload = _valid_png()
    entry = struct.pack("<BBBBHHII", 16, 16, 0, 0, 1, 32, len(payload), 22)
    return struct.pack("<HHH", 0, 1, 1) + entry + payload


def test_ico_bytes_valid_judges_shape():
    assert ico_bytes_valid(_ico()) is True
    assert ico_bytes_valid(b"") is False
    assert ico_bytes_valid(b"not an ico") is False
    assert ico_bytes_valid(None) is False
    assert ico_bytes_valid("x") is False
    # Truncated frame / offset out of bounds / zero frames / CUR type.
    assert ico_bytes_valid(_ico()[:24]) is False
    assert ico_bytes_valid(struct.pack("<HHH", 0, 1, 0)) is False
    assert ico_bytes_valid(struct.pack("<HHH", 0, 2, 1) + _ico()[6:]) is False
    bad = bytearray(_ico())
    bad[18:22] = struct.pack("<I", 10**6)
    assert ico_bytes_valid(bytes(bad)) is False


def test_shortcut_corrupt_xiaotie_falls_back(tmp_path):
    xiaotie = tmp_path / ds.XIAOTIE_ICON
    xiaotie.parent.mkdir(parents=True)
    xiaotie.write_bytes(b"garbage")
    fallback = tmp_path / ds.FALLBACK_ICON
    fallback.parent.mkdir(parents=True)
    fallback.write_bytes(_ico())
    assert ds.icon_path(tmp_path) == fallback


def test_shortcut_both_corrupt_no_icon(tmp_path):
    for rel in (ds.XIAOTIE_ICON, ds.FALLBACK_ICON):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"")
    assert ds.icon_path(tmp_path) is None
    assert ico_file_valid(tmp_path / ds.XIAOTIE_ICON) is False
    assert ico_file_valid(tmp_path / "missing.ico") is False
