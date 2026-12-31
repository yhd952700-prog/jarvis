"""snapshot-check-c 20261227 guard: cloud snapshot residual faces.

Filename/meta identity, prune honesty, create-result shape,
delete failure, restore-result shape, bundle size match.
"""
import hashlib
import json

import pytest

from src.gateway import cloud_backup as cb

A = "snap-20260101T000000Z-aaaaaa"
B = "snap-20260102T000000Z-bbbbbb"
D = "snap-20260104T000000Z-dddddd"
E = "snap-20260105T000000Z-eeeeee"


@pytest.fixture()
def snap_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_CLOUD_BACKUP_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_CLOUD_BACKUP_RETENTION", raising=False)
    return tmp_path


def _meta(sid, created="2026-01-01T00:00:00+00:00", **kw):
    row = {"format": cb.SNAPSHOT_META_FORMAT, "snapshot_id": sid,
           "created_at": created, "exported_by": "alice",
           "bundle_bytes": 2, "bundle_sha256": "a" * 64}
    row.update(kw)
    return row


def _write(d, file_id, meta):
    (d / f"{file_id}.meta.json").write_text(json.dumps(meta))
    (d / f"{file_id}.bundle.json").write_text("{}")


def test_list_skips_filename_meta_mismatch_and_prune_keeps_real(
        snap_dir, monkeypatch):
    _write(snap_dir, A, _meta(B, "2026-01-01T00:00:00+00:00"))
    _write(snap_dir, B, _meta(B, "2026-01-02T00:00:00+00:00"))
    assert [m["snapshot_id"] for m in cb.list_snapshots()] == [B]
    monkeypatch.setenv("JARVIS_CLOUD_BACKUP_RETENTION", "1")
    assert cb._prune_locked() == []
    assert (snap_dir / f"{B}.meta.json").exists()
    assert (snap_dir / f"{B}.bundle.json").exists()


def test_sort_uses_snapshot_stamp_not_garbage_created_at(snap_dir):
    _write(snap_dir, A, _meta(A, "9999-99-99 garbage"))
    _write(snap_dir, B, _meta(B, "2026-01-02T00:00:00+00:00"))
    assert [m["snapshot_id"] for m in cb.list_snapshots()] == [B, A]
    assert cb.cloud_backup_status()["latest"]["snapshot_id"] == B


def test_prune_does_not_report_failed_unlink(snap_dir, monkeypatch):
    _write(snap_dir, B, _meta(B, "2026-01-02T00:00:00+00:00"))
    (snap_dir / f"{A}.meta.json").write_text(json.dumps(_meta(A)))
    (snap_dir / f"{A}.bundle.json").mkdir()  # unlink must fail
    monkeypatch.setenv("JARVIS_CLOUD_BACKUP_RETENTION", "1")
    assert cb._prune_locked() == []
    assert (snap_dir / f"{A}.meta.json").exists()  # still visible/retryable


def test_create_result_garbage_never_rides_or_crashes(
        snap_dir, monkeypatch):
    events = []

    class Mgr:
        def subtree_principals(self, actor):
            return [actor]

        def record_event(self, **kw):
            events.append(kw)

    monkeypatch.setattr(cb, "get_identity_manager", lambda: Mgr())

    def fake_export(**kw):
        cb.Path(kw["sealed_bundle_to"]).write_text('{"x": 1}')
        return {"bundle_bytes": {"secret": 1}, "manifest": [],
                "bundle_id": {"secret": 2}, "scope": {"secret": 3},
                "members": 1, "notice": {"secret": 4}}

    monkeypatch.setattr(cb._ab, "export_bundle", fake_export)
    out = cb.create_snapshot(actor="alice", scope="all",
                             passphrase="password123", is_root=True,
                             label="x")
    assert out["ok"] is True
    assert out["snapshot"]["bundle_bytes"] == len('{"x": 1}')
    assert out["snapshot"]["scope"] == "all"
    assert out["notice"] == ""
    stored = cb.list_snapshots()[0]
    assert stored["bundle_id"] == "" and stored["scope"] == "all"
    assert "secret" not in json.dumps(stored)
    assert "secret" not in json.dumps(events)


def test_delete_unlink_failure_is_neutral_error_not_crash(
        snap_dir, monkeypatch):
    (snap_dir / f"{D}.meta.json").write_text(json.dumps(_meta(D)))
    (snap_dir / f"{D}.bundle.json").mkdir()
    events = []

    class Mgr:
        def record_event(self, **kw):
            events.append(kw)

    monkeypatch.setattr(cb, "get_identity_manager", lambda: Mgr())
    with pytest.raises(Exception) as exc:
        cb.delete_snapshot(actor="alice", snapshot_id=D)
    assert "Is a directory" not in str(exc.value)
    assert events == []


def test_restore_non_dict_result_is_neutral_error(snap_dir, monkeypatch):
    monkeypatch.setattr(cb, "load_snapshot_bundle", lambda sid: {"x": 1})

    class Mgr:
        def account_root(self):
            return None

    monkeypatch.setattr(cb, "get_identity_manager", lambda: Mgr())
    monkeypatch.setattr(cb._ab, "import_bundle",
                        lambda **kw: ["not-a-dict"])
    with pytest.raises(Exception) as exc:
        cb.restore_snapshot(snapshot_id=D, passphrase="password123")
    assert "list indices" not in str(exc.value)


def test_load_rejects_bundle_size_mismatch(snap_dir):
    raw = b'{"x": "yyyyyyyyyy"}'
    (snap_dir / f"{E}.bundle.json").write_bytes(raw)
    meta = _meta(E, bundle_bytes=1,
                 bundle_sha256=hashlib.sha256(raw).hexdigest())
    (snap_dir / f"{E}.meta.json").write_text(json.dumps(meta))
    with pytest.raises(Exception):
        cb.load_snapshot_bundle(E)
    meta["bundle_bytes"] = len(raw)
    (snap_dir / f"{E}.meta.json").write_text(json.dumps(meta))
    assert cb.load_snapshot_bundle(E)["x"] == "yyyyyyyyyy"
