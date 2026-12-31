"""Packaging-gate shape judging sole authority (packaging-check).

The build manifest / release gate trusted its JSON as-is: a tampered
digest, file count, total or per-file byte count still verified, a
duplicate entry masked the first, an empty manifest verified an empty
payload, bare-string/container shapes crashed raw, secret-shaped build
info rode into the shipped manifest, a symlinked payload file was
hashed through to its outside target, a symlinked output overwrote its
target, release artifacts could traverse out of the release dir (or be
empty/duplicated), container acceptance/test-status values read as
accepted, duplicate JSON keys flipped pending to accepted, and ui2
manifest icons crashed or traversed.  Everything here is exact-type,
bounded and fail-closed; strict JSON delegates to atomic_value and
secret shapes to redaction.  Stdlib only: the packaging gate runs
before the release venv exists.
"""
from __future__ import annotations
from src.common.policy_value import PATH_TYPE_NAMES

import os
import re
from pathlib import Path
from typing import Any

try:  # package import (src.common.packaging_value)
    from .atomic_value import strict_json_loads
    from .policy_value import EMPTY_DOT_SEGMENTS
    from .redaction import contains_secret
except ImportError:  # direct file load (packaging script / guards)
    import importlib.util
    import sys

    def _sibling(name: str):
        path = Path(__file__).with_name(f"{name}.py")
        spec = importlib.util.spec_from_file_location(
            f"packaging_value_{name}", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        return mod

    strict_json_loads = _sibling("atomic_value").strict_json_loads
    EMPTY_DOT_SEGMENTS = _sibling("policy_value").EMPTY_DOT_SEGMENTS
    contains_secret = _sibling("redaction").contains_secret

MAX_MANIFEST_BYTES = 64 * 1024 * 1024
MAX_FILES = 1_000_000
MAX_PATH = 1024
MAX_TEXT = 512
MAX_BUILD_NODES = 10_000

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.!+_-]*$")
_SECRET_KEYS = {
    "api_key", "apikey", "secret", "token", "password", "passwd",
    "credential", "credentials", "private_key", "access_key",
}
_ACCEPTANCE = {"pending", "accepted", "rejected"}


def exact_text(value: Any, limit: int = MAX_TEXT) -> str | None:
    if type(limit) is not int:
        return None
    if type(value) is not str or not value or len(value) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if contains_secret(value):
        return None
    return value


def judged_relpath(value: Any) -> str | None:
    """Payload-relative POSIX path: no traversal, absolute, drive,
    backslash, empty/dot segments or secret shapes."""
    text = exact_text(value, MAX_PATH)
    if text is None or "\\" in text or text.startswith("/"):
        return None
    if re.match(r"^[A-Za-z]:", text):
        return None
    parts = text.split("/")
    if any(part in EMPTY_DOT_SEGMENTS for part in parts):
        return None
    return text


def judged_sha256(value: Any) -> str | None:
    return value if type(value) is str and _SHA256_RE.match(value) else None


def judged_count(value: Any, limit: int = MAX_FILES) -> int | None:
    if type(value) is not int or type(limit) is not int \
            or not 0 <= value <= limit:
        return None
    return value


def judged_plain_json(value: Any) -> Any:
    """Bounded plain-JSON copy, or None: exact containers only, no
    secret-shaped keys/values, no evil hooks (unbound dict access)."""
    budget = [MAX_BUILD_NODES]

    def walk(node: Any, depth: int) -> Any:
        budget[0] -= 1
        if budget[0] < 0 or depth > 32:
            return None
        if node is None or type(node) is bool:
            return node
        if type(node) is int:
            return node if abs(node) < 2 ** 63 else None
        if type(node) is float:
            return node if node == node and abs(node) != float("inf") else None
        if type(node) is str:
            return node if exact_text(node, 4096) is not None or node == "" \
                else None
        if type(node) is list:
            out = []
            for item in list.__iter__(node):
                judged = walk(item, depth + 1)
                if judged is None and item is not None:
                    return None
                out.append(judged)
            return out
        if type(node) is dict:
            out = {}
            for key in dict.keys(node):
                if type(key) is not str or exact_text(key, 256) is None:
                    return None
                if key.lower().replace("-", "_") in _SECRET_KEYS:
                    return None
                item = dict.__getitem__(node, key)
                judged = walk(item, depth + 1)
                if judged is None and item is not None:
                    return None
                out[key] = judged
            return out
        return None

    if value is None:
        return None
    return walk(value, 0)


