"""Promptfoo single exit (Hughes 2026-12-30 batch 8, face 5,
batch 10 entry-run closure 2027-01-01).

promptfoo 0.128.0 (MIT, Copyright (c) Promptfoo 2025, LICENSE read
from the official npm tarball; unpacked 36,522,845 bytes, 73 npm
dependencies) is the sole deterministic assertion-evaluation
authority: the official CLI runs eval/promptfoo/promptfooconfig.yaml
as-is (echo provider, contains/is-json/regex/equals only, no model,
no grader spend). deepeval lost the face-5 choose-one (judge-model
default, posthog dependency, cloud-platform default; its metric
face overlaps opik local heuristic metrics and promptfoo
llm-rubric) and is not installed as a second authority; its preset
entry was deleted in batch 10. Model-graded runs still need Hughes
approval, a Hughes-chosen grader, own/authorised targets.
Telemetry is hard-off via PROMPTFOO_DISABLE_TELEMETRY=1 (verified
in the shipped telemetry bundle) before any invocation.

This exit reports status and, on explicit request, runs the fixed
in-repo deterministic suite only: no caller-supplied config,
target, provider or prompt is accepted, so the clickable entry
cannot be turned into a model/target evaluation. It never echoes
credentials; a missing npx or suite file is honest unavailable,
never a fake pass.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict

from .atomic_write import read_bounded_text

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "TELEMETRY_ENV",
           "SUITE_CONFIG", "promptfoo_status", "run_promptfoo_suite"]

PINNED_VERSION = "0.128.0"

PRESET_ARGS = (
    "-y",
    f"promptfoo@{PINNED_VERSION}",
)

TELEMETRY_ENV = {"PROMPTFOO_DISABLE_TELEMETRY": "1"}

SUITE_CONFIG = (Path(__file__).resolve().parents[2]
                / "eval" / "promptfoo" / "promptfooconfig.yaml")


def promptfoo_status() -> Dict[str, Any]:
    return {
        "provider": "promptfoo",
        "pinned_version": PINNED_VERSION,
        "licence": "MIT",
        "npx_available": shutil.which("npx") is not None,
        "preset_args": list(PRESET_ARGS),
        "telemetry_env": dict(TELEMETRY_ENV),
        "telemetry_disabled": True,
        "bundled": False,
        "runs_evaluation": False,
        "suite_available": SUITE_CONFIG.is_file(),
        "note": "status exit; input run in promptfoo-check runs "
                "the fixed deterministic suite (echo provider, "
                "no model, no grader spend) via pinned npx, "
                "telemetry hard-off; promptfoo is not bundled "
                "or installed (dev-only pinned npx preset); "
                "model-graded evaluation "
                "needs Hughes approval, a Hughes-chosen grader "
                "and own/authorised targets only",
    }


def run_promptfoo_suite(timeout: int = 900) -> Dict[str, Any]:
    """Run the fixed deterministic suite via the official CLI.

    Returns promptfoo's own reported counts; passed only when
    every suite test succeeded with zero failures and errors.
    """
    base: Dict[str, Any] = {
        "provider": "promptfoo",
        "pinned_version": PINNED_VERSION,
        "suite": "eval/promptfoo/promptfooconfig.yaml",
        "model_called": False,
        "telemetry_disabled": True,
    }
    if shutil.which("npx") is None:
        return {**base, "available": False, "passed": False,
                "reason": "npx not found; promptfoo suite cannot "
                          "run on this machine"}
    if not SUITE_CONFIG.is_file():
        return {**base, "available": False, "passed": False,
                "reason": "deterministic suite config missing"}
    env = dict(os.environ)
    env.update(TELEMETRY_ENV)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "promptfoo-out.json"
        cmd = ["npx", *PRESET_ARGS, "eval", "-c",
               str(SUITE_CONFIG), "--no-cache", "-j", "1",
               "--output", str(out)]
        try:
            proc = subprocess.run(
                cmd, env=env, cwd=str(SUITE_CONFIG.parents[2]),
                text=True, encoding="utf-8", errors="replace",
                capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {**base, "available": True, "passed": False,
                    "reason": "timeout waiting for promptfoo eval"}
        if proc.returncode != 0:
            return {**base, "available": True, "passed": False,
                    "reason": "promptfoo eval exit "
                              f"{proc.returncode}",
                    "stderr_tail": proc.stderr[-2000:]}
        try:
            data = json.loads(read_bounded_text(out))
            stats = data["results"]["stats"]
            successes = int(stats["successes"])
            failures = int(stats["failures"])
            errors = int(stats.get("errors", 0))
        except (OSError, ValueError, KeyError, TypeError,
                RecursionError) as exc:
            return {**base, "available": True, "passed": False,
                    "reason": f"promptfoo output unreadable: {exc}"}
    return {**base, "available": True,
            "passed": successes >= 3 and failures == 0
            and errors == 0,
            "successes": successes, "failures": failures,
            "errors": errors}
