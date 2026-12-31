"""Byte-format judgement sole authority is the TS core
(dual201 A): src/common/byte_format.py judges through
sidecar/src/byte-format-judgement.ts via the resident
test transport injected in conftest; only typed facts
cross IPC and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.byte_format_judgement as contract
from src.common.byte_format import ByteFormatError, format_byte_size


def test_styles_and_units():
    assert format_byte_size(0, decimals=1, integer_bytes=True) == "0 B"
    assert format_byte_size(512, decimals=2) == "512.00 B"
    assert format_byte_size(1023, decimals=1, integer_bytes=True) == "1023 B"
    assert format_byte_size(1024, decimals=1) == "1.0 KB"
    assert format_byte_size(1536, decimals=1, binary_units=True) == "1.5 KiB"
    assert format_byte_size(1024 ** 6, decimals=2) == "1.00 EB"
    assert format_byte_size(3 * 1024 ** 6, decimals=1) == "3.0 EB"
    # rich log-magnitude quirk: 2**50-1 picks PB, not 1024.00 TB
    assert format_byte_size(1024 ** 5 - 1, decimals=2) == "1.00 PB"


def test_half_even_rounding():
    assert format_byte_size(2.5, decimals=0) == "2 B"
    assert format_byte_size(3.5, decimals=0) == "4 B"
    assert format_byte_size(1024 * 1.25, decimals=1) == "1.2 KB"


def test_invalid_gates():
    for bad in (-1, True, float("nan"), float("inf"), None, "512"):
        with pytest.raises(ByteFormatError):
            format_byte_size(bad)
    for bad_decimals in (-1, 7, 1.5, True, "1", None):
        with pytest.raises(ByteFormatError):
            format_byte_size(512, decimals=bad_decimals)
    with pytest.raises(IndexError):
        format_byte_size(1024 ** 7)
    with pytest.raises(OverflowError):
        format_byte_size(10 ** 400)


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        format_byte_size(512)
