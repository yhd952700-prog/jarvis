"""Shortcut boundary judgement sole authority (shortcut-check 20261227).

The desktop-shortcut surface promised never to raise, yet
garbage app_root/desktop values crashed Path joining, a
runner returning garbage stdout (or None/None) over a
pre-existing .lnk read as fake "updated" success, container
stdout crashed, and runner/PowerShell error text (secrets
included) rode into the returned reason and logs.  Only
bounded real paths and the two real runner verdicts
(saved/foreign) cross now; errors read as a neutral label.
Icon byte judgement stays with icon_value.
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import os
from pathlib import Path
from typing import Any, Optional, Tuple

__all__ = ["shortcut_path_or_none", "shortcut_runner_result"]

_MAX_PATH_CHARS = 4096
_VERDICTS = {"saved", "foreign"}


def shortcut_path_or_none(value: Any) -> Optional[Path]:
    """Bounded real str/PathLike only; garbage reads None."""
    if type(value) is not str and not (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        return None
    try:
        text = os.fspath(value)
    except (TypeError, ValueError):
        return None
    if type(text) is not str or not text.strip() \
            or len(text) > _MAX_PATH_CHARS or "\x00" in text:
        return None
    return Path(text)


def shortcut_runner_result(value: Any) -> Optional[Tuple[Optional[str], Optional[str]]]:
    """Judge a runner (stdout, error) pair fail-closed.

    Exactly a 2-tuple/list; a real error string reads as the
    neutral label (raw text never echoes); with no error the
    stdout must be exactly a real verdict, anything else is
    malformed (None) rather than fake success.
    """
    if type(value) not in (tuple, list) or len(value) != 2:
        return None
    stdout, error = value
    if error is not None:
        if isinstance(error, str) and error.strip():
            return None, "powershell_failed"
        return None
    if not isinstance(stdout, str):
        return None
    verdict = stdout.strip()
    if verdict not in _VERDICTS:
        return None
    return verdict, None
