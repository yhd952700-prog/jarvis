"""temp-check guard: predictable temp names must not follow symlinks.

Residual surfaces wrote ``<target>.tmp`` (or pid-suffixed variants)
with plain write/open, so a planted symlink at the predictable name
redirected the write outside the data directory. All such writes go
through the atomic_write sole authority (unpredictable mkstemp).
Temp dirs only.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"

# Files whose temp names are unpredictable by construction (random /
# uuid token) or are the sole authority itself.
_ALLOWED = {
    "common/atomic_write.py",
    "common/atomic_value.py",
    "common/temp_sweep.py",
    "common/instance_lock.py",
    "common/integrity_key.py",
    "desktop/auto_login.py",
    "ai/world_interface.py",
    "ai/model_config.py",
    "ai/team_store.py",
}

_PREDICTABLE = re.compile(
    r"""with_suffix\([^)]*\.tmp|with_name\([^)]*["']\.tmp["']"""
    r"""|\+ *["']\.tmp["']|/ *["'][^"']*\.tmp["']"""
    r"""|\.tmp-\{os\.getpid\(\)\}(?!\-\{)|\.\{os\.getpid\(\)\}\.tmp"""
    r"""|scrub\.tmp|registry\.json\.tmp"""
)


def test_no_predictable_temp_write_names_in_src():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        rel = path.relative_to(SRC).as_posix()
        if rel in _ALLOWED:
            continue
        for lineno, line in enumerate(
                path.read_text(encoding="utf-8", errors="replace")
                .splitlines(), 1):
            if _PREDICTABLE.search(line):
                offenders.append(f"{rel}:{lineno}: {line.strip()}")
    assert offenders == []


def test_tray_paused_write_never_follows_planted_symlink(tmp_path):
    from src.desktop.tray_state import _paused_path, write_paused

    victim = tmp_path / "victim.txt"
    victim.write_text("keep-me", encoding="utf-8")
    path = _paused_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".tmp").symlink_to(victim)
    write_paused(tmp_path, True, employees=2)
    assert victim.read_text(encoding="utf-8") == "keep-me"
    assert json.loads(path.read_text(encoding="utf-8"))["paused"] is True


def test_fulltext_meta_write_never_follows_planted_symlink(tmp_path):
    from src.common.fulltext_search import ScopedFullTextIndex

    victim = tmp_path / "victim.txt"
    victim.write_text("keep-me", encoding="utf-8")
    index = ScopedFullTextIndex(tmp_path / "idx", "scope-a")
    index._meta_path.parent.mkdir(parents=True, exist_ok=True)
    index._meta_path.with_suffix(".tmp").symlink_to(victim)
    index._write_meta({"fingerprint": "abc"})
    assert victim.read_text(encoding="utf-8") == "keep-me"
    assert json.loads(
        index._meta_path.read_text(encoding="utf-8"))["fingerprint"] == "abc"


def test_checkpoint_write_never_follows_planted_symlink(tmp_path):
    from src.tasks.checkpoint import CheckpointedBatch

    victim = tmp_path / "victim.txt"
    victim.write_text("keep-me", encoding="utf-8")
    writer = CheckpointedBatch.__new__(CheckpointedBatch)
    writer.checkpoint_path = tmp_path / "ckpt.json"
    writer.output_path = tmp_path / "out.jsonl"
    writer.scope = "s"
    writer.interval = 10
    writer.checkpoint_path.with_suffix(".tmp").symlink_to(victim)
    writer._write_checkpoint([{"id": "a"}])
    assert victim.read_text(encoding="utf-8") == "keep-me"
    assert json.loads(
        writer.checkpoint_path.read_text(encoding="utf-8"))["last_id"] == "a"
