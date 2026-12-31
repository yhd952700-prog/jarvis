"""tus-check guards (2026-12-27): resumable-upload residual shapes."""
import base64
import json
import os
import time
import types

import pytest
from fastapi import HTTPException

from src.gateway import tus_uploads as tus
import src.security.upload_scan as upload_scan

UID = "a" * 32


def _record(**over):
    now = time.time()
    rec = {"id": UID, "principal": "p", "account": None, "path": "",
           "filename": "a.txt", "logical_path": "a.txt", "length": 3,
           "created_at": now, "expires_at": now + 3600}
    rec.update(over)
    return rec


class _Ctx:
    principal = "p"


@pytest.fixture()
def tus_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(tus, "_tus_dir", lambda: str(tmp_path))
    monkeypatch.setattr(
        upload_scan, "scan_bytes",
        lambda data, filename="": types.SimpleNamespace(ok=True, findings=[]))
    return tmp_path


def test_finalize_oversize_part_never_replaces_target(tus_dir):
    (tus_dir / f"{UID}.part").write_bytes(b"X" * 100000)
    target = tus_dir / "out.txt"
    target.write_text("keep")
    with pytest.raises(HTTPException) as exc:
        tus._finalize(_Ctx(), _record(), str(target))
    assert exc.value.status_code == 409
    assert target.read_text() == "keep"


def test_finalize_missing_or_dir_part_is_neutral_not_crash(tus_dir):
    with pytest.raises(HTTPException) as exc:
        tus._finalize(_Ctx(), _record(), str(tus_dir / "out.txt"))
    assert exc.value.status_code == 409
    (tus_dir / f"{UID}.part").mkdir()
    assert tus._offset_of(UID) is None
    with pytest.raises(HTTPException):
        tus._finalize(_Ctx(), _record(), str(tus_dir / "out.txt"))


def test_finalize_exact_part_still_lands(tus_dir):
    (tus_dir / f"{UID}.part").write_bytes(b"abc")
    target = tus_dir / "out.txt"
    tus._finalize(_Ctx(), _record(), str(target))
    assert target.read_bytes() == b"abc"


def test_cleanup_no_fake_count_and_old_orphan_part_reaped(tus_dir):
    (tus_dir / "garbage.json").write_text("{}")
    orphan = tus_dir / ("b" * 32 + ".part")
    orphan.write_bytes(b"orphan")
    # Fresh orphan may be a create in flight (part precedes record).
    assert tus.cleanup_expired_tus_uploads() == 0
    assert orphan.exists()
    old = time.time() - 25 * 3600
    os.utime(orphan, (old, old))
    assert tus.cleanup_expired_tus_uploads() == 1
    assert not orphan.exists()
    assert tus.cleanup_expired_tus_uploads() == 0


def test_huge_and_far_future_records_read_absent(tus_dir):
    rec = _record(pad="x" * 5000000)
    (tus_dir / f"{UID}.json").write_text(json.dumps(rec))
    assert tus._load_record(UID) is None
    (tus_dir / f"{UID}.json").write_text(
        json.dumps(_record(expires_at=4102444800)))
    assert tus._load_record(UID) is None
    (tus_dir / f"{UID}.json").write_text(json.dumps(_record()))
    assert tus._load_record(UID)["length"] == 3


def test_metadata_control_chars_refused(tus_dir):
    for raw in (
            "filename " + base64.b64encode(b"a\x00.txt").decode(),
            "filename " + base64.b64encode("a\nb.txt".encode()).decode(),
            "bad\x01key YQ==",
            "x" * 300000):
        with pytest.raises(HTTPException) as exc:
            tus._parse_metadata(raw)
        assert exc.value.status_code == 400
    assert tus._parse_metadata("filename YS50eHQ=") == {"filename": "a.txt"}


def test_unadvertised_extensions_refused_not_ignored(tus_dir):
    class Req:
        def __init__(self, headers):
            self.headers = headers
    base = {"tus-resumable": "1.0.0", "upload-length": "3",
            "upload-metadata": "filename YS50eHQ="}
    for extra in ({"upload-concat": "final"},
                  {"upload-checksum": "sha1 YQ=="}):
        with pytest.raises(HTTPException) as exc:
            tus.tus_create(Req({**base, **extra}), context=_Ctx())
        assert exc.value.status_code == 400
