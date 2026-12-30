"""Unified diff summary single exit (counts only, no body echo).

Backed by unidiff (MIT, locked 1.0.1, declared dependency
already the parsing authority in src.documents.patch_job)
used directly as a library -- no diff parser reimplemented
here.  patrol-entry-wiring14 lands this exit plus the
text-tools ``diff-summary`` entry so Hughes can paste a
.patch/.diff and see which files change and how many lines
move (real-backend cutover still owed).  Diff body lines
are never returned, so code or secrets inside a patch
cannot leak through the summary; only the old/new paths
from ---/+++ headers are listed.

Fail-closed: bounded text, at least one file with hunks,
bounded file count; garbage returns ``None`` instead of a
guessed summary.  Missing library raises ImportError
upstream (honest 503), never a hand-rolled fallback.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

_MAX_TEXT = 100000  # aligns text-tools request cap
_MAX_FILES = 500

__all__ = ["summarize_patch"]


def _clean_path(raw: str) -> str:
    path = raw.strip().split("\t", 1)[0].strip()
    if path == "/dev/null":
        return ""
    for prefix in ("a/", "b/"):
        if path.startswith(prefix):
            return path[2:]
    return path


def summarize_patch(text: object) -> Optional[Dict[str, Any]]:
    """Summarise a unified diff, or ``None`` if not a patch."""
    if not isinstance(text, str) or not 0 < len(text) <= _MAX_TEXT:
        return None

    from unidiff import PatchSet

    try:
        patch = PatchSet(text)
    except Exception:  # noqa: BLE001 - upstream parse refusal
        return None
    entries = []
    for patched in patch:
        if len(patched) == 0:
            continue
        old = _clean_path(patched.source_file or "")
        new = _clean_path(patched.target_file or "")
        if patched.is_added_file or (not old and new):
            change, old = "added", ""
        elif patched.is_removed_file or (old and not new):
            change, new = "deleted", ""
        elif old != new:
            change = "renamed"
        else:
            change = "modified"
        entries.append({
            "old_path": old, "new_path": new, "change": change,
            "hunks": len(patched),
            "added_lines": patched.added,
            "removed_lines": patched.removed})
        if len(entries) > _MAX_FILES:
            return None
    if not entries:
        return None
    return {
        "files": len(entries),
        "hunks": sum(e["hunks"] for e in entries),
        "added_lines": sum(e["added_lines"] for e in entries),
        "removed_lines": sum(e["removed_lines"] for e in entries),
        "entries": entries}
