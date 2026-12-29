"""Rclone audit guard (patrol, design learned).

rclone/rclone: rsync for cloud storage, MIT, ~62k stars,
70+ backends, copy/sync/bisync/move, checksum integrity,
crypt remote, mount/serve. Jarvis stricter: named Space,
registered remotes only, destructive modes (sync deletes
at destination, bisync both ways, move deletes source)
need a dry run first and owner approval for deletions,
checksum verified, credentials owner-approved (real
accounts), encrypted before leaving for cloud, garbage
None never runs. Sync is not backup.
"""
from src.common.backup_value import (
    cloud_file_sync_may_run,
    judged_cloud_file_sync,
)

GOOD = dict(
    space_id="space-1",
    mode="copy",
    source_registered=True,
    dest_registered=True,
    dry_run_done=True,
    deletes_files=False,
    delete_approved=False,
    checksum_verified=True,
    encrypted_before_upload=True,
    credentials_owner_approved=True,
)


def test_registered_copy_runs():
    assert judged_cloud_file_sync(**GOOD) == "run"
    assert cloud_file_sync_may_run(**GOOD) is True
    assert judged_cloud_file_sync(
        **{**GOOD, "mode": "sync", "deletes_files": True,
           "delete_approved": True}) == "run"


def test_destructive_modes_need_dry_run_and_approval():
    assert judged_cloud_file_sync(
        **{**GOOD, "mode": "sync", "dry_run_done": False}
    ) == "refuse_no_dry_run"
    assert judged_cloud_file_sync(
        **{**GOOD, "mode": "bisync", "dry_run_done": False}
    ) == "refuse_no_dry_run"
    assert judged_cloud_file_sync(
        **{**GOOD, "mode": "sync", "deletes_files": True}
    ) == "refuse_delete_unapproved"
    assert judged_cloud_file_sync(
        **{**GOOD, "mode": "move"}
    ) == "refuse_delete_unapproved"
    assert judged_cloud_file_sync(
        **{**GOOD, "mode": "move", "delete_approved": True}
    ) == "run"


def test_registered_remotes_and_named_space():
    assert judged_cloud_file_sync(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"
    assert judged_cloud_file_sync(
        **{**GOOD, "source_registered": False}
    ) == "refuse_unregistered_remote"
    assert judged_cloud_file_sync(
        **{**GOOD, "dest_registered": False}
    ) == "refuse_unregistered_remote"
    assert judged_cloud_file_sync(
        **{**GOOD, "mode": "mirror"}) == "refuse_unknown_mode"


def test_integrity_encryption_credentials():
    assert judged_cloud_file_sync(
        **{**GOOD, "checksum_verified": False}
    ) == "refuse_no_checksum"
    assert judged_cloud_file_sync(
        **{**GOOD, "encrypted_before_upload": False}
    ) == "refuse_unencrypted_upload"
    assert judged_cloud_file_sync(
        **{**GOOD, "credentials_owner_approved": False}
    ) == "refuse_credentials_unapproved"


def test_garbage_none_never_runs():
    for bad in (None, True, 5, [], {}):
        assert judged_cloud_file_sync(
            **{**GOOD, "mode": bad}) is None
        assert cloud_file_sync_may_run(
            **{**GOOD, "space_id": bad}) is False
    assert judged_cloud_file_sync(
        **{**GOOD, "dry_run_done": 1}) is None
