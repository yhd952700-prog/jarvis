"""upload-check guards (2026-12-27): tus session record shapes.

Tampered on-disk records must fail closed: inner id traversal must
never reach discard/finalize paths, length must stay within the
upload cap, garbage upload ids are a neutral 404 (not a 500), and
Upload-Metadata is bounded with no duplicate-key ambiguity.
"""
import json
import os
import time

import pytest
from fastapi import HTTPException

from src.common.upload_value import judged_tus_record, judged_upload_id
from src.gateway import tus_uploads as tus

UID = "a" * 32
MAX_LEN = 10_000_000


def _record(**mut):
    rec = {
        "id": UID, "principal": "p1", "account": None, "path": "",
        "filename": "a.txt", "logical_path": "a.txt", "length": 5,
        "created_at": time.time(), "expires_at": time.time() + 3600,
    }
    rec.update(mut)
    return rec


def test_judged_upload_id():
    assert judged_upload_id(UID) == UID
    for bad in ["abc", "../x", "", "A" * 32, None, ["x"], {"s": 1},
                UID + "0", "g" * 32]:
        assert judged_upload_id(bad) is None


def test_record_inner_id_must_match_filename_id():
    assert judged_tus_record(_record(), UID, MAX_LEN)["id"] == UID
    for bad_id in ["../../victim", "b" * 32, None, {"s": "SECRET"}, ""]:
        assert judged_tus_record(_record(id=bad_id), UID, MAX_LEN) is None


def test_record_length_judged_within_cap():
    assert judged_tus_record(_record(length=0), UID, MAX_LEN)
    assert judged_tus_record(_record(length=MAX_LEN), UID, MAX_LEN)
    for bad in [{"s": "SECRET"}, "5", True, -5, MAX_LEN + 1, 10 ** 18,
                5.0, None, float("nan")]:
        assert judged_tus_record(_record(length=bad), UID, MAX_LEN) is None


def test_record_text_and_time_fields_judged():
    for field, bad in [
        ("principal", {"s": "SECRET"}), ("principal", ""),
        ("principal", "x" * 300), ("account", {"s": 1}),
        ("path", {"s": 1}), ("path", "x" * 3000),
        ("filename", {"s": "SECRET"}), ("filename", None),
        ("filename", "x" * 300), ("expires_at", {"s": 1}),
        ("expires_at", "inf"), ("expires_at", float("inf")),
        ("expires_at", True), ("created_at", "now"),
    ]:
        assert judged_tus_record(
            _record(**{field: bad}), UID, MAX_LEN) is None, field
    judged = judged_tus_record(_record(extra={"s": "SECRET"}), UID, MAX_LEN)
    assert judged is not None and "extra" not in judged


def test_load_record_rejects_tampered(tmp_path, monkeypatch):
    monkeypatch.setattr(tus, "_tus_dir", lambda: str(tmp_path))
    (tmp_path / f"{UID}.json").write_text(
        json.dumps(_record(id="../../victim", length=10 ** 18)))
    (tmp_path / f"{UID}.part").write_bytes(b"hello")
    assert tus._load_record(UID) is None
    (tmp_path / f"{UID}.json").write_text(json.dumps(_record()))
    assert tus._load_record(UID)["length"] == 5


def test_discard_never_traverses(tmp_path, monkeypatch):
    tus_dir = tmp_path / "tus"
    tus_dir.mkdir()
    victim = tmp_path / "victim.part"
    victim.write_text("keep")
    monkeypatch.setattr(tus, "_tus_dir", lambda: str(tus_dir))
    tus._discard("../victim")
    tus._discard({"s": "SECRET"})
    assert victim.read_text() == "keep"


def test_garbage_id_is_neutral_404_not_500():
    class Req:
        headers = {"tus-resumable": "1.0.0"}
    for bad in ["abc", "../x", "", "A" * 32]:
        with pytest.raises(HTTPException) as exc:
            tus.tus_head(bad, Req(), context=None)
        assert exc.value.status_code == 404
        with pytest.raises(HTTPException) as exc:
            tus.tus_delete(bad, Req(), context=None)
        assert exc.value.status_code == 404


def test_metadata_bounded_no_duplicates():
    assert tus._parse_metadata("filename YS50eHQ=") == {"filename": "a.txt"}
    for raw in [
        ",".join(f"k{i} YQ==" for i in range(5000)),
        "filename YQ==,filename Yg==",
        "filename " + "YWFh" * 5000,
        "k" * 200 + " YQ==",
    ]:
        with pytest.raises(HTTPException) as exc:
            tus._parse_metadata(raw)
        assert exc.value.status_code == 400
    with pytest.raises(HTTPException):
        tus._parse_metadata(["x"])


def test_cleanup_garbage_now_does_not_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(tus, "_tus_dir", lambda: str(tmp_path))
    assert tus.cleanup_expired_tus_uploads(now={"s": 1}) == 0
    assert tus.cleanup_expired_tus_uploads(now=float("nan")) == 0


def test_expires_header_judged_record_only():
    rec = judged_tus_record(_record(), UID, MAX_LEN)
    assert tus._expires_header(rec).endswith("GMT")
    assert os.path.basename(tus._part_path(UID)) == f"{UID}.part"
