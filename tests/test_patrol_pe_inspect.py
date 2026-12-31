"""Patrol takeover109: pefile Windows PE single-exit guard."""
import struct

from src.common.pe_inspect import inspect_pe


def _make_pe(machine=0x8664, chars=0x0022, ts=1735689600,
             section=b".text\x00\x00\x00"):
    dos = bytearray(0x80)
    dos[0:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, 0x80)
    coff = struct.pack("<HHIIIHH", machine, 1, ts, 0, 0, 240, chars)
    opt = bytearray(240)
    struct.pack_into("<H", opt, 0, 0x20B)  # PE32+
    struct.pack_into("<I", opt, 108, 16)  # NumberOfRvaAndSizes
    sect = bytearray(40)
    sect[0:8] = section
    struct.pack_into("<IIII", sect, 8, 0x100, 0x1000, 0x200, 0x200)
    return bytes(dos) + b"PE\x00\x00" + coff + bytes(opt) + bytes(sect) \
        + b"\x00" * 0x200


def test_exe_and_dll_headers():
    info = inspect_pe(_make_pe())
    assert info is not None
    assert info.machine == "x86_64" and info.machine_code == 0x8664
    assert info.is_dll is False and info.is_64bit is True
    assert info.timestamp == 1735689600
    assert info.sections == (".text",)
    assert info.imports == ()
    dll = inspect_pe(_make_pe(machine=0xAA64, chars=0x2022, ts=0))
    assert dll is not None and dll.machine == "arm64"
    assert dll.is_dll is True and dll.timestamp is None


def test_garbage_fail_closed_no_path_read():
    for bad in [None, 123, "C:/setup.exe", [], b"", b"MZ" + b"\x00" * 100,
                b"hello world" * 20, _make_pe()[:100],
                b"\x7fELF" + b"\x00" * 500]:
        assert inspect_pe(bad) is None, repr(bad)[:60]


def test_bad_section_name_replaced_not_crash():
    info = inspect_pe(_make_pe(section=b"\xff\xfe\x00\x00\x00\x00\x00\x00"))
    assert info is not None and len(info.sections) == 1
    assert info.sections[0]
