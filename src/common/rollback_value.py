"""Rollback shape judgement sole authority (rollback-check 2026-12-27).

Residual rollback surfaces: a3s startup auto-rollback (checks /
dry_run / listen port / stored records) and selfupgrade
known-good rollback. Probes before fix: garbage checks crashed
evaluate (bare string, container item, dict) and container status
read as pass; dry_run="false" read as dry-run; garbage listen
port produced nonsense port items; tampered rollback records rode
through list/status with extra fields; known-good non-dict
crashed, container installer echoed its repr, empty sha256
skipped hash verification entirely, garbage port passed through.

Shape only: a check is a dict with text name/label/detail and a
status in pass/fail/not_configured; dry_run is True or it is not
a dry run; a port is a true int in 1..65535; a stored record is
whitelisted text/bool/list-of-text; a known-good entry is a dict
with a text installer path and a real 64-hex sha256 (empty never
means "skip verification"). Garbage never rides into errors.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

CHECK_STATUSES = ("pass", "fail", "not_configured")
MAX_CHECKS = 100
MAX_RECORDS = 200
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _text(value: Any, cap: int = 500) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return value[:cap]


def judged_checks(value: Any) -> Optional[List[Dict[str, str]]]:
    """Cleaned startup checks or None when the shape is garbage.

    None means "cannot judge" — callers must fail closed (no fake
    pass, no rollback on garbage), never read it as all-pass.
    """
    if not isinstance(value, (list, tuple)) or len(value) > MAX_CHECKS:
        return None
    out: List[Dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            return None
        status = item.get("status")
        if status not in CHECK_STATUSES:
            return None
        name = _text(item.get("name"), 128)
        label = _text(item.get("label"), 128)
        detail = _text(item.get("detail"), 1000)
        if name is None and label is None:
            return None
        out.append({"name": name or "", "label": label or "",
                    "status": status, "detail": detail or ""})
    return out


def judged_port(value: Any) -> Optional[int]:
    """True-int TCP port in 1..65535 or None (bool is not a port)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def judged_minutes(value: Any) -> Optional[int]:
    """True-int guard window in 1..1440 minutes or None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 1440 else None


def judged_record(value: Any) -> Optional[Dict[str, Any]]:
    """Whitelisted stored rollback record or None for garbage rows."""
    if not isinstance(value, dict):
        return None
    at = _text(value.get("at"), 64)
    if not at:
        return None
    failed = value.get("failed_checks")
    failed_list = ([t for t in (_text(v, 128) for v in failed)
                    if t] if isinstance(failed, (list, tuple)) else [])
    details = value.get("failed_details")
    detail_list = []
    if isinstance(details, (list, tuple)):
        for d in details[:MAX_CHECKS]:
            if isinstance(d, dict):
                detail_list.append({
                    "name": _text(d.get("name"), 128) or "",
                    "label": _text(d.get("label"), 128) or "",
                    "detail": _text(d.get("detail"), 1000) or ""})
    return {
        "at": at,
        "reason": _text(value.get("reason")) or "",
        "failed_checks": failed_list[:MAX_CHECKS],
        "failed_details": detail_list,
        "backup_id": _text(value.get("backup_id"), 128),
        "restore_ok": value.get("restore_ok") is True,
        "restore_message": _text(value.get("restore_message")) or "",
        "message": _text(value.get("message"), 1000) or "",
    }


def judged_records(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, (list, tuple)):
        return []
    rows = [r for r in (judged_record(v) for v in value) if r is not None]
    return rows[-MAX_RECORDS:]


def judged_known_good(value: Any) -> Optional[Dict[str, str]]:
    """Known-good installer entry or None.

    The sha256 is mandatory and must be real 64-hex: an empty or
    garbage hash never means "skip verification" for the package
    that replaces the installed app.
    """
    if not isinstance(value, dict):
        return None
    installer = _text(value.get("installer"), 4096)
    sha = value.get("sha256")
    if not installer or not installer.strip():
        return None
    if not isinstance(sha, str) or not _SHA256_RE.match(sha.strip()):
        return None
    return {"installer": installer, "sha256": sha.strip().lower()}
