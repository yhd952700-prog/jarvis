"""prune-check guard: residual deletion surfaces fail closed.

Stamp symlink overwrite / duplicate-key fresh stamp, evidence
sandbox deep-fresh + symlinked fingerprint/secret files, allowlist
version prune deleting foreign files, goal-temp negative-age
deleting the only recovery copy + symlinked recovery candidate,
desktop cleanup garbage root / symlinked lock. Temp dirs only.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from src.common import temp_sweep

OLD = 40 * 24 * 3600


def _age(path, seconds=OLD):
    stamp = time.time() - seconds
    os.utime(path, (stamp, stamp))


def _sandbox(root: Path) -> Path:
    box = root / temp_sweep.EVIDENCE_DIR_NAME
    (box / "data").mkdir(parents=True)
    (box / "data" / "master.key").write_text("k", encoding="utf-8")
    (box / "capture_evidence.js").write_text("//x", encoding="utf-8")
    for item in (box, box / "data", box / "data" / "master.key",
                 box / "capture_evidence.js"):
        _age(item)
    return box


# --- temp_sweep stamp -------------------------------------------------

def test_stamp_write_never_follows_planted_symlink(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("keep-me", encoding="utf-8")
    stamp = tmp_path / "temp-sweep.stamp.json"
    planted = Path(f"{stamp}.{os.getpid()}.tmp")
    planted.symlink_to(victim)
    temp_sweep._write_stamp(str(stamp), str(tmp_path), 123)
    assert victim.read_text(encoding="utf-8") == "keep-me"
    assert json.loads(stamp.read_text(encoding="utf-8"))["mtime_ns"] == 123


def test_stamp_read_rejects_duplicate_keys_oversize_and_symlink(tmp_path):
    stamp = tmp_path / "s.json"
    stamp.write_text(
        '{"temp_dir": "x", "swept_at": 0, "swept_at": 9999999999}',
        encoding="utf-8")
    assert temp_sweep._read_stamp(str(stamp)) is None
    stamp.write_text('{"pad": "' + "y" * 70000 + '"}', encoding="utf-8")
    assert temp_sweep._read_stamp(str(stamp)) is None
    real = tmp_path / "real.json"
    real.write_text('{"temp_dir": "x"}', encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(real)
    assert temp_sweep._read_stamp(str(link)) is None


# --- evidence sandbox ---------------------------------------------------

def test_evidence_deep_fresh_file_keeps_sandbox(tmp_path):
    box = _sandbox(tmp_path)
    deep = box / "a" / "b" / "c" / "d" / "e"
    deep.mkdir(parents=True)
    (deep / "fresh.txt").write_text("new", encoding="utf-8")
    for item in (box / "a", box / "a" / "b", box / "a" / "b" / "c",
                 box / "a" / "b" / "c" / "d", deep, box):
        _age(item)
    stats = temp_sweep.sweep_stale_evidence_sandboxes(directory=str(tmp_path))
    assert stats["removed"] == 0 and box.exists()


def test_evidence_symlinked_anchor_is_not_fingerprint(tmp_path):
    outside = tmp_path / "outside.key"
    outside.write_text("k", encoding="utf-8")
    box = tmp_path / temp_sweep.EVIDENCE_DIR_NAME
    (box / "data").mkdir(parents=True)
    (box / "data" / "master.key").symlink_to(outside)
    (box / "capture_evidence.js").write_text("//x", encoding="utf-8")
    for item in (box, box / "data", box / "capture_evidence.js"):
        _age(item)
    stats = temp_sweep.sweep_stale_evidence_sandboxes(directory=str(tmp_path))
    assert stats["matched"] == 0 and box.exists()
    assert outside.read_text(encoding="utf-8") == "k"


def test_evidence_tighten_skips_symlinked_secret(tmp_path, monkeypatch):
    box = _sandbox(tmp_path)
    victim = tmp_path / "victim.json"
    victim.write_text("{}", encoding="utf-8")
    (box / "auth_secrets.json").symlink_to(victim)
    calls = []
    import src.common.fs_permissions as perms
    monkeypatch.setattr(
        perms, "ensure_restricted_to_current_user",
        lambda p: calls.append(str(p)) or True)
    temp_sweep._tighten_evidence_secrets(str(box))
    assert not any("auth_secrets" in c for c in calls)
    assert any("master.key" in c for c in calls)


# --- allowlist versions ---------------------------------------------------

def test_prune_versions_only_own_stamps(tmp_path, monkeypatch):
    from src.ai.host_command import allowlist as A
    monkeypatch.setenv(A.ALLOWLIST_FILE_ENV, str(tmp_path / "allow.json"))
    versions = tmp_path / A.ALLOWLIST_VERSIONS_DIRNAME
    versions.mkdir()
    for i in range(6):
        (versions / f"2026010{i + 1}T000000000000.json").write_text("{}")
    (versions / "29990101T000000000000.json").write_text("{}")  # future
    (versions / "foreign.json").write_text("{}")
    (versions / "notes.txt").write_text("x")
    A._prune_versions()
    names = sorted(p.name for p in versions.iterdir())
    assert "foreign.json" in names and "notes.txt" in names
    assert "29990101T000000000000.json" in names
    own = [n for n in names if n.startswith("2026")]
    assert len(own) == A.ALLOWLIST_MAX_VERSIONS
    assert "20260101T000000000000.json" not in names  # oldest pruned


def test_prune_versions_symlinked_dir_is_noop(tmp_path, monkeypatch):
    from src.ai.host_command import allowlist as A
    monkeypatch.setenv(A.ALLOWLIST_FILE_ENV, str(tmp_path / "allow.json"))
    target = tmp_path / "elsewhere"
    target.mkdir()
    for i in range(8):
        (target / f"2026010{i + 1}T000000000000.json").write_text("{}")
    (tmp_path / A.ALLOWLIST_VERSIONS_DIRNAME).symlink_to(target)
    A._prune_versions()
    assert len(list(target.iterdir())) == 8


# --- goal temps -----------------------------------------------------------

def test_goal_temp_cleanup_garbage_age_keeps_fresh(tmp_path):
    from src.gateway.ai_management import AIStateManager
    path = str(tmp_path / "goals.json")
    tmp = tmp_path / "goals.json.abc.tmp"
    tmp.write_text("{}", encoding="utf-8")
    for bad in (-99999.0, "false", {"x": 1}, None, float("nan"), True):
        AIStateManager._cleanup_goal_temps(path, bad)
        assert tmp.exists(), bad


def test_goal_tmp_candidates_exclude_symlink_and_dir(tmp_path):
    from src.gateway.ai_management import AIStateManager
    path = str(tmp_path / "goals.json")
    real = tmp_path / "goals.json.real.tmp"
    real.write_text("{}", encoding="utf-8")
    outside = tmp_path / "outside.json"
    outside.write_text('{"evil": 1}', encoding="utf-8")
    (tmp_path / "goals.json.link.tmp").symlink_to(outside)
    (tmp_path / "goals.json.dir.tmp").mkdir()
    cands = AIStateManager._goal_tmp_candidates(path)
    assert cands == [str(real)]


def test_goal_recovery_rejects_duplicate_keys_and_oversize(tmp_path):
    from src.gateway.ai_management import AIStateManager, GoalCorruptError
    path = tmp_path / "goals.json"
    path.write_text("{corrupt", encoding="utf-8")
    (tmp_path / "goals.json.dup.tmp").write_text(
        '{"a": 1, "a": 2}', encoding="utf-8")
    with pytest.raises(GoalCorruptError):
        AIStateManager._recover_corrupt_goals_file(
            str(path), ValueError("x"))


# --- desktop cleanup -------------------------------------------------------

def test_cleanup_instance_files_garbage_root(tmp_path):
    from src.desktop.service import cleanup_instance_files
    for bad in (123, {"x": 1}, None, "", ["x"]):
        outcome = cleanup_instance_files(bad)
        assert outcome["cleaned"] is False
        assert outcome["removed"] == []


def test_cleanup_instance_files_skips_symlinked_lock(tmp_path, monkeypatch):
    from src.desktop.service import cleanup_instance_files
    [monkeypatch.delenv(n, raising=False) for n in ("JARVIS_DATA_DIR", "JARVIS_INSTANCE_ROOT", "JARVIS_INSTANCE_DIR")]
    run = tmp_path / "run"
    run.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    (run / "instance.lock").symlink_to(victim)
    (run / "instance.json").write_text("{}", encoding="utf-8")
    outcome = cleanup_instance_files(tmp_path)
    assert victim.read_text(encoding="utf-8") == "keep"
    assert (run / "instance.lock").is_symlink()
    assert outcome["cleaned"] is False
