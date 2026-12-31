"""Audit-monetise wiring72: pe-check (pefile) entry.

pefile (MIT) single exit src.common.pe_inspect landed patrol109
library-layer only: Windows PE inspection with no daily entry
Hughes could click. Paste base64 of an .exe/.dll (never a path,
never executed), get machine/is_dll/is_64bit/timestamp/sections/
imports. Empty, non-base64, non-PE or extra-options input fails
closed 400; missing library is honest 503 upstream.
"""
import base64
import random
import struct

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def _make_pe(machine=0x8664, chars=0x0022, ts=1735689600,
             section=b".text\x00\x00\x00"):
    dos = bytearray(0x80)
    dos[0:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, 0x80)
    coff = struct.pack("<HHIIIHH", machine, 1, ts, 0, 0, 240, chars)
    opt = bytearray(240)
    struct.pack_into("<H", opt, 0, 0x20B)
    struct.pack_into("<I", opt, 108, 16)
    sect = bytearray(40)
    sect[0:8] = section
    struct.pack_into("<IIII", sect, 8, 0x100, 0x1000, 0x200, 0x200)
    return (bytes(dos) + b"PE\x00\x00" + coff + bytes(opt)
            + bytes(sect) + b"\x00" * 0x200)


def test_pe_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "pe-check" in tools
    tool = tools["pe-check"]
    assert tool["library"] == "pefile"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 87
    assert tool["frontend_entry"]["example_text"]


def test_pe_check_runs_blind_and_fails_closed():
    pytest.importorskip("pefile")
    from src.common.pe_inspect import inspect_pe

    ok = run_tool("pe-check", TextToolRunRequest(
        text=base64.b64encode(_make_pe()).decode(), options={}))
    assert ok["result"]["machine"] == "x86_64"
    assert ok["result"]["is_dll"] is False
    assert ok["result"]["is_64bit"] is True
    assert ok["result"]["timestamp"] == 1735689600
    assert ok["result"]["sections"] == [".text"]
    assert ok["result"]["imports"] == []

    rng = random.Random(72)
    for _ in range(50):
        raw = _make_pe(
            machine=rng.choice([0x8664, 0xAA64, 0x014C]),
            chars=rng.choice([0x0022, 0x2022]),
            ts=rng.choice([0, 1735689600, 1700000000]),
            section=rng.choice([b".text\x00\x00\x00", b".data\x00\x00\x00",
                                b".rdata\x00\x00"]))
        info = inspect_pe(raw)
        got = run_tool("pe-check", TextToolRunRequest(
            text=base64.b64encode(raw).decode(), options={}))["result"]
        assert got["machine"] == info.machine
        assert got["machine_code"] == info.machine_code
        assert got["is_dll"] == info.is_dll
        assert got["is_64bit"] == info.is_64bit
        assert got["timestamp"] == info.timestamp
        assert got["sections"] == list(info.sections)
        assert got["imports"] == list(info.imports)

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("not!base64!", {}),
        (base64.b64encode(b"hello world" * 20).decode(), {}),
        ("C:/setup.exe", {}),
        (base64.b64encode(_make_pe()).decode(), {"extra": 1}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("pe-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
