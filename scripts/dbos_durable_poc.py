"""Face 8 POC: official DBOS whole package, hard-kill restart resume.

Hughes whole-set order: upstream official usage only -- DBOS
workflow/step checkpointing via src/workflow/durable.py (the sole
durable checkpoint face; engine/store stay workflow authority).
Child process is hard-killed inside step2 (os._exit); same
(space, run) restart must resume without re-running step1.
Exit 0 only if DBOS itself checkpoints and resumes.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = """
import importlib.util, os, sys
sys.path.insert(0, os.environ["REPO_ROOT"])
# Load durable.py by path: package __init__ pulls the whole app
# dependency tree (jsonpointer etc.) which the POC runner env
# does not install; durable top-level is stdlib-only by design.
spec = importlib.util.spec_from_file_location(
    "jarvis_durable", os.path.join(os.environ["REPO_ROOT"], "src/workflow/durable.py"))
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
run_durable_steps = mod.run_durable_steps
db_dir, log_path, kill_at = sys.argv[1], sys.argv[2], sys.argv[3]
def execute(name):
    if name == kill_at:
        print(f"HARD KILL inside {name}", flush=True)
        os._exit(17)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(name + "\\n")
    return name + "-done"
out = run_durable_steps(space_id="space-a", run_id="run-1",
    step_names=["step1", "step2", "step3"],
    execute_step=execute, db_dir=db_dir)
print("RESULT", out["result"], out["workflow_id"], flush=True)
"""


def _run(db_dir: str, log: str, kill_at: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, REPO_ROOT=str(ROOT), JARVIS_DBOS_DURABLE="1")
    return subprocess.run(
        [sys.executable, "-c", HARNESS, db_dir, log, kill_at],
        capture_output=True, text=True, env=env, timeout=180,
    )


def main() -> int:
    import importlib.util

    if importlib.util.find_spec("dbos") is None:
        print("FAIL dbos not installed (CI installs hashed pins)")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        db_dir = os.path.join(tmp, "db")
        log = os.path.join(tmp, "steps.log")
        first = _run(db_dir, log, "step2")
        print(first.stdout, first.stderr, sep="")
        if first.returncode != 17:
            print(f"FAIL expected hard kill rc17, got {first.returncode}")
            return 1
        second = _run(db_dir, log, "")
        print(second.stdout, second.stderr, sep="")
        if second.returncode != 0 or "RESULT workflow-complete" not in second.stdout:
            print("FAIL restart did not complete")
            return 1
        steps = Path(log).read_text(encoding="utf-8").split()
        print("steps executed:", steps)
        if steps != ["step1", "step2", "step3"]:
            print("FAIL completed step re-ran or step missing")
            return 1
    print("PASS dbos durable kill-restart resume, step1 not re-run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
