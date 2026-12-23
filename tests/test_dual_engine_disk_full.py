"""Disk-full classification sole authority is the TS
core (dual208 A): src/common/disk_pressure.py
is_disk_full_error judges through
sidecar/src/disk-full-judgement.ts via the resident
test transport injected in conftest; only typed facts
(type name, sqlite code / errno exact integers,
platform EDQUOT flag, substring-presence flags) cross
IPC -- the exception text itself never does -- and a
core outage fails closed.
"""
from __future__ import annotations

import errno

import pytest

import src.dual_engine.disk_full_judgement as contract
from src.common.disk_pressure import is_disk_full_error


class AuditDiskFullError(Exception):
    pass


class _Coded(Exception):
    def __init__(self, message, code):
        super().__init__(message)
        self.sqlite_errorcode = code


def test_none_and_audit_class_name():
    assert is_disk_full_error(None) is False
    assert is_disk_full_error(AuditDiskFullError("x")) is True
    assert is_disk_full_error(ValueError("plain")) is False


def test_sqlite_codes():
    assert is_disk_full_error(_Coded("whatever", 13)) is True
    assert is_disk_full_error(_Coded("whatever", 13 + 256)) is True
    assert is_disk_full_error(_Coded("database or disk is full", 10)) is True
    assert is_disk_full_error(_Coded("disk I/O error", 10)) is False
    # BUSY is lock contention, never disk full.
    assert is_disk_full_error(_Coded("database is locked", 5)) is False


def test_errno_and_text_fallback():
    assert is_disk_full_error(OSError(errno.ENOSPC, "x")) is True
    if hasattr(errno, "EDQUOT"):
        assert is_disk_full_error(OSError(errno.EDQUOT, "x")) is True
    assert is_disk_full_error(OSError(errno.EACCES, "denied")) is False
    assert is_disk_full_error(RuntimeError("No space left on device")) is True
    assert is_disk_full_error(RuntimeError("DISK QUOTA EXCEEDED")) is True
    assert is_disk_full_error(RuntimeError("quota")) is False


def test_core_outage_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        is_disk_full_error(OSError(errno.ENOSPC, "x"))
