"""Artifact report/CLI shape judgement sole authority
(artifact-check 20261227).

The TS cores (artifact-report / artifacts-cli-judgement) remain
the judgement authority. This module only judges the refill
shape against staged facts so a tampered verdict can never
wrap index -1 onto another artifact, read a garbage outcome
as cancelled, dispatch a CLI lookup/handler to an arbitrary
method, or ride container/secret shapes into IPC, errors or
presentation. Envelope space/method/params and error parts
delegate to report_value (report-check-b), not a second copy.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

from typing import Any, Optional

__all__ = [
    "artifact_text_ok",
    "judged_latest_indices",
    "judged_usage_result",
    "judged_cleanup_result",
    "judged_cli_verdict",
    "artifact_status_or_unknown",
    "exact_int_or_none",
]

_STATUSES = frozenset({
    "present_unchanged", "present_changed", "missing",
    "unverifiable",
})
_MAX = 10 ** 15


def exact_int_or_none(value: Any, *, minimum: int = 0) -> Optional[int]:
    """Exact int in range only; bool/str/container read None.

    The bound itself is judged too (artifact-check-b): a garbage
    minimum crashed the comparison instead of reading None.
    """
    if type(value) is not int or type(minimum) is not int:
        return None
    if value < minimum or value > _MAX:
        return None
    return value


def _count_ok(value: Any) -> bool:
    return type(value) is int and 0 <= value <= _MAX


def artifact_text_ok(value: Any, *, max_len: int = 10000) -> bool:
    """Exact bounded presentation text: no secret shape, no
    Cc/Cf/Cs/Zl/Zp (bidi/surrogate/control) riding (b)."""
    if type(value) is not str or type(max_len) is not int:
        return False
    if not value or len(value) > max_len:
        return False
    import unicodedata

    if any(unicodedata.category(ch) in
           UNSAFE_TEXT_CATEGORIES for ch in value):
        return False
    from src.common.session_value import secret_shaped_text

    return not secret_shaped_text(value)


def artifact_status_or_unknown(value: Any) -> str:
    return value if type(value) is str and value in _STATUSES \
        else "unverifiable"


def _indices(value: Any, count: int, *, allow_empty: bool = True,
             allowed: Optional[set] = None) -> Optional[list]:
    if not _count_ok(count):
        return None
    if allowed is not None and (
            type(allowed) is not set
            or any(not _count_ok(item) for item in allowed)):
        return None
    if type(value) is not list or len(value) > count:
        return None
    if allow_empty is not True and not value:
        return None
    out = []
    seen = set()
    for item in value:
        judged = exact_int_or_none(item)
        if judged is None or judged >= count or judged in seen:
            return None
        if allowed is not None and judged not in allowed:
            return None
        seen.add(judged)
        out.append(judged)
    return out


def judged_latest_indices(result: Any, count: int) -> Optional[list]:
    """Exact ``{indices}`` refill, unique and in bounds."""
    if type(result) is not dict or set(result) != {"indices"}:
        return None
    return _indices(result["indices"], count)


def judged_usage_result(result: Any, *, index_records: int,
                        latest_count: int, dir_count: int,
                        exists_count: int, exists_bytes: int,
                        top: int) -> Optional[dict]:
    """Exact usage refill reconciled with staged facts."""
    if not all(_count_ok(v) for v in (
            index_records, latest_count, dir_count, exists_count,
            exists_bytes)) or type(top) is not int \
            or abs(top) > _MAX:
        return None
    if type(result) is not dict or set(result) != {
            "total_files", "total_bytes", "index_records",
            "missing_records", "directories", "largest_indices"}:
        return None
    total_files = exact_int_or_none(result["total_files"])
    total_bytes = exact_int_or_none(result["total_bytes"])
    records = exact_int_or_none(result["index_records"])
    missing = exact_int_or_none(result["missing_records"])
    if None in (total_files, total_bytes, records, missing):
        return None
    if records != index_records or total_files != exists_count \
            or total_bytes != exists_bytes \
            or missing != latest_count - exists_count:
        return None
    directories = result["directories"]
    if type(directories) is not list \
            or len(directories) > dir_count:
        return None
    seen_dirs = set()
    files_sum = bytes_sum = 0
    clean_dirs = []
    for entry in directories:
        if type(entry) is not dict or set(entry) != {
                "dir", "files", "bytes"}:
            return None
        dir_id = exact_int_or_none(entry["dir"])
        files = exact_int_or_none(entry["files"], minimum=1)
        size = exact_int_or_none(entry["bytes"])
        if dir_id is None or dir_id >= dir_count \
                or dir_id in seen_dirs or files is None \
                or size is None:
            return None
        seen_dirs.add(dir_id)
        files_sum += files
        bytes_sum += size
        clean_dirs.append(
            {"dir": dir_id, "files": files, "bytes": size})
    if files_sum != total_files or bytes_sum != total_bytes:
        return None
    largest = _indices(result["largest_indices"], latest_count)
    # Exact count (b): fewer than min(top, kept) fabricated a
    # shorter largest list than the staged facts support.
    if largest is None \
            or len(largest) != min(max(top, 0), total_files):
        return None
    return {
        "total_files": total_files, "total_bytes": total_bytes,
        "index_records": records, "missing_records": missing,
        "directories": clean_dirs, "largest_indices": largest,
    }


_CLEANUP_KEYS = {
    "failed_execution": {
        "kind", "record_indices", "reclaimable_bytes",
        "execution", "outcome", "files"},
    "version_pileup": {
        "kind", "record_indices", "reclaimable_bytes", "path",
        "versions", "latest_version", "latest_status",
        "latest_size"},
    "duplicate_content": {
        "kind", "record_indices", "reclaimable_bytes", "hash",
        "files", "size_each", "keep_index"},
    "stale_record": {
        "kind", "record_indices", "reclaimable_bytes",
        "records", "statuses"},
}


def judged_cleanup_result(result: Any, *, record_count: int,
                          latest_indices: set) -> Optional[list]:
    """Exact cleanup refill; every index a staged latest row."""
    if not _count_ok(record_count) or type(latest_indices) is not set \
            or any(not _count_ok(item) or item >= record_count
                   for item in latest_indices):
        return None
    if type(result) is not dict or set(result) != {"suggestions"}:
        return None
    suggestions = result["suggestions"]
    if type(suggestions) is not list \
            or len(suggestions) > record_count + 1:
        return None
    out = []
    seen_suggestions = set()
    for item in suggestions:
        if type(item) is not dict:
            return None
        kind = item.get("kind")
        if type(kind) is not str or kind not in _CLEANUP_KEYS \
                or set(item) != _CLEANUP_KEYS[kind]:
            return None
        indices = _indices(item["record_indices"], record_count,
                           allow_empty=False,
                           allowed=latest_indices)
        reclaimable = exact_int_or_none(item["reclaimable_bytes"])
        if indices is None or reclaimable is None:
            return None
        clean = {"kind": kind, "record_indices": indices,
                 "reclaimable_bytes": reclaimable}
        if kind == "failed_execution":
            execution = exact_int_or_none(item["execution"])
            files = exact_int_or_none(item["files"])
            # Exact str (b): an evil-eq outcome rode the tuple
            # membership test; encoder ids are bounded by records.
            if execution is None or execution >= record_count \
                    or files != len(indices) \
                    or type(item["outcome"]) is not str \
                    or item["outcome"] not in ("failed", "cancelled"):
                return None
            clean.update(execution=execution,
                         outcome=item["outcome"], files=files)
        elif kind == "version_pileup":
            path = exact_int_or_none(item["path"])
            versions = exact_int_or_none(item["versions"], minimum=2)
            latest_version = exact_int_or_none(
                item["latest_version"], minimum=1)
            latest_size = item["latest_size"]
            if len(indices) != 1 or reclaimable != 0 \
                    or path is None or path >= record_count \
                    or versions is None \
                    or versions > record_count \
                    or latest_version is None \
                    or type(item["latest_status"]) is not str \
                    or item["latest_status"] not in (
                        _STATUSES | {"unknown"}) \
                    or not (latest_size is None
                            or exact_int_or_none(latest_size) is not None):
                return None
            clean.update(path=path, versions=versions,
                         latest_version=latest_version,
                         latest_status=item["latest_status"],
                         latest_size=latest_size)
        elif kind == "duplicate_content":
            hash_id = exact_int_or_none(item["hash"])
            files = exact_int_or_none(item["files"])
            size_each = exact_int_or_none(item["size_each"],
                                          minimum=1)
            keep = exact_int_or_none(item["keep_index"])
            if len(indices) < 2 or hash_id is None \
                    or hash_id >= record_count \
                    or files != len(indices) or size_each is None \
                    or keep not in indices:
                return None
            clean.update(hash=hash_id, files=files,
                         size_each=size_each, keep_index=keep)
        else:  # stale_record
            records = exact_int_or_none(item["records"])
            statuses = item["statuses"]
            if reclaimable != 0 or records != len(indices) \
                    or type(statuses) is not list or not statuses \
                    or len(statuses) != len(set(statuses)) \
                    or any(type(s) is not str or s not in _STATUSES
                           for s in statuses):
                return None
            clean.update(records=records, statuses=list(statuses))
        # One suggestion per identity (b): a duplicated stale/
        # execution/path/hash suggestion double-counted cleanup.
        identity = (kind, clean.get("execution", clean.get(
            "path", clean.get("hash", -1))))
        if identity in seen_suggestions:
            return None
        seen_suggestions.add(identity)
        out.append(clean)
    return out


_BY_KEY = {
    "execution": {"action": "kind", "command": "execution",
                  "key_attr": "execution_id",
                  "lookup": "artifacts_for_execution",
                  "empty_id": "execution_empty",
                  "title_id": "execution_title"},
    "goal": {"action": "kind", "command": "goal",
             "key_attr": "goal_id",
             "lookup": "artifacts_for_goal",
             "empty_id": "goal_empty", "title_id": "goal_title"},
}
_ROW_FIELDS = {
    "state": ["path", "version", "size", "recorded_at",
              "status", "task"],
    "history": ["path", "version", "size", "recorded_at",
                "status", "execution", "task"],
    "execution": ["execution_id", "goal_id", "first_seen",
                  "last_seen", "max_version", "task_names"],
    "directory": ["directory", "files", "bytes"],
    "largest": ["path", "size", "version", "recorded_at",
                "status"],
}
# phase -> {action: exact extra keys}
_CLI_ACTIONS = {
    "fmt_bytes": {"dash": set(), "value": set(),
                  "raise": {"source"}},
    "resolve_workspace": {"ok": set(), "raise_workspace": set(),
                          "raise": {"source"}},
    "by_key_lookup": {"lookup": {"latest_only"}},
    "by_key_output": {"json": set(), "empty": set(),
                      "table": set()},
    "file_output": {"json": set(), "empty": set(),
                    "table": {"history_count",
                              "executions_branch"}},
    "usage_output": {"json": set(), "no_directories": set(),
                     "directories": set(),
                     "directories_largest": set()},
    "cleanup_output": {"json": set(),
                       "empty": {"journal_note"},
                       "list": {"journal_note"}},
    "main_db": {"open": set(), "missing": set(),
                "raise": {"source"}},
    "main_missing": {"missing_json": set(),
                     "missing_text": set()},
    "main_open": {"dispatch": set(), "return_one": set(),
                  "raise": {"source"}},
    "main_dispatch": {"handler": {"handler"},
                      "return_two": set()},
    "main_outcome": {"pass": set(), "return_two": set(),
                     "raise": {"source"}},
}
_RAISE_SOURCES = frozenset(
    {"format", "is_dir", "exists", "open", "handler"})
_HANDLERS = ("execution", "file", "goal", "usage", "cleanup")


def judged_cli_verdict(verdict: Any, params: Any) -> Optional[dict]:
    """Exact CLI verdict refill for the staged phase/facts."""
    if type(verdict) is not dict or type(params) is not dict:
        return None
    phase = params.get("phase")
    if type(phase) is not str:
        return None
    if phase == "by_key_kind":
        if type(params.get("kind")) is not str:
            return None
        expected = _BY_KEY.get(params.get("kind"))
        return dict(expected) if expected is not None \
            and verdict == expected else None
    if phase == "row_fields":
        if type(params.get("kind")) is not str:
            return None
        fields = _ROW_FIELDS.get(params.get("kind"))
        if fields is None or verdict != {
                "action": "fields", "fields": fields}:
            return None
        return {"action": "fields", "fields": list(fields)}
    if phase == "file_history":
        if set(verdict) != {"history_count"}:
            return None
        count = exact_int_or_none(params.get("count"))
        history_count = exact_int_or_none(verdict["history_count"])
        if count is None or history_count is None \
                or history_count > count:
            return None
        if params.get("history") is False and history_count > 1:
            return None
        return {"history_count": history_count}
    actions = _CLI_ACTIONS.get(phase)
    if actions is None:
        return None
    action = verdict.get("action")
    if type(action) is not str or action not in actions \
            or set(verdict) != {"action"} | actions[action]:
        return None
    clean = {"action": action}
    if action == "raise":
        if type(verdict["source"]) is not str \
                or verdict["source"] not in _RAISE_SOURCES:
            return None
        clean["source"] = verdict["source"]
    elif phase == "by_key_lookup":
        if type(verdict["latest_only"]) is not bool:
            return None
        clean["latest_only"] = verdict["latest_only"]
    elif phase == "file_output" and action == "table":
        count = exact_int_or_none(params.get("count"))
        history_count = verdict["history_count"]
        if type(verdict["executions_branch"]) is not bool:
            return None
        if history_count is not None:
            history_count = exact_int_or_none(history_count)
            if history_count is None or count is None \
                    or history_count > count:
                return None
        clean.update(history_count=history_count,
                     executions_branch=verdict["executions_branch"])
    elif phase == "cleanup_output" and action in ("empty", "list"):
        if type(verdict["journal_note"]) is not bool:
            return None
        clean["journal_note"] = verdict["journal_note"]
    elif phase == "main_dispatch" and action == "handler":
        handler = verdict["handler"]
        # staged-fact reconciliation: only the probed command
        if type(handler) is not str or handler not in _HANDLERS \
                or params.get(f"eq_{handler}") is not True:
            return None
        clean["handler"] = handler
    return clean