def judged_build_info(value: Any) -> dict | None:
    if type(value) is not dict:
        return None
    judged = judged_plain_json(value)
    return judged if type(judged) is dict else None


def judged_manifest_entry(value: Any) -> dict | None:
    if type(value) is not dict:
        return None
    path = judged_relpath(dict.get(value, "path"))
    size = judged_count(dict.get(value, "bytes"), 2 ** 62)
    sha = judged_sha256(dict.get(value, "sha256"))
    if path is None or size is None or sha is None:
        return None
    return {"path": path, "bytes": size, "sha256": sha}


def judged_manifest_doc(value: Any, digest_of) -> dict | None:
    """Whole build-manifest document, reconciled: schema, non-empty
    unique entries, file_count/total_bytes/digest all agree."""
    if type(value) is not dict or dict.get(value, "schema") != 1 \
            or type(dict.get(value, "schema")) is not int:
        return None
    files = dict.get(value, "files")
    if type(files) is not list or not 1 <= len(files) <= MAX_FILES:
        return None
    entries, seen = [], set()
    for raw in files:
        entry = judged_manifest_entry(raw)
        if entry is None or entry["path"] in seen:
            return None
        seen.add(entry["path"])
        entries.append(entry)
    if judged_count(dict.get(value, "file_count")) != len(entries):
        return None
    total = sum(entry["bytes"] for entry in entries)
    if judged_count(dict.get(value, "total_bytes"), 2 ** 62) != total:
        return None
    digest = judged_sha256(dict.get(value, "digest"))
    if digest is None or digest != digest_of(entries):
        return None
    build = dict.get(value, "build", {})
    judged_build = judged_build_info(build) if build != {} else {}
    if judged_build is None:
        return None
    return {"entries": entries, "digest": digest, "build": judged_build,
            "total_bytes": total}


def judged_artifact(value: Any) -> dict | None:
    if type(value) is not dict:
        return None
    name = judged_relpath(dict.get(value, "file"))
    sha = judged_sha256(dict.get(value, "sha256"))
    if name is None or sha is None:
        return None
    out = {"file": name, "sha256": sha}
    if "bytes" in value:
        size = judged_count(dict.get(value, "bytes"), 2 ** 62)
        if size is None:
            return None
        out["bytes"] = size
    if "signed" in value:
        if type(dict.get(value, "signed")) is not bool:
            return None
        out["signed"] = dict.get(value, "signed")
    return out


def judged_text_map(value: Any, keys: tuple) -> dict | None:
    if type(value) is not dict:
        return None
    out = {}
    for key in keys:
        text = dict.get(value, key, "")
        if text != "" and exact_text(text) is None:
            return None
        out[key] = text
    return out


def judged_release_build(value: Any) -> dict | None:
    """Build-info inputs for release_manifest: exact bounded fields."""
    if type(value) is not dict:
        return None
    version = judged_version(dict.get(value, "version"))
    if version is None:
        return None
    commit = dict.get(value, "commit")
    if commit not in (None, "") and not (
            type(commit) is str and _COMMIT_RE.match(commit)):
        return None
    frontend = dict.get(value, "frontend") or {}
    if type(frontend) is not dict:
        return None
    fe = {}
    for key in ("entry",):
        text = dict.get(frontend, key, "")
        if text != "" and judged_relpath(text) is None:
            return None
        fe[key] = text
    for key in ("sha256", "single_file_sha256"):
        sha = dict.get(frontend, key)
        if sha not in (None, "") and judged_sha256(sha) is None:
            return None
        fe[key] = sha
    size = dict.get(frontend, "bytes")
    if size is not None and judged_count(size, 2 ** 62) is None:
        return None
    fe["bytes"] = size
    out = {"version": version, "commit": commit, "frontend": fe}
    for key in ("branch", "build_time_utc", "build_time",
                "migration_revision", "backend_version"):
        text = dict.get(value, key)
        if text not in (None, "") and exact_text(text) is None:
            return None
        out[key] = text
    runtime = dict.get(value, "runtime") or {}
    judged_runtime = judged_plain_json(runtime) if runtime != {} else {}
    if judged_runtime is None:
        return None
    out["runtime"] = judged_runtime
    return out


def judged_acceptance_status(value: Any) -> str | None:
    return value if type(value) is str and value in _ACCEPTANCE else None


