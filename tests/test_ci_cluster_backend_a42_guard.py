"""A42 guard: backup topic paths + tampered archive metadata.

CI 52942131630: test_missing_password_is_readable died in
BackupManager.__post_init__ because the pytest tmp dir
``test_missing_password_is_reada0`` read as a labelled
credential (password_<digit-word>) and every backup path
under it refused; test_verify_backup_detects_tampering
crashed with zlib.error because _metadata_from_archive did
not catch it (tampered .gz must read unreadable, verify
reports tampering instead of crashing).
"""

from src.common.backup_value import judged_optional_path_text


def test_topic_directory_paths_keep():
    assert judged_optional_path_text(
        "/tmp/pytest-of-runner/pytest-0/"
        "test_missing_password_is_reada0/backups")
    assert judged_optional_path_text(
        "/tmp/test_wrong_password_leaves0/backups")
    assert judged_optional_path_text("/home/user/backups") == \
        "/home/user/backups"


def test_labelled_credential_segments_still_refuse():
    # Label-first / short labelled segments keep the
    # labelled-credential judgement.
    assert judged_optional_path_text(
        "/tmp/password_is_reada0/backups") is False
    assert judged_optional_path_text(
        "/tmp/my_password_hunter2/backups") is False


def test_tampered_gzip_metadata_reads_unreadable(tmp_path):
    from src.cli.backup_commands import BackupCommandManager

    archive = tmp_path / "backup_tampered.gz"
    archive.write_bytes(b"tampered archive")
    assert BackupCommandManager._metadata_from_archive(
        archive) is None
    truncated = tmp_path / "backup_truncated.gz"
    truncated.write_bytes(b"\x1f\x8b\x08\x00" + b"\x00" * 20)
    assert BackupCommandManager._metadata_from_archive(
        truncated) is None
