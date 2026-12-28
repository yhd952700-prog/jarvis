"""Intel client/budget shape judgement sole authority (intel-check).

Exact types only (evil subclass hooks never run), bounded single-line
text, no secret echo. TS budget core stays judgement authority; this
module only judges the verdict shape backfilled into Python state.
"""
from __future__ import annotations

import math
import re
from urllib.parse import urlsplit

_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
_PKG = re.compile(r"^@?[A-Za-z0-9][A-Za-z0-9._/@-]{0,212}$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def exact_text(value, maximum, *, allow_newline=False):
    if type(value) is not str or len(value) > maximum:
        return None
    if any(ord(c) < 32 and not (allow_newline and c in "\n\t")
           or 0x7F <= ord(c) <= 0x9F or 0xD800 <= ord(c) <= 0xDFFF
           or ord(c) in (0x200E, 0x200F, 0xFEFF)
           or 0x202A <= ord(c) <= 0x202E
           or 0x2066 <= ord(c) <= 0x2069 for c in value):
        return None
    return value


def repo_part(value):
    text = exact_text(value, 100)
    if text is None or text in (".", "..") or not _PART.match(text):
        return None
    if text.endswith(".git"):
        text = text[:-4]
    return text if text and text not in (".", "..") else None


def parse_repo(value):
    text = exact_text(value, 500)
    if text is None:
        return None
    text = text.strip()
    for prefix in ("https://github.com/", "http://github.com/",
                   "git@github.com:", "ssh://git@github.com/"):
        if text.startswith(prefix):
            text = text[len(prefix):]
            break
    else:
        if "://" in text or "@" in text or "?" in text or "#" in text:
            return None
    parts = text.strip("/").split("/")
    if len(parts) != 2:
        return None
    owner, name = repo_part(parts[0]), repo_part(parts[1])
    return (owner, name) if owner and name else None


def base_url(value, allowed_hosts):
    text = exact_text(value, 500)
    if text is None:
        return None
    text = text.rstrip("/")
    try:
        parsed = urlsplit(text)
        port = parsed.port
    except ValueError:
        return None
    if (parsed.scheme != "https" or parsed.hostname not in allowed_hosts
            or parsed.username or parsed.password or parsed.query
            or parsed.fragment or port not in (None, 443)):
        return None
    return text


def https_url(value):
    text = exact_text(value, 2000)
    if text is None:
        return None
    try:
        parsed = urlsplit(text)
    except ValueError:
        return None
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.password or parsed.fragment):
        return None
    return text


