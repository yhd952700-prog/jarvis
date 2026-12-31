"""ty status single exit (Hughes 2026-12-30 batch 25).

ty (astral-sh/ty, MIT, 20,791 stars read 2026-12-30; PyPI
ty 1.5.0 manylinux x86_64 wheel 17,705,492 bytes) is a
mature extremely fast Python type checker part for the
Jarvis backend. The wheel is too heavy to bundle under the
disk quota, so it is a pinned dev preset only: not bundled,
installed or redistributed. This exit only reports status
via a PATH probe: it never imports, installs or runs ty,
never type-checks Hughes files, and never echoes
credentials. Installing it and running it on the backend
needs Hughes approval first.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import path_tool_status

__all__ = ["ty_status"]


def ty_status() -> Dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status('ty', 'MIT', ('ty',), 'runs_ty', 'status only; mature Python type checker part preset, not bundled or installed (wheel about 18MB), install and type-check runs need Hughes approval', pinned_version='1.5.0')
