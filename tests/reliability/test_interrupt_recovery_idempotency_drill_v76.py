"""I/J v76 drill: Agent interrupt recovery + idempotency (reliability-26426521).

Acceptance: kill mid-task, resume without duplicate side effects.

Unlike the in-process crash simulations, every scenario here runs the goal
in a real child process and hard-kills it with SIGKILL while a task is
in flight, then resumes the SAME goal id + pinned plan snapshot in a fresh
process against the same journal.  Side effects are counted from an
append-only effects log written by the executor itself, so "duplicate side
effects 0" is measured on disk, not asserted from status flags.

Plan shape (sequential dependencies t1 -> t2 -> t3):
  t1 SendFirst  network_bus (hard side effect, non-reentrant)
  t2 Second     capability under test, hangs in the child until killed
  t3 SendThird  network_bus (hard side effect, non-reentrant)
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
assert (ROOT / "src" / "kernels").is_dir(), f"ROOT misresolved: {ROOT}"

_CHILD = '''
import json, sys, time
from pathlib import Path
from src.kernels.execution import ExecutionEngine, ExecutionJournal, Goal

db, effects, mode, cap2, hang_task, hang_before = sys.argv[1:7]
effects = Path(effects)


def executor(capability_id, inputs, *, action_id=None):
    name = inputs["name"]
    if mode == "kill" and name == hang_task and hang_before == "1":
        # exec_started is journaled (committed) before the executor is
        # called, so entering this branch proves the journal row exists.
        # Signal the parent: waiting only for the previous task's effect
        # plus a fixed sleep races slow runners -- the kill can land
        # before this task starts, and resume then legitimately re-runs
        # it (CI run 53319502021 shard 28: all tasks completed).
        (effects.parent / "hang-started").write_text(name, encoding="utf-8")
        time.sleep(60)  # exec_started is journaled, effect not yet landed
    with effects.open("a", encoding="utf-8") as fh:
        fh.write(name + "-" + mode + "\\n")
    if mode == "kill" and name == hang_task:
        time.sleep(60)  # effect landed, result never returns: SIGKILL lands here
    if mode != "kill" and name == "t3":
        time.sleep(1)  # widen the concurrent-resume overlap window
    return {"success": True, "name": name}


engine = ExecutionEngine(journal=ExecutionJournal(db))
engine.set_capability_executor(executor)
specs = [
    {"id": "t1", "name": "SendFirst", "capability_id": "network_bus",
     "inputs": {"name": "t1"}},
    {"id": "t2", "name": "Second", "capability_id": cap2,
     "inputs": {"name": "t2"}, "dependencies": ["t1"]},
    {"id": "t3", "name": "SendThird", "capability_id": "network_bus",
     "inputs": {"name": "t3"}, "dependencies": ["t2"]},
]
ctx = engine.execute_goal(
    Goal(id="goal-drill-v76", natural_language="drill", scope="L1"),
    pinned_tasks=specs,
)
print("RESULT " + json.dumps({
    "plan": ctx.plan.status.value,
    "tasks": [[t.name, t.status.value, t.error] for t in ctx.plan.tasks],
}), flush=True)
'''


def _env(tmp_path: Path) -> dict:
    return dict(
        os.environ,
        PYTHONPATH=str(ROOT),
        AUDIT_DB_PATH=str(tmp_path / "audit.db"),
        JARVIS_WORKSPACE_ROOT=str(tmp_path),
    )


def _spawn(tmp_path: Path, mode: str, cap2: str, hang_task: str = "t2",
           hang_before: str = "0") -> subprocess.Popen:
    script = tmp_path / "child.py"
    if not script.exists():
        script.write_text(_CHILD, encoding="utf-8")
    return subprocess.Popen(
        [sys.executable, str(script), str(tmp_path / "j.db"),
         str(tmp_path / "effects.log"), mode, cap2, hang_task, hang_before],
        env=_env(tmp_path), stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True,
    )


def _effects(tmp_path: Path) -> list:
    path = tmp_path / "effects.log"
    if not path.exists():
        return []
    return [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln]


def _kill_mid_task(tmp_path: Path, cap2: str, hang_task: str = "t2",
                   hang_before: str = "0", expect_effects: int = 2) -> None:
    proc = _spawn(tmp_path, "kill", cap2, hang_task, hang_before)
    try:
        deadline = time.time() + 60
        while time.time() < deadline:
            if len(_effects(tmp_path)) >= expect_effects:
                break
            assert proc.poll() is None, "child exited before the kill point"
            time.sleep(0.05)
        else:
            raise AssertionError(f"kill point never reached: {_effects(tmp_path)}")
        if hang_before == "1":
            # The effect count above only proves the *previous* task ran;
            # it does not prove the hang task started.  Wait for the
            # executor-entry marker (written after exec_started is
            # committed, before the effect lands) so the SIGKILL point
            # is deterministic on slow runners instead of a fixed sleep.
            marker = tmp_path / "hang-started"
            deadline = time.time() + 60
            while time.time() < deadline:
                if marker.exists():
                    break
                assert proc.poll() is None, "child exited before hang point"
                time.sleep(0.05)
            else:
                raise AssertionError(
                    f"hang point never reached: {_effects(tmp_path)}")
            assert marker.read_text(encoding="utf-8") == hang_task
        proc.send_signal(signal.SIGKILL)
        proc.communicate(timeout=30)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate(timeout=30)
    assert proc.returncode == -signal.SIGKILL


def _resume(tmp_path: Path, mode: str, cap2: str) -> dict:
    proc = _spawn(tmp_path, mode, cap2)
    out, _ = proc.communicate(timeout=120)
    lines = [ln for ln in out.splitlines() if ln.startswith("RESULT ")]
    assert lines, f"resume produced no result:\n{out[-2000:]}"
    return json.loads(lines[-1][len("RESULT "):])


def test_sigkill_mid_non_reentrant_resume_no_duplicate_effects(tmp_path):
    _kill_mid_task(tmp_path, "network_bus")
    assert _effects(tmp_path) == ["t1-kill", "t2-kill"]

    result = _resume(tmp_path, "resume", "network_bus")
    # t1 adopted from journal, t2 unknown -> human, t3 never runs.
    assert result["plan"] == "partial"
    assert [t[1] for t in result["tasks"]] == ["completed", "failed", "failed"]
    assert "人工确认" in (result["tasks"][1][2] or "")
    assert _effects(tmp_path) == ["t1-kill", "t2-kill"], "duplicate side effect"

    # Resuming again is a no-op: still zero new effects.
    again = _resume(tmp_path, "resume2", "network_bus")
    assert again["plan"] == "partial"
    assert _effects(tmp_path) == ["t1-kill", "t2-kill"]


def test_sigkill_mid_reentrant_resume_completes_without_repeating_hard_tasks(tmp_path):
    _kill_mid_task(tmp_path, "file_write")
    assert _effects(tmp_path) == ["t1-kill", "t2-kill"]

    result = _resume(tmp_path, "resume", "file_write")
    assert result["plan"] == "completed"
    assert [t[1] for t in result["tasks"]] == ["completed"] * 3
    # t1 (hard) not repeated; t2 (reentrant) safely re-run once; t3 once.
    assert _effects(tmp_path) == ["t1-kill", "t2-kill", "t2-resume", "t3-resume"]


def test_sigkill_during_first_hard_task_blocks_dependents(tmp_path):
    _kill_mid_task(tmp_path, "network_bus", hang_task="t1", expect_effects=1)
    assert _effects(tmp_path) == ["t1-kill"]

    result = _resume(tmp_path, "resume", "network_bus")
    assert result["plan"] in ("failed", "partial")
    assert [t[1] for t in result["tasks"]] == ["failed"] * 3
    assert "人工确认" in (result["tasks"][0][2] or "")
    assert _effects(tmp_path) == ["t1-kill"], "duplicate side effect"


def test_sigkill_before_effect_lands_is_unknown_not_rerun(tmp_path):
    # exec_started journaled but the effect never landed before SIGKILL:
    # recovery cannot prove that, so a non-reentrant task must go to a
    # human instead of being auto-rerun (which could duplicate it).
    _kill_mid_task(tmp_path, "network_bus", hang_before="1", expect_effects=1)
    assert _effects(tmp_path) == ["t1-kill"]

    result = _resume(tmp_path, "resume", "network_bus")
    assert [t[1] for t in result["tasks"]] == ["completed", "failed", "failed"]
    assert "人工确认" in (result["tasks"][1][2] or "")
    assert _effects(tmp_path) == ["t1-kill"]


def test_concurrent_double_resume_hard_effect_exactly_once(tmp_path):
    _kill_mid_task(tmp_path, "file_write")
    procs = [_spawn(tmp_path, mode, "file_write")
             for mode in ("resumeA", "resumeB")]
    results = []
    for proc in procs:
        out, _ = proc.communicate(timeout=120)
        lines = [ln for ln in out.splitlines() if ln.startswith("RESULT ")]
        assert lines, f"concurrent resume produced no result:\n{out[-2000:]}"
        results.append(json.loads(lines[-1][len("RESULT "):]))
    assert all(r["plan"] == "completed" for r in results), results
    effects = _effects(tmp_path)
    assert effects.count("t1-kill") == 1
    hard_t3 = [e for e in effects if e.startswith("t3-")]
    assert len(hard_t3) == 1, f"hard side effect duplicated: {effects}"


def test_resume_after_completion_is_noop(tmp_path):
    _kill_mid_task(tmp_path, "file_write")
    first = _resume(tmp_path, "resume", "file_write")
    assert first["plan"] == "completed"
    before = _effects(tmp_path)
    second = _resume(tmp_path, "resume2", "file_write")
    assert second["plan"] == "completed"
    assert _effects(tmp_path) == before, "completed goal re-executed effects"
