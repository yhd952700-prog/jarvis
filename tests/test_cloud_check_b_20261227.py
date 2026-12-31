"""cloud-check-b 20261227 guard: cloud residual faces.

Upload bundle verification, restore result/passphrase/actor,
create partial failure, settings/meta bounds, stored-meta cleaning.
"""
import hashlib
import json
from pathlib import Path

import pytest

from src.gateway import cloud_backup as cb

SID = "snap-20260101T000000Z-abcdef"
OTHER = "snap-20260102T000000Z-bbbbbb"
RAW = b'{"x": 1}'


@pytest.fixture()
def snap_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_CLOUD_BACKUP_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_CLOUD_BACKUP_RETENTION", raising=False)
    return tmp_path


def _write_meta(d, sid=SID, raw=RAW, **kw):
    meta = {"format": cb.SNAPSHOT_META_FORMAT, "snapshot_id": sid,
            "created_at": "2026-01-01T00:00:00+00:00",
            "exported_by": "alice", "label": "x", "scope": "all",
            "members": 1, "files": 2, "bytes": 3,
            "bundle_id": "b1", "bundle_bytes": len(raw),
            "bundle_sha256": hashlib.sha256(raw).hexdigest()}
    meta.update(kw)
    (d / f"{sid}.meta.json").write_text(json.dumps(meta))
    return meta


def test_upload_missing_or_corrupt_bundle_never_calls_provider(snap_dir):
    _write_meta(snap_dir)
    cb._write_settings({"cloud_upload_enabled": True, "retention": 5})
    calls = []

    class P:
        def upload(self, path, meta):
            calls.append((path, meta))
            return {"ok": True, "remote_id": "r1"}

    out = cb.upload_snapshot(SID, provider=P())  # bundle missing
    assert out["ok"] is False and out["status"] != "uploaded"
    assert calls == []
    (snap_dir / f"{SID}.bundle.json").write_bytes(b"corrupt!")
    out = cb.upload_snapshot(SID, provider=P())  # sha/size mismatch
    assert out["ok"] is False and calls == []
    (snap_dir / f"{SID}.bundle.json").write_bytes(RAW)
    out = cb.upload_snapshot(SID, provider=P())
    assert out["ok"] is True and len(calls) == 1


def test_upload_meta_identity_mismatch_never_calls_provider(snap_dir):
    _write_meta(snap_dir, sid=SID)
    meta = json.loads((snap_dir / f"{SID}.meta.json").read_text())
    meta["snapshot_id"] = OTHER
    (snap_dir / f"{SID}.meta.json").write_text(json.dumps(meta))
    (snap_dir / f"{SID}.bundle.json").write_bytes(RAW)
    cb._write_settings({"cloud_upload_enabled": True, "retention": 5})
    calls = []

    class P:
        def upload(self, path, meta):
            calls.append(meta)
            return {"ok": True}

    out = cb.upload_snapshot(SID, provider=P())
    assert out["ok"] is False and calls == []


def test_upload_result_text_is_redacted(snap_dir):
    _write_meta(snap_dir)
    (snap_dir / f"{SID}.bundle.json").write_bytes(RAW)
    cb._write_settings({"cloud_upload_enabled": True, "retention": 5})

    class P:
        def upload(self, path, meta):
            return {"ok": True, "message": "token=LEAKMSG done",
                    "url": "https://x.test/?token=LEAKURL"}

    out = cb.upload_snapshot(SID, provider=P())
    assert out["ok"] is True
    assert "LEAKMSG" not in json.dumps(out)
    assert "LEAKURL" not in json.dumps(out)


