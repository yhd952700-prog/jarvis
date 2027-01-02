"""Spec Kit status single exit (SBOM winner batch 27).

spec-kit / specify-cli (github/spec-kit, MIT verbatim
Copyright GitHub, Inc.; pin 1.5.1, speckit optional extra
in pyproject/uv.lock, wheel sha256 3b4d533e) is proven
whole in the batch 27 Actions POC (official uv tool
install, specify version, official init scaffold with
.specify constitution/templates). Division: Jarvis
task/plan/approval flow stays the runtime authority --
spec-kit is a spec-scaffolding preset only, never a
second task authority, and no agent is driven here.
This probe never runs specify; presence via find_spec.
"""
from __future__ import annotations

import importlib.util


def spec_kit_status() -> dict:
    try:
        installed = importlib.util.find_spec(
            "specify_cli") is not None
    except (ImportError, ValueError):
        installed = False
    return {
        "provider": "spec-kit",
        "licence": "MIT",
        "pinned_version": "1.5.1",
        "installed": installed,
        "authority": "spec scaffolding preset only",
        "note": "status only; Jarvis task/plan flow stays "
                "runtime authority, not run here",
    }


__all__ = ["spec_kit_status"]
