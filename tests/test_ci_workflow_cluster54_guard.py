"""Workflow cluster54 guard: ScanCode shards must cover the whole repo.

scancode.yml calls itself a "full-repo license scan" sharded across
8 matrix legs, but the shard target lists were hand-enumerated when
the repo had far fewer top-level directories. By 2026-12-31 the tree
had grown 132 top-level evidence directories (126 click-audit-b*,
click-audit-b325-after, shots-fe-cmd-*, w2/w3/w4-frontend-shots)
holding 403 tracked files that belonged to NO shard: the weekly
scan reported its BLOCK/WARN counts as if they covered the repo
while silently never opening those trees. A new top-level directory
landing tomorrow would join the blind spot the same way.

The rest shard now carries glob tokens (click-audit-* etc.), which
the unquoted TARGET_ARR=($TARGETS) expansion resolves in the shell;
a glob matching nothing stays literal and scancode errors on the
missing path instead of skipping quietly. This guard pins the
coverage itself: every tracked top-level directory must match a
shard target token (exact name or glob), and every target token
must match at least one tracked path, so a renamed/removed target
also goes red instead of scanning nothing.
"""
from __future__ import annotations

import fnmatch
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCANCODE = ROOT / ".github" / "workflows" / "scancode.yml"


def _shard_targets() -> list[str]:
    data = yaml.safe_load(SCANCODE.read_text(encoding="utf-8"))
    include = data["jobs"]["scancode"]["strategy"]["matrix"]["include"]
    assert len(include) >= 8, f"scancode shards shrank: {len(include)}"
    tokens: list[str] = []
    for leg in include:
        targets = leg["targets"]
        if targets == "__ROOT_FILES__":
            continue  # root-files leg covers tracked root-level files
        tokens.extend(targets.split())
    assert len(tokens) >= 30, f"scancode target census shrank: {tokens}"
    return tokens


def _tracked_top_level() -> tuple[set[str], set[str]]:
    # -z: plain ls-files C-quotes non-ASCII paths ("docs/spec/.."),
    # inventing quoted top-level dirs that match no shard.
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True,
        text=True, timeout=120, check=True,
    ).stdout.replace("\0", "\n")
    dirs: set[str] = set()
    files: set[str] = set()
    for line in out.splitlines():
        if "/" in line:
            dirs.add(line.split("/", 1)[0])
        elif line:
            files.add(line)
    assert len(dirs) >= 30, f"tracked top-level census shrank: {len(dirs)}"
    return dirs, files


def test_every_tracked_top_level_dir_is_in_a_scancode_shard():
    tokens = _shard_targets()
    dirs, _files = _tracked_top_level()
    uncovered = sorted(
        d for d in dirs
        if not any(fnmatch.fnmatchcase(d, tok) for tok in tokens)
    )
    assert not uncovered, (
        "top-level directories in no ScanCode shard (the 'full-repo' "
        f"scan silently skips them): {uncovered}"
    )


def test_every_scancode_target_token_matches_a_tracked_path():
    tokens = _shard_targets()
    dirs, files = _tracked_top_level()
    names = dirs | files
    stale = sorted(
        tok for tok in tokens
        if not any(fnmatch.fnmatchcase(name, tok) for name in names)
    )
    assert not stale, (
        f"ScanCode target tokens matching no tracked path: {stale}"
    )
