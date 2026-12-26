"""Upload scan judgement TS sole authority (dual314 A)."""
from __future__ import annotations

import io
import tarfile
import zipfile

import pytest

import src.dual_engine.upload_scan_judgement as contract
from src.security.upload_scan import EICAR, scan_bytes


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in members:
            z.writestr(name, data)
    return buf.getvalue()


def test_clean_eicar_macro_traversal_ole():
    assert scan_bytes(b"hello").ok is True
    assert scan_bytes(EICAR).findings == ["eicar_test_signature"]
    macro = _zip([("word/vbaProject.bin", b"x")])
    assert scan_bytes(macro).findings == ["office_macro_present"]
    trav = _zip([("../evil.txt", b"x")])
    assert scan_bytes(trav).findings == ["archive_path_traversal"]
    ole = bytes.fromhex("D0CF11E0A1B11AE1") + b"\x00" * 32
    assert scan_bytes(ole).findings == ["ole_compound_legacy_office"]


def test_tar_symlink_and_corrupt_zip():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        info = tarfile.TarInfo("link")
        info.type = tarfile.SYMTYPE
        info.linkname = "/etc/passwd"
        t.addfile(info)
    assert scan_bytes(buf.getvalue()).findings == [
        "archive_path_traversal"]


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("down")
    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        scan_bytes(b"hello")
