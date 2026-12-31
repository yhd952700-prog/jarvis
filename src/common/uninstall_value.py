"""Uninstall shape judgement sole authority (uninstall-check).

Residual uninstall surfaces str()-ed or crashed on garbage shapes:
skill package uninstall followed a symlink alias into a sibling
victim dir and accepted nested ids deleting another skill's subdir;
external-plugin uninstall crashed on garbage registry rows, crashed
after saving the registry when install_dir was container/missing
(half-uninstall), fake-succeeded for file/root/outside install_dir,
and str()-ed container space_id into a repr identity; skill-package
uninstall crashed/repr-leaked on container skill_id; selfupgrade
uninstall str()-ed container install_dir into a path and echoed its
repr in the refusal.

Text judgement delegates to install_value (sole text authority);
this module only judges uninstall-specific shapes.
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS, CONCRETE_PATH_TYPE_NAMES

import os
from pathlib import Path
from typing import Any, Dict, Optional

from src.common.install_value import install_text

__all__ = [
    "uninstall_dir_target",
    "uninstall_path_text",
    "uninstall_plugin_record",
    "uninstall_skill_id",
    "uninstall_text",
]


def uninstall_text(value: Any, *, allow_empty: bool = False) -> Optional[str]:
    return install_text(value, allow_empty=allow_empty)


def uninstall_skill_id(value: Any) -> Optional[str]:
    """Single-segment skill id; nested/alias paths never uninstall."""
    text = install_text(value)
    if text is None or "/" in text or "\\" in text or text in DOT_SEGMENTS:
        return None
    return text


def uninstall_path_text(value: Any) -> Optional[str]:
    """True str/Path path text; container/number/None never str()-ed."""
    if (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        value = str(value)
    return install_text(value)


def uninstall_plugin_record(row: Any) -> Optional[Dict[str, Any]]:
    """Registry row usable for uninstall: dict, true-text id/space/dir.

    Missing space_id reads as legacy "" (existing contract); a
    container space_id is garbage, never a repr identity. Missing or
    container install_dir is garbage: uninstall must refuse before
    mutating the registry, not crash after saving it.
    """
    if type(row) is not dict:
        return None
    if install_text(row.get("id")) is None:
        return None
    space = row.get("space_id", "")
    if install_text(space, allow_empty=True) is None:
        return None
    if install_text(row.get("install_dir")) is None:
        return None
    return row


def uninstall_dir_target(root: Any, install_dir: Any) -> Optional[Path]:
    """Resolved package dir strictly inside root, real dir, not a link.

    File/root/outside/symlink targets refuse (None) so callers fail
    closed before mutating any registry instead of fake-succeeding
    while the target remains.
    """
    root_text = uninstall_path_text(root)
    dir_text = uninstall_path_text(install_dir)
    if root_text is None or dir_text is None:
        return None
    lexical = Path(dir_text)
    try:
        if lexical.is_symlink():
            return None
        resolved_root = Path(root_text).resolve()
        resolved = lexical.resolve()
    except (OSError, RuntimeError):
        return None
    if resolved == resolved_root or not resolved.is_relative_to(resolved_root):
        return None
    if not resolved.is_dir() or os.path.islink(resolved):
        return None
    return resolved