def test_restore_result_cleaned_and_ok_false_is_error(snap_dir, monkeypatch):
    _write_meta(snap_dir)
    (snap_dir / f"{SID}.bundle.json").write_bytes(RAW)

    class Mgr:
        def account_root(self):
            return object()

    monkeypatch.setattr(cb, "get_identity_manager", lambda: Mgr())
    seen = {}

    def fake_import(**kw):
        seen.update(kw)
        return {"ok": True, "token": "LEAK1",
                "nested": {"secret": "LEAK2"},
                "manifest": {"token": "LEAK3"},
                "token_policy": {"x": "LEAK4"},
                "accounts": 2, "credentials": "false",
                "goals": {"restored": 3, "token": "LEAK5",
                          "junk": {"secret": 1}},
                "workbench": {"groups": 1, "bots": 2},
                "notice": "done token=LEAK6"}

    monkeypatch.setattr(cb._ab, "import_bundle_for_account", fake_import)
    out = cb.restore_snapshot(snapshot_id=SID, passphrase="password123",
                              actor="  alice  ")
    assert seen["actor"] == "alice"
    assert out["ok"] is True and out["accounts"] == 2
    assert out["credentials"] == 0
    assert out["goals"] == {"restored": 3}
    assert out["workbench"] == {"groups": 1, "bots": 2}
    assert "LEAK" not in json.dumps(out)

    monkeypatch.setattr(cb._ab, "import_bundle_for_account",
                        lambda **kw: {"ok": False, "error": "nope"})
    with pytest.raises(Exception):
        cb.restore_snapshot(snapshot_id=SID, passphrase="password123",
                            actor="alice")


def test_restore_rejects_huge_passphrase_before_import(snap_dir, monkeypatch):
    _write_meta(snap_dir)
    (snap_dir / f"{SID}.bundle.json").write_bytes(RAW)
    called = []
    monkeypatch.setattr(cb._ab, "import_bundle",
                        lambda **kw: called.append(kw))
    monkeypatch.setattr(cb._ab, "import_bundle_for_account",
                        lambda **kw: called.append(kw))
    with pytest.raises(Exception):
        cb.restore_snapshot(snapshot_id=SID, passphrase="p" * 5000,
                            actor="alice")
    assert called == []


def test_create_meta_write_failure_cleans_orphan_neutral(snap_dir, monkeypatch):
    events = []

    class Mgr:
        def subtree_principals(self, actor):
            return [actor]

        def record_event(self, **kw):
            events.append(kw)

    monkeypatch.setattr(cb, "get_identity_manager", lambda: Mgr())

    def fake_export(**kw):
        Path(kw["sealed_bundle_to"]).write_text('{"x": 1}')
        return {"bundle_id": "b1", "members": 1,
                "manifest": {"files": 1, "bytes": 2}, "notice": "ok"}

    monkeypatch.setattr(cb._ab, "export_bundle", fake_export)
    # meta 落盘走 atomic_write_json 单权威（不再 Path.write_text），
    # 故障注入必须打在真写缝上，否则测的是不存在的路径。
    import src.common.atomic_write as aw

    def boom(path, *a, **k):
        if str(path).endswith(".meta.json"):
            raise OSError("disk full SECRET_PATH")
        raise AssertionError(f"unexpected atomic write: {path}")

    monkeypatch.setattr(aw, "atomic_write_json", boom)
    with pytest.raises(Exception) as exc:
        cb.create_snapshot(actor="alice", scope="all",
                           passphrase="password123", is_root=True)
    assert "SECRET_PATH" not in str(exc.value)
    assert list(snap_dir.glob("snap-*")) == []
    assert events == []


def test_settings_and_meta_oversize_bounded(snap_dir):
    _write_meta(snap_dir, label="L" * 100000, token="LEAKMETA")
    (snap_dir / f"{SID}.bundle.json").write_bytes(RAW)
    listed = cb.list_snapshots()
    assert len(listed) == 1
    assert "token" not in listed[0]
    assert len(listed[0]["label"]) <= 80
    # oversize meta file: skipped in list, broken on direct read
    big = {"format": cb.SNAPSHOT_META_FORMAT, "snapshot_id": OTHER,
           "label": "L" * 2_000_000}
    (snap_dir / f"{OTHER}.meta.json").write_text(json.dumps(big))
    assert [m["snapshot_id"] for m in cb.list_snapshots()] == [SID]
    with pytest.raises(Exception):
        cb._read_meta(OTHER)
    # oversize settings: read as empty, upload stays off
    (snap_dir / "settings.json").write_text(json.dumps(
        {"cloud_upload_enabled": True, "pad": "x" * 2_000_000}))
    assert cb._read_settings() == {}
    assert cb.cloud_upload_enabled() is False


def test_set_retention_write_failure_is_neutral(snap_dir):
    (snap_dir / "settings.json").mkdir()
    with pytest.raises(Exception) as exc:
        cb.set_retention(3)
    assert str(snap_dir) not in str(exc.value)
