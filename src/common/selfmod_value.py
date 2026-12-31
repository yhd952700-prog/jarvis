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
from .enum_value import canonical_enum_or_none

import math
from typing import Any, Dict, List, Optional

from .ledger_value import MAX_SELFMOD_EDITS
from .policy_value import canonical_rel_path, finite_number_or_none
from src.common.policy_value import true_bool as _true_bool
true_only = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_CONTENT_BYTES = 64 * 1024 * 1024
RESERVED_EVIDENCE_KEYS = frozenset({
    "schema", "proposal_id", "tier", "stage", "result", "created_at",
    "base_version", "base_hashes", "edits", "changed_files", "diff",
    "diff_sha256", "diff_stat", "gates", "gate_summary", "gate_mode",
    "test", "approvals", "approver", "snapshot", "rollback_command",
    "content_sha256",
})


def bounded_positive_int(value: Any, high: int = MAX_CONTENT_BYTES) -> Optional[int]:
    if type(value) is not int or type(high) is not int:
        return None
    return value if 1 <= value <= high else None


def text_or_none(value: Any, high: int = 10000) -> Optional[str]:
    if not isinstance(value, str) or type(high) is not int \
            or len(value) > high:
        return None
    return value


def edit_shape_ok(path: Any, content: Any) -> bool:
    return (isinstance(path, str) and bool(path.strip())
            and (content is None or isinstance(content, str)))


def edits_or_none(value: Any) -> Optional[List[Dict[str, Any]]]:
    """Evidence/ledger edit rows: list of dicts, str path, str|None content."""
    if type(value) is not list or len(value) > MAX_SELFMOD_EDITS:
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
    if isinstance(value, (str, bytes)) or type(value) not in (list, tuple):
        return None
    if not value or len(value) > 100:
        return None
    if any(type(t) is not str or not t or len(t) > 1000 for t in value):
        return None
    return list(value)


def run_passed(returncode: Any, timed_out: Any, limit_reason: Any) -> bool:
    return (type(returncode) is int
            and returncode == 0 and timed_out is False
            and limit_reason == "")


def finite_number(value: Any) -> float:
    number = finite_number_or_none(value)
    return number if number is not None and number >= 0 else 0.0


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
    return {k: v for k, v in dict.items(value)
            if isinstance(k, str) and k not in RESERVED_EVIDENCE_KEYS}


def backup_entries_or_none(manifest: Any) -> Optional[List[Dict[str, Any]]]:
    if type(manifest) is not dict:
        return None
    entries = manifest.get("entries")
    if type(entries) is not list or len(entries) > MAX_SELFMOD_EDITS:
        return None
    rows = []
    for entry in entries:
        if type(entry) is not dict:
            return None
        if not isinstance(entry.get("path"), str) or not entry["path"].strip():
            return None
        if entry.get("existed") is not True and entry.get("existed") is not False:
            return None
        sha = entry.get("sha256")
        # Existed files must carry a real sha256 hex digest; a missing
        # or garbage hash can never prove the rollback point (b batch).
        if entry["existed"]:
            if not (isinstance(sha, str) and len(sha) == 64
                    and all(c in "0123456789abcdef" for c in sha.lower())):
                return None
            sha = sha.lower()
        elif sha is not None:
            return None
        rows.append({"path": entry["path"], "existed": entry["existed"],
                     "sha256": sha})
    return rows


def approver_present(approvals: Any, stage: str) -> bool:
    """Dual-approval record: only a real non-empty approver text counts."""
    if type(approvals) is not dict:
        return False
    record = approvals.get(stage)
    if type(record) is not dict:
        return False
    approver = record.get("approver")
    return (type(approver) is str and bool(approver.strip())
            and len(approver) <= 200 and "\n" not in approver)


_INPUT_MANIFEST_KEYS = frozenset(
    {"prompt_template", "fingerprint", "sources", "model", "tier"})


