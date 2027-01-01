"""Face 5 POC: run official promptfoo whole package on the suite.

Hughes whole-set order: use upstream code as-is via its official
CLI usage (npx promptfoo@<pinned> eval -c promptfooconfig.yaml),
never a self-built assertion engine. The suite
(eval/promptfoo/promptfooconfig.yaml) is deterministic-only with
the echo provider: no model is called, no grader tokens are
spent, telemetry is hard-off via PROMPTFOO_DISABLE_TELEMETRY=1
from src.common.promptfoo_status (single authority for the pin).
Exit 0 only if promptfoo itself reports every test passed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.promptfoo_status import PRESET_ARGS, TELEMETRY_ENV  # noqa: E402

CONFIG = ROOT / "eval" / "promptfoo" / "promptfooconfig.yaml"


def main() -> int:
    env = dict(os.environ)
    env.update(TELEMETRY_ENV)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "promptfoo-out.json"
        cmd = ["npx", *PRESET_ARGS, "eval", "-c", str(CONFIG),
               "--no-cache", "-j", "1", "--output", str(out)]
        try:
            proc = subprocess.run(cmd, env=env, cwd=ROOT, text=True,
                                  capture_output=True, timeout=900)
        except subprocess.TimeoutExpired:
            print("FAIL timeout waiting for promptfoo eval")
            return 1
        print(proc.stdout[-3000:])
        if proc.returncode != 0:
            print("FAIL promptfoo eval exit", proc.returncode)
            print(proc.stderr[-2000:])
            return 1
        try:
            data = json.loads(out.read_text(encoding="utf-8"))
            stats = data["results"]["stats"]
            successes = stats["successes"]
            failures = stats["failures"]
            errors = stats.get("errors", 0)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print("FAIL promptfoo output unreadable:", exc)
            return 1
    print(f"promptfoo successes={successes} "
          f"failures={failures} errors={errors}")
    if successes < 3 or failures != 0 or errors != 0:
        print("FAIL deterministic suite did not fully pass")
        return 1
    print("PASS promptfoo official package deterministic eval")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
