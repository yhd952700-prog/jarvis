"""ACL judgement TS sole authority (dual320 A)."""
from __future__ import annotations

import os
import stat
import sys
import types

import pytest

import src.dual_engine.acl_judgement as contract
from src.common import fs_permissions, windows_acl


@pytest.fixture(autouse=True)
def _resident_core(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


@pytest.mark.skipif(os.name == "nt", reason="POSIX mode gate")
def test_posix_mode_gate(tmp_path):
    target = tmp_path / "secret.txt"
    target.write_text("x")
    os.chmod(target, 0o644)
    assert windows_acl.acl_is_current_user_only(target) is False
    assert fs_permissions.is_restricted_to_current_user(
        target) is False
    assert fs_permissions.ensure_restricted_to_current_user(
        target) is True
    assert stat.S_IMODE(target.stat().st_mode) & 0o077 == 0
    assert windows_acl.acl_is_current_user_only(target) is True
    assert fs_permissions.is_restricted_to_current_user(
        target) is True
    missing = tmp_path / "missing.txt"
    assert windows_acl.acl_is_current_user_only(missing) is False
    assert fs_permissions.ensure_restricted_to_current_user(
        missing) is False


def test_dacl_gate_facts(monkeypatch):
    # Simulate the Windows probe surface on any host:
    # judgement itself is the TS core's.
    monkeypatch.setattr(windows_acl.os, "name", "nt")
    fake = types.SimpleNamespace(
        INHERITED_ACE=0x10, ACCESS_ALLOWED_ACE_TYPE=0,
        ConvertSidToStringSid=lambda sid: sid)
    monkeypatch.setitem(sys.modules, "win32security", fake)

    class FakeDacl:
        def __init__(self, entries):
            self._entries = entries

    monkeypatch.setattr(
        windows_acl, "dacl_entries",
        lambda dacl: dacl._entries)
    good = FakeDacl(
        [{"type": 0, "flags": 0, "sid": "S-1-5-21-1"}])
    assert windows_acl.dacl_is_current_user_only(
        good, "S-1-5-21-1") is True
    for entries in (
        [],
        [{"type": 1, "flags": 0, "sid": "S-1-5-21-1"}],
        [{"type": 0, "flags": 0x10, "sid": "S-1-5-21-1"}],
        [{"type": 0, "flags": 0, "sid": "S-1-5-21-2"}],
    ):
        assert windows_acl.dacl_is_current_user_only(
            FakeDacl(entries), "S-1-5-21-1") is False
    assert windows_acl.dacl_is_current_user_only(
        None, "S-1-5-21-1") is False


def test_core_unavailable_fail_closed(tmp_path, monkeypatch):
    target = tmp_path / "secret.txt"
    target.write_text("x")
    os.chmod(target, 0o600)

    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert windows_acl.acl_is_current_user_only(target) is False
    assert fs_permissions.is_restricted_to_current_user(
        target) is False
