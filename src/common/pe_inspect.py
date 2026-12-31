"""Windows PE (.exe/.dll) inspection single exit, backed by pefile.

pefile (MIT, Ero Carrera) is the sole authority for parsing Portable
Executable headers in Jarvis -- verifying our own Windows installer /
binaries (architecture, DLL vs EXE, sections, imported DLLs) before
release, and inspecting caller-supplied PE bytes. Callers must not
hand-roll MZ/PE header parsing or import pefile elsewhere. Archive /
installer-container parsing stays with its own exits; this module
never executes, loads, or writes the binary.

Fail-closed shell around upstream pitfalls (probed 2026-12-30,
pefile 2024.8.26): truncated MZ and non-PE input raise PEFormatError,
section names are raw bytes that may not decode, and a path string
would be a file-read surface. So: bytes/bytearray only (never a
path), size cap before the parser, fast_load with only the import
directory parsed under guard, names decoded with replacement and
capped, timestamp 0 reported as absent. Any failure returns None,
never a guessed header. Daily entry (workbench) is still owed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

__all__ = ["PeInfo", "inspect_pe"]

_MAX_PE = 512_000_000
_MAX_SECTIONS = 96
_MAX_IMPORTS = 512
_MACHINES = {
    0x014C: "i386",
    0x8664: "x86_64",
    0xAA64: "arm64",
    0x01C0: "arm",
    0x01C4: "armnt",
    0x0200: "ia64",
    0x5064: "riscv64",
    0x6232: "loongarch32",
    0x6264: "loongarch64",
}
_IMAGE_FILE_DLL = 0x2000
_PE32_PLUS = 0x20B


@dataclass(frozen=True)
class PeInfo:
    machine: str
    machine_code: int
    is_dll: bool
    is_64bit: bool
    timestamp: Optional[int]
    sections: tuple
    imports: tuple


def _clean_name(raw: object) -> str:
    if isinstance(raw, bytes):
        text = raw.split(b"\x00", 1)[0].decode("utf-8", "replace")
    elif isinstance(raw, str):
        text = raw.split("\x00", 1)[0]
    else:
        return ""
    return text.strip()[:64]


def inspect_pe(data: object) -> Optional[PeInfo]:
    """Inspect PE bytes; None if not a parseable PE. Never executes it."""
    if type(data) not in (bytes, bytearray):
        return None
    if not data or len(data) > _MAX_PE or data[:2] != b"MZ":
        return None
    try:
        import pefile

        pe = pefile.PE(data=bytes(data), fast_load=True)
        try:
            pe.parse_data_directories(
                directories=[
                    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]
                ]
            )
        except Exception:
            pass  # header facts still valid; imports stay empty
        header = pe.FILE_HEADER
        machine_code = int(header.Machine)
        sections = tuple(
            name for name in (
                _clean_name(getattr(s, "Name", b""))
                for s in list(pe.sections)[:_MAX_SECTIONS]
            ) if name
        )
        imports = []
        seen = set()
        for entry in list(getattr(pe, "DIRECTORY_ENTRY_IMPORT", []) or []):
            name = _clean_name(getattr(entry, "dll", b""))
            if name and name.lower() not in seen:
                seen.add(name.lower())
                imports.append(name)
            if len(imports) >= _MAX_IMPORTS:
                break
        timestamp = int(header.TimeDateStamp)
        return PeInfo(
            machine=_MACHINES.get(
                machine_code, "unknown-0x%04x" % machine_code),
            machine_code=machine_code,
            is_dll=bool(int(header.Characteristics) & _IMAGE_FILE_DLL),
            is_64bit=bool(
                getattr(pe, "OPTIONAL_HEADER", None) is not None
                and int(pe.OPTIONAL_HEADER.Magic) == _PE32_PLUS
            ),
            timestamp=timestamp if timestamp > 0 else None,
            sections=sections,
            imports=tuple(imports),
        )
    except Exception:
        return None
