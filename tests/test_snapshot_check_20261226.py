"""snapshot-check 20261226 guard: cloud snapshot meta/settings shape."""
import json

import pytest

from src.gateway import cloud_backup as cb

SID = "snap-20260101T000000Z-abcdef"


@pytest.fixture()
def snap_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_CLOUD_BACKUP_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_CLOUD_BACKUP_RETENTION", raising=False)
    return tmp_path


def _write_meta(d, meta, sid=SID):
    (d / f"{sid}.meta.json").write_text(json.dumps(meta))


def test_settings_false_flag_and_garbage_retention(snap_dir):
    cb._write_settings({"retention": True, "cloud_upload_enabled": "false"})
    assert cb.cloud_upload_enabled() is False
    assert cb.effective_retention() == cb.DEFAULT_RETENTION
    cb._write_settings({"retention": 2.9, "cloud_upload_enabled": 1})
    assert cb.cloud_upload_enabled() is False
    assert cb.effective_retention() == cb.DEFAULT_RETENTION
    cb._write_settings({"retention": 3, "cloud_upload_enabled": True})
    assert cb.cloud_upload_enabled() is True
    assert cb.effective_retention() == 3


def test_set_retention_rejects_bool_float_container(snap_dir):
    for bad in (True, 3.9, {"x": 1}, "3", None):
        with pytest.raises(Exception):
            cb.set_retention(bad)
    assert cb.set_retention(4) == 4


def test_public_meta_cleans_containers_and_counts(snap_dir):
    out = cb._public_meta({
        "snapshot_id": {"token": "x"}, "created_at": ["t"],
        "label": {"a": 1}, "scope": ["all"], "members": -5,
        "files": "x", "bytes": True, "bundle_bytes": float("nan"),
    })
    assert out == {"snapshot_id": "", "created_at": "", "label": "",
                   "scope": "", "members": 0, "files": 0, "bytes": 0,
                   "bundle_bytes": 0}


def test_status_survives_garbage_meta_and_visibility(snap_dir):
    meta = {"format": cb.SNAPSHOT_META_FORMAT, "snapshot_id": SID,
            "created_at": {"x": 1}, "exported_by": {"token": "t"},
            "bundle_bytes": {"x": 1}, "members": -1}
    _write_meta(snap_dir, meta)
    status = cb.cloud_backup_status()
    assert status["count"] == 1 and status["total_bytes"] == 0
    # container exported_by never matches a repr-shaped actor
    assert cb._snapshot_visible(meta, "{'token': 't'}") is False
    assert cb.list_snapshots(actor="alice") == []


def test_load_rejects_id_mismatch_and_missing_checksum(snap_dir):
    meta = {"format": cb.SNAPSHOT_META_FORMAT,
            "snapshot_id": "snap-20260102T000000Z-123456",
            "bundle_sha256": "", "exported_by": "alice"}
    _write_meta(snap_dir, meta)
    (snap_dir / f"{SID}.bundle.json").write_text('{"x": 1}')
    with pytest.raises(Exception):
        cb.load_snapshot_bundle(SID)
    # matching id but empty checksum: no unverified bundle into restore
    meta["snapshot_id"] = SID
    _write_meta(snap_dir, meta)
    with pytest.raises(Exception):
        cb.load_snapshot_bundle(SID)


def test_restic_snapshot_id_and_seed_shape():
    from src.backup import restic_engine as re_

    with pytest.raises((TypeError, ValueError)):
        re_._password_from_seed("x" * 32)
    with pytest.raises((TypeError, ValueError)):
        re_.restic_restore_verify(
            cb.Path("/tmp"), b"x" * 32, {"token": "t"}, cb.Path("/tmp"), {})
