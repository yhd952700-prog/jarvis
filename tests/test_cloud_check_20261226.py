"""cloud-check 20261226 guard: upload/create/settings residual shape."""
import hashlib
import json

import pytest

from src.gateway import cloud_backup as cb

SID = "snap-20260101T000000Z-abcdef"


@pytest.fixture()
def snap_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_CLOUD_BACKUP_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_CLOUD_BACKUP_RETENTION", raising=False)
    meta = {"format": cb.SNAPSHOT_META_FORMAT, "snapshot_id": SID,
            "bundle_bytes": 2,
            "bundle_sha256": hashlib.sha256(b"{}").hexdigest(),
            "exported_by": "alice",
            "label": "x", "token": "SECRET", "approval_id": "A0"}
    (tmp_path / f"{SID}.meta.json").write_text(json.dumps(meta))
    (tmp_path / f"{SID}.bundle.json").write_text("{}")
    return tmp_path


def test_upload_false_result_never_fake_uploaded(snap_dir):
    cb._write_settings({"cloud_upload_enabled": True, "retention": 5})
    class P:
        def upload(self, path, meta):
            assert "token" not in meta and "approval_id" not in meta
            return {"ok": "false", "token": "LEAK", "approval_id": "A1"}
    out = cb.upload_snapshot(SID, provider=P())
    assert out["ok"] is False and out["status"] != "uploaded"
    assert "LEAK" not in json.dumps(out)

    class P2:
        def upload(self, path, meta):
            return False
    assert cb.upload_snapshot(SID, provider=P2())["ok"] is False

    class P3:
        def upload(self, path, meta):
            raise RuntimeError("boom token=LEAK")
    out = cb.upload_snapshot(SID, provider=P3())
    assert out["ok"] is False and "LEAK" not in json.dumps(out)

    class P4:
        def upload(self, path, meta):
            return {"ok": True, "remote_id": "r1", "token": "LEAK",
                    "nested": {"secret": 1}}
    out = cb.upload_snapshot(SID, provider=P4())
    assert out["ok"] is True and out["status"] == "uploaded"
    assert "LEAK" not in json.dumps(out)


def test_settings_whitelist_strips_sensitive_unknown(snap_dir):
    (snap_dir / "settings.json").write_text(json.dumps(
        {"cloud_upload_enabled": True, "retention": 5,
         "token": "SECRET2", "approval_id": "A2", "junk": {"x": 1}}))
    assert cb.set_retention(3) == 3
    saved = json.loads((snap_dir / "settings.json").read_text())
    assert saved == {"cloud_upload_enabled": True, "retention": 3}


def test_create_rejects_garbage_args_before_export(snap_dir, monkeypatch):
    called = []
    monkeypatch.setattr(cb._ab, "export_bundle",
                        lambda **kw: called.append(kw))
    for kw in (
        dict(actor=["alice"], scope="all", passphrase="password1",
             is_root=True),
        dict(actor="alice", scope={"x": 1}, passphrase="password1",
             is_root=True),
        dict(actor="alice", scope="banana", passphrase="password1",
             is_root=True),
        dict(actor="alice", scope="all", passphrase=12345678,
             is_root=True),
        dict(actor="alice", scope="all", passphrase="short",
             is_root=True),
        dict(actor="alice", scope="all", passphrase="password1",
             is_root="false"),
        dict(actor="alice", scope="all", passphrase="password1",
             is_root=True, label={"y": 2}),
    ):
        with pytest.raises(Exception):
            cb.create_snapshot(**kw)
    assert called == []


def test_delete_rejects_container_actor(snap_dir):
    with pytest.raises(Exception):
        cb.delete_snapshot(actor=["alice"], snapshot_id=SID)
    assert (snap_dir / f"{SID}.meta.json").exists()
