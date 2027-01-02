"""OR-Tools status single exit (Hughes 2026-12-30 batch 21).

OR-Tools (google/or-tools, Apache-2.0, upstream LICENSE
verbatim; 16,979 stars read 2026-12-30; PyPI ortools
9.15.6755, manylinux x86_64 wheel plus pandas/numpy/
protobuf/absl-py, hash-pinned closure in packaging/
ci-runtime-solver-poc-requirements.txt) is a mature
optimization part (CP-SAT, routing, scheduling), proven
whole in the SBOM batch 24 Actions POC (CP-SAT OPTIMAL +
GLOP cross-check). The wheel is too heavy to bundle under
the disk quota and no solver authority is created in src
(zero ortools import; wiring needs a QG/Hughes ruling), so
it is a pinned dev preset only: not bundled,
installed or redistributed. This exit only reports status via
distribution metadata: it never imports ortools, never runs
a solver, and never echoes credentials. Installing it and
running a solver on Hughes data needs Hughes approval first.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.policy_value import installed_version_or_none

__all__ = ["ortools_status"]


def _installed_version() -> Optional[str]:
    return installed_version_or_none("ortools")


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
