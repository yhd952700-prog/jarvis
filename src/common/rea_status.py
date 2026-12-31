"""REA status single exit (Hughes 2026-12-30 batch 9).

REA (morluto/rea, MIT; npm rea-agents 7.2.0, unpacked
209,872,602 bytes, 44 declared deps, npm registry metadata
read 2026-12-30) is a reverse-engineering agent stack. Its
own DISCLAIMER forbids DRM/anti-cheat bypass, cloning and
unauthorised targets: own or authorised systems only, and
any run needs Hughes approval first. The npm payload alone
is about 210MB, far past the disk quota, so it is a pinned
dev preset, not bundled, installed or redistributed. This
exit only reports status: it never installs, imports or
runs REA, never touches a target binary, and never echoes
credentials.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["PINNED_VERSION", "rea_status",
           "rea_boundary_check"]

PINNED_VERSION = "7.2.0"


def rea_status() -> Dict[str, Any]:
    # Presence probe only; the binary is never executed.
    present = shutil.which("rea") is not None
    return {
        "provider": "rea-agents",
        "pinned_version": PINNED_VERSION,
        "licence": "MIT",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_reverse_engineering": False,
        "own_or_authorised_only": True,
        "approval_required": True,
        "note": "status only; dev-time reverse-engineering "
                "preset pinned, not bundled or installed "
                "(npm unpacked about 210MB), upstream "
                "DISCLAIMER forbids DRM/anti-cheat bypass, "
                "cloning and unauthorised targets, any run "
                "needs Hughes approval and own/authorised "
                "systems only",
    }


_ALLOWED_OWNERSHIP = ("own", "authorized")
_ALLOWED_PURPOSE = ("audit", "debug", "interoperability")
_FORBIDDEN_PURPOSE = ("drm_bypass", "anti_cheat_bypass", "clone",
                      "unauthorized_access")


def rea_boundary_check(ownership: Any, purpose: Any,
                       approved: Any) -> Dict[str, Any]:
    """DISCLAIMER boundary gate (batch 7): fail closed, never runs REA."""
    reasons = []
    if type(purpose) is str and purpose in _FORBIDDEN_PURPOSE:
        reasons.append("forbidden purpose under REA DISCLAIMER")
    elif type(purpose) is not str or purpose not in _ALLOWED_PURPOSE:
        reasons.append("unknown purpose, fail closed")
    if type(ownership) is not str or ownership not in _ALLOWED_OWNERSHIP:
        reasons.append("target is not own/authorised")
    if approved is not True:
        reasons.append("Hughes approval not given")
    return {
        **rea_status(),
        "ownership": ownership if type(ownership) is str else None,
        "purpose": purpose if type(purpose) is str else None,
        "allowed": not reasons,
        "reasons": reasons,
    }