def input_manifest_problems(manifest: Any) -> List[str]:
    """G11 input manifest: dict shape, known keys, real fingerprint text."""
    if type(manifest) is not dict:
        return ["输入清单形状非法（须为对象）"]
    problems = []
    unknown = [k for k in manifest if k not in _INPUT_MANIFEST_KEYS]
    if unknown:
        labels = sorted(k if isinstance(k, str) else "<非文本字段>"
                        for k in unknown)
        problems.append(f"输入清单含未定义字段：{labels}")
    fingerprint = manifest.get("fingerprint")
    if not (isinstance(fingerprint, str) and fingerprint.strip()
            and len(fingerprint) <= 1000):
        problems.append("输入清单缺少 fingerprint（同输入不得重复尝试）")
    return problems


def gate_status_or_fail(value: Any) -> str:
    return value if type(value) is str and value in ("pass", "fail", "skip") else "fail"


def duration_ms_or_zero(value: Any) -> int:
    number = finite_number_or_none(value)
    if number is None or number < 0:
        return 0
    return min(int(number), 86_400_000)


def finding_text(value: Any, high: int = 10000) -> str:
    if type(high) is not int:
        return ""
    return value if isinstance(value, str) and len(value) <= high else ""


def finding_paths(value: Any) -> tuple:
    """Bare string is one path, never split per character."""
    if isinstance(value, str):
        return (value,) if value.strip() else ()
    if type(value) not in (list, tuple) or len(value) > 1000:
        return ()
    return tuple(p for p in value
                 if isinstance(p, str) and p.strip() and len(p) <= 1000)


_PROPOSAL_STATUSES = frozenset({
    "pending", "confirmed", "testing", "pending_gate", "passed",
    "rejected", "applied", "failed", "rolled_back"})


def clean_text(value: Any, high: int = 10000) -> str:
    """Read-face text: real bounded text or empty, never repr-ride."""
    if type(high) is not int:
        return ""
    return value if isinstance(value, str) and len(value) <= high else ""


def proposal_status_text(value: Any) -> str:
    return canonical_enum_or_none(value, _PROPOSAL_STATUSES) or ""


def hashes_or_empty(value: Any) -> Dict[str, Optional[str]]:
    if not isinstance(value, dict) or dict.__len__(value) > MAX_SELFMOD_EDITS:
        return {}
    rows: Dict[str, Optional[str]] = {}
    for key, item in dict.items(value):
        if not isinstance(key, str) or not key or len(key) > 1000:
            return {}
        if item is not None and not (isinstance(item, str) and len(item) <= 128):
            return {}
        rows[key] = item
    return rows


def summary_or_empty(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict) or len(value) > 1000:
        return {}
    if any(not isinstance(k, str) or len(k) > 200 for k in value):
        return {}
    return dict(value)


def proposal_edits_or_empty(value: Any) -> List[Dict[str, Any]]:
    """Proposal edits read face: FileEdit/dict rows cleaned, else []."""
    if type(value) not in (list, tuple) or len(value) > MAX_SELFMOD_EDITS:
        return []
    rows = []
    for item in value:
        if type(item) is dict:
            path, content = item.get("path"), item.get("content")
        else:
            path = getattr(item, "path", None)
            content = getattr(item, "content", None)
            if not hasattr(item, "path") or not hasattr(item, "content"):
                return []
        if not edit_shape_ok(path, content):
            return []
        rows.append({"path": path, "content": content,
                     "delete": content is None})
    return rows


def limits_ok(limits: Any) -> bool:
    """Resource limits judged whole at service construction (c batch).

    The dataclass itself stays constructible (sandbox guard builds
    garbage limits to prove run_isolated refuses); the service and
    CLI must never accept them as a working configuration.
    """

    def _num(v, high, allow_zero=False):
        if type(v) not in (int, float):
            return False
        n = float(v)
        return math.isfinite(n) and (0 <= n <= high if allow_zero is True
                                     else 0 < n <= high)

    def _int(v, high, allow_zero=False):
        if type(v) is not int:
            return False
        return 0 <= v <= high if allow_zero is True else 1 <= v <= high

    return bool(
        _num(getattr(limits, "timeout_seconds", None), 86_400.0)
        and _int(getattr(limits, "memory_mb", None), 1 << 20, True)
        and _num(getattr(limits, "cpu_seconds", None), 86_400.0, True)
        and _num(getattr(limits, "poll_interval_seconds", None), 60.0)
        and _int(getattr(limits, "max_output_bytes", None),
                 16 * 1024 * 1024))
