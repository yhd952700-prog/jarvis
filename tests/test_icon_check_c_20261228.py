"""Icon check c: corrupt payload / tray / window / packaging residual."""
import struct
import zlib
from pathlib import Path

from src.common.icon_value import ico_bytes_valid, ico_file_valid

ROOT = Path(__file__).resolve().parents[1]


def _png(w=16, h=16):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x00" * (w * 4) for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _ico(payload, w=16, h=16, planes=0, bits=32, reserved=0):
    entry = struct.pack("<BBBBHHII", w, h, 0, reserved, planes, bits,
                        len(payload), 22)
    return struct.pack("<HHH", 0, 1, 1) + entry + payload


def test_garbage_payload_and_entry_rejected():
    assert ico_bytes_valid(_ico(_png()))
    assert not ico_bytes_valid(_ico(b"X"))
    assert not ico_bytes_valid(_ico(_png()[:-10]))  # truncated PNG
    bad = bytearray(_png()); bad[-5] ^= 0xFF  # corrupt IEND CRC
    assert not ico_bytes_valid(_ico(bytes(bad)))
    assert not ico_bytes_valid(_ico(_png(32, 32)))  # dims mismatch entry
    assert not ico_bytes_valid(_ico(_png(), planes=999, bits=7))
    assert not ico_bytes_valid(_ico(_png(), reserved=99))
    class Evil(bytearray):
        pass
    assert not ico_bytes_valid(Evil(_ico(_png())))


def test_overlapping_frames_rejected():
    payload = _png()
    e = struct.pack("<BBBBHHII", 16, 16, 0, 0, 0, 32, len(payload), 38)
    assert not ico_bytes_valid(struct.pack("<HHH", 0, 1, 2) + e + e + payload)


def test_real_assets_still_valid():
    for rel in ("src/desktop/assets/xiaotie.ico",
                "src/desktop/assets/tray/idle.ico",
                "src/desktop/assets/tray/error.ico"):
        assert ico_file_valid(ROOT / rel), rel


def test_tray_and_window_probe_validity_not_just_existence():
    tray = (ROOT / "src/desktop/tray_icons.py").read_text(encoding="utf-8")
    window = (ROOT / "src/desktop/window_icon.py").read_text(encoding="utf-8")
    assert "ico_file_valid" in tray
    assert "ico_file_valid" in window
    assert "png_file_valid" in window


def test_packaging_delegates_to_icon_authority():
    stage = (ROOT / "packaging/stage_payload.py").read_text(encoding="utf-8")
    assert "ico_bytes_valid" in stage
    # weaker local container copy deleted
    assert "不是合法 ICO" not in stage or "ico_bytes_valid(data)" in stage