def timeout_or_none(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    return float(value) if 0 < value <= 120 else None


def package_name(value):
    text = exact_text(value, 214)
    if text is None:
        return None
    text = text.strip()
    return text if _PKG.match(text) else None


def advisory_id(value):
    text = exact_text(value, 128)
    return text if text and _ID.match(text) else "unknown"


def clean_text(value, maximum):
    text = exact_text(value, maximum, allow_newline=True)
    if text is None:
        return None
    return " ".join(text.split())[:maximum] or None


def budget_verdict(verdict, *, kind=None, exhausted=None, negative=None,
                   over=None):
    """Exact TS verdict shape + staged-fact agreement; None = reject."""
    if type(verdict) is not dict:
        return None
    action = verdict.get("action")
    if action == "raise":
        if set(verdict) != {"action", "source"}:
            return None
        return verdict if verdict["source"] in ("used", "max", "cmp", "add") else None
    if kind is not None:  # reserve_gate
        field = {"repo": "repos_reserved", "api": "api_calls_used"}.get(kind)
        if exhausted:
            ok = verdict == {"action": "return", "value": False}
        else:
            ok = verdict == {"action": "increment", "field": field,
                             "by": 1, "value": True}
        return verdict if ok else None
    if negative is not None:
        want = "raise_negative" if negative else "proceed"
        return verdict if verdict == {"action": want} else None
    if over is not None:
        want = "raise_quota" if over else "apply_consumption"
        return verdict if verdict == {"action": want} else None
    return None


_GAP_STATES = ("existing", "partial", "fake", "missing")
_JOB_KEY = re.compile(r"^jarvis\.intel\.weekly_scan:\d{4}-W\d{2}$")
_REPORT_FILE = re.compile(r"^osi-weekly-[A-Za-z0-9][A-Za-z0-9._-]{0,63}\.md$")


def _opt_text(value, maximum):
    if value is None:
        return None, True
    text = exact_text(value, maximum)
    return text, text is not None


def _path_list(value):
    if type(value) is not list or len(value) > 256:
        return None
    out = []
    for item in value:
        text = exact_text(item, 512)
        if text is None or not text:
            return None
        out.append(text)
    return out


def judged_change_decision(result, *, current_version, current_commit):
    """Exact TS decision shape + staged current facts; None = reject."""
    if type(result) is not dict or set(result) != {"decision"}:
        return None
    decision = result["decision"]
    keys = {"changed", "first_capture", "previous_version",
            "current_version", "previous_commit", "current_commit",
            "reason"}
    if type(decision) is not dict or set(decision) != keys:
        return None
    if type(decision["changed"]) is not bool:
        return None
    if type(decision["first_capture"]) is not bool:
        return None
    if decision["changed"] and decision["first_capture"]:
        return None
    out = {"changed": decision["changed"],
           "first_capture": decision["first_capture"]}
    for field in ("previous_version", "current_version",
                  "previous_commit", "current_commit"):
        text, ok = _opt_text(decision[field], 256)
        if not ok:
            return None
        out[field] = text
    if out["current_version"] != current_version:
        return None
    if out["current_commit"] != current_commit:
        return None
    if decision["first_capture"] and (
            out["previous_version"] is not None
            or out["previous_commit"] is not None):
        return None
    reason = exact_text(decision["reason"], 512)
    if not reason:
        return None
    out["reason"] = reason
    return out


def judged_capability_rows(result):
    if type(result) is not dict or set(result) != {"rows"}:
        return None
    rows = result["rows"]
    if type(rows) is not list or len(rows) > 10000:
        return None
    keys = {"row_id", "layer", "title", "state", "state_label",
            "evidence", "file_paths"}
    out = []
    for row in rows:
        if type(row) is not dict or set(row) != keys:
            return None
        if row["state"] not in _GAP_STATES:
            return None
        judged = {}
        for field, maximum in (("row_id", 64), ("layer", 256),
                               ("title", 512), ("state_label", 256)):
            text = exact_text(row[field], maximum)
            if text is None or (field == "row_id" and not text):
                return None
            judged[field] = text
        evidence = exact_text(row["evidence"], 4000, allow_newline=True)
        if evidence is None:
            return None
        paths = _path_list(row["file_paths"])
        if paths is None:
            return None
        judged.update(state=row["state"], evidence=evidence,
                      file_paths=tuple(paths))
        out.append(judged)
    return out


def judged_indices(result, count):
    if type(result) is not dict or set(result) != {"indices"}:
        return None
    indices = result["indices"]
    if type(indices) is not list or len(indices) > count:
        return None
    if any(type(i) is not int or not 0 <= i < count for i in indices):
        return None
    if len(set(indices)) != len(indices):
        return None
    return indices


def judged_gap_records(result, *, repo_url, assessed_at, count):
    if type(result) is not dict or set(result) != {"records"}:
        return None
    records = result["records"]
    if type(records) is not list or len(records) != count:
        return None
    keys = {"repo_url", "capability", "status", "file_paths",
            "assessed_at", "note", "relevant"}
    out = []
    for record in records:
        if type(record) is not dict or set(record) != keys:
            return None
        if record["repo_url"] != repo_url:
            return None
        if record["assessed_at"] != assessed_at:
            return None
        if record["status"] not in _GAP_STATES:
            return None
        if type(record["relevant"]) is not bool:
            return None
        capability = exact_text(record["capability"], 512)
        note = exact_text(record["note"], 4000, allow_newline=True)
        paths = _path_list(record["file_paths"])
        if capability is None or note is None or paths is None:
            return None
        out.append({"repo_url": repo_url, "capability": capability,
                    "status": record["status"], "file_paths": paths,
                    "assessed_at": assessed_at, "note": note,
                    "relevant": record["relevant"]})
    return out


def judged_weekly_days(verdict):
    if type(verdict) is not dict or set(verdict) != {"days"}:
        return None
    return 7 if verdict["days"] == 7 and type(verdict["days"]) is int else None


def judged_job_key(verdict):
    if type(verdict) is not dict or set(verdict) != {"job_key"}:
        return None
    text = exact_text(verdict["job_key"], 64)
    return text if text and _JOB_KEY.match(text) else None


def judged_allow_env(verdict):
    if type(verdict) is not dict or set(verdict) != {"action", "allow"}:
        return None
    if verdict["action"] != "env" or type(verdict["allow"]) is not bool:
        return None
    return verdict["allow"]


def judged_action(verdict, allowed):
    if type(verdict) is not dict or set(verdict) != {"action"}:
        return None
    return verdict["action"] if verdict["action"] in allowed else None


def judged_report_stamp(verdict):
    """Return ('none', None) / ('path', filename) / None reject."""
    if type(verdict) is not dict:
        return None
    if verdict == {"action": "none"}:
        return ("none", None)
    if set(verdict) != {"action", "filename"} or verdict["action"] != "path":
        return None
    text = exact_text(verdict["filename"], 96)
    if not text or ".." in text or not _REPORT_FILE.match(text):
        return None
    return ("path", text)


def judged_summary_branch(verdict, *, tracked_count):
    if type(verdict) is not dict:
        return None
    if tracked_count:
        return verdict if verdict == {"action": "scan"} else None
    patch = {"skipped": "no_tracked_repos", "repos_requested": 0,
             "repos_reserved": 0, "tokens_used": 0, "report_path": None}
    if verdict != {"action": "skipped", "patch": patch}:
        return None
    return verdict
