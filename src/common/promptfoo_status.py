"""Promptfoo status single exit (Hughes 2026-12-30 batch 8).

promptfoo 0.128.0 (MIT, Copyright (c) Promptfoo 2025, LICENSE read
from the official npm tarball; unpacked 36,522,845 bytes, 73 npm
dependencies) is the dev-time LLM evaluation/red-team CLI. It is
invoked via pinned npx, not bundled or redistributed, and is not a
second runtime evaluation authority: garak stays the dev red-team
scanner. Face 5 (2026-12-31): promptfoo is the deterministic
assertion-evaluation authority (eval/promptfoo suite, echo
provider, no model); model-graded runs still need Hughes
approval, a Hughes-chosen grader, own/authorised targets. Telemetry is hard-off via
PROMPTFOO_DISABLE_TELEMETRY=1 (verified in the shipped telemetry
bundle) before any invocation. This exit only reports status: it
never runs an evaluation, never calls a model, and never echoes
credentials.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "TELEMETRY_ENV",
           "promptfoo_status"]

PINNED_VERSION = "0.128.0"

PRESET_ARGS = (
    "-y",
    f"promptfoo@{PINNED_VERSION}",
)

TELEMETRY_ENV = {"PROMPTFOO_DISABLE_TELEMETRY": "1"}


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
        "note": "status exit only; deterministic assertion face "
                "via pinned "
                "npx, not bundled, telemetry hard-off, running an "
                "evaluation needs Hughes approval and own/authorised "
                "targets only",
    }
