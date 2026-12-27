"""backup-check 20261227 guards: auto_backup entry + CLI source shapes."""
import pytest

from src.backup import auto_backup as ab
from src.cli.backup_commands import BackupCommandManager

SECRET = "SECRET-XYZ"
BAD_DIRS = [{"api_key": SECRET}, None, 123, b"/tmp", ["x"], "", "   ", "a\x00b"]


def test_data_dir_garbage_rejected_everywhere(tmp_path):
    for bad in BAD_DIRS:
        for fn in (ab.load_backup_key, ab.list_local_backups,
                   ab.auto_backup_status, ab.run_temp_restore_drill,
                   ab.auto_backup_source_paths):
            with pytest.raises(ValueError) as exc:
                fn(bad)
            assert SECRET not in str(exc.value)
        with pytest.raises(ValueError):
            ab.run_daily_auto_backup(bad, respect_resource_pressure=False)
        with pytest.raises(ValueError):
            ab.run_pre_restore_snapshot(bad)


def test_data_dir_file_rejected(tmp_path):
    f = tmp_path / "afile"
    f.write_text("x")
    for fn in (ab.list_local_backups, ab.auto_backup_status,
               ab.run_temp_restore_drill, ab.load_backup_key):
        with pytest.raises(ValueError):
            fn(f)


def test_backup_key_dir_and_short_key_human_error(tmp_path):
    (tmp_path / "backup.key").mkdir()
    with pytest.raises(ValueError):
        ab.load_backup_key(tmp_path)
    assert ab.auto_backup_status(tmp_path)["key_exists"] is False
    (tmp_path / "backup.key").rmdir()
    (tmp_path / "backup.key").write_bytes(b"x" * 10)
    with pytest.raises(ValueError) as exc:
        ab.load_backup_key(tmp_path)
    assert "not a machine-bound" not in str(exc.value)


def test_knowledge_file_not_a_source(tmp_path):
    (tmp_path / "knowledge").write_text("x")
    sources = ab.auto_backup_source_paths(tmp_path)
    assert all(p.name != "knowledge" for p in sources.values())
    (tmp_path / "knowledge").unlink()
    (tmp_path / "knowledge").mkdir()
    sources = ab.auto_backup_source_paths(tmp_path)
    assert any(p.name == "knowledge" for p in sources.values())


def test_cli_resolve_sources_shapes(tmp_path):
    m = BackupCommandManager(data_dir=str(tmp_path))
    assert [s.value for s in m._resolve_sources("config")] == ["config"]
    before = dict(m._source_paths)
    for bad in (123, [{"api_key": SECRET}], [None], [""], ["   "], ["a\x00b"]):
        with pytest.raises(ValueError) as exc:
            m._resolve_sources(bad)
        assert SECRET not in str(exc.value)
    assert m._source_paths == before


def test_valid_paths_still_work(tmp_path):
    assert ab.list_local_backups(tmp_path) == {"backups": [], "snapshots": []}
    status = ab.auto_backup_status(str(tmp_path))
    assert status["latest"] is None and status["key_exists"] is False
    drill = ab.run_temp_restore_drill(tmp_path)
    assert drill["ok"] is False and drill["backup_id"] is None
