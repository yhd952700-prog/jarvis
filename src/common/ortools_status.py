"""OR-Tools status single exit (Hughes 2026-12-30 batch 21).

OR-Tools (google/or-tools, Apache-2.0, 16,979 stars read
2026-12-30; PyPI ortools 9.15.6755, manylinux x86_64 wheel
29,802,795 bytes plus pandas/numpy/protobuf/absl-py) is a
mature optimization part (CP-SAT, routing, scheduling), not
a whole machine. The wheel is too heavy to bundle under the
disk quota, so it is a pinned dev preset only: not bundled,
installed or redistributed. This exit only reports status via
distribution metadata: it never imports ortools, never runs
a solver, and never echoes credentials. Installing it and
running a solver on Hughes data needs Hughes approval first.
"""
from __future__ import annotations

from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["ortools_status"]


def _installed_version() -> Optional[str]:
    try:
        return metadata.version("ortools")
    except metadata.PackageNotFoundError:
        return None


def ortools_status() -> Dict[str, Any]:
    # Metadata probe only; ortools itself is never imported.
    version = _installed_version()
    return {
        "provider": "ortools",
        "licence": "Apache-2.0",
        "pinned_version": "9.15.6755",
        "installed": version is not None,
        "installed_version": version,
        "bundled": False,
        "runs_solver": False,
        "approval_required": True,
        "note": "status only; mature optimization part preset, "
                "not bundled or installed (wheel about 30MB "
                "plus pandas/numpy/protobuf), install and "
                "solver runs need Hughes approval",
    }
