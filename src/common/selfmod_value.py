"""Self-modification shape judgement sole authority (selfmod-check 20261226).

Self-modification is the surface that can rewrite Jarvis itself, so
its shape gates must never read garbage as consent: before this,
``allow_promote="false"`` was truthy and enabled promotion,
``is_root="false"`` read as owner, phase-1 allowlist accepted
``frontend/src/../../src/security/x.css`` and substring
``xlocales/`` copy dirs, a container edit path repr-rode into a
proposal filename, 2MB content bypassed the 1MB file cap,
``RunResult(returncode=False)`` read passed, evidence ``extra``
could override ``result`` to PASS, and garbage backup manifests
crashed restore.  Write faces refuse; read faces clean to
empty/None and never crash or invent facts.  Path canonicalisation
delegates to ``policy_value``; caps delegate to ``ledger_value``.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from .ledger_value import MAX_SELFMOD_EDITS
from .policy_value import canonical_rel_path

MAX_CONTENT_BYTES = 64 * 1024 * 1024
RESERVED_EVIDENCE_KEYS = frozenset({
    "schema", "proposal_id", "tier", "stage", "result", "created_at",
    "base_version", "base_hashes", "edits", "changed_files", "diff",
    "diff_sha256", "diff_stat", "gates", "gate_summary", "gate_mode",
    "test", "approvals", "approver", "snapshot", "rollback_command",
    "content_sha256",
})


def true_only(value: Any) -> bool:
    """Only the real True consents; "false"/1/containers never do."""
    return value is True


def bounded_positive_int(value: Any, high: int = MAX_CONTENT_BYTES) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= high else None


def text_or_none(value: Any, high: int = 10000) -> Optional[str]:
    if not isinstance(value, str) or len(value) > high:
        return None
    return value


def edit_shape_ok(path: Any, content: Any) -> bool:
    return (isinstance(path, str) and bool(path.strip())
            and (content is None or isinstance(content, str)))


def edits_or_none(value: Any) -> Optional[List[Dict[str, Any]]]:
    """Evidence/ledger edit rows: list of dicts, str path, str|None content."""
    if not isinstance(value, list) or len(value) > MAX_SELFMOD_EDITS:
        return None
    rows = []
    for item in value:
        if not isinstance(item, dict) or "content" not in item:
            return None
        if not edit_shape_ok(item.get("path"), item.get("content")):
            return None
        rows.append({"path": item["path"], "content": item["content"]})
    return rows


def command_tokens_or_none(value: Any) -> Optional[List[str]]:
    """Token list only; a bare string is not a token list."""
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        return None
    if not value or len(value) > 100:
        return None
    if any(not isinstance(t, str) or not t or len(t) > 1000 for t in value):
        return None
    return list(value)


def run_passed(returncode: Any, timed_out: Any, limit_reason: Any) -> bool:
    return (isinstance(returncode, int) and not isinstance(returncode, bool)
            and returncode == 0 and timed_out is False
            and limit_reason == "")


def finite_number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else 0.0


def phase1_rel_or_none(path: Any) -> Optional[str]:
    """Canonical repo-relative path or None (traversal refused)."""
    if not isinstance(path, str):
        return None
    return canonical_rel_path(path)


def public_files(edits: Any) -> List[str]:
    rows = edits_or_none(edits)
    return [row["path"] for row in rows] if rows else []


def public_text(value: Any) -> Optional[str]:
    return value if isinstance(value, str) else None


def extra_or_empty(value: Any) -> Dict[str, Any]:
    """Evidence extra may add verdict/post_apply, never override reserved."""
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in value.items()
            if isinstance(k, str) and k not in RESERVED_EVIDENCE_KEYS}


def backup_entries_or_none(manifest: Any) -> Optional[List[Dict[str, Any]]]:
    if not isinstance(manifest, dict):
        return None
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) > MAX_SELFMOD_EDITS:
        return None
    rows = []
    for entry in entries:
        if not isinstance(entry, dict):
            return None
        if not isinstance(entry.get("path"), str) or not entry["path"].strip():
            return None
        if entry.get("existed") is not True and entry.get("existed") is not False:
            return None
        sha = entry.get("sha256")
        if sha is not None and not isinstance(sha, str):
            return None
        rows.append({"path": entry["path"], "existed": entry["existed"],
                     "sha256": sha})
    return rows
