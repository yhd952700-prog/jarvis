"""restore-check-d guard 20261227: CLI stage/commit/rollback/verify shapes.

恢复提交面：final/stage 符号链接绝不跟随写/读目录外、提交中途
失败绝不留半恢复、sqlite="false" 绝不删 sidecar、回滚绝不删
链接/目录、verify 垃圾 id 绝不回吐。探针只临时目录。
"""
from __future__ import annotations

import pytest

from src.cli.backup_commands import BackupCommandManager as M


def test_commit_refuses_symlink_final_and_stage(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL")
    stage = tmp_path / "stage.txt"
    stage.write_text("RESTORED")
    final = tmp_path / "out" / "f.txt"
    final.parent.mkdir()
    final.symlink_to(victim)
    with pytest.raises(ValueError):
        M._commit_restore([(stage, final)])
    assert victim.read_text() == "ORIGINAL"

    secret = tmp_path / "secret.txt"
    secret.write_text("SECRET")
    link_stage = tmp_path / "link-stage.txt"
    link_stage.symlink_to(secret)
    out = tmp_path / "out2.txt"
    with pytest.raises(ValueError):
        M._commit_restore([(link_stage, out)])
    assert not out.exists()


def test_commit_failure_leaves_no_partial(tmp_path):
    s1 = tmp_path / "s1"
    s1.write_text("one")
    f1 = tmp_path / "out" / "a.txt"
    f2 = tmp_path / "out" / "b.txt"
    with pytest.raises(ValueError):
        M._commit_restore([(s1, f1), (tmp_path / "missing", f2)])
    assert not f1.exists()
    assert not f2.exists()


def test_commit_garbage_shapes_neutral(tmp_path):
    stage = tmp_path / "s"
    stage.write_text("x")
    for bad in [None, "x", [(stage,)], [({"api_key": "SECRET"}, tmp_path / "o")],
                [(stage, tmp_path / "o"), (stage, tmp_path / "o")]]:
        with pytest.raises(ValueError) as ei:
            M._commit_restore(bad)
        assert "SECRET" not in str(ei.value)


def test_stage_sqlite_false_string_keeps_sidecar(tmp_path):
    mgr = M.__new__(M)
    stage_root = tmp_path / "stage"
    (stage_root / "00000").mkdir(parents=True)
    wal = stage_root / "00000" / "db.sqlite-wal"
    wal.write_text("WAL")
    plan = [(tmp_path / "db.sqlite",
             {"type": "file", "content": "aGVsbG8=", "sqlite": "false"}, 5)]
    mgr._stage_restore(plan, stage_root)
    assert wal.exists()


def test_stage_garbage_plan_neutral(tmp_path):
    mgr = M.__new__(M)
    for bad in [None, [(tmp_path / "f", {"api_key": "SECRET"}, "x")],
                [({"x": 1}, {}, 0)], [(tmp_path / "..", {}, 0)]]:
        with pytest.raises(ValueError) as ei:
            mgr._stage_restore(bad, tmp_path / "stage")
        assert "SECRET" not in str(ei.value)


def test_rollback_only_regular_files_and_real_dirs(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("KEEP")
    link = tmp_path / "link.txt"
    link.symlink_to(victim)
    real_dir = tmp_path / "realdir"
    real_dir.mkdir()
    link_dir = tmp_path / "linkdir"
    link_dir.symlink_to(real_dir, target_is_directory=True)
    created = tmp_path / "created.txt"
    created.write_text("new")
    M._rollback_restore([link, real_dir, created], [link_dir], set())
    assert victim.read_text() == "KEEP"
    assert link.is_symlink()
    assert real_dir.is_dir()
    assert link_dir.is_symlink()
    assert not created.exists()
    # garbage shapes: no crash, no deletion
    M._rollback_restore([{"api_key": "SECRET"}], "x", {"a": 1})
    assert victim.exists()


def test_verify_garbage_id_no_echo(tmp_path):
    mgr = M(data_dir=tmp_path / "data", backup_dir=tmp_path / "backups")
    for bad in [{"api_key": "SECRET"}, "x" * 5000, None, 123, "../etc"]:
        with pytest.raises(ValueError) as ei:
            mgr.verify_backup(bad)
        assert "SECRET" not in str(ei.value)
        assert "x" * 100 not in str(ei.value)