def judged_version(value: Any) -> str | None:
    """Exact bounded version text; traversal/dash/labelled never ride
    into ps1 args or the staging path built from the version."""
    text = exact_text(value, 128)
    if text is None or not _VERSION_RE.match(text):
        return None
    return text


_COMMIT_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")


def judged_commit_ref(value: Any) -> str | None:
    """HEAD, a 7-40 hex sha, or a plain ref name.  Option-shaped
    (--force), traversal, reflog and range spellings never reach
    ``git worktree add`` as the commit argument."""
    text = exact_text(value, 256)
    if text is None:
        return None
    if text == "HEAD" or re.fullmatch(r"[0-9a-f]{7,40}", text):
        return text
    if not _COMMIT_REF_RE.match(text):
        return None
    if ".." in text or "//" in text or text.endswith(("/", ".", ".lock")):
        return None
    if any(part.startswith(".") or part.endswith(".lock")
           for part in text.split("/")):
        return None
    return text


def _judged_package_path(value: Any) -> Path | None:
    if type(value) is str:
        text = value
    elif type(value).__name__ in PATH_TYPE_NAMES \
            and type(value).__module__ in ("pathlib", "pathlib._local"):
        text = str(value)
    else:
        return None
    if not text or len(text) > 4096:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    return Path(os.path.abspath(text))


def _path_overlaps(a: Path, b: Path) -> bool:
    pa = tuple(part.casefold() for part in a.parts)
    pb = tuple(part.casefold() for part in b.parts)
    n = min(len(pa), len(pb))
    return pa[:n] == pb[:n]


def judged_package_request(repo: Any, version: Any, out_root: Any,
                           commit: Any, staging_root: Any,
                           dry_run: Any, allow_real: Any,
                           skip_release_page: Any) -> dict | None:
    """One judged run_package request, or None fail-closed.

    Flags must be exact bools ("false"/1 never open the real gate or
    add the skip args); staging must not overlap the repo (cleanup
    rmtree's it), must not be a filesystem root, and out must not
    overlap staging or be/cover the repo.
    """
    if type(dry_run) is not bool or type(allow_real) is not bool \
            or type(skip_release_page) is not bool:
        return None
    judged_v = judged_version(version)
    judged_c = judged_commit_ref(commit)
    repo_p = _judged_package_path(repo)
    out_p = _judged_package_path(out_root)
    staging_p = _judged_package_path(staging_root)
    if None in (judged_v, judged_c, repo_p, out_p, staging_p):
        return None
    if staging_p.parent == staging_p:
        return None
    if _path_overlaps(staging_p, repo_p):
        return None
    if _path_overlaps(out_p, staging_p):
        return None
    out_parts = tuple(part.casefold() for part in out_p.parts)
    repo_parts = tuple(part.casefold() for part in repo_p.parts)
    if repo_parts[:len(out_parts)] == out_parts:
        return None  # out is the repo or covers it; inside repo is fine
    return {"repo": repo_p, "version": judged_v, "out_root": out_p,
            "commit": judged_c, "staging_root": staging_p,
            "dry_run": dry_run, "allow_real": allow_real,
            "skip_release_page": skip_release_page}


def read_strict_json_file(path: Path, limit: int = MAX_MANIFEST_BYTES):
    """(ok, value): bounded, no symlink, strict JSON (duplicate keys
    and NaN/Infinity rejected by atomic_value)."""
    try:
        if path.is_symlink() or not path.is_file():
            return False, None
        if path.stat().st_size > limit:
            return False, None
        from .atomic_write import read_bounded_bytes

        raw = read_bounded_bytes(path, limit)
    except OSError:
        return False, None
    if len(raw) > limit:
        return False, None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return False, None
    return strict_json_loads(text)


def atomic_replace_text(path: Path, text: str) -> None:
    """Atomic replace via the sole authority ``atomic_write_text``.

    The hand-rolled copy here lacked directory fsync, the Windows
    sharing-violation replace retry and orphan-temp cleanup, and it
    silently tightened an existing file to 0600.  The authority is
    stdlib-only (the packaging gate runs before the release venv
    exists), creates the parent directory, and replaces a symlinked
    target itself, never following it.  Imported lazily so importing
    this module for shape judging does not pull the write authority.
    """
    try:  # package import (src.common.packaging_value)
        from .atomic_write import atomic_write_text
    except ImportError:  # direct file load with repo root on sys.path
        from src.common.atomic_write import atomic_write_text

    atomic_write_text(path, text)
