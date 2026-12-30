"""DeepEval status single exit (Hughes 2026-12-30 batch 9).

deepeval 4.3.7 (Apache-2.0, License read from the official PyPI
wheel METADATA; wheel 2,686,963 bytes, 36 declared dependencies
incl. posthog) is the dev-time Python LLM evaluation framework
(pytest-style metrics). It is a pinned dev preset, not bundled or
redistributed, and not a second runtime evaluation authority:
promptfoo stays the cross-model matrix preset, garak the dev
red-team scanner; this preset only runs when Hughes approves an
evaluation against his own/authorised targets. Telemetry is
hard-off via DEEPEVAL_TELEMETRY_OPT_OUT=1 (verified in the shipped
wheel: deepeval/config/settings.py and deepeval/telemetry) before
any invocation. This exit only reports status via find_spec and
package metadata: it never imports deepeval (importing it would
load posthog), never runs an evaluation, never calls a model,
and never echoes credentials.
"""
from __future__ import annotations

import importlib.util
from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "TELEMETRY_ENV",
           "deepeval_status"]

PINNED_VERSION = "4.3.7"

PRESET_ARGS = (
    "pip",
    "install",
    f"deepeval=={PINNED_VERSION}",
)

TELEMETRY_ENV = {"DEEPEVAL_TELEMETRY_OPT_OUT": "1"}


def _installed_version() -> Optional[str]:
    if importlib.util.find_spec("deepeval") is None:
        return None
    try:
        return metadata.version("deepeval")
    except metadata.PackageNotFoundError:
        return None


def deepeval_status() -> Dict[str, Any]:
    version = _installed_version()
    return {
        "provider": "deepeval",
        "pinned_version": PINNED_VERSION,
        "licence": "Apache-2.0",
        "installed": version is not None,
        "installed_version": version,
        "preset_args": list(PRESET_ARGS),
        "telemetry_env": dict(TELEMETRY_ENV),
        "telemetry_disabled": True,
        "bundled": False,
        "runs_evaluation": False,
        "note": "status only; dev-time evaluation preset pinned, "
                "not bundled, telemetry hard-off, running an "
                "evaluation needs Hughes approval and "
                "own/authorised targets only",
    }
