"""Dual-engine 230A: resumable upload judgement TS sole authority."""
from __future__ import annotations

import hashlib

import pytest

from src.common.resumable_upload import UploadLedger
from src.dual_engine.resumable_upload_judgement import build_request


def test_contract_shape():
    request = build_request("resumable_upload", "space-a",
                            {"phase": "create"})
    assert request["method"] == "resumable_upload"
    assert request["space_id"] == "space-a"


def test_create_append_complete_roundtrip():
    ledger = UploadLedger(max_total_bytes=10)
    sid = ledger.create(space_id="s", total_bytes=5, filename="a.bin")
    assert ledger.append(sid, space_id="s", offset=0, chunk=b"ab") == 2
    assert ledger.append(sid, space_id="s", offset=2, chunk=b"cde") == 5
    out = ledger.complete(sid, space_id="s")
    assert out == {"complete": True, "filename": "a.bin",
                   "total_bytes": 5,
                   "sha256": hashlib.sha256(b"abcde").hexdigest()}


def test_create_gates_fail_closed():
    ledger = UploadLedger(max_total_bytes=10)
    with pytest.raises(ValueError, match="space_id required"):
        ledger.create(space_id="", total_bytes=1, filename="a")
    with pytest.raises(ValueError, match="total_bytes out of range"):
        ledger.create(space_id="s", total_bytes=True, filename="a")
    with pytest.raises(ValueError, match="total_bytes out of range"):
        ledger.create(space_id="s", total_bytes=11, filename="a")
    with pytest.raises(ValueError, match="bad filename"):
        ledger.create(space_id="s", total_bytes=1, filename="a/b")
    with pytest.raises(ValueError, match="bad filename"):
        ledger.create(space_id="s", total_bytes=1, filename="..")


def test_append_complete_gates_fail_closed():
    ledger = UploadLedger(max_total_bytes=10)
    sid = ledger.create(space_id="s", total_bytes=3, filename="a")
    with pytest.raises(ValueError, match="upload session not found"):
        ledger.append(sid, space_id="other", offset=0, chunk=b"a")
    with pytest.raises(ValueError, match="offset mismatch"):
        ledger.append(sid, space_id="s", offset=1, chunk=b"a")
    with pytest.raises(ValueError, match="chunk exceeds"):
        ledger.append(sid, space_id="s", offset=0, chunk=b"abcd")
    with pytest.raises(ValueError, match="upload incomplete"):
        ledger.complete(sid, space_id="s")
    ledger.append(sid, space_id="s", offset=0, chunk=b"abc")
    ledger.complete(sid, space_id="s")
    with pytest.raises(ValueError, match="upload already complete"):
        ledger.append(sid, space_id="s", offset=3, chunk=b"")


def test_zero_total_and_space_forms():
    ledger = UploadLedger()
    sid = ledger.create(space_id=" ", total_bytes=0, filename="a")
    out = ledger.complete(sid, space_id=" ")
    assert out["total_bytes"] == 0
    assert out["sha256"] == hashlib.sha256(b"").hexdigest()


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.resumable_upload_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        UploadLedger().create(space_id="s", total_bytes=1, filename="a")
