#!/usr/bin/env python3
"""Backend cutover rehearsal tool (stdlib only).

Turns docs/BACKEND-CUTOVER-EXECUTABLE-20261229.md into executable
checks: health assessment (fail-closed rollback triggers), backup
tar+sha256, traversal-safe restore. Does NOT switch the resident
gateway; CI-green pin + cutover remain owed (half-finished is not
repayment). Never reads secret values; backup is whole-directory.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import ipaddress
import importlib
import importlib.util
import os
import posixpath
import shutil
import subprocess
import socket
import json
import sys
import tarfile
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha_matches(actual: str, expected: str | None) -> bool:
    # Pins are hex digests: an operator pasting the uppercase
    # or whitespace-padded form from another tool got a false
    # mismatch refusal at gate-pre and at rollback alike.
    if not expected:
        return False
    normalised = expected.strip().lower()
    return len(normalised) == 64 and all(
        c in "0123456789abcdef" for c in normalised) \
        and actual == normalised


def _verify_gzip_stream(archive: Path) -> None:
    # tarfile stops at the tar EOF blocks and never reads the
    # gzip CRC trailer: a flipped byte in the compressed
    # stream passed assess_backup (headers intact) and
    # restore silently wrote wrong data at rollback. Stream
    # the whole gzip member to EOF so the CRC is verified
    # before anything is trusted or written.
    with gzip.open(archive, "rb") as handle:
        while handle.read(1024 * 1024):
            pass


def _member_key(name: str) -> str:
    # Duplicate detection on raw names let "state.db" +
    # "./state.db" (or "a//state.db") through assess_backup,
    # and restore let the empty second copy overwrite real
    # data at rollback. Compare normalised member paths.
    # Case/NFC variants ("State.db"+"state.db", composed vs
    # decomposed accents) are distinct on Linux but one file
    # on Windows/macOS rollback targets: same overwrite.
    # Backslash is a separator on Windows rollback targets:
    # "a/b.txt" + "a\\b.txt" is one file there, and
    # "..\\evil" traverses while Linux sees one harmless name.
    # Windows strips trailing dots/spaces per component:
    # "state.db" + "state.db." (or "a /b.txt") passed assess
    # and the empty second copy overwrites real data on a
    # Windows rollback target.
    normalised = posixpath.normpath(name.replace("\\", "/"))
    stripped = "/".join(
        part.rstrip(" .") for part in normalised.split("/"))
    return unicodedata.normalize("NFC", stripped).casefold()


_WINDOWS_RESERVED = (
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    | {f"COM{i}" for i in range(10)}
    | {f"LPT{i}" for i in range(10)})
# Windows also treats superscript COM\u00b9/COM\u00b2/COM\u00b3
# (and LPT equivalents) as the same device names.
_SUPERSCRIPT_DIGITS = {"\u00b9": "1", "\u00b2": "2", "\u00b3": "3"}


def _part_reserved(part: str) -> bool:
    stem = part.rstrip(" .").split(".")[0].upper()
    stem = "".join(_SUPERSCRIPT_DIGITS.get(c, c) for c in stem)
    return stem in _WINDOWS_RESERVED


def _member_unsafe(member) -> bool:
    parts = member.name.replace("\\", "/").split("/")
    if member.name.startswith(("/", "\\")) or ".." in parts:
        return True
    # A backslash is a plain filename character on Linux but a
    # separator on a Windows rollback target: single member
    # "a\\b.txt" passed assess and lands nested there, where
    # the gateway never finds it. Same for a component with
    # trailing dots/spaces ("state.db.", "a /b.txt"): Windows
    # strips them, so the restored path is a different name.
    if "\\" in member.name:
        return True
    for part in parts:
        if part not in (".", "..") and part != part.rstrip(" ."):
            return True
    # Drive-absolute "C:/evil" and drive-relative "C:evil"
    # (current dir on that drive) both escape on Windows.
    if len(parts[0]) >= 2 and parts[0][1] == ":":
        return True
    # Reserved device names pass as harmless on Linux but
    # restore on Windows opens a device / fails at rollback.
    for part in parts:
        if _part_reserved(part):
            return True
        # "state.db:evil" is an NTFS alternate data stream on a
        # Windows rollback target (data lands in a stream, not
        # the file); <>"|?* and control chars cannot be created
        # there at all. Both passed assess as harmless names.
        if any(c in '<>:"|?*' or ord(c) < 32 for c in part):
            return True
        # A >255-byte component cannot be created on ext4 or
        # NTFS: assess passed it, restore died ENAMETOOLONG.
        if len(part.encode("utf-8", "surrogateescape")) > 255:
            return True
    # Lone-surrogate names (invalid UTF-8 bytes in the tar)
    # restore on Linux under a mangled name the gateway never
    # finds, and cannot be created on Windows at all.
    if any(0xD800 <= ord(c) <= 0xDFFF for c in member.name):
        return True
    # A member path over 240 chars leaves no room for any real
    # destination under Windows MAX_PATH (260): assess passed
    # it, rollback extract dies ENAMETOOLONG there.
    if len(member.name.replace("\\", "/")) > 240:
        return True
    # File member "." / "a/." passed assess (gate-pre green)
    # but restore crashed IsADirectoryError at rollback.
    return bool(member.isfile() and (
        not member.name or parts[-1] in (".", "")))


def _member_conflicts(members) -> list[str]:
    # A file member that is also another member's parent ("a" +
    # "a/b.txt", either order) passed assess_backup and restore
    # crashed mid-extract, leaving a partial destination the
    # non-empty refusal then made unretryable at rollback.
    file_keys = {_member_key(m.name) for m in members if m.isfile()}
    conflicts = []
    for member in members:
        parts = _member_key(member.name).split("/")
        for i in range(1, len(parts)):
            if "/".join(parts[:i]) in file_keys:
                conflicts.append(member.name)
                break
    return conflicts


def _resolve_partial(path: Path) -> Path:
    # Resolve the existing ancestor chain (symlinks included)
    # and re-attach the not-yet-existing remainder, so an
    # archive under a symlinked alias of the source is still
    # recognised as inside it before anything is created.
    absolute = path.absolute()
    existing = absolute
    remainder: list[str] = []
    while not existing.exists() and existing.parent != existing:
        remainder.append(existing.name)
        existing = existing.parent
    resolved = existing.resolve()
    # Remainder may contain ".." through a not-yet-existing dir
    # ("nope/../data/backup.tgz"): keeping it lexically let an
    # archive inside the source slip the inside-source refusal
    # and write itself into the data dir it was packing. The
    # remainder does not exist yet, so lexical folding is exact.
    for part in reversed(remainder):
        if part in ("", "."):
            continue
        if part == "..":
            resolved = resolved.parent
        else:
            resolved = resolved / part
    return resolved


def _parent_chain_ok(path: Path) -> bool:
    # Nearest existing (lexists, so broken symlinks count)
    # ancestor must be a directory: a parent that is a file
    # crashed mkdir with FileExists/NotADirectory tracebacks
    # instead of failing closed before writing anything.
    for ancestor in (path, *path.parents):
        if os.path.lexists(ancestor):
            return ancestor.is_dir()
    return True


def create_backup(source: Path, archive: Path) -> str:
    if not source.is_dir():
        raise ValueError(f"backup source not a directory: {source}")
    if archive.exists() and not archive.is_file():
        # An existing FIFO/device archive made tarfile.open
        # block forever: the cutover backup hung instead of
        # failing closed (source-side FIFO was refused earlier,
        # the archive side was not). A directory archive crashed
        # with IsADirectoryError the same way.
        raise ValueError(
            f"backup archive not a regular file refused: {archive}")
    if not _parent_chain_ok(archive.parent):
        raise ValueError(
            f"backup archive parent not a directory: {archive}")
    if archive.is_symlink():
        # tarfile.open follows the link: an archive symlink
        # into the source truncated the very file it pointed
        # at, overwriting state.db with gzip bytes.
        raise ValueError(f"backup archive symlink refused: {archive}")
    source_root = source.resolve()
    archive_abs = _resolve_partial(archive)
    if archive_abs == source_root or \
            source_root in archive_abs.parents:
        raise ValueError(
            f"backup archive inside source refused: {archive}")
    # A stopped gateway leaves stale socket files in its data
    # dir (config/local_proof.sock): runtime artifacts with no
    # persistent data, recreated on start. Refusing the whole
    # backup over one blocks the rollback copy; skip sockets
    # (restore still refuses socket members in an archive).
    # Path.rglob silently skips unreadable subdirectories:
    # the backup looked complete and rollback lost that data.
    # Walk with an error handler so any unreadable part of
    # the source refuses the backup before writing anything.
    walked: list[Path] = []

    def _walk_error(exc: OSError) -> None:
        raise ValueError(
            f"backup source unreadable refused: {exc.filename}")

    for dirpath, dirnames, filenames in os.walk(
            source, onerror=_walk_error):
        for name in dirnames + filenames:
            walked.append(Path(dirpath) / name)
    # is_socket() follows links: a symlink to a socket was
    # silently dropped here instead of getting the link
    # refusal every other symlink in the source gets below.
    items = [item for item in sorted(walked)
             if not (item.is_socket() and not item.is_symlink())]
    if not items:
        # assess_backup rejects an empty archive; creating one
        # here only defers the failure to gate-pre / rollback.
        raise ValueError(f"backup source empty refused: {source}")
    if not any(item.is_file() and not item.is_symlink()
               for item in items):
        # Directories-only source: same deferral one step later,
        # archive has no file members and assess_backup rejects it.
        raise ValueError(
            f"backup source has no file members refused: {source}")
    for item in items:
        # Restore refuses link members; packing one silently makes
        # an unrestorable backup found only at rollback. Refuse
        # before writing anything (dereferencing could pull files
        # outside the data dir into the archive). Special files
        # (FIFO/device/socket) are refused by restore too, and
        # tar.add on a FIFO blocks forever -- the cutover backup
        # would hang instead of failing closed.
        if item.is_symlink():
            raise ValueError(
                f"link in backup source refused: "
                f"{item.relative_to(source)}")
        if not (item.is_file() or item.is_dir()):
            raise ValueError(
                f"special file in backup source refused: "
                f"{item.relative_to(source)}")
    if archive.exists() and archive.is_file():
        # A hardlink to a source file lives outside the source
        # path but shares its inode: opening it for writing
        # truncates the source file all the same.
        for item in items:
            if item.is_file() and not item.is_symlink() and \
                    os.path.samefile(item, archive):
                raise ValueError(
                    "backup archive is the same file as source "
                    f"member refused: {item.relative_to(source)}")
    seen_keys: set[str] = set()
    for item in items:
        key = _member_key(str(item.relative_to(source)))
        if key in seen_keys:
            # assess_backup refuses case/NFC-colliding members;
            # packing them defers failure to gate-pre/rollback.
            raise ValueError(
                "case/NFC-colliding member in backup source "
                f"refused: {item.relative_to(source)}")
        seen_keys.add(key)
        rel = item.relative_to(source)
        # assess_backup refuses reserved / Windows-invalid /
        # surrogate / over-long names; packing one defers the
        # failure to gate-pre/rollback. Share the exact check
        # (a hand-copied subset here is how COM\u00b9 slipped).
        probe = tarfile.TarInfo(str(rel))
        probe.type = tarfile.DIRTYPE if item.is_dir() \
            else tarfile.REGTYPE
        if _member_unsafe(probe):
            raise ValueError(
                "windows-invalid/unsafe name in backup source "
                f"refused: {rel}")
    archive.parent.mkdir(parents=True, exist_ok=True)
    # Atomic publish: writing in place meant a disk-full /
    # unreadable failure mid-backup destroyed the previous
    # verified archive, the only rollback copy. Temp sibling
    # (same filesystem, outside source like the archive) +
    # os.replace; failure leaves old bytes and no temp.
    import tempfile
    fd, tmp_name = tempfile.mkstemp(
        dir=archive.parent, prefix=archive.name + ".tmp-")
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        with tarfile.open(tmp, "w:gz") as tar:
            for item in items:
                arcname = str(item.relative_to(source))
                if item.is_dir() or item.stat().st_nlink <= 1:
                    tar.add(item, arcname=arcname, recursive=False)
                else:
                    # tar.add stores a hardlinked file's second
                    # name as a hardlink member, which assess/
                    # restore refuse: the backup was silently
                    # unrestorable, found only at rollback.
                    # Write every file as a regular member with
                    # its own bytes.
                    info = tar.gettarinfo(str(item), arcname)
                    info.type = tarfile.REGTYPE
                    info.linkname = ""
                    info.size = item.stat().st_size
                    with item.open("rb") as handle:
                        tar.addfile(info, handle)
        with tmp.open("rb") as handle:
            os.fsync(handle.fileno())
        os.replace(tmp, archive)
        # Fsync the parent too: without it a crash after the
        # rename can lose the directory entry, and with it the
        # only verified rollback archive. Best-effort where the
        # platform refuses directory fsync (Windows).
        try:
            dir_fd = os.open(archive.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return sha256_file(archive)


def restore_backup(archive: Path, destination: Path,
                   expected_sha256: str | None = None) -> None:
    if not archive.is_file():
        # sha256_file on a FIFO archive blocks forever before
        # any check runs; rollback must fail closed, not hang.
        raise ValueError(
            f"backup archive not a regular file refused: {archive}")
    if os.path.lexists(destination) and not destination.is_dir():
        # lexists: a broken-symlink destination passed the old
        # exists() check and died later as a misleading
        # "unsafe path in backup" for the first member.
        raise ValueError(
            f"restore destination not a directory: {destination}")
    if not _parent_chain_ok(destination.parent):
        raise ValueError(
            f"restore destination parent not a directory: "
            f"{destination}")
    if destination.is_dir() and any(destination.iterdir()):
        # Stale files survive extract: a failed cutover's
        # state.db-wal beside the restored state.db replays
        # new-tree writes onto the old DB at rollback.
        raise ValueError(
            f"restore destination not empty refused: {destination}")
    if expected_sha256 is not None and not _sha_matches(
            sha256_file(archive), expected_sha256):
        raise ValueError("backup sha256 mismatch; refusing restore")
    root = _resolve_partial(destination)
    try:
        _restore_members(archive, destination, root)
    except ValueError:
        raise
    except (tarfile.TarError, EOFError, OSError) as exc:
        # A truncated member (header size beyond the stream)
        # died here as a tarfile.ReadError traceback instead
        # of the fail-closed refusal every other restore
        # check uses; rollback must name a reason, not crash.
        raise ValueError(
            "backup archive corrupt/unreadable; refusing "
            f"restore ({type(exc).__name__})") from exc


def _restore_members(archive: Path, destination: Path,
                     root: Path) -> None:
    with tarfile.open(archive, "r:gz") as tar:
        seen: set[str] = set()
        members = tar.getmembers()
        for member in members:
            # Last copy wins on extract: a duplicate member can
            # overwrite real data with an empty file at rollback.
            if _member_key(member.name) in seen:
                raise ValueError(
                    f"duplicate member in backup: {member.name}")
            seen.add(_member_key(member.name))
            target = (root / member.name).resolve()
            if root != target and root not in target.parents:
                raise ValueError(f"unsafe path in backup: {member.name}")
            if member.issym() or member.islnk():
                raise ValueError(f"link in backup refused: {member.name}")
            if not (member.isfile() or member.isdir()):
                # Special members (FIFO/device) were only refused
                # by assess_backup: restore crashed mid-extract
                # with SpecialFileError after writing earlier
                # members, leaving a partial destination the
                # non-empty refusal made unretryable at rollback.
                raise ValueError(
                    f"special member in backup refused: {member.name}")
            if _member_unsafe(member):
                raise ValueError(
                    f"unsafe path in backup: {member.name}")
        conflicts = _member_conflicts(members)
        if conflicts:
            raise ValueError(
                f"parent-file conflict in backup: {conflicts[0]}")
        # No space check meant disk-full mid-extract left a
        # partial destination the non-empty refusal then made
        # unretryable at rollback. Refuse before writing.
        total = sum(m.size for m in members if m.isfile())
        probe = destination
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        free = shutil.disk_usage(probe).free
        if total > free:
            raise ValueError(
                f"restore needs {total}B > free space {free}B")
        try:
            _verify_gzip_stream(archive)
        except Exception:
            raise ValueError(
                "backup archive corrupt (gzip stream/CRC); "
                "refusing restore")
        destination.mkdir(parents=True, exist_ok=True)
        root = destination.resolve()
        tar.extractall(root, filter="data")


def _commit_matches(actual: str, expected: str) -> bool:
    # A one-char prefix ("f") once satisfied the pin; require at
    # least a short-sha worth of agreement.
    actual, expected = actual.strip().lower(), expected.strip().lower()
    # A pin is a git sha: hex, 7..40 chars. Without this a pin of
    # full-sha+"garbage" passed via expected.startswith(actual),
    # and a non-hex string could "match" itself.
    if not (7 <= len(actual) <= 40 and 7 <= len(expected) <= 40):
        return False
    if any(c not in "0123456789abcdef" for c in actual + expected):
        return False
    return actual.startswith(expected) or expected.startswith(actual)


def assess_health(status_code: int, payload: dict | None,
                  expected_commit: str | None) -> list[str]:
    """Return rollback-trigger reasons; empty list means pass."""
    reasons: list[str] = []
    if status_code != 200:
        reasons.append(f"health status {status_code} != 200")
    if not isinstance(payload, dict):
        reasons.append("health payload not an object")
        return reasons
    # Unknown is not complete: a payload without routes_* fields
    # (old / half-registered gateway) once passed gate-post
    # because only True was checked. Require explicit False.
    if payload.get("routes_loading") is not False:
        reasons.append("routes still loading or unreported")
    if payload.get("routes_failed") is not False:
        reasons.append("routes_failed=true or unreported")
    # Health is HTTP 200 even when degraded (missing core deps /
    # sidecar hard-down / dependency state unknown); status is
    # the only field that says so. Gate-post passing a degraded
    # gateway repeats the resident failure being replaced.
    if payload.get("status") != "ok":
        reasons.append(
            f"health status {payload.get('status')!r} != 'ok'")
    # An explicitly empty pin must not skip the check:
    # gate-post --expected-commit "" satisfied argparse and
    # `if expected_commit:` let any serving tree pass.
    if expected_commit is not None:
        commit = str(payload.get("commit") or "")
        if not expected_commit.strip():
            reasons.append("pin commit missing (empty)")
        elif not _commit_matches(commit, expected_commit):
            reasons.append(
                f"commit {commit or 'missing'} != pin {expected_commit}")
    return reasons


REQUIRED_MODULES = ("fastapi", "uvicorn", "tenacity",
                    "rouge_score", "sacrebleu", "tantivy",
                    "requests_toolbelt")


def effective_modules(extra=None) -> tuple[str, ...]:
    # --module once REPLACED the required list: preflight
    # --module json returned rc0 on a venv missing five required
    # pieces, the exact degraded resident shape. Operator-added
    # modules are additive only; the required set cannot shrink.
    return tuple(dict.fromkeys(
        (*REQUIRED_MODULES, *(extra or ()))))


def repo_dirty_entries(repo: Path) -> list[str] | None:
    """Porcelain status lines; None when git cannot answer."""
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "status", "--porcelain"],
            capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    return [line for line in out.stdout.splitlines() if line.strip()]


def repo_skip_worktree_entries(repo: Path) -> list[str] | None:
    """Tracked files hidden from status; None if git fails.

    A sparse worktree has a clean porcelain status and HEAD
    matches the pin, yet thousands of tracked files are simply
    not on disk: the gateway would run an incomplete tree and
    only gate-post root 404 would notice, after the switch.
    --assume-unchanged hides a *modified* tracked file the same
    way (status clean, ls-files -t still "H"; only -v
    lowercases the tag), so the pin passed while the gateway
    would run unpinned code.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "ls-files", "-v"],
            capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    return [line[2:] for line in out.stdout.splitlines()
            if line[:1] == "S" or line[:1].islower()]


_CODE_SUFFIXES = {".py", ".pyc", ".pyo", ".so", ".pyd",
                  ".dll", ".dylib",
                  ".pth", ".js", ".mjs", ".cjs", ".ts", ".tsx",
                  ".html", ".css", ".json", ".yaml", ".yml",
                  ".toml", ".ini", ".cfg", ".conf", ".env",
                  ".sh", ".ps1", ".bat", ".cmd"}
_CODE_ROOTS = ("src/", "sidecar/", "scripts/", "ui2-workbench/")
_IGNORED_OK_PARTS = {"__pycache__", "node_modules", ".venv",
                     "venv", ".pytest_cache", ".ruff_cache"}


def repo_ignored_code_entries(repo: Path) -> list[str] | None:
    """Ignored executable code that would ride the pin unseen.

    Porcelain status hides ignored files, but the gateway does
    not: an ignored src/*.so shadows the tracked .py at import
    (extension suffixes win), and a root .env is loaded config.
    Bytecode caches and dependency dirs are runtime, not code.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "status", "--porcelain",
             "--ignored=matching"],
            capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    entries = []
    for line in out.stdout.splitlines():
        if not line.startswith("!! "):
            continue
        path = line[3:].strip().strip('"')
        parts = path.rstrip("/").split("/")
        if any(part in _IGNORED_OK_PARTS for part in parts):
            continue
        if "/" not in path.rstrip("/"):
            if path.startswith(".env") or \
                    Path(path).suffix.lower() in _CODE_SUFFIXES:
                entries.append(path)
            elif path.endswith("/"):
                # An ignored root package dir rides the pin the
                # same way: importable from the repo root, yet
                # porcelain hides it and the suffix check never
                # sees the .py files inside the collapsed entry.
                pkg = repo / path.rstrip("/")
                try:
                    # Recursive: a subpackage's .py is just as
                    # importable from the root, and checking
                    # only direct children let pkg/sub/evil.py
                    # ride the pin unseen.
                    # Not only .py/.pyc: an extension module
                    # (.so/.pyd), .pth or config inside the
                    # package is just as loadable from the
                    # root and rode the pin unseen.
                    if any(Path(dirpath, name).suffix.lower()
                           in _CODE_SUFFIXES
                           or name.startswith(".env")
                           for dirpath, _dirs, files
                           in os.walk(pkg) for name in files):
                        entries.append(path)
                except OSError:
                    entries.append(path)
        elif path.startswith(_CODE_ROOTS):
            # Any ignored entry under a code root, not only
            # known suffixes: src/evil.pyc (sourceless import),
            # src/.env (loaded config) and a no-suffix binary
            # all passed the suffix list and rode the pin.
            entries.append(path)
    return entries


def _entries_or_sentinel(entries) -> list[str]:
    return ["<git check failed>"] if entries is None else entries


def _dirty_or_sentinel(repo: Path) -> list[str]:
    entries = repo_dirty_entries(repo)
    # Unknown is not clean: if git cannot answer, fail closed.
    return ["<git status failed>"] if entries is None else entries


def _env_flag_on(env: dict, name: str) -> bool:
    """Mirror env_flag's bool table (sole authority
    src/common/env_parse.py env_flag -> bool_value):
    1/true/yes/on/enable/enabled plus numeric-one
    spellings like 1.0/+1. Off-shape neighbours
    (0/off/2/garbage) read off, never false-refuse.
    """
    raw = str(env.get(name) or "").strip().lower()
    if raw in ("1", "true", "yes", "on", "enable",
               "enabled"):
        return True
    if not raw:
        return False
    try:
        return float(raw) == 1.0 and all(
            c in "+-0123456789.e" for c in raw)
    except ValueError:
        return False


def assess_preflight(modules=REQUIRED_MODULES, port: int = 19052,
                     env: dict | None = None,
                     min_free_mb: int = 1024) -> list[str]:
    """Fail-closed pre-cutover checks; empty list means pass.

    Catches missing venv pieces (rouge/sacre/tantivy degraded the
    resident) and a busy port BEFORE stopping anything.
    """
    reasons: list[str] = []
    for name in modules:
        try:
            spec = importlib.util.find_spec(name)
        except (Exception, SystemExit):
            # find_spec("missing_pkg.sub") raises
            # ModuleNotFoundError instead of returning None:
            # preflight/gate-pre crashed with a traceback and
            # listed no reasons at all.
            spec = None
        if spec is None or spec.loader is None:
            # A namespace package (loader None, e.g. an empty dir
            # shadowing the real package) satisfied find_spec but
            # carries no code: the gateway import then fails or
            # degrades after the switch.
            reasons.append(f"missing module {name}")
            continue
        try:
            importlib.import_module(name)
        except (Exception, SystemExit):
            # SystemExit is not an Exception: a module calling
            # sys.exit on import crashed preflight with no
            # reasons listed instead of failing closed.
            # find_spec alone also passed a package whose
            # __init__ raises (broken native dep): gate-pre green
            # on a venv that boots degraded is the resident
            # failure being replaced. Import is the real check.
            reasons.append(f"unimportable module {name}")
    env = os.environ if env is None else env
    # Match the gateway's own parsing (src/gateway/main.py strip
    # + "on"): disagreeing here false-refused a correctly set env.
    if str(env.get("JARVIS_LAZY_ROUTES", "")).strip().lower() not in (
            "1", "true", "yes", "on"):
        reasons.append("JARVIS_LAZY_ROUTES not enabled")
    # HOST/PORT were never checked: garbage HOST makes the
    # gateway SystemExit on start, a PORT env different from
    # the probed port binds elsewhere, and HOST=0.0.0.0 with
    # a LAN-only listener passed the loopback probe while
    # the wildcard bind fails after the resident is stopped.
    # Never echo the HOST value (it may be secret-shaped).
    probe_addresses = [(socket.AF_INET, "127.0.0.1"),
                       (socket.AF_INET6, "::1")]
    host_raw = str(env.get("HOST") or "").strip()
    if host_raw:
        inner = host_raw[1:-1] if host_raw.startswith("[") \
            and host_raw.endswith("]") else host_raw
        try:
            host_ip = ipaddress.ip_address(inner)
        except ValueError:
            host_ip = None
        if host_ip is not None:
            family = socket.AF_INET6 if host_ip.version == 6 \
                else socket.AF_INET
            # Cutover recipe binds loopback only: HOST=0.0.0.0
            # (or a LAN address) passed gate-pre and exposed
            # the new gateway beyond this machine. A specific
            # loopback (127.0.0.2) was never probed at its own
            # address either, so a listener there passed the
            # 127.0.0.1 probe and bind failed after the
            # resident was stopped. Probe the exact address.
            if host_ip.is_unspecified or not host_ip.is_loopback:
                reasons.append(
                    "HOST env must be loopback for cutover "
                    "(wildcard/LAN bind refused)")
            if (family, inner) not in probe_addresses:
                probe_addresses.append((family, inner))
        elif all(c in "0123456789." for c in inner) or \
                inner.lower().startswith("0x"):
            # Numeric-but-not-canonical HOST (999.1.1.1, 127.1,
            # hex) passed the label check below, yet the
            # gateway bind judge rejects it with SystemExit
            # after the resident is stopped.
            reasons.append(
                "HOST env invalid (gateway would refuse to start)")
        elif not all(
                label and len(label) <= 63 and label.isascii()
                and label.replace("-", "").isalnum()
                and not label.startswith("-")
                and not label.endswith("-")
                for label in inner.rstrip(".").split(".")):
            reasons.append(
                "HOST env invalid (gateway would refuse to start)")
        else:
            # A hostname was never probed at its resolved
            # address: HOST=example.com passed the loopback
            # probe, then the gateway bind to an off-machine
            # address failed after the resident was stopped.
            # Resolve like the bind will and probe each
            # resolved address; unresolvable fails closed.
            try:
                resolved = socket.getaddrinfo(
                    inner, port, type=socket.SOCK_STREAM)
            except (OSError, OverflowError, UnicodeError):
                resolved = []
            if not resolved:
                reasons.append(
                    "HOST env unresolvable (gateway would "
                    "refuse to start)")
            for family, _type, _proto, _name, sockaddr in resolved:
                try:
                    resolved_ip = ipaddress.ip_address(sockaddr[0])
                except ValueError:
                    resolved_ip = None
                if resolved_ip is None or \
                        not resolved_ip.is_loopback:
                    reasons.append(
                        "HOST env must resolve to loopback "
                        "for cutover")
                    break
                entry = (family, sockaddr[0])
                if entry not in probe_addresses:
                    probe_addresses.append(entry)
    # Start recipe sets PORT explicitly: unset, the gateway
    # defaults to 8080, so gate-pre green on the cutover
    # port still left Hughes clicking a dead 19052 after
    # the resident was stopped. Auto-switch is likewise
    # default-on in the gateway: a busy race steps to
    # another port instead of failing. Recipe pins both.
    if str(env.get("JARVIS_PORT_AUTO_SWITCH") or "") \
            .strip().lower() not in (
                "0", "false", "no", "off", "disabled"):
        reasons.append(
            "JARVIS_PORT_AUTO_SWITCH must be explicitly off "
            "for cutover (default steps to another port)")
    # Shadow env the recipe never named: JARVIS_REMOTE_MODE=
    # tailscale rebinds a loopback HOST to 0.0.0.0 at startup
    # (remote_access.effective_bind_host), and unset falls
    # through to the persisted setting, so only an explicit
    # off keeps the cutover bind loopback. A set
    # JARVIS_TRUSTED_HOSTS replaces the derived loopback list:
    # without a loopback entry every loopback request 400s
    # after the switch. A relative or non-directory
    # JARVIS_DATA_DIR lands data cwd-dependently or nowhere.
    # Never echo the values (paths/hosts may be sensitive).
    if str(env.get("JARVIS_REMOTE_MODE") or "") \
            .strip().lower() != "off":
        reasons.append(
            "JARVIS_REMOTE_MODE must be explicitly off for "
            "cutover (tailscale rebinds loopback to 0.0.0.0, "
            "unset falls through to the persisted setting)")
    trusted_raw = str(env.get("JARVIS_TRUSTED_HOSTS") or "")
    if trusted_raw.strip(" \t"):
        trusted = {item.strip().strip("[]").lower()
                   for item in trusted_raw.split(",")}
        if not trusted & {"127.0.0.1", "localhost", "::1"}:
            reasons.append(
                "JARVIS_TRUSTED_HOSTS set without a loopback "
                "entry (gateway would 400 loopback requests)")
    data_dir_raw = str(env.get("JARVIS_DATA_DIR") or "").strip()
    if data_dir_raw:
        data_dir = Path(data_dir_raw)
        if not data_dir.is_absolute() or not data_dir.is_dir():
            reasons.append(
                "JARVIS_DATA_DIR must be an absolute existing "
                "directory for cutover")
    # More shadow env the recipe never named, all probed
    # green before this check: JARVIS_DEMO_SEED=1 (exact
    # "1" only, env_parse.demo_seed_enabled) seeds demo /
    # fake data into the real backend Hughes clicks;
    # APP_ENV=development/testing loads that config overlay
    # and opens /docs+/redoc+/openapi.json (gateway main
    # http_docs); JARVIS_HTTP_DOCS truthy opens the same
    # route-recon surface alone. Mirror the gateway's own
    # parsing so off-shape neighbours (" 1", "true" seed,
    # docs off-words, APP_ENV=production) never false-refuse.
    if str(env.get("JARVIS_DEMO_SEED") or "") == "1":
        reasons.append(
            "JARVIS_DEMO_SEED=1 would seed demo data into "
            "the real backend for cutover")
    # Posture aliases (src/security/posture.py
    # POSTURE_ENV_VARS): JARVIS_ENV / LIUHAO_ENV /
    # ENVIRONMENT=development all probed green before
    # this check, resolving a determined non-production
    # posture so secret-store / JWT / vault safety
    # branches take the dev path on the real backend.
    # APP_ENV development/testing additionally loads the
    # dev config overlay and opens HTTP docs. Any alias
    # explicitly declaring non-production (staging/dev
    # spellings downgrade the same branches) is refused
    # even when a higher-priority alias says production:
    # other readers consult the aliases independently.
    # Blank/unset stays the recipe shape (no new gate);
    # production/prod never false-refuse. Never echo
    # the values.
    for posture_name in ("JARVIS_ENV", "LIUHAO_ENV",
                         "ENVIRONMENT", "APP_ENV"):
        posture_value = str(
            env.get(posture_name) or "").strip().lower()
        if posture_value and posture_value not in (
                "production", "prod"):
            reasons.append(
                f"{posture_name} declares non-production "
                "posture and must not ride cutover "
                "(safety branches downgrade)")
    if str(env.get("JARVIS_HTTP_DOCS") or "") \
            .strip().lower() in ("1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_HTTP_DOCS must be off for cutover "
            "(/docs route-recon surface)")
    # Security-downgrade shadow env, all probed green
    # before this check: JARVIS_SECRET_DEV_EPHEMERAL
    # truthy (secret_env_flag table 1/true/yes/on)
    # downgrades secret storage to the dev-only
    # in-memory plaintext backend, so keys Hughes saved
    # vanish on restart; JARVIS_UPGRADE_ALLOW_UNSIGNED
    # truthy (update-policy TS core, same table) lets
    # unsigned upgrade packages apply; a non-empty
    # JARVIS_API_DEBUG_ALLOWLIST arms the tech-ops
    # api-debug execute surface. Mirror both truthy
    # tables so off-shape neighbours ("enabled", "0")
    # never false-refuse. Never echo the values.
    if str(env.get("JARVIS_SECRET_DEV_EPHEMERAL") or "") \
            .strip().lower() in ("1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_SECRET_DEV_EPHEMERAL must be off for "
            "cutover (dev in-memory plaintext secrets)")
    if str(env.get("JARVIS_UPGRADE_ALLOW_UNSIGNED") or "") \
            .strip().lower() in ("1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_UPGRADE_ALLOW_UNSIGNED must be off "
            "for cutover (unsigned upgrades refused)")
    if any(item.strip() for item in str(
            env.get("JARVIS_API_DEBUG_ALLOWLIST") or ""
    ).split(",")):
        reasons.append(
            "JARVIS_API_DEBUG_ALLOWLIST must be empty "
            "for cutover (api-debug surface disarmed)")
    # Mock shadow env, all probed green before this
    # check: JARVIS_MOCK_METERING=1 (exact "1",
    # src/cost/metering.py) lets fake usage write into
    # the real cost ledger; JARVIS_EMBEDDING_PROVIDER=
    # mock (strip+lower, src/knowledge/embedding.py)
    # builds the mock embedder or leaves knowledge
    # degraded; JARVIS_KNOWLEDGE_ALLOW_MOCK truthy
    # (1/true/yes/on) is the second key to that mock.
    # Mirror each reader's parsing so off-shape
    # neighbours never false-refuse. Never echo values.
    if str(env.get("JARVIS_MOCK_METERING") or "") == "1":
        reasons.append(
            "JARVIS_MOCK_METERING=1 would write fake "
            "usage into the real cost ledger for cutover")
    if str(env.get("JARVIS_EMBEDDING_PROVIDER") or "") \
            .strip().lower() == "mock":
        reasons.append(
            "JARVIS_EMBEDDING_PROVIDER=mock must not ride "
            "cutover (mock embedder / degraded knowledge)")
    if str(env.get("JARVIS_KNOWLEDGE_ALLOW_MOCK") or "") \
            .strip().lower() in ("1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_KNOWLEDGE_ALLOW_MOCK must be off for "
            "cutover (mock embedding second key)")
    # Armed shadow env, all probed green before this
    # check: JARVIS_TEST_FAULT_FILE set
    # (src/tasks/reminder_notify.py maybe_test_crash)
    # hangs reminder delivery 120s then os._exit(98)
    # kills the real backend mid-notify;
    # JARVIS_OPENCLAW_TOOL_EXECUTE truthy (truthy_in
    # 1/true/on/yes, src/dual_engine/host_tool_execute.py)
    # arms host tool execution;
    # JARVIS_RESTORE_ALLOW_NEW_KEY truthy (same table,
    # src/upgrade/backups.py) lets a restore mint a new
    # master key so saved secrets stop decrypting.
    # Mirror each reader's parsing so off-shape
    # neighbours never false-refuse. Never echo values.
    if str(env.get("JARVIS_TEST_FAULT_FILE") or "").strip():
        reasons.append(
            "JARVIS_TEST_FAULT_FILE must be unset for "
            "cutover (test fault injection kills the "
            "backend mid-notify)")
    if str(env.get("JARVIS_OPENCLAW_TOOL_EXECUTE") or "") \
            .strip().lower() in ("1", "true", "on", "yes"):
        reasons.append(
            "JARVIS_OPENCLAW_TOOL_EXECUTE must be off for "
            "cutover (host tool execution disarmed)")
    if str(env.get("JARVIS_RESTORE_ALLOW_NEW_KEY") or "") \
            .strip().lower() in ("1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_RESTORE_ALLOW_NEW_KEY must be off for "
            "cutover (restore must not mint a new master "
            "key)")
    # Armed shadow env, all probed green before this
    # check: JARVIS_ALLOW_SIMULATED_EXECUTION truthy
    # (truthy_in 1/true/yes/on, src/kernels/execution)
    # lets an unwired kernel report simulated success
    # as completed; JARVIS_ALLOW_DATA_DOWNGRADE truthy
    # (same table, src/upgrade/startup_guard, LIUHAO_
    # legacy fallback via env_compat.get_env: legacy
    # read only when new name unset or empty) lets the
    # new backend boot on newer-schema data accepting
    # capability loss; JARVIS_ALLOW_REMOTE_RECOVERY
    # truthy (same table, src/gateway/recovery_handoff)
    # arms non-local recovery. Mirror each reader's
    # parsing so off-shape neighbours never
    # false-refuse. Never echo values.
    if str(env.get("JARVIS_ALLOW_SIMULATED_EXECUTION")
           or "").strip().lower() in (
            "1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_ALLOW_SIMULATED_EXECUTION must be "
            "off for cutover (simulated success must "
            "not pass as completed work)")
    downgrade_raw = str(
        env.get("JARVIS_ALLOW_DATA_DOWNGRADE") or "")
    if not downgrade_raw.strip():
        downgrade_raw = str(
            env.get("LIUHAO_ALLOW_DATA_DOWNGRADE") or "")
    if downgrade_raw.strip().lower() in (
            "1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_ALLOW_DATA_DOWNGRADE must be off "
            "for cutover (new backend must not boot "
            "accepting data-schema capability loss)")
    if str(env.get("JARVIS_ALLOW_REMOTE_RECOVERY")
           or "").strip().lower() in (
            "1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_ALLOW_REMOTE_RECOVERY must be off "
            "for cutover (non-local recovery disarmed)")
    # Armed shadow env probed green before this check:
    # JARVIS_ALLOW_REMOTE_BACKUP_EXPORT via env_flag
    # (sole authority, TS bool table
    # 1/true/yes/on/enable/enabled plus numeric-one
    # spellings like 1.0/+1, src/gateway/
    # account_backup.py remote_export_enabled) arms
    # non-local backup export on the real backend.
    # Mirror the reader's table so off-shape
    # neighbours (0/off/2/garbage) never
    # false-refuse. Never echo the value.
    if _env_flag_on(
            env, "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT"):
        reasons.append(
            "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT must be "
            "off for cutover (non-local backup export "
            "disarmed)")
    # Armed shadow env probed green before this check:
    # JARVIS_MCP_ADAPTER_ENABLED via env_flag (default
    # False, src/adapters/mcp/mcp_adapter.py
    # is_adapter_enabled) makes chat/gateway MCP faces
    # really connect and stdio transport executes the
    # configured command string on the real backend;
    # JARVIS_MCP_STDIO_ALLOWED_COMMANDS replaces the
    # default stdio command allowlist wholesale
    # (sh/bash/curl probed green). Adapter must be
    # off and the allowlist override empty (reader
    # falls back to defaults on empty/blank names).
    # Never echo values.
    if _env_flag_on(env, "JARVIS_MCP_ADAPTER_ENABLED"):
        reasons.append(
            "JARVIS_MCP_ADAPTER_ENABLED must be off "
            "for cutover (MCP connections disarmed)")
    if any(part.strip() for part in str(
            env.get("JARVIS_MCP_STDIO_ALLOWED_COMMANDS")
            or "").split(",")):
        reasons.append(
            "JARVIS_MCP_STDIO_ALLOWED_COMMANDS must "
            "be empty for cutover (default stdio "
            "command allowlist kept)")
    # Inverse shadow env probed green before this
    # check: JARVIS_TRUSTED_LAUNCH unset/off (env_flag
    # default False, src/gateway/local_proof.py
    # trusted_launch) boots the real backend in dev
    # mode: first registration needs no desktop proof
    # and the same-user peer check is skipped, so any
    # local process can race-register the root account
    # after cutover. The desktop shell sets =1
    # (src/desktop/service.py); the cutover recipe
    # must too. Mirror env_flag's table so on-spellings
    # (enable/enabled/1.0/+1) pass and off-shape
    # neighbours refuse. Never echo the value.
    if not _env_flag_on(env, "JARVIS_TRUSTED_LAUNCH"):
        reasons.append(
            "JARVIS_TRUSTED_LAUNCH must be explicitly "
            "on for cutover (unset/off boots dev mode: "
            "first registration without desktop proof)")
    # Shadow env probed green before this check:
    # JARVIS_CORS_ALLOW_ORIGINS=https://evil.example (or
    # "*") passed preflight, so that origin would read
    # the real backend cross-origin with credentials
    # after cutover (src/gateway/main.py CORS_ORIGINS_ENV
    # override; wildcard is dropped/refused there, a
    # named non-loopback origin is not).
    # JARVIS_HOST_COMMAND_ENABLED=1 also passed: the
    # host-command subsystem (default OFF/DENY,
    # src/ai/host_command/enablement.py; enablement_flag
    # table true/1/yes/on only -- "enabled" reads off)
    # would ride the cutover armed. Loopback origins
    # and off-shape neighbours pass. Never echo values.
    cors_raw = str(env.get("JARVIS_CORS_ALLOW_ORIGINS")
                   or "")
    for entry in cors_raw.split(","):
        origin = entry.strip(" \t")
        if not origin:
            continue
        scheme, sep, rest = origin.partition("://")
        hostport = rest.split("/")[0] if sep else ""
        host = hostport
        if host.startswith("[") and "]" in host:
            host = host[1:host.index("]")]
            tail = hostport[hostport.index("]") + 1:]
            port_ok = tail == "" or (
                tail.startswith(":")
                and tail[1:].isascii()
                and tail[1:].isdigit())
        else:
            host, colon, port_text = hostport.rpartition(":")
            if not colon:
                host, port_ok = hostport, True
            else:
                port_ok = port_text.isascii() \
                    and port_text.isdigit()
        loopback = host.lower() == "localhost"
        if not loopback:
            try:
                addr = ipaddress.ip_address(host)
            except ValueError:
                addr = None
            loopback = bool(addr is not None
                            and addr.version == 4
                            and addr.is_loopback) \
                or host == "::1"
        if scheme.lower() not in ("http", "https") \
                or not sep or not port_ok \
                or rest != hostport or "@" in hostport \
                or not loopback:
            reasons.append(
                "JARVIS_CORS_ALLOW_ORIGINS must list "
                "loopback origins only for cutover "
                "(non-loopback origin reads the real "
                "backend cross-origin with credentials)")
            break
    if str(env.get("JARVIS_HOST_COMMAND_ENABLED") or "") \
            .strip().lower() in ("true", "1", "yes", "on"):
        reasons.append(
            "JARVIS_HOST_COMMAND_ENABLED must be off "
            "for cutover (host-command subsystem "
            "default OFF/DENY, armed switch must not "
            "ride the switch)")
    # Shadow env probed green before this check:
    # JARVIS_ACP_ENABLED=1 passed preflight -- the ACP
    # external-agent driver switch (default off;
    # acp_enabled exact NFKC-strip "1" only, so "true"
    # reads off and fullwidth １ reads on,
    # src/ai/tools/acp_driver.py) would ride the
    # cutover armed. Mirror that table. Never echo.
    if unicodedata.normalize(
            "NFKC",
            str(env.get("JARVIS_ACP_ENABLED") or "")
            ).strip() == "1":
        reasons.append(
            "JARVIS_ACP_ENABLED must be off for cutover "
            "(ACP external-agent driver default off, "
            "armed switch must not ride the switch)")
    # Shadow env probed green before this check:
    # JARVIS_BOT_TERMINAL_ENABLED=1 and
    # JARVIS_AUTOMATION_SHELL_ENABLED=true passed
    # preflight -- per-bot terminal and owner shell
    # channels (default off, table true/1/yes/on,
    # src/computer/terminal/config.py) would ride
    # the cutover armed. Mirror that table so
    # off-shape neighbours ("enabled", "0") never
    # false-refuse. Never echo values.
    for terminal_name in ("JARVIS_BOT_TERMINAL_ENABLED",
                          "JARVIS_AUTOMATION_SHELL_ENABLED"):
        if str(env.get(terminal_name) or "") \
                .strip(" \t").lower() in (
                "true", "1", "yes", "on"):
            reasons.append(
                f"{terminal_name} must be off for "
                "cutover (terminal/shell channel "
                "default off, armed switch must not "
                "ride the switch)")
    # Shadow env probed green before this check:
    # JARVIS_AUTOMATION_ENABLED=1 passed preflight --
    # the desktop-automation assembly gate (default
    # closed, truthy 1/true/yes/on, sidecar
    # automation-gate.ts via src/automation/gate.py)
    # would ride the cutover armed. JARVIS_UPGRADE_AUTO
    # =auto likewise passed: the update policy (default
    # notify, sidecar update-policy.ts normalizePolicy
    # strip+lower, only off/notify/auto) would download
    # and apply upgrades on the real backend unasked,
    # and a garbage value makes the reader raise.
    # Mirror both tables so off-shape neighbours
    # ("enabled", "0", notify/off/blank) never
    # false-refuse. Never echo values.
    if str(env.get("JARVIS_AUTOMATION_ENABLED") or "") \
            .strip().lower() in ("1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_AUTOMATION_ENABLED must be off for "
            "cutover (desktop-automation assembly gate "
            "default closed, armed switch must not "
            "ride the switch)")
    upgrade_auto = str(env.get("JARVIS_UPGRADE_AUTO")
                       or "").strip().lower()
    if upgrade_auto and upgrade_auto not in (
            "off", "notify"):
        reasons.append(
            "JARVIS_UPGRADE_AUTO must be off or notify "
            "for cutover (auto downloads/applies "
            "upgrades unasked, invalid value breaks the "
            "update-policy reader)")
    # Disarming shadow env probed green before this
    # check: JARVIS_PERMISSION_RUNTIME_GATE=off
    # (reader table off/0/false/disabled/disable,
    # src/permission_center/runtime_gate.py) turns
    # the permission gate fully off, reserved
    # boundaries included; JARVIS_HOST_COMMAND_
    # CONFIRM=off (off/0/false/no/disabled,
    # src/ai/host_command/confirm.py) force-closes
    # irreversible-action confirmation at highest
    # priority. Both must not ride the cutover.
    # Garbage neighbours read compat/default-on in
    # the readers, never false-refuse. No echo.
    if str(env.get("JARVIS_PERMISSION_RUNTIME_GATE")
           or "").strip().lower() in (
            "off", "0", "false", "disabled", "disable"):
        reasons.append(
            "JARVIS_PERMISSION_RUNTIME_GATE must not "
            "be off for cutover (permission gate "
            "disarmed, reserved boundaries included)")
    if str(env.get("JARVIS_HOST_COMMAND_CONFIRM")
           or "").strip().lower() in (
            "off", "0", "false", "no", "disabled"):
        reasons.append(
            "JARVIS_HOST_COMMAND_CONFIRM must not be "
            "off for cutover (irreversible-action "
            "confirmation force-closed)")
    # Full-authority / sandbox-disarm shadows probed
    # green before this check: JARVIS_AUTHORITY_MODE
    # =full (reader parse_mode strip/lower, garbage
    # reads standard, src/security/authority_mode.py)
    # waives per-action approval for every executor;
    # JARVIS_SANDBOX_ENFORCE explicit non-arming value
    # (reader truthy on/1/true/yes only,
    # src/plugins/sandbox/assurance.py) declares the
    # HIGH/CRITICAL isolation fail-closed off. Neither
    # explicit downgrade may ride the cutover; blank
    # (reader default) and standard/armed neighbours
    # pass. No echo.
    if str(env.get("JARVIS_AUTHORITY_MODE")
           or "").strip().lower() == "full":
        reasons.append(
            "JARVIS_AUTHORITY_MODE must not be full "
            "for cutover (full authority waives "
            "per-action approval for all executors)")
    sandbox_enforce = str(
        env.get("JARVIS_SANDBOX_ENFORCE")
        or "").strip().lower()
    if sandbox_enforce and sandbox_enforce not in (
            "on", "1", "true", "yes"):
        reasons.append(
            "JARVIS_SANDBOX_ENFORCE must arm or stay "
            "unset for cutover (explicit non-arming "
            "value disarms isolation fail-closed)")
    # Ambient network grants probed green:
    # JARVIS_ALLOW_NETWORK=1 is the skill-sandbox
    # runner grant (reader exact "1", no strip,
    # src/gateway/skill_runtime.py; parents set it
    # per skill, ambient armed would grant network
    # beyond the per-skill decision) and
    # JARVIS_INTEL_ALLOW_NETWORK armed opens outbound
    # GitHub/OSV (src/intel/__main__.py exact "1",
    # scheduling strip/lower). Neither ambient grant
    # may ride the cutover; off/garbage neighbours
    # pass. No echo.
    if env.get("JARVIS_ALLOW_NETWORK") == "1":
        reasons.append(
            "JARVIS_ALLOW_NETWORK must not be armed "
            "for cutover (ambient skill-sandbox "
            "network grant)")
    if str(env.get("JARVIS_INTEL_ALLOW_NETWORK")
           or "").strip().lower() in (
            "1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_INTEL_ALLOW_NETWORK must not be "
            "armed for cutover (ambient outbound "
            "intel network grant)")
    # Env-override grant probed green armed:
    # JARVIS_ALLOW_ENV_OVERRIDE (reader
    # scripts/launch_installed.py strip/lower
    # 1/true/yes/on) lets ambient env redirect the
    # installed product to a dev repo and override
    # data-dir keys, bypassing the pinned cutover
    # tree. Armed must not ride the cutover;
    # off/garbage/unset neighbours pass. No echo.
    if str(env.get("JARVIS_ALLOW_ENV_OVERRIDE")
           or "").strip().lower() in (
            "1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_ALLOW_ENV_OVERRIDE must not be "
            "armed for cutover (ambient env override "
            "redirects off the pinned tree)")
    # Allowlist-file redirect probed green armed:
    # JARVIS_HOST_COMMAND_ALLOWLIST_FILE /
    # JARVIS_NET_GUARD_ALLOWLIST_FILE (readers
    # src/ai/host_command/allowlist.py, src/ai/net_guard.py
    # via resolve_store_path/_env_path: any non-empty
    # stripped value is highest priority) let ambient env
    # point the host-command / egress allowlist at a file
    # outside the data dir, riding the cutover. Set must
    # refuse; empty/whitespace/unset neighbours pass.
    # No echo.
    for _allowlist_env in (
            "JARVIS_HOST_COMMAND_ALLOWLIST_FILE",
            "JARVIS_NET_GUARD_ALLOWLIST_FILE"):
        if str(env.get(_allowlist_env) or "").strip():
            reasons.append(
                f"{_allowlist_env} must not be set for "
                "cutover (ambient allowlist file redirect "
                "outside the data dir)")
    # Policy-file redirect probed green armed:
    # JARVIS_AUTHORITY_MODE_FILE (reader
    # src/security/authority_mode.py via
    # resolve_store_path: any non-empty stripped value
    # wins) points the authority-mode settings file --
    # whose contents can arm full-authority mode -- at
    # an ambient file, bypassing the
    # JARVIS_AUTHORITY_MODE=full refusal above;
    # JARVIS_APPROVALS_CENTER_RULES_FILE (reader
    # src/gateway/approvals_center.py, same resolver)
    # likewise redirects standing approval rules.
    # Neither is set by the launcher. Set must refuse;
    # empty/whitespace/unset neighbours pass. No echo.
    for _policy_env in (
            "JARVIS_AUTHORITY_MODE_FILE",
            "JARVIS_APPROVALS_CENTER_RULES_FILE"):
        if str(env.get(_policy_env) or "").strip():
            reasons.append(
                f"{_policy_env} must not be set for "
                "cutover (ambient policy file redirect "
                "outside the data dir)")
    # TOTP-file redirect probed green armed:
    # JARVIS_TOTP_STORE_FILE / JARVIS_TOTP_KEY_FILE
    # (readers src/gateway/totp.py store_path/key_path:
    # any non-empty stripped value wins over the data
    # dir) point the 2FA record store and its AES-GCM
    # key file at ambient files outside the data dir,
    # so cutover would silently switch whose second
    # factor counts. Neither is set by the launcher.
    # Set must refuse; empty/whitespace/unset pass.
    # No echo.
    for _totp_env in (
            "JARVIS_TOTP_STORE_FILE",
            "JARVIS_TOTP_KEY_FILE"):
        if str(env.get(_totp_env) or "").strip():
            reasons.append(
                f"{_totp_env} must not be set for "
                "cutover (ambient TOTP file redirect "
                "outside the data dir)")
    # Audit-chain key redirect probed green armed:
    # JARVIS_AUDIT_CHAIN_KEY_FILE / JARVIS_AUDIT_CHAIN_KEY
    # (reader src/kernels/audit/chain_key.py: any
    # non-empty stripped value wins) point the audit
    # hash-chain HMAC key at an ambient file, or supply
    # the raw key itself from the environment, so
    # cutover would silently re-key the audit chain
    # and old events would never verify. Neither is
    # set by the launcher. Set must refuse;
    # empty/whitespace/unset pass. No echo.
    for _audit_key_env in (
            "JARVIS_AUDIT_CHAIN_KEY_FILE",
            "JARVIS_AUDIT_CHAIN_KEY"):
        if str(env.get(_audit_key_env) or "").strip():
            reasons.append(
                f"{_audit_key_env} must not be set for "
                "cutover (ambient audit-chain key "
                "redirect outside the data dir)")
    # Audit-chain key MODE probed green armed:
    # JARVIS_AUDIT_CHAIN_KEY_MODE=off (reader
    # src/kernels/audit/chain_key.py key_mode:
    # 0/off/false/no/disabled strip-lower wins
    # over the production default) silently
    # disables the audit hash-chain HMAC key at
    # cutover, so the whole chain can be
    # recomputed and still verify -- exactly
    # what the key exists to prevent. The key
    # and key-file redirects above are refused
    # but the mode switch was not. The launcher
    # never pins it; production default is on.
    # Any non-empty stripped value must refuse
    # (ambient must not decide either way);
    # empty/whitespace/unset pass. No echo.
    if str(env.get("JARVIS_AUDIT_CHAIN_KEY_MODE")
           or "").strip():
        reasons.append(
            "JARVIS_AUDIT_CHAIN_KEY_MODE must not "
            "be set for cutover (ambient audit-chain "
            "key mode can disable chain signing)")
    # Master/secret key file redirect probed green
    # armed: JARVIS_MASTER_KEY_FILE (reader
    # src/security/encryption.py resolve_master_key_file:
    # any non-empty stripped value wins over the data
    # root) and JARVIS_SECRET_KEY_FILE (reader
    # src/security/secret_store.py require_secret_backend:
    # existing file selects the encrypted store KEK)
    # point the master key / secret-store key at ambient
    # files outside the data dir, so cutover would
    # silently re-key encrypted data and old secrets
    # would never decrypt. Neither is set by the
    # launcher. Set must refuse; empty/whitespace/unset
    # pass. No echo.
    for _master_key_env in (
            "JARVIS_MASTER_KEY_FILE",
            "JARVIS_SECRET_KEY_FILE"):
        if str(env.get(_master_key_env) or "").strip():
            reasons.append(
                f"{_master_key_env} must not be set for "
                "cutover (ambient master/secret key file "
                "redirect outside the data dir)")
    # App-env file redirect probed green armed:
    # JARVIS_APP_ENV_FILE (reader
    # src/security/jwt_handler.py _app_env_candidates:
    # any non-empty stripped value is the sole app.env
    # candidate) points the JWT signing-secret source
    # at an ambient file outside the data dir, so
    # cutover would silently take its signing key
    # from wherever the environment says. The launcher
    # resolves data_dir/config/app.env itself and never
    # sets this variable. Set must refuse;
    # empty/whitespace/unset pass. No echo.
    if str(env.get("JARVIS_APP_ENV_FILE") or "").strip():
        reasons.append(
            "JARVIS_APP_ENV_FILE must not be set for "
            "cutover (ambient app-env file redirect "
            "outside the data dir)")
    # JWT signing-key env probed green armed:
    # JARVIS_JWT_SECRET (+ legacy aliases) and the
    # JARVIS_JWT_PRIVATE_KEY/PUBLIC_KEY/ALGORITHM trio
    # (reader src/security/jwt_handler.py
    # _configured_secret/_handler_from_env: any
    # non-empty stripped value wins) let the ambient
    # environment supply the token signing key itself,
    # overriding the data-dir app.env the launcher
    # loads with override=False -- cutover would
    # silently re-key every session to an ambient
    # secret. The launcher never sets these in the
    # recipe env. Set must refuse; empty/whitespace/
    # unset pass. No echo.
    for _jwt_env in (
            "JARVIS_JWT_SECRET", "LIUHAO_JWT_SECRET",
            "JWT_SECRET_KEY", "JWT_SECRET",
            "JARVIS_JWT_PRIVATE_KEY",
            "JARVIS_JWT_PUBLIC_KEY",
            "JARVIS_JWT_ALGORITHM"):
        if str(env.get(_jwt_env) or "").strip():
            reasons.append(
                f"{_jwt_env} must not be set for "
                "cutover (ambient JWT signing key "
                "overrides the data-dir app.env)")
    # Model-config raw key env probed green armed:
    # JARVIS_MODEL_CONFIG_KEY (reader
    # src/ai/model_config.py _encryption_key: any
    # truthy value, no strip, wins over the key file)
    # lets the ambient environment supply the model
    # config encryption passphrase itself, overriding
    # the data-dir model_config.key the launcher pins
    # via JARVIS_MODEL_CONFIG_KEY_FILE -- cutover
    # would silently re-key saved model API keys to
    # an ambient passphrase. The launcher never sets
    # the raw key. Any non-empty value (whitespace
    # included, mirroring the reader) must refuse;
    # empty/unset pass. No echo.
    if env.get("JARVIS_MODEL_CONFIG_KEY"):
        reasons.append(
            "JARVIS_MODEL_CONFIG_KEY must not be set "
            "for cutover (ambient model-config key "
            "overrides the data-dir key file)")
    # Secret-store master passphrase probed green armed:
    # JARVIS_SECRET_MASTER_PASSPHRASE (+ LIUHAO_ legacy
    # alias via src/common/env_compat.py get_env; reader
    # src/security/secret_store.py
    # _env_secret_passphrase: any truthy value, no strip)
    # derives the secret-store KEK from an ambient
    # passphrase instead of the generated KEK in the OS
    # keyring / data-dir master.key -- cutover would
    # silently re-key every stored secret and old
    # secrets would never decrypt. The launcher never
    # sets it. Any non-empty value (whitespace included,
    # mirroring the reader) must refuse; empty/unset
    # pass. No echo.
    for _secret_pass_env in (
            "JARVIS_SECRET_MASTER_PASSPHRASE",
            "LIUHAO_SECRET_MASTER_PASSPHRASE"):
        if env.get(_secret_pass_env):
            reasons.append(
                f"{_secret_pass_env} must not be set "
                "for cutover (ambient secret-store master "
                "passphrase re-keys stored secrets)")
    # API-key registry store probed green armed:
    # JARVIS_API_KEY_STORE (reader
    # src/security/api_keys.py get_api_key_manager:
    # os.environ value is the file-backed registry
    # path, unset stays in-memory) lets the ambient
    # environment point the API-key registry at any
    # file outside the data dir -- cutover would
    # silently validate against an ambient registry
    # (planted key hashes authenticate) instead of
    # the data-dir store. The launcher never pins
    # it. Non-empty stripped value must refuse;
    # empty/whitespace/unset pass. No echo.
    if str(env.get("JARVIS_API_KEY_STORE") or "").strip():
        reasons.append(
            "JARVIS_API_KEY_STORE must not be set "
            "for cutover (ambient API-key registry "
            "store redirects key validation)")
    # Account-settings file probed green armed:
    # JARVIS_ACCOUNT_SETTINGS_FILE (+ LIUHAO_ legacy
    # fallback via env_compat get_env; reader
    # src/gateway/account_settings.py _settings_path
    # via data_store_path, explicit env wins over the
    # data root) lets the ambient environment point
    # the account policy file outside the data dir --
    # cutover would silently take allow_self_
    # registration / idle-lock timeout from an
    # ambient file instead of the data-dir policy
    # (a planted file re-opens self-registration the
    # owner closed). The launcher never pins it.
    # Non-empty stripped value must refuse;
    # empty/whitespace/unset pass. No echo.
    for _acct_env in ("JARVIS_ACCOUNT_SETTINGS_FILE",
                      "LIUHAO_ACCOUNT_SETTINGS_FILE"):
        if str(env.get(_acct_env) or "").strip():
            reasons.append(
                f"{_acct_env} must not be set "
                "for cutover (ambient account-settings "
                "file redirects account policy)")
    # Identity/credential stores probed green armed:
    # JARVIS_HUMAN_IDENTITIES_FILE (reader
    # src/kernels/identity/_persistence.py) and
    # JARVIS_AUTH_SECRETS_FILE (reader
    # src/gateway/auth.py resolve_secret_store,
    # explicit env wins over the data dir) let the
    # ambient environment point the identity registry
    # and the credential file outside the data dir.
    # The launcher (_point_at_console_stores in
    # src/desktop/service.py) only fills these when
    # unset and the data-dir file exists, so an
    # ambient value wins: cutover would silently
    # authenticate against planted identities /
    # credentials instead of the owner's stores.
    # Non-empty stripped value must refuse;
    # empty/whitespace/unset pass. No echo.
    for _store_env in ("JARVIS_HUMAN_IDENTITIES_FILE",
                       "JARVIS_AUTH_SECRETS_FILE"):
        if str(env.get(_store_env) or "").strip():
            reasons.append(
                f"{_store_env} must not be set "
                "for cutover (ambient identity/"
                "credential store redirects "
                "authentication)")
    # Secret-store directory probed green armed:
    # JARVIS_SECRET_STORE_DIR (+ LIUHAO_ legacy
    # fallback via env_compat get_env; readers
    # src/security/secret_store.py
    # resolve_secret_store_dir, explicit value fully
    # trusted with no migration, and the key-file
    # branch `get_env(...) or _default_store_dir()`)
    # lets the ambient environment point the whole
    # encrypted secret store outside the data dir --
    # cutover would silently read/write an ambient
    # store instead of the owner's data-dir secrets.
    # The launcher never pins it. Any non-empty
    # value (whitespace included, mirroring the
    # key-file reader) must refuse; empty/unset
    # pass. No echo.
    for _secret_dir_env in ("JARVIS_SECRET_STORE_DIR",
                            "LIUHAO_SECRET_STORE_DIR"):
        if env.get(_secret_dir_env):
            reasons.append(
                f"{_secret_dir_env} must not be set "
                "for cutover (ambient secret-store "
                "directory redirects stored secrets)")
    # Identity integrity key probed green armed:
    # JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY (readers
    # src/common/integrity_key.py ensure_integrity_key
    # and src/gateway/__main__.py
    # _ensure_identity_integrity_key) -- a judged
    # ambient key wins over the data-dir
    # config/integrity.key, and is even persisted
    # into the data dir when the file is missing, so
    # cutover would silently re-key the human
    # identity registry to an environment-supplied
    # signing key (planted rows signed with it would
    # verify; the owner's rows would be refused).
    # The launcher never pins it; the data-dir key
    # file is the pinned source. Any non-empty
    # stripped value must refuse (weak values are
    # ignored by the reader, but an ambient attempt
    # must not ride the recipe); empty/whitespace/
    # unset pass. No echo.
    if str(env.get(
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY")
            or "").strip():
        reasons.append(
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY "
            "must not be set for cutover (ambient "
            "identity signing key overrides the "
            "data-dir integrity key)")
    # Audit root-of-trust key paths probed green
    # armed: JARVIS_AUDIT_ROT_KEY /
    # JARVIS_AUDIT_ROT_KEY_PUB (reader
    # src/kernels/audit/root_of_trust.py
    # _load_rot_key: env value is the PEM path,
    # unset means opt-in off) -- ambient values
    # silently arm the audit Root of Trust with an
    # environment-supplied signing key and point
    # attestation verification at an
    # environment-supplied public key, so planted
    # attestations would verify after cutover. The
    # launcher never pins either; RoT stays off
    # unless deliberately configured post-cutover.
    # Any non-empty value must refuse (reader does
    # not strip: whitespace is a truthy path that
    # fail-closes at load); empty/unset pass.
    # No echo.
    # JARVIS_AUDIT_ROT_PUBRING probed green armed
    # too (next77): KeyRing.from_env checks the
    # pubring directory FIRST, ahead of the
    # single ROT_KEY_PUB above, and every *.pem
    # in an environment-supplied directory
    # becomes a trusted attestation verification
    # key. Launcher/installer never pin it.
    for _rot_env in ("JARVIS_AUDIT_ROT_KEY",
                     "JARVIS_AUDIT_ROT_KEY_PUB",
                     "JARVIS_AUDIT_ROT_PUBRING"):
        if str(env.get(_rot_env) or ""):
            reasons.append(
                f"{_rot_env} must not be set for "
                "cutover (ambient audit root-of-trust "
                "key path arms environment-supplied "
                "attestation signing/verification)")
    # Audit durability probed green armed
    # (next78): JARVIS_AUDIT_SYNCHRONOUS=
    # OFF/NORMAL drops the audit store below
    # its FULL default (src/kernels/audit/
    # __init__.py _synchronous_level, upper()
    # only, no strip), so a crash/power loss
    # after cutover can silently lose audit
    # evidence. Launcher/installer never pin
    # it. FULL/EXTRA/empty/unset and reader-
    # invalid values (fallback FULL) pass.
    # No echo.
    if str(env.get("JARVIS_AUDIT_SYNCHRONOUS")
           or "").upper() in ("OFF", "NORMAL"):
        reasons.append(
            "JARVIS_AUDIT_SYNCHRONOUS must not "
            "downgrade audit durability below "
            "FULL for cutover")
    # Confirm-file redirect probed green armed
    # (next80): JARVIS_HOST_COMMAND_CONFIRM_FILE
    # (reader src/ai/host_command/confirm.py
    # _settings_path via resolve_store_path: any
    # non-empty stripped value wins) points the
    # dangerous-command confirmation settings
    # file -- whose stored switch can disable
    # confirmation -- at an ambient file,
    # bypassing the JARVIS_HOST_COMMAND_CONFIRM
    # refusal above. Launcher/installer never
    # pin it. Empty/whitespace/unset pass.
    # No echo.
    if str(env.get("JARVIS_HOST_COMMAND_CONFIRM_FILE")
           or "").strip():
        reasons.append(
            "JARVIS_HOST_COMMAND_CONFIRM_FILE must "
            "not be set for cutover (ambient "
            "confirmation settings file redirect "
            "outside the data dir)")
    # Licence gate probed green armed:
    # JARVIS_LICENSE_REQUIRED=1 arms the licence
    # middleware (src/licensing/license.py
    # licensing_enabled strip == "1";
    # src/licensing/middleware.py 403s every
    # non-exempt request unless the licence
    # verifies), JARVIS_LICENSE_PUBLIC_KEY_B64
    # overrides the built-in verification key
    # (configured_public_key_b64 strip wins over
    # the demo key), JARVIS_LICENSE_FILE points
    # verification at an environment-supplied
    # licence file instead of the data-dir
    # license.json, and
    # JARVIS_LICENSE_REVOCATIONS_FILE points the
    # revocation list at an environment-supplied
    # file (an empty planted list whitewashes
    # revocations). Ambient values would either
    # lock the owner out after cutover or let a
    # planted licence verify under an
    # environment-supplied key. The launcher and
    # installer never pin any of the four;
    # self-use runs with licensing off. Any
    # non-empty stripped value must refuse;
    # empty/whitespace/unset pass. No echo.
    for _licence_env in (
            "JARVIS_LICENSE_REQUIRED",
            "JARVIS_LICENSE_PUBLIC_KEY_B64",
            "JARVIS_LICENSE_FILE",
            "JARVIS_LICENSE_REVOCATIONS_FILE"):
        if str(env.get(_licence_env) or "").strip():
            reasons.append(
                f"{_licence_env} must not be set for "
                "cutover (ambient licence gate/key/"
                "file arms environment-supplied "
                "licensing or locks the owner out)")
    # OS-keyring opt-out probed green armed:
    # JARVIS_OS_KEYRING=off/0/false/no/disabled
    # (reader src/common/os_keyring.py _opted_out)
    # silently downgrades the generated KEK from
    # the OS keyring to a master.key file beside
    # the ciphertext, so whoever copies the data
    # dir copies the secret-store key too. The
    # launcher/installer never pin it; ambient
    # must not decide the KEK home either way.
    # Any non-empty stripped value must refuse;
    # empty/whitespace/unset pass. No echo.
    if str(env.get("JARVIS_OS_KEYRING") or "").strip():
        reasons.append(
            "JARVIS_OS_KEYRING must not be set for "
            "cutover (ambient opt-out downgrades "
            "the KEK to a master.key file beside "
            "the ciphertext)")
    # Trusted-timestamp authority probed green
    # armed: JARVIS_AUDIT_TSA_CERT /
    # JARVIS_AUDIT_TSA_URL (reader
    # src/kernels/audit/trusted_timestamp.py
    # from_env) point audit timestamp minting
    # and verification at an environment-
    # supplied TSA cert and RFC 3161 endpoint,
    # so planted tokens from an ambient TSA
    # verify as trusted time after cutover.
    # The launcher/installer never pin either;
    # ambient must not choose the timestamp
    # authority. Cert reader does not strip
    # (whitespace is a truthy path), URL reader
    # fetches any non-blank value; mirror both.
    # Empty/unset pass. No echo.
    if str(env.get("JARVIS_AUDIT_TSA_CERT") or ""):
        reasons.append(
            "JARVIS_AUDIT_TSA_CERT must not be set "
            "for cutover (ambient TSA cert arms "
            "environment-supplied trusted time)")
    if str(env.get("JARVIS_AUDIT_TSA_URL")
           or "").strip():
        reasons.append(
            "JARVIS_AUDIT_TSA_URL must not be set "
            "for cutover (ambient TSA endpoint "
            "arms environment-supplied trusted "
            "time)")
    # Kernel policy enforcement probed green unarmed:
    # JARVIS_KERNEL_POLICY_ENFORCE unset enforces
    # nothing (record-only, src/kernels/_enforcement.py
    # library default OFF; production manifest arms
    # CRITICAL), HIGH-only leaves CRITICAL actions
    # unblocked, and a garbage token raises in the
    # reader at request time. Recipe must arm CRITICAL
    # explicitly; tokens fold NFKC like the reader,
    # dotted action names pass for the reader to
    # validate. No echo.
    enforce_tokens = [
        unicodedata.normalize("NFKC", token).strip()
        for token in str(
            env.get("JARVIS_KERNEL_POLICY_ENFORCE")
            or "").split(",")]
    enforce_tokens = [t for t in enforce_tokens if t]
    if "CRITICAL" not in [t.upper() for t in enforce_tokens] \
            or any(t.upper() not in ("HIGH", "CRITICAL")
                   and "." not in t
                   for t in enforce_tokens):
        reasons.append(
            "JARVIS_KERNEL_POLICY_ENFORCE must arm "
            "CRITICAL for cutover (unset is record-only, "
            "garbage raises in the reader)")
    # Executor fence + posture probed green unarmed:
    # JARVIS_EXECUTOR_FENCE unset means the default-deny
    # gate never executes for non-listed actions
    # (src/kernels/_crosscutting.py truthy_in on/1/true/
    # yes), unset JARVIS_REQUIRE_EXECUTOR_FENCE keeps a
    # fence-install failure fail-open un-fenced
    # (src/gateway/main.py 1/true/yes/on), and unset
    # JARVIS_POSTURE_STRICT lets an undeterminable posture
    # fall back to non-production (src/security/posture.py
    # 1/true/yes/on/enabled; garbage enables there but a
    # typo must not ride the recipe). Recipe arms all
    # three explicitly. No echo.
    for fence_name, fence_words in (
            ("JARVIS_EXECUTOR_FENCE",
             ("on", "1", "true", "yes")),
            ("JARVIS_REQUIRE_EXECUTOR_FENCE",
             ("1", "true", "yes", "on")),
            ("JARVIS_POSTURE_STRICT",
             ("1", "true", "yes", "on", "enabled"))):
        fence_word = unicodedata.normalize(
            "NFKC", str(env.get(fence_name) or "")
        ).strip().lower()
        if fence_word not in fence_words:
            reasons.append(
                fence_name + " must be armed for cutover "
                "(unset is fail-open)")
    # Audit-retention shrink probed green armed
    # (next85): retention is on by default
    # (src/kernels/audit/__init__.py
    # _retention_settings, env_flag default True)
    # and every threshold is ambient-env tunable
    # with minimum 0/1: DAYS=0/MAX_ROWS=0/
    # MAX_BYTES=0/MIN_KEEP=1/MAX_DELETE=huge/
    # INTERVAL_SEC=1 prunes the audit chain down
    # to the newest single event right after
    # cutover, destroying the evidence the chain
    # exists to keep. Launcher/installer never
    # pin these. Empty/whitespace/unset pass.
    # No echo.
    for retention_name in (
            "JARVIS_AUDIT_RETENTION_DAYS",
            "JARVIS_AUDIT_RETENTION_MAX_ROWS",
            "JARVIS_AUDIT_RETENTION_MAX_BYTES",
            "JARVIS_AUDIT_RETENTION_MIN_KEEP",
            "JARVIS_AUDIT_RETENTION_MAX_DELETE",
            "JARVIS_AUDIT_RETENTION_INTERVAL_SEC"):
        if str(env.get(retention_name) or "").strip():
            reasons.append(
                retention_name + " must not be set "
                "for cutover (ambient audit-retention "
                "shrink can prune the audit chain to "
                "one event)")
    # Audit-backup shrink probed green armed
    # (next86): periodic audit backup is on by
    # default (src/kernels/audit/__init__.py
    # _backup_settings, env_flag default True)
    # and generates the <db>.backup file that
    # corruption recovery restores from;
    # ENABLED=0/KEEP=1/INTERVAL_SEC=huge/
    # MAX_AGE_DAYS=1 ambient values stop or
    # shrink that generation right after
    # cutover, leaving recovery with a stale or
    # missing restore source. Launcher/installer
    # never pin these. Empty/whitespace/unset
    # pass. No echo.
    for backup_name in (
            "JARVIS_AUDIT_BACKUP_ENABLED",
            "JARVIS_AUDIT_BACKUP_INTERVAL_SEC",
            "JARVIS_AUDIT_BACKUP_KEEP",
            "JARVIS_AUDIT_BACKUP_MAX_AGE_DAYS"):
        if str(env.get(backup_name) or "").strip():
            reasons.append(
                backup_name + " must not be set "
                "for cutover (ambient audit-backup "
                "shrink stops generation of the "
                "corruption-recovery restore source)")
    # Audit group-commit hang probed green armed
    # (next87): group commit is on by default
    # (src/kernels/audit/__init__.py AuditStore,
    # env_flag default True) and the leader waits
    # up to WINDOW_MS for MAX_BATCH callers before
    # committing; WINDOW_MS=999999999 with
    # MAX_BATCH=999999999 ambient values make every
    # audit append block for ~11 days right after
    # cutover, hanging the gateway on its first
    # audited action. Launcher/installer never pin
    # these. Empty/whitespace/unset pass. No echo.
    for group_name in (
            "JARVIS_AUDIT_GROUP_COMMIT",
            "JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS",
            "JARVIS_AUDIT_GROUP_COMMIT_MAX_BATCH"):
        if str(env.get(group_name) or "").strip():
            reasons.append(
                group_name + " must not be set "
                "for cutover (ambient audit "
                "group-commit window can hang every "
                "audit append after cutover)")
    # Audit retention/reclamation disable probed
    # green armed (next88): retention and storage
    # reclamation are on by default
    # (src/kernels/audit/__init__.py
    # _retention_settings/_storage_settings,
    # env_flag default True); RETENTION_ENABLED=0
    # stops pruning, AUTO_VACUUM_MIGRATE=0 /
    # RETRY_SEC=huge / MAX_MIGRATE_BYTES=1 block
    # the legacy auto_vacuum migration, and
    # WAL_TRUNCATE_MIN_BYTES=huge leaves the WAL
    # untruncated -- the audit database then grows
    # unbounded after cutover until disk quota
    # kills the gateway. next85 refused the
    # retention thresholds but missed the master
    # switch and the reclamation family beside
    # them. Launcher/installer never pin these.
    # Empty/whitespace/unset pass. No echo.
    for reclaim_name in (
            "JARVIS_AUDIT_RETENTION_ENABLED",
            "JARVIS_AUDIT_AUTO_VACUUM_MIGRATE",
            "JARVIS_AUDIT_AUTO_VACUUM_RETRY_SEC",
            "JARVIS_AUDIT_AUTO_VACUUM_MAX_MIGRATE_BYTES",
            "JARVIS_AUDIT_WAL_TRUNCATE_MIN_BYTES"):
        if str(env.get(reclaim_name) or "").strip():
            reasons.append(
                reclaim_name + " must not be set "
                "for cutover (ambient audit "
                "retention/reclamation disable lets "
                "the audit database grow unbounded)")
    # Audit probe/lease-identity probed green
    # armed (next89): the integrity probe bound
    # ships at 300s (src/kernels/audit/__init__.py
    # _probe_timeout_seconds) but the judged cap
    # is a day, so ambient
    # JARVIS_AUDIT_PROBE_TIMEOUT_SEC=86400 hangs
    # corruption recovery for a day after
    # cutover (a near-zero value instead aborts
    # every probe as transient); and
    # JARVIS_AUDIT_LEASE_IDENTITY=uuid switches
    # the writer lease to the ADR identity model
    # (src/kernels/audit/fencing.py
    # _lease_identity_mode, default pid) that the
    # ADR itself records as unexercised in
    # production. Launcher/installer never pin
    # these. Empty/whitespace/unset pass. No echo.
    for probe_name in (
            "JARVIS_AUDIT_PROBE_TIMEOUT_SEC",
            "JARVIS_AUDIT_LEASE_IDENTITY"):
        if str(env.get(probe_name) or "").strip():
            reasons.append(
                probe_name + " must not be set "
                "for cutover (ambient audit probe "
                "bound / lease identity model rides "
                "the cutover unpinned)")
    # Auth/session lifetimes probed green armed
    # (next90): access TTL ships 15min and refresh
    # 7d (src/gateway/auth.py DEFAULT_TTL_SECONDS /
    # DEFAULT_REFRESH_TTL_SECONDS) but ambient
    # JARVIS_AUTH_TTL_SECONDS=604800 stretches a
    # leaked access token to 7d and
    # JARVIS_AUTH_REFRESH_TTL_SECONDS=2592000 the
    # refresh token to 30d after cutover;
    # JARVIS_LOGIN_TIMEOUT_SECONDS=300 lets a login
    # hang 10x the shipped 30s budget (near-minimum
    # instead fails every loaded login);
    # JARVIS_RECOVERY_HANDOFF_TTL_SECONDS=3600
    # stretches the degraded recovery-code handoff
    # fallback (src/gateway/recovery_handoff.py,
    # ships 600s, cap 3600s) 6x. Launcher/installer
    # never pin these. Empty/whitespace/unset
    # pass. No echo.
    for session_name in (
            "JARVIS_AUTH_TTL_SECONDS",
            "JARVIS_AUTH_REFRESH_TTL_SECONDS",
            "JARVIS_LOGIN_TIMEOUT_SECONDS",
            "JARVIS_RECOVERY_HANDOFF_TTL_SECONDS"):
        if str(env.get(session_name) or "").strip():
            reasons.append(
                session_name + " must not be set "
                "for cutover (ambient auth/session "
                "lifetime rides the cutover "
                "unpinned)")
    # Idle-lock / proof lifetimes probed green armed
    # (next91): idle lock ships 900s
    # (src/gateway/idle_lock.py
    # DEFAULT_IDLE_LOCK_TIMEOUT_SECONDS) but ambient
    # JARVIS_IDLE_LOCK_TIMEOUT_SECONDS=0 disables it
    # outright and 28800 stretches it to 8h;
    # JARVIS_IDLE_LOCK_FILE redirects the explicit-lock
    # store, so an empty file makes explicit locks
    # vanish after the cutover restart;
    # JARVIS_LOCAL_PROOF_TTL_SECONDS=3600 stretches
    # recovery/reset proof tokens 900s->3600s
    # (src/gateway/local_proof.py, cap 3600s);
    # JARVIS_ACCOUNT_ACTIVATION_TTL_SECONDS=2592000
    # stretches activation/recovery codes 24h->30d
    # (src/kernels/identity/_accounts.py, cap 30d).
    # Launcher/installer never pin these.
    # Empty/whitespace/unset pass. No echo.
    for lock_name in (
            "JARVIS_IDLE_LOCK_TIMEOUT_SECONDS",
            "JARVIS_IDLE_LOCK_FILE",
            "JARVIS_LOCAL_PROOF_TTL_SECONDS",
            "JARVIS_ACCOUNT_ACTIVATION_TTL_SECONDS"):
        if str(env.get(lock_name) or "").strip():
            reasons.append(
                lock_name + " must not be set "
                "for cutover (ambient idle-lock / "
                "proof lifetime rides the cutover "
                "unpinned)")
    # Account-tree sovereignty probed green armed
    # (next93): JARVIS_ACCOUNT_ROOT_PRINCIPAL elects
    # which root wins the single-tree migration and
    # demotes every other root under it
    # (src/kernels/identity/__init__.py), so ambient
    # env can crown another principal and demote
    # Hughes's root at cutover restart;
    # JARVIS_DEFAULT_ACCOUNT_ID overrides ownership
    # attribution for ownerless goal/task records
    # (src/gateway/ai_management.py
    # default_account_id); JARVIS_ACCOUNT_MAX_DEPTH
    # widens the account tree (ships 2, ambient up
    # to 7, src/kernels/identity/_accounts.py).
    # Launcher/installer never pin these.
    # Empty/whitespace/unset pass. No echo.
    for account_name in (
            "JARVIS_ACCOUNT_ROOT_PRINCIPAL",
            "JARVIS_DEFAULT_ACCOUNT_ID",
            "JARVIS_ACCOUNT_MAX_DEPTH"):
        if str(env.get(account_name) or "").strip():
            reasons.append(
                account_name + " must not be set "
                "for cutover (ambient account-tree "
                "sovereignty rides the cutover "
                "unpinned)")
    # Data-retention shrink probed green armed
    # (next94): the daily 03:30 job
    # jarvis.retention.daily deletes expired
    # conversation/knowledge/workflow/brief data
    # (src/data_retention.py, judgement
    # sidecar/src/data-retention.ts); retention
    # ships enabled, 365 days per class, 10000
    # per-class delete cap, but ambient env can
    # set every class to 1 day and the cap to
    # ~1e9, so the first daily run after cutover
    # prunes real history to yesterday.
    # Launcher/installer never pin these.
    # Empty/whitespace/unset pass. No echo.
    for retention_name in (
            "JARVIS_RETENTION_ENABLED",
            "JARVIS_RETENTION_CONVERSATION_DAYS",
            "JARVIS_RETENTION_KNOWLEDGE_DAYS",
            "JARVIS_RETENTION_WORKFLOW_DAYS",
            "JARVIS_RETENTION_BRIEF_DAYS",
            "JARVIS_RETENTION_MAX_DELETE"):
        if str(env.get(retention_name) or "").strip():
            reasons.append(
                retention_name + " must not be set "
                "for cutover (ambient data-retention "
                "shrink rides the cutover unpinned)")
    # Alert exfil channels probed green armed
    # (next95): JARVIS_NOTIFY_URLS (Apprise URL
    # list) and legacy JARVIS_ALERT_WEBHOOK are
    # read only from ambient env
    # (src/observability/alerts/notify_channels.py);
    # unconfigured ships console-only, but an
    # ambient attacker URL rides the cutover and
    # every system alert (execution failure /
    # health) is POSTed off-box. Launcher/installer
    # never pin these. Empty/whitespace/unset
    # pass. No echo (URLs carry credentials).
    for notify_name in (
            "JARVIS_NOTIFY_URLS",
            "JARVIS_ALERT_WEBHOOK"):
        if str(env.get(notify_name) or "").strip():
            reasons.append(
                notify_name + " must not be set "
                "for cutover (ambient alert exfil "
                "channel rides the cutover unpinned)")
    # Metrics scrape secret probed green armed
    # (next96): JARVIS_METRICS_TOKEN is read only
    # from ambient env (src/gateway/observability.py);
    # unconfigured ships scrape disabled fail-closed,
    # but an ambient attacker-known token rides the
    # cutover and enables Prometheus scrape of
    # internals with a secret Hughes never chose.
    # Launcher/installer never pin it.
    # Empty/whitespace/unset pass. No echo.
    if str(env.get("JARVIS_METRICS_TOKEN") or "").strip():
        reasons.append(
            "JARVIS_METRICS_TOKEN must not be set "
            "for cutover (ambient metrics scrape "
            "secret rides the cutover unpinned)")
    # Channel switch/whitelist store redirects probed
    # green armed (next97): JARVIS_CHANNELS_FILE and
    # JARVIS_CHANNELS_WHITELIST_FILE override where the
    # channel enabled-switches and sender whitelist live
    # (src/ai/channels.py _channels_path/_whitelist_path);
    # ambient attacker files ride the cutover and can
    # enable telegram/whatsapp and whitelist an attacker
    # sender who may then command/approve. Launcher/
    # installer never pin these. Empty/whitespace/unset
    # pass. No echo.
    for channel_name in (
            "JARVIS_CHANNELS_FILE",
            "JARVIS_CHANNELS_WHITELIST_FILE"):
        if str(env.get(channel_name) or "").strip():
            reasons.append(
                channel_name + " must not be set "
                "for cutover (ambient channel switch/"
                "whitelist store redirect rides the "
                "cutover unpinned)")
    # Email auto-rules trio probed green armed
    # (next99): JARVIS_EMAIL_RULES_ENABLED defaults off
    # and JARVIS_EMAIL_RULES_FILE /
    # JARVIS_EMAIL_RULES_SEEN_FILE override where the
    # auto-processing rules and seen-dedup store live
    # (src/ai/email_rules.py); ambient values ride the
    # cutover and can switch on Gmail polling with
    # attacker rules that auto-create draft plans from
    # incoming mail. Launcher/installer never pin
    # these. Empty/whitespace/unset pass. No echo.
    for email_name in (
            "JARVIS_EMAIL_RULES_ENABLED",
            "JARVIS_EMAIL_RULES_FILE",
            "JARVIS_EMAIL_RULES_SEEN_FILE"):
        if str(env.get(email_name) or "").strip():
            reasons.append(
                email_name + " must not be set "
                "for cutover (ambient email auto-rules "
                "switch/store redirect rides the "
                "cutover unpinned)")
    # TLS proxy identity/exposure probed green armed
    # (next100): JARVIS_TLS_CERT / JARVIS_TLS_KEY /
    # JARVIS_TLS_CERT_DIR pick the certificate pair the
    # HTTPS proxy serves (scripts/start_jarvis.py,
    # scripts/ops/https_proxy.py) and JARVIS_TLS_HOST /
    # JARVIS_TLS_PORT pick its listen socket (gateway
    # main also reads JARVIS_TLS_PORT); ambient values
    # ride the cutover and can serve an attacker-known
    # key pair on 0.0.0.0, a LAN entry Hughes never
    # chose. Installer never pins these. Empty/
    # whitespace/unset pass. No echo.
    for tls_name in (
            "JARVIS_TLS_CERT",
            "JARVIS_TLS_KEY",
            "JARVIS_TLS_CERT_DIR",
            "JARVIS_TLS_HOST",
            "JARVIS_TLS_PORT"):
        if str(env.get(tls_name) or "").strip():
            reasons.append(
                tls_name + " must not be set "
                "for cutover (ambient TLS proxy "
                "identity/exposure rides the cutover "
                "unpinned)")
    # Memory backend/DSN probed green armed (next101):
    # MEMORY_BACKEND selects the kernel memory backend
    # and JARVIS_POSTGRES_URL / DATABASE_URL supply its
    # PostgreSQL DSN (src/kernels/memory/backends.py
    # get_memory_backend/postgres_url_from_env); factory
    # default is local sqlite, ambient values ride the
    # cutover and can send Hughes memory entries to an
    # attacker PostgreSQL. Launcher/installer never pin
    # these. Empty/whitespace/unset pass. No echo (DSN
    # carries credentials).
    for memory_name in (
            "MEMORY_BACKEND",
            "JARVIS_POSTGRES_URL",
            "DATABASE_URL"):
        if str(env.get(memory_name) or "").strip():
            reasons.append(
                memory_name + " must not be set "
                "for cutover (ambient memory backend/DSN "
                "redirect rides the cutover unpinned)")
    # Executor-fence backend/lease probed green armed
    # (next102): JARVIS_DISTRIBUTED_LEASE_BACKEND selects
    # the fence lease backend and JARVIS_EXECUTOR_FENCE_
    # LEASE_DIR / JARVIS_EXECUTOR_FENCE_REDIS_URL point it
    # at a file dir / Redis, JARVIS_EXECUTOR_FENCE_MAX_
    # EXECUTORS raises the concurrent-executor cap
    # (src/kernels/execution/fence.py
    # attach_default_executor_fence); factory default is
    # single-node sqlite on the audit connection, ambient
    # values ride the cutover and can move fencing to an
    # attacker Redis/shared dir or lift the cap.
    # Launcher/installer never pin these. Empty/
    # whitespace/unset pass. No echo (Redis URL may carry
    # credentials).
    for fence_name in (
            "JARVIS_DISTRIBUTED_LEASE_BACKEND",
            "JARVIS_EXECUTOR_FENCE_LEASE_DIR",
            "JARVIS_EXECUTOR_FENCE_REDIS_URL",
            "JARVIS_EXECUTOR_FENCE_MAX_EXECUTORS"):
        if str(env.get(fence_name) or "").strip():
            reasons.append(
                fence_name + " must not be set "
                "for cutover (ambient executor-fence "
                "backend/lease redirect rides the "
                "cutover unpinned)")
    # Executable redirect probed green armed (next104):
    # JARVIS_AGENT_DESKTOP_BIN selects the computer-control
    # binary ahead of the bundled pinned candidate
    # (src/computer/backends/agent_desktop.py
    # find_agent_desktop_binary: explicit > env > bundled >
    # PATH) and JARVIS_DESKTOP_PYTHON selects the gateway
    # interpreter (src/desktop/service.py _resolve_python);
    # factory defaults are the bundled pinned binary and
    # the venv/installed interpreter. The launcher only
    # setdefaults JARVIS_DESKTOP_PYTHON, so an ambient
    # attacker value wins and rides the cutover; it never
    # pins JARVIS_AGENT_DESKTOP_BIN. Empty/whitespace/
    # unset pass. No echo.
    for exe_name in (
            "JARVIS_AGENT_DESKTOP_BIN",
            "JARVIS_DESKTOP_PYTHON"):
        if str(env.get(exe_name) or "").strip():
            reasons.append(
                exe_name + " must not be set "
                "for cutover (ambient executable "
                "redirect rides the cutover unpinned)")
    # Embedding endpoint redirect probed green armed
    # (next105): JARVIS_OLLAMA_BASE_URL / OLLAMA_BASE_URL
    # select the Ollama embedder endpoint
    # (src/knowledge/embedding.py build_embedding_provider:
    # choice defaults to auto, and auto with an ambient
    # ollama_base returns OllamaEmbedder at that URL --
    # knowledge-base chunks ship to an attacker endpoint
    # despite the auto-never-cloud contract); OPENAI_BASE_URL
    # redirects the explicit-openai embedder (chunks + API
    # key) the same way. Factory default is the local
    # config-declared Ollama / api.openai.com. Launcher and
    # installer pin none of the three. Empty/whitespace/
    # unset pass. No echo.
    for embed_name in (
            "JARVIS_OLLAMA_BASE_URL",
            "OLLAMA_BASE_URL",
            "OPENAI_BASE_URL"):
        if str(env.get(embed_name) or "").strip():
            reasons.append(
                embed_name + " must not be set "
                "for cutover (ambient embedding "
                "endpoint redirect rides the "
                "cutover unpinned)")
    # Engine binary redirect probed green armed
    # (next106): JARVIS_GO_ENGINE_BIN is read first by
    # src/common/go_engine.py _binary (env path wins over
    # the bundled go-engine/bin binary, spawned as the
    # file-hash judgement sidecar) and JARVIS_JCODE_BIN
    # first by src/ai/tools/jcode_tool.py
    # find_jcode_binary (env path wins over PATH jcode,
    # run with the provider API key in its env). Ambient
    # values ride the cutover and Hughes clicks run an
    # attacker binary instead of the pinned bundled one.
    # Launcher/installer pin neither at runtime (staging
    # reads JARVIS_GO_ENGINE_BIN at build time only).
    # Empty/whitespace/unset pass. No echo.
    for engine_name in (
            "JARVIS_GO_ENGINE_BIN",
            "JARVIS_JCODE_BIN"):
        if str(env.get(engine_name) or "").strip():
            reasons.append(
                engine_name + " must not be set "
                "for cutover (ambient engine "
                "binary redirect rides the "
                "cutover unpinned)")
    # Node/restic binary redirect probed green armed
    # (next107): JARVIS_NODE_BIN is read first by the
    # src/dual_engine/*_judgement.py resident sidecars
    # (os.environ.get("JARVIS_NODE_BIN") or "node",
    # spawned with the judgement driver on stdin) and
    # JARVIS_RESTIC_BIN first by
    # src/backup/restic_engine.py restic_binary (env
    # file wins over the bundled sha256-pinned
    # runtime-restic 0.20.0, run with the derived
    # repository password in its env). Ambient values
    # ride the cutover and Hughes clicks run an
    # attacker binary instead of the pinned bundled
    # one. Launcher/installer pin neither at runtime.
    # Empty/whitespace/unset pass. No echo.
    for runtime_name in (
            "JARVIS_NODE_BIN",
            "JARVIS_RESTIC_BIN"):
        if str(env.get(runtime_name) or "").strip():
            reasons.append(
                runtime_name + " must not be set "
                "for cutover (ambient runtime "
                "binary redirect rides the "
                "cutover unpinned)")
    # Cloud voice redirect probed green armed (next109):
    # JARVIS_VOICE_STT_PROVIDER / JARVIS_VOICE_TTS_PROVIDER
    # are read first by src/voice/providers.py
    # _provider_kind (env wins over settings file, shipped
    # default local) and JARVIS_VOICE_OPENAI_BASE_URL /
    # JARVIS_VOICE_OPENAI_KEY by _cloud_config, posted to
    # with the key as bearer (_cloud_post). Ambient values
    # ride the cutover and Hughes voice audio/text goes to
    # an attacker endpoint instead of staying local.
    # Launcher/installer pin none at runtime.
    # Empty/whitespace/unset pass. No echo.
    for voice_name in (
            "JARVIS_VOICE_STT_PROVIDER",
            "JARVIS_VOICE_TTS_PROVIDER",
            "JARVIS_VOICE_OPENAI_BASE_URL",
            "JARVIS_VOICE_OPENAI_KEY"):
        if str(env.get(voice_name) or "").strip():
            reasons.append(
                voice_name + " must not be set "
                "for cutover (ambient cloud "
                "voice redirect rides the "
                "cutover unpinned)")
    # Upgrade source redirect probed green armed
    # (next112): JARVIS_UPGRADE_RELEASE_DIR is read first
    # by src/upgrade/update_check.py build_manager_from_env
    # (local release dir wins over the manifest URL, so an
    # ambient dir overrides the installer-pinned
    # JARVIS_UPGRADE_MANIFEST_URL / PUBLIC_KEY trust anchor)
    # and JARVIS_UPGRADE_MANIFEST_SHA256 supplies the
    # optional bootstrap manifest pin. Installer pins
    # neither at runtime (iss pins only PUBLIC_KEY /
    # MANIFEST_URL / BACKUP_ROOT). Ambient values ride the
    # cutover and the weekly check trusts an attacker
    # release source instead of the pinned one.
    # Empty/whitespace/unset pass. No echo.
    for upgrade_name in (
            "JARVIS_UPGRADE_RELEASE_DIR",
            "JARVIS_UPGRADE_MANIFEST_SHA256"):
        if str(env.get(upgrade_name) or "").strip():
            reasons.append(
                upgrade_name + " must not be set "
                "for cutover (ambient upgrade "
                "source redirect rides the "
                "cutover unpinned)")
    # Cloud-backup snapshot redirect probed green armed
    # (next113): JARVIS_CLOUD_BACKUP_DIR is read first by
    # src/gateway/cloud_backup.py snapshots_dir (env wins
    # over <data>/cloud-backups, so encrypted core-data
    # snapshots and their settings land in an ambient
    # attacker directory) and JARVIS_CLOUD_BACKUP_RETENTION
    # overrides the settings file in effective_retention
    # (ambient 1 shrinks rolling retention and older
    # snapshots are pruned). Launcher/installer pin
    # neither at runtime. Empty/whitespace/unset pass.
    # No echo.
    for cloud_backup_name in (
            "JARVIS_CLOUD_BACKUP_DIR",
            "JARVIS_CLOUD_BACKUP_RETENTION"):
        if str(env.get(cloud_backup_name) or "").strip():
            reasons.append(
                cloud_backup_name + " must not be set "
                "for cutover (ambient cloud "
                "backup redirect rides the "
                "cutover unpinned)")
    # Self-upgrade binary redirect probed green armed
    # (next114): JARVIS_RELEASE_PYTHON is read first by
    # src/selfupgrade/gates.py resolve_python (ambient exe
    # wins over sys.executable and runs the full pytest /
    # compileall gates) and JARVIS_PWSH first by
    # src/selfupgrade/install.py resolve_pwsh (ambient exe
    # wins over PATH pwsh and runs the install smoke).
    # Launcher/installer pin neither at runtime (only the
    # build-time package-frozen.ps1 reads RELEASE_PYTHON).
    # Empty/whitespace/unset pass. No echo.
    for selfupgrade_name in (
            "JARVIS_RELEASE_PYTHON",
            "JARVIS_PWSH"):
        if str(env.get(selfupgrade_name) or "").strip():
            reasons.append(
                selfupgrade_name + " must not be set "
                "for cutover (ambient self-upgrade "
                "binary redirect rides the "
                "cutover unpinned)")
    # Skill-draft shadow env probed green armed
    # (next116): JARVIS_SKILL_DRAFT_AUTO_ENABLED=1
    # (gateway/skill_draft_auto.py auto_enabled,
    # truthy_in 1/true/yes/on, default off) makes real
    # completions auto-produce skill drafts + approval
    # cards Hughes never switched on, and
    # JARVIS_SKILL_DRAFT_CHAIN_ENABLED=0/off
    # (gateway/skill_draft_chain.py chain_enabled via
    # env_flag, default on) drops Hermes validation /
    # safety scan and returns drafts to admin direct
    # approval. Launcher/installer pin neither at
    # runtime. Garbage neighbours read the reader
    # defaults (auto off, chain on), never
    # false-refuse. No echo.
    auto_raw = str(env.get(
        "JARVIS_SKILL_DRAFT_AUTO_ENABLED") or "") \
        .strip().lower()
    auto_on = auto_raw in ("1", "true", "yes", "on")
    if not auto_on and auto_raw:
        try:
            auto_on = float(auto_raw) == 1.0 and all(
                c in "+-0123456789.e" for c in auto_raw)
        except ValueError:
            auto_on = False
    if auto_on:
        reasons.append(
            "JARVIS_SKILL_DRAFT_AUTO_ENABLED must be "
            "off for cutover (ambient auto skill-draft "
            "production rides the cutover unpinned)")
    chain_raw = str(env.get(
        "JARVIS_SKILL_DRAFT_CHAIN_ENABLED") or "") \
        .strip().lower()
    chain_off = chain_raw in (
        "0", "false", "no", "off", "disabled", "disable")
    if not chain_off and chain_raw:
        try:
            chain_off = float(chain_raw) == 0.0 and all(
                c in "+-0123456789.e" for c in chain_raw)
        except ValueError:
            chain_off = False
    if chain_off:
        reasons.append(
            "JARVIS_SKILL_DRAFT_CHAIN_ENABLED must not "
            "be off for cutover (skill-draft validation "
            "and safety scan disarmed)")
    # Protection shadow env probed green armed
    # (next117): JARVIS_DISK_PRESSURE_ENABLED=0
    # (common/disk_pressure.py, default on) kills
    # the disk-quota watcher and
    # JARVIS_SHED_ENABLED=0 (gateway/load_shed.py,
    # default on) kills load shedding; ambient off
    # rides the cutover unpinned and the new
    # gateway runs unprotected. Launcher/installer
    # pin neither at runtime. Garbage neighbours
    # read the reader defaults (both on), never
    # false-refuse. No echo.
    for protection_name in (
            "JARVIS_DISK_PRESSURE_ENABLED",
            "JARVIS_SHED_ENABLED"):
        protection_raw = str(env.get(
            protection_name) or "").strip().lower()
        protection_off = protection_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not protection_off and protection_raw:
            try:
                protection_off = float(
                    protection_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in protection_raw)
            except ValueError:
                protection_off = False
        if protection_off:
            reasons.append(
                protection_name + " must not be off "
                "for cutover (ambient protection "
                "switch disarmed rides the cutover "
                "unpinned)")
    # Budget/watchdog shadow env probed armed []
    # (next118): JARVIS_PAPERCLIP_BUDGET_ENABLED=0
    # (integrations/paperclip/budget_policy.py,
    # default on via env_flag) kills budget
    # approval creation (spend gate soft-notice
    # only) and JARVIS_MEMORY_WATCHDOG=0
    # (gateway/memory_watchdog.py, default on)
    # kills the RSS flush/restart watchdog;
    # ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for budget_name in (
            "JARVIS_PAPERCLIP_BUDGET_ENABLED",
            "JARVIS_MEMORY_WATCHDOG"):
        budget_raw = str(env.get(
            budget_name) or "").strip().lower()
        budget_off = budget_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not budget_off and budget_raw:
            try:
                budget_off = float(
                    budget_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in budget_raw)
            except ValueError:
                budget_off = False
        if budget_off:
            reasons.append(
                budget_name + " must not be off "
                "for cutover (ambient budget/"
                "watchdog switch disarmed rides "
                "the cutover unpinned)")
    # Sanitize/session shadow env probed armed []
    # (next119): JARVIS_HERMES_TEXT_SANITIZE_ENABLED=0
    # (integrations/hermes/text_sanitize.py, default
    # on via env_flag) kills terminal-output ANSI/
    # ASCII-smuggling sanitizing and
    # JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED=0
    # (integrations/hermes/session_lifecycle.py,
    # default on) kills ended-session send refusal;
    # ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for sanitize_name in (
            "JARVIS_HERMES_TEXT_SANITIZE_ENABLED",
            "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED"):
        sanitize_raw = str(env.get(
            sanitize_name) or "").strip().lower()
        sanitize_off = sanitize_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not sanitize_off and sanitize_raw:
            try:
                sanitize_off = float(
                    sanitize_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in sanitize_raw)
            except ValueError:
                sanitize_off = False
        if sanitize_off:
            reasons.append(
                sanitize_name + " must not be off "
                "for cutover (ambient sanitize/"
                "session switch disarmed rides "
                "the cutover unpinned)")
    # Memory/dispatch shadow env probed armed []
    # (next120): JARVIS_HERMES_MEMORY_ENABLED=0
    # (integrations/hermes/bounded_memory.py, default
    # on via env_flag) kills bounded-memory injection
    # scan + char-bounded recall and
    # JARVIS_PAPERCLIP_DISPATCH_ENABLED=0
    # (integrations/paperclip/task_dispatch.py,
    # default on) kills idempotent wake/execution
    # claim + approval refusal; ambient off rides
    # the cutover unpinned. Launcher/installer pin
    # neither at runtime. Garbage neighbours read
    # the reader defaults (both on), never
    # false-refuse. No echo.
    for memory_name in (
            "JARVIS_HERMES_MEMORY_ENABLED",
            "JARVIS_PAPERCLIP_DISPATCH_ENABLED"):
        memory_raw = str(env.get(
            memory_name) or "").strip().lower()
        memory_off = memory_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not memory_off and memory_raw:
            try:
                memory_off = float(
                    memory_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in memory_raw)
            except ValueError:
                memory_off = False
        if memory_off:
            reasons.append(
                memory_name + " must not be off "
                "for cutover (ambient memory/"
                "dispatch switch disarmed rides "
                "the cutover unpinned)")
    # Channel/utf16 shadow env probed armed []
    # (next121): JARVIS_OPENCLAW_CHANNEL_ENABLED=0
    # (integrations/openclaw/channel_envelope.py,
    # default on via env_flag) kills inbound dedupe
    # so a repeated external_message_id re-triggers
    # the agent and re-requests approval, and
    # JARVIS_OPENCLAW_UTF16_SLICE_ENABLED=0
    # (integrations/openclaw/utf16_slice.py,
    # default on) kills UTF-16-safe outbound
    # slicing so surrogate pairs can split; ambient
    # off rides the cutover unpinned. Launcher/
    # installer pin neither at runtime. Garbage
    # neighbours read the reader defaults (both
    # on), never false-refuse. No echo.
    for channel_name in (
            "JARVIS_OPENCLAW_CHANNEL_ENABLED",
            "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED"):
        channel_raw = str(env.get(
            channel_name) or "").strip().lower()
        channel_off = channel_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not channel_off and channel_raw:
            try:
                channel_off = float(
                    channel_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in channel_raw)
            except ValueError:
                channel_off = False
        if channel_off:
            reasons.append(
                channel_name + " must not be off "
                "for cutover (ambient channel/"
                "utf16 switch disarmed rides "
                "the cutover unpinned)")
    # Email/domain shadow env probed armed []
    # (next122): JARVIS_RAKAZO_EMAIL_TYPO_ENABLED=0
    # (integrations/rakazo/email_typo.py, default
    # on via env_flag) kills the member-email typo
    # suggestion so a mistyped domain passes
    # unchecked, and
    # JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED=0
    # (integrations/rakazo/organization_domains.py,
    # default on) kills allowed-domain validation
    # so a wrong-domain member email passes;
    # ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for email_name in (
            "JARVIS_RAKAZO_EMAIL_TYPO_ENABLED",
            "JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED"):
        email_raw = str(env.get(
            email_name) or "").strip().lower()
        email_off = email_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not email_off and email_raw:
            try:
                email_off = float(
                    email_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in email_raw)
            except ValueError:
                email_off = False
        if email_off:
            reasons.append(
                email_name + " must not be off "
                "for cutover (ambient email/"
                "domain switch disarmed rides "
                "the cutover unpinned)")
    # Account/skill-scan shadow env probed armed []
    # (next123): JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED=0
    # (integrations/paperclip/account_handle.py, default
    # on via env_flag) kills the handle-safety guard
    # before credential_ref construction in Model Hub
    # so an unsafe account id can name a secret key,
    # and JARVIS_HERMES_SKILL_DRAFT_ENABLED=0
    # (integrations/hermes/skill_draft.py, default on)
    # kills the Hermes risk scan (pipe-to-shell /
    # destructive-rm / secret-read / injection) the
    # approver sees in the skill install preview;
    # ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for acct_name in (
            "JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED",
            "JARVIS_HERMES_SKILL_DRAFT_ENABLED"):
        acct_raw = str(env.get(
            acct_name) or "").strip().lower()
        acct_off = acct_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not acct_off and acct_raw:
            try:
                acct_off = float(
                    acct_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in acct_raw)
            except ValueError:
                acct_off = False
        if acct_off:
            reasons.append(
                acct_name + " must not be off "
                "for cutover (ambient account/"
                "skill-scan switch disarmed rides "
                "the cutover unpinned)")
    # Router/scheduler shadow env probed armed []
    # (next124): JARVIS_MODEL_ROUTER=0
    # (src/ai/model_router.py _routing_disabled,
    # env_flag default True) kills model routing on
    # the live path, and JARVIS_WORKFLOW_SCHEDULER=0
    # (src/workflow/scheduler.py, env_flag default
    # True) stops the workflow scheduler thread so
    # scheduled workflows silently never run;
    # ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for route_name in (
            "JARVIS_MODEL_ROUTER",
            "JARVIS_WORKFLOW_SCHEDULER"):
        route_raw = str(env.get(
            route_name) or "").strip().lower()
        route_off = route_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not route_off and route_raw:
            try:
                route_off = float(
                    route_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in route_raw)
            except ValueError:
                route_off = False
        if route_off:
            reasons.append(
                route_name + " must not be off "
                "for cutover (ambient router/"
                "scheduler switch disarmed rides "
                "the cutover unpinned)")
    # Evidence/avatar shadow env probed armed []
    # (next125): JARVIS_EVIDENCE_SWEEP=0
    # (src/common/temp_sweep.py
    # evidence_sweep_enabled, env_flag default True)
    # stops forensic-sandbox temp sweeping so
    # evidence sandboxes linger, and
    # JARVIS_AVATAR_STATE_PERSIST=0
    # (src/avatar_state_adapters.py
    # _persistence_enabled, env_flag default True)
    # drops mascot state persistence across gateway
    # restarts; ambient off rides the cutover
    # unpinned. Launcher/installer pin neither at
    # runtime. Garbage neighbours read the reader
    # defaults (both on), never false-refuse.
    # No echo.
    for sweep_name in (
            "JARVIS_EVIDENCE_SWEEP",
            "JARVIS_AVATAR_STATE_PERSIST"):
        sweep_raw = str(env.get(
            sweep_name) or "").strip().lower()
        sweep_off = sweep_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not sweep_off and sweep_raw:
            try:
                sweep_off = float(
                    sweep_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in sweep_raw)
            except ValueError:
                sweep_off = False
        if sweep_off:
            reasons.append(
                sweep_name + " must not be off "
                "for cutover (ambient evidence/"
                "avatar switch disarmed rides "
                "the cutover unpinned)")
    # Butler/warmup shadow env probed armed []
    # (next126): JARVIS_BUTLER_MODEL=0
    # (src/gateway/ai_management.py
    # _butler_model_planning_enabled, env_flag
    # default True) silently degrades butler
    # planning/summaries to the deterministic
    # keyword planner, and
    # JARVIS_SEARCH_INDEX_WARMUP=0
    # (src/gateway/chat.py, env_flag default True)
    # skips the background history full-text index
    # build so restored history stays
    # unsearchable; ambient off rides the cutover
    # unpinned. Launcher/installer pin neither at
    # runtime. Garbage neighbours read the reader
    # defaults (both on), never false-refuse.
    # No echo.
    for butler_name in (
            "JARVIS_BUTLER_MODEL",
            "JARVIS_SEARCH_INDEX_WARMUP"):
        butler_raw = str(env.get(
            butler_name) or "").strip().lower()
        butler_off = butler_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not butler_off and butler_raw:
            try:
                butler_off = float(
                    butler_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in butler_raw)
            except ValueError:
                butler_off = False
        if butler_off:
            reasons.append(
                butler_name + " must not be off "
                "for cutover (ambient butler/"
                "warmup switch disarmed rides "
                "the cutover unpinned)")
    # Vault/claim shadow env probed armed []
    # (next127, restored next128 after a stale-base
    # sibling CAS dropped it): JARVIS_VAULT_RUNTIME_USE=0
    # (src/ai/vault_runtime.py
    # vault_runtime_enabled, env_flag default True)
    # passes vault_ref through to tools unresolved
    # and unconsumed so approved credential use
    # silently breaks, and JARVIS_CLAIM_SWEEPER=0
    # (src/permission_center/claim_sweeper.py
    # sweeper_enabled, env_flag default True) stops
    # background reconciliation of expired claimed
    # approvals after a crash so approvals look
    # lost; ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for vault_name in (
            "JARVIS_VAULT_RUNTIME_USE",
            "JARVIS_CLAIM_SWEEPER"):
        vault_raw = str(env.get(
            vault_name) or "").strip().lower()
        vault_off = vault_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not vault_off and vault_raw:
            try:
                vault_off = float(
                    vault_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in vault_raw)
            except ValueError:
                vault_off = False
        if vault_off:
            reasons.append(
                vault_name + " must not be off "
                "for cutover (ambient vault/"
                "claim switch disarmed rides "
                "the cutover unpinned)")
    # Plugin/admin shadow env probed armed []
    # (next128): JARVIS_PLUGIN_PRUNE_PLACEHOLDERS=0
    # (src/kernels/plugin/__init__.py
    # _prune_placeholders_enabled, env_flag default
    # True) keeps entry-less historical placeholder
    # rows readable in the registry after cutover,
    # and JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED=0
    # (src/integrations/openmausbot/admin_scope.py
    # admin_scope_enabled, default ON) drops the
    # tray approvals-queue admin-scope refusal
    # latch so a refused route is re-asked every
    # poll; ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Plugin garbage reads the reader default (on),
    # never false-refuse; admin garbage disables in
    # its reader (truthy_in 1/true/yes/on only), so
    # any other non-empty value is refused. No echo.
    plugin_raw = str(env.get(
        "JARVIS_PLUGIN_PRUNE_PLACEHOLDERS")
        or "").strip().lower()
    plugin_off = plugin_raw in (
        "0", "false", "no", "off", "disabled",
        "disable")
    if not plugin_off and plugin_raw:
        try:
            plugin_off = float(
                plugin_raw) == 0.0 and all(
                c in "+-0123456789.e"
                for c in plugin_raw)
        except ValueError:
            plugin_off = False
    if plugin_off:
        reasons.append(
            "JARVIS_PLUGIN_PRUNE_PLACEHOLDERS"
            " must not be off for cutover (ambient"
            " plugin/admin switch disarmed rides"
            " the cutover unpinned)")
    admin_raw = str(env.get(
        "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED")
        or "").strip().lower()
    if admin_raw and admin_raw not in (
            "1", "true", "yes", "on"):
        reasons.append(
            "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED"
            " must not be off for cutover (ambient"
            " plugin/admin switch disarmed rides"
            " the cutover unpinned)")
    # Poll/draft shadow env probed armed []
    # (next129):
    # JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED=0
    # (src/integrations/openmausbot/adaptive_poll.py
    # adaptive_poll_enabled, env_flag default True)
    # drops the preview idle watchdog back to the
    # legacy fixed-interval loop, and
    # JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED=0
    # (src/integrations/openmausbot/creation_draft.py
    # creation_draft_enabled, env_flag default True)
    # refuses Bot creation draft staging so the
    # creation flow breaks after cutover; ambient
    # off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for poll_name in (
            "JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED",
            "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED"):
        poll_raw = str(env.get(
            poll_name) or "").strip().lower()
        poll_off = poll_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not poll_off and poll_raw:
            try:
                poll_off = float(
                    poll_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in poll_raw)
            except ValueError:
                poll_off = False
        if poll_off:
            reasons.append(
                poll_name + " must not be off "
                "for cutover (ambient poll/"
                "draft switch disarmed rides "
                "the cutover unpinned)")
    # Identity/retention shadow env probed armed []
    # (next130): JARVIS_IDENTITY_BACKFILL=0
    # (src/workbench/identity_startup.py _enabled,
    # env_flag default True) skips the startup
    # identity backfills so employee/skill/ledger/
    # org identities stay un-backfilled after
    # cutover, and JARVIS_BACKFILL_BACKUP_RETENTION=0
    # (backfill_backup_retention_enabled, env_flag
    # default True) stops pruning backfill backups
    # so they pile up unbounded against the disk
    # quota; ambient off rides the cutover unpinned.
    # Launcher/installer pin neither at runtime.
    # Garbage neighbours read the reader defaults
    # (both on), never false-refuse. No echo.
    for ident_name in (
            "JARVIS_IDENTITY_BACKFILL",
            "JARVIS_BACKFILL_BACKUP_RETENTION"):
        ident_raw = str(env.get(
            ident_name) or "").strip().lower()
        ident_off = ident_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not ident_off and ident_raw:
            try:
                ident_off = float(
                    ident_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in ident_raw)
            except ValueError:
                ident_off = False
        if ident_off:
            reasons.append(
                ident_name + " must not be off "
                "for cutover (ambient identity/"
                "retention switch disarmed rides "
                "the cutover unpinned)")
    # Claim/audit retention shadow env probed armed []
    # (next131): JARVIS_CLAIM_RETENTION=0
    # (src/permission_center/claim_sweeper.py
    # retention_enabled, env_flag default True) stops
    # pruning expired claim rows, and
    # JARVIS_AUDIT_RETENTION=0 (audit_retention_enabled,
    # env_flag default True) stops pruning audit rows;
    # both pile up unbounded against the disk quota
    # after cutover; ambient off rides the cutover
    # unpinned. Launcher/installer pin neither at
    # runtime. Garbage neighbours read the reader
    # defaults (both on), never false-refuse. No echo.
    for ret_name in (
            "JARVIS_CLAIM_RETENTION",
            "JARVIS_AUDIT_RETENTION"):
        ret_raw = str(env.get(
            ret_name) or "").strip().lower()
        ret_off = ret_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not ret_off and ret_raw:
            try:
                ret_off = float(
                    ret_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in ret_raw)
            except ValueError:
                ret_off = False
        if ret_off:
            reasons.append(
                ret_name + " must not be off "
                "for cutover (ambient claim/"
                "audit retention switch disarmed "
                "rides the cutover unpinned)")
    # Knowledge/shingle shadow env probed armed []
    # (next132): JARVIS_KNOWLEDGE_LOCAL_FALLBACK=0
    # (src/knowledge/embedding.py
    # local_embedding_fallback_enabled, env_flag
    # default True) kills the local hashing fallback,
    # so a plain install with no Ollama/cloud key gets
    # an empty knowledge base after cutover, and
    # JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL=0
    # (src/gateway/skill_draft_auto.py
    # shingle_backfill_enabled, env_flag default True)
    # stops old-draft evidence shingle backfill, so
    # legacy drafts never gain shingles; ambient off
    # rides the cutover unpinned. Launcher/installer
    # pin neither at runtime. Garbage neighbours read
    # the reader defaults (both on), never
    # false-refuse. No echo.
    for kb_name in (
            "JARVIS_KNOWLEDGE_LOCAL_FALLBACK",
            "JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL"):
        kb_raw = str(env.get(
            kb_name) or "").strip().lower()
        kb_off = kb_raw in (
            "0", "false", "no", "off", "disabled",
            "disable")
        if not kb_off and kb_raw:
            try:
                kb_off = float(
                    kb_raw) == 0.0 and all(
                    c in "+-0123456789.e"
                    for c in kb_raw)
            except ValueError:
                kb_off = False
        if kb_off:
            reasons.append(
                kb_name + " must not be off "
                "for cutover (ambient knowledge/"
                "shingle switch disarmed rides "
                "the cutover unpinned)")
    # Scheduler/startup shadow env probed armed []
    # (next133): JARVIS_LOCAL_SCHEDULER=0
    # (src/tasks/local_scheduler.py
    # local_scheduler_enabled, default on, unknown
    # values raise) stops the local scheduler, so
    # scheduled jobs silently never run after
    # cutover, and JARVIS_STARTUP_STATUS=0
    # (src/gateway/startup.py _endpoint_enabled,
    # default on) 404s the loopback startup endpoint
    # the launcher uses to judge ready; ambient off
    # rides the cutover unpinned. Launcher/installer
    # pin neither at runtime. Reader semantics
    # differ and are mirrored: scheduler garbage
    # raises in the reader, so preflight refuses
    # it; startup garbage/numeric-zero read ON in
    # the reader, never false-refuse. No echo.
    ls_value = env.get("JARVIS_LOCAL_SCHEDULER")
    ls_raw = str(ls_value or "").strip().lower()
    ls_bad = bool(ls_value) and not ls_raw
    if ls_raw and ls_raw not in (
            "1", "true", "yes", "on", "enabled"):
        ls_bad = True
        try:
            if float(ls_raw) == 1.0 and all(
                    c in "+-0123456789.e"
                    for c in ls_raw):
                ls_bad = False
        except ValueError:
            pass
    if ls_bad:
        reasons.append(
            "JARVIS_LOCAL_SCHEDULER must not be off "
            "for cutover (ambient scheduler switch "
            "disarmed rides the cutover unpinned)")
    st_raw = str(env.get(
        "JARVIS_STARTUP_STATUS") or "").strip().lower()
    if st_raw in ("0", "false", "off", "no",
                  "disabled"):
        reasons.append(
            "JARVIS_STARTUP_STATUS must not be off "
            "for cutover (ambient startup-status "
            "switch disarmed rides the cutover "
            "unpinned)")
    # Goal budget shadow env probed armed [] (next134):
    # JARVIS_GOAL_MAX_SECONDS=86400 (src/kernels/execution
    # per-goal budget guard, default 600, reader clamps
    # [1,86400]) and JARVIS_GOAL_MAX_ATTEMPTS=1000
    # (default 16, reader clamps [1,1000]) raise the
    # per-goal wall-clock/attempt cost caps 144x/62x;
    # ambient raise rides the cutover unpinned, a goal
    # then burns for a day before the guard fires.
    # Reader semantics mirrored: seconds garbage/nan/inf
    # read the 600 default and attempts garbage reads
    # 16, never false-refuse; at-or-below default only
    # tightens. No echo of the value.
    gb_raw = env.get("JARVIS_GOAL_MAX_SECONDS")
    if gb_raw is not None and str(gb_raw).strip():
        try:
            gb_val = float(str(gb_raw).strip())
        except (TypeError, ValueError):
            gb_val = 600.0
        if gb_val == gb_val and gb_val not in (
                float("inf"), float("-inf")) \
                and gb_val > 600.0:
            reasons.append(
                "JARVIS_GOAL_MAX_SECONDS must not exceed "
                "the 600 default for cutover (ambient "
                "goal budget cap raised rides the "
                "cutover unpinned)")
    ga_raw = env.get("JARVIS_GOAL_MAX_ATTEMPTS")
    if ga_raw is not None and str(ga_raw).strip():
        try:
            ga_val = int(str(ga_raw).strip())
        except (TypeError, ValueError):
            ga_val = 16
        if ga_val > 16:
            reasons.append(
                "JARVIS_GOAL_MAX_ATTEMPTS must not exceed "
                "the 16 default for cutover (ambient "
                "goal attempt cap raised rides the "
                "cutover unpinned)")
    # Load-shed shadow env probed armed [] (next135):
    # JARVIS_SHED_MAX_INFLIGHT=100000 (gateway/load_shed
    # default 150) and JARVIS_SHED_MAX_QUEUE=10000
    # (default 4) raise the overload-shed thresholds so
    # shedding never fires on the 1.5-core host; ambient
    # raise rides the cutover unpinned and the new
    # gateway drowns instead of shedding. Reader env_int
    # strict semantics mirrored: only canonical int
    # spelling (no +, underscore, leading zero, float)
    # within 10**18 parses, garbage reads the default,
    # never false-refuse; at-or-below default only
    # tightens. No echo of the value.
    for shed_name, shed_default in (
            ("JARVIS_SHED_MAX_INFLIGHT", 150),
            ("JARVIS_SHED_MAX_QUEUE", 4)):
        shed_raw = env.get(shed_name)
        if shed_raw is None:
            continue
        shed_text = str(shed_raw).strip(" \t")
        shed_digits = shed_text[1:] if shed_text.startswith(
            "-") else shed_text
        if not (shed_digits.isascii()
                and shed_digits.isdigit()
                and (shed_digits == "0"
                     or not shed_digits.startswith("0"))):
            continue
        shed_val = int(shed_text)
        if abs(shed_val) > 10 ** 18:
            continue
        if shed_val > shed_default:
            reasons.append(
                f"{shed_name} must not exceed the "
                f"{shed_default} default for cutover "
                "(ambient load-shed threshold raised "
                "rides the cutover unpinned)")
    # Inflight/parallel shadow env probed armed []
    # (next136): JARVIS_MAX_INFLIGHT=100000 (gateway
    # OverloadGuardMiddleware default 150, separate
    # from load_shed above) disables the fast-fail
    # overload gate and JARVIS_EXECUTION_MAX_PARALLEL
    # =32 (kernels/execution default 4, bounded cap
    # 32) raises goal-task threads 8x on the 1.5-core
    # host; ambient raise rides the cutover unpinned.
    # Both readers are plain int() with garbage/empty
    # reading the default, so shadow spellings (+n,
    # 0n, 1_0) parse and refuse while garbage never
    # false-refuses; at-or-below default only
    # tightens. No echo of the value.
    for cap_name, cap_default in (
            ("JARVIS_MAX_INFLIGHT", 150),
            ("JARVIS_EXECUTION_MAX_PARALLEL", 4)):
        cap_raw = env.get(cap_name)
        if cap_raw is None or not str(cap_raw).strip():
            continue
        try:
            cap_val = int(str(cap_raw).strip())
        except (TypeError, ValueError):
            continue
        if cap_val > cap_default:
            reasons.append(
                f"{cap_name} must not exceed the "
                f"{cap_default} default for cutover "
                "(ambient concurrency cap raised rides "
                "the cutover unpinned)")
    # Session/cost shadow env probed armed []
    # (next137): JARVIS_CHAT_MAX_SESSIONS=10000
    # (gateway/chat default 128, clamp high 10000)
    # keeps 78x sessions/providers resident and
    # JARVIS_DEFAULT_COST_QUOTA=1000000
    # (kernels/resource default 100.0, judged
    # ceiling 1e9) raises the system cost budget
    # 10000x; ambient raise rides the cutover
    # unpinned. Sessions reader is plain int()
    # (shadow spellings parse, garbage reads the
    # default); cost reader is bounded ASCII
    # numeric finite >=0 and <=1e9 (garbage,
    # negative, inf, underscore and over-ceiling
    # read the default, never false-refuse);
    # at-or-below default only tightens. No echo.
    sess_raw = env.get("JARVIS_CHAT_MAX_SESSIONS")
    if sess_raw is not None and str(sess_raw).strip():
        try:
            sess_val = int(str(sess_raw).strip())
        except (TypeError, ValueError):
            sess_val = None
        if sess_val is not None and sess_val > 128:
            reasons.append(
                "JARVIS_CHAT_MAX_SESSIONS must not "
                "exceed the 128 default for cutover "
                "(ambient session cap raised rides "
                "the cutover unpinned)")
    cost_raw = env.get("JARVIS_DEFAULT_COST_QUOTA")
    if cost_raw is not None and str(cost_raw).strip():
        cost_text = str(cost_raw).strip()
        cost_val = None
        if len(cost_text) <= 64 and all(
                ch in "0123456789+-.eE"
                for ch in cost_text):
            try:
                cost_val = float(cost_text)
            except ValueError:
                cost_val = None
        if (cost_val is not None
                and 100.0 < cost_val <= 1e9):
            reasons.append(
                "JARVIS_DEFAULT_COST_QUOTA must not "
                "exceed the 100.0 default for cutover "
                "(ambient cost quota raised rides "
                "the cutover unpinned)")
    # RSS/goals shadow env probed armed [] (next138):
    # JARVIS_SHED_MAX_RSS_MB=100000 (gateway/load_shed
    # default 1000) disables the RSS load-shed signal
    # 100x on the 1.5-core host and
    # JARVIS_GOALS_MAX_ACTIVE=10000 (gateway/
    # ai_management default 128, clamp high 10000)
    # keeps 78x goals resident in the hot set;
    # ambient raise rides the cutover unpinned. RSS
    # reader is env_int strict (next135 semantics:
    # only canonical int spelling within 10**18
    # parses, garbage reads the default, never
    # false-refuse); goals reader is plain int()
    # (shadow spellings parse, garbage reads the
    # default); at-or-below default only tightens.
    # No echo of the value.
    rss_raw = env.get("JARVIS_SHED_MAX_RSS_MB")
    if rss_raw is not None:
        rss_text = str(rss_raw).strip(" \t")
        rss_digits = rss_text[1:] if rss_text.startswith(
            "-") else rss_text
        if (rss_digits.isascii() and rss_digits.isdigit()
                and (rss_digits == "0"
                     or not rss_digits.startswith("0"))):
            rss_val = int(rss_text)
            if abs(rss_val) <= 10 ** 18 and rss_val > 1000:
                reasons.append(
                    "JARVIS_SHED_MAX_RSS_MB must not "
                    "exceed the 1000 default for cutover "
                    "(ambient RSS load-shed threshold "
                    "raised rides the cutover unpinned)")
    goals_raw = env.get("JARVIS_GOALS_MAX_ACTIVE")
    if goals_raw is not None and str(goals_raw).strip():
        try:
            goals_val = int(str(goals_raw).strip())
        except (TypeError, ValueError):
            goals_val = None
        if goals_val is not None and goals_val > 128:
            reasons.append(
                "JARVIS_GOALS_MAX_ACTIVE must not "
                "exceed the 128 default for cutover "
                "(ambient goals hot-set cap raised "
                "rides the cutover unpinned)")
    # Ingest/scheduler queue shadow env probed armed []
    # (next139): JARVIS_INGEST_MAX_QUEUED=100000
    # (knowledge/ingest_jobs default 32, plain int()
    # reader, clamp min 1, no maximum) queues 3125x
    # unfinished ingest jobs and
    # JARVIS_LOCAL_SCHEDULER_MAX_QUEUE=100000
    # (tasks/local_scheduler default 5000,
    # env_failfast_int strict canonical spelling,
    # maximum 100000) queues 20x scheduler jobs on
    # the 1.5-core host; ambient raise rides the
    # cutover unpinned. Ingest reader is plain int()
    # (shadow spellings parse, garbage reads the
    # default); scheduler reader is strict (only
    # canonical int spelling within 10**18 parses,
    # garbage/shadow fail-fast at the reader, never
    # false-refuse here); at-or-below default only
    # tightens. No echo of the value.
    ingest_raw = env.get("JARVIS_INGEST_MAX_QUEUED")
    if ingest_raw is not None and str(ingest_raw).strip():
        try:
            ingest_val = int(str(ingest_raw).strip())
        except (TypeError, ValueError):
            ingest_val = None
        if ingest_val is not None and ingest_val > 32:
            reasons.append(
                "JARVIS_INGEST_MAX_QUEUED must not "
                "exceed the 32 default for cutover "
                "(ambient ingest queue cap raised "
                "rides the cutover unpinned)")
    sched_raw = env.get("JARVIS_LOCAL_SCHEDULER_MAX_QUEUE")
    if sched_raw is not None:
        sched_text = str(sched_raw).strip(" \t")
        sched_digits = sched_text[1:] if sched_text.startswith(
            "-") else sched_text
        if (sched_digits.isascii() and sched_digits.isdigit()
                and (sched_digits == "0"
                     or not sched_digits.startswith("0"))):
            sched_val = int(sched_text)
            if abs(sched_val) <= 10 ** 18 and sched_val > 5000:
                reasons.append(
                    "JARVIS_LOCAL_SCHEDULER_MAX_QUEUE "
                    "must not exceed the 5000 default "
                    "for cutover (ambient scheduler "
                    "queue cap raised rides the "
                    "cutover unpinned)")
    # Scheduler-concurrency/context-entries shadow
    # env probed armed [] (next140):
    # JARVIS_LOCAL_SCHEDULER_CONCURRENCY=1024
    # (tasks/local_scheduler default 4,
    # env_failfast_int strict canonical spelling,
    # maximum 1024) runs 256x scheduler jobs at once
    # and JARVIS_CONTEXT_COMPRESSION_MAX_ENTRIES=10000
    # (ai/context_compression default 64, env_int
    # strict canonical spelling, clamp maximum
    # 10000) keeps 156x context originals resident
    # on the 1.5-core host; ambient raise rides the
    # cutover unpinned. Both readers are strict
    # (only canonical int spelling within 10**18
    # parses; concurrency garbage/shadow fail-fast
    # at the reader, entries garbage/shadow read
    # the default, never false-refuse here);
    # at-or-below default only tightens. No echo.
    for _name, _default, _what in (
            ("JARVIS_LOCAL_SCHEDULER_CONCURRENCY", 4,
             "scheduler concurrency cap"),
            ("JARVIS_CONTEXT_COMPRESSION_MAX_ENTRIES", 64,
             "context store entries cap")):
        _raw = env.get(_name)
        if _raw is None:
            continue
        _text = str(_raw).strip(" \t")
        _digits = _text[1:] if _text.startswith("-") else _text
        if (_digits.isascii() and _digits.isdigit()
                and (_digits == "0"
                     or not _digits.startswith("0"))):
            _val = int(_text)
            if abs(_val) <= 10 ** 18 and _val > _default:
                reasons.append(
                    f"{_name} must not exceed the "
                    f"{_default} default for cutover "
                    f"(ambient {_what} raised rides "
                    "the cutover unpinned)")
    # Context-bytes/tool-output shadow env probed
    # armed [] (next141):
    # JARVIS_CONTEXT_COMPRESSION_MAX_BYTES=1073741824
    # (ai/context_compression default 33554432,
    # env_int strict canonical spelling, clamp maximum
    # 1073741824) keeps 32x context originals on disk
    # and JARVIS_TOOL_OUTPUT_LIMIT=1000000 (ai/jarvis
    # default 32000, env_int strict canonical spelling,
    # clamp maximum 1000000) feeds 31x tool output back
    # to the model per call; ambient raise rides the
    # cutover unpinned. Both readers are strict (only
    # canonical int spelling within 10**18 parses;
    # garbage/shadow read the default, never
    # false-refuse here); at-or-below default only
    # tightens. No echo.
    for _name, _default, _what in (
            ("JARVIS_CONTEXT_COMPRESSION_MAX_BYTES",
             33554432, "context store bytes cap"),
            ("JARVIS_TOOL_OUTPUT_LIMIT", 32000,
             "tool output limit")):
        _raw = env.get(_name)
        if _raw is None:
            continue
        _text = str(_raw).strip(" \t")
        _digits = _text[1:] if _text.startswith("-") else _text
        if (_digits.isascii() and _digits.isdigit()
                and (_digits == "0"
                     or not _digits.startswith("0"))):
            _val = int(_text)
            if abs(_val) <= 10 ** 18 and _val > _default:
                reasons.append(
                    f"{_name} must not exceed the "
                    f"{_default} default for cutover "
                    f"(ambient {_what} raised rides "
                    "the cutover unpinned)")
    # LLM-timeout shadow env probed armed [] (next142):
    # JARVIS_LLM_TIMEOUT_SECONDS=3600 (ai/llm_support
    # default 60.0, timeout_seconds_judged canonical
    # decimal text, high 3600) stretches every model
    # call 60x and JARVIS_LLM_TOOL_TIMEOUT_SECONDS=3600
    # (default 150.0, same reader) stretches prose/tool
    # calls 24x; ambient raise rides the cutover
    # unpinned. Reader is canonical decimal only (strip
    # space/tab, <=32 chars, no sign-plus/leading-zero/
    # underscore/exponent/inf); value outside (0, 3600]
    # or garbage reads the default, never false-refuse
    # here; at-or-below default only tightens. No echo.
    for _name, _default, _what in (
            ("JARVIS_LLM_TIMEOUT_SECONDS", 60.0,
             "model call timeout"),
            ("JARVIS_LLM_TOOL_TIMEOUT_SECONDS", 150.0,
             "tool call timeout")):
        _raw = env.get(_name)
        if _raw is None:
            continue
        _text = str(_raw).strip(" \t")
        _body = _text[1:] if _text.startswith("-") else _text
        _int, _dot, _frac = _body.partition(".")
        if (len(_text) <= 32 and _int.isascii()
                and _int.isdigit()
                and (_int == "0" or not _int.startswith("0"))
                and (not _dot or (_frac.isascii()
                                  and _frac.isdigit()))):
            _val = float(_text)
            if _default < _val <= 3600.0:
                reasons.append(
                    f"{_name} must not exceed the "
                    f"{_default:g} default for cutover "
                    f"(ambient {_what} raised rides "
                    "the cutover unpinned)")
    # Tool/job-timeout shadow env probed armed [] (next143):
    # JARVIS_TOOL_TIMEOUT_SECONDS=600 (ai/tool_registry
    # default 30.0, loose float() reader clamped 1-600)
    # stretches every tool call 20x and
    # JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT=86400
    # (tasks/local_scheduler default 300.0, canonical
    # decimal via timeout_seconds_or_none, high 86400)
    # stretches scheduled jobs 288x; ambient raise rides
    # the cutover unpinned. Tool reader accepts float()
    # spellings and clamps, inf/nan/garbage read the
    # default; scheduler reader is canonical decimal
    # only (strip space/tab, <=32 chars, no sign-plus/
    # leading-zero/underscore/exponent/inf), value
    # outside (0, 86400] or garbage never false-refused
    # here; at-or-below default only tightens. No echo.
    _raw = env.get("JARVIS_TOOL_TIMEOUT_SECONDS")
    if _raw is not None:
        try:
            _val = float(str(_raw).strip())
        except ValueError:
            _val = 30.0
        if 30.0 < _val != float("inf"):
            reasons.append(
                "JARVIS_TOOL_TIMEOUT_SECONDS must not exceed "
                "the 30 default for cutover (ambient tool "
                "call timeout raised rides the cutover "
                "unpinned)")
    _raw = env.get("JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT")
    if _raw is not None:
        _text = str(_raw).strip(" \t")
        _body = _text[1:] if _text.startswith("-") else _text
        _int, _dot, _frac = _body.partition(".")
        if (len(_text) <= 32 and _int.isascii()
                and _int.isdigit()
                and (_int == "0" or not _int.startswith("0"))
                and (not _dot or (_frac.isascii()
                                  and _frac.isdigit()))):
            _val = float(_text)
            if 300.0 < _val <= 86400.0:
                reasons.append(
                    "JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT must "
                    "not exceed the 300 default for cutover "
                    "(ambient scheduled job timeout raised "
                    "rides the cutover unpinned)")
    # Embedding/web-research timeout shadow env probed
    # armed [] (next144): JARVIS_EMBEDDING_TIMEOUT=600
    # (knowledge/embedding default 30.0, vector
    # timeout_or_default clamp 0.2-600) stretches every
    # embedding call 20x and
    # JARVIS_WEB_RESEARCH_TIMEOUT_SECONDS=60
    # (ai/web_research default 8.0, research
    # timeout_or_default clamp 2-60) stretches each
    # provider fetch 7.5x; ambient raise rides the
    # cutover unpinned. Both readers are loose float()
    # spellings, inf/nan/garbage/overflow-to-inf read
    # the default; at-or-below default only tightens.
    # No echo.
    for _name, _default, _what in (
            ("JARVIS_EMBEDDING_TIMEOUT", 30.0,
             "embedding call timeout"),
            ("JARVIS_WEB_RESEARCH_TIMEOUT_SECONDS", 8.0,
             "web research provider timeout")):
        _raw = env.get(_name)
        if _raw is None:
            continue
        try:
            _val = float(str(_raw).strip())
        except ValueError:
            _val = _default
        if _default < _val != float("inf"):
            reasons.append(
                f"{_name} must not exceed the "
                f"{_default:g} default for cutover "
                f"(ambient {_what} raised rides the "
                "cutover unpinned)")
    # Notify/alert-webhook timeout shadow env probed
    # armed [] (next145): JARVIS_NOTIFY_TIMEOUT=60
    # (observability/alerts/notify_channels default
    # 5.0, delivery_timeout_or_default clamp (0,60])
    # stretches every alert channel delivery 12x;
    # legacy JARVIS_ALERT_WEBHOOK_TIMEOUT is the
    # fallback only when the primary is unset/empty
    # (reader: primary or legacy), so a raised legacy
    # value shadowed by a set primary never takes
    # effect and is never false-refused here. Reader
    # is loose float() spellings, inf/nan/garbage/
    # overflow-to-inf read the default; at-or-below
    # default only tightens. No echo.
    _raw = env.get("JARVIS_NOTIFY_TIMEOUT")
    _name = "JARVIS_NOTIFY_TIMEOUT"
    if not _raw:
        _raw = env.get("JARVIS_ALERT_WEBHOOK_TIMEOUT")
        _name = "JARVIS_ALERT_WEBHOOK_TIMEOUT"
    if _raw:
        try:
            _val = float(str(_raw).strip())
        except ValueError:
            _val = 5.0
        if 5.0 < _val != float("inf"):
            reasons.append(
                f"{_name} must not exceed the 5 default "
                "for cutover (ambient alert channel "
                "delivery timeout raised rides the "
                "cutover unpinned)")
    # Probe/identity timeout shadow env probed armed []
    # (next146): JARVIS_EMBEDDING_PROBE_TIMEOUT_SECONDS=10
    # (knowledge/embedding default 2.0, vector
    # timeout_or_default clamp [0.2,10]) stretches the
    # Ollama probe 5x on every knowledge check and
    # JARVIS_IDENTITY_TIMEOUT_SECONDS=60
    # (gateway/rate_limiter default 2.0, throttle
    # env_seconds canonical-decimal clamp [0.05,60])
    # stretches per-request identity parsing 30x;
    # ambient raise rides the cutover unpinned. Probe
    # reader is loose float() spellings, inf/nan/
    # garbage/overflow-to-inf read the default;
    # identity reader is canonical decimal only (strip
    # space/tab, <=32 chars, no sign-plus/leading-zero/
    # underscore/exponent/inf), shadow spellings read
    # the default; at-or-below default only tightens.
    # No echo.
    _raw = env.get("JARVIS_EMBEDDING_PROBE_TIMEOUT_SECONDS")
    if _raw is not None:
        try:
            _val = float(str(_raw).strip())
        except ValueError:
            _val = 2.0
        if 2.0 < _val != float("inf"):
            reasons.append(
                "JARVIS_EMBEDDING_PROBE_TIMEOUT_SECONDS must "
                "not exceed the 2 default for cutover "
                "(ambient embedding probe timeout raised "
                "rides the cutover unpinned)")
    _raw = env.get("JARVIS_IDENTITY_TIMEOUT_SECONDS")
    if _raw is not None:
        _text = str(_raw).strip(" \t")
        _body = _text[1:] if _text.startswith("-") else _text
        _int, _dot, _frac = _body.partition(".")
        if (len(_text) <= 32 and _int.isascii()
                and _int.isdigit()
                and (_int == "0" or not _int.startswith("0"))
                and (not _dot or (_frac.isascii()
                                  and _frac.isdigit()))):
            _val = float(_text)
            if _val > 2.0:
                reasons.append(
                    "JARVIS_IDENTITY_TIMEOUT_SECONDS must not "
                    "exceed the 2 default for cutover "
                    "(ambient identity timeout raised rides "
                    "the cutover unpinned)")
    port_raw = str(env.get("PORT") or "").strip()
    if not port_raw:
        reasons.append(
            "PORT env missing (gateway would default to "
            "8080, not the probed cutover port)")
    if port_raw:
        # int() accepts shadow spellings (+19052, 019052,
        # 19_052, fullwidth digits) that the gateway bind
        # judge rejects with SystemExit: gate-pre green,
        # then the new gateway refuses to start after the
        # resident is stopped. One canonical spelling only.
        canonical = port_raw.isascii() and port_raw.isdigit() \
            and len(port_raw) <= 5 \
            and not (len(port_raw) > 1
                     and port_raw.startswith("0"))
        if not canonical or int(port_raw) != port:
            reasons.append(
                "PORT env invalid or does not match the "
                "probed cutover port")
    # Port 0 once skipped the bind probe entirely: gate-pre
    # --port 0 passed without checking the cutover port.
    if not 1 <= port <= 65535:
        reasons.append(f"port {port} out of range")
    else:
        # An IPv6-only listener passed the IPv4-only probe:
        # preflight green, then the new gateway fails to bind
        # after the resident is stopped. Probe both loopbacks;
        # a family the host lacks is not "busy".
        for family, address in probe_addresses:
            with socket.socket(family) as sock:
                # Match uvicorn bind semantics: a just-stopped
                # resident leaves TIME_WAIT sockets; without
                # SO_REUSEADDR the probe false-reports busy for
                # ~60s and blocks cutover.
                sock.setsockopt(socket.SOL_SOCKET,
                                socket.SO_REUSEADDR, 1)
                try:
                    sock.bind((address, port))
                except OSError as exc:
                    if exc.errno in (98, 10048):  # EADDRINUSE
                        reasons.append(f"port {port} busy")
                        break
                    if exc.errno in (99, 10049):  # EADDRNOTAVAIL
                        reasons.append(
                            "HOST address not available on "
                            "this machine")
                        break
                    if exc.errno in (13, 10013):  # EACCES
                        reasons.append(
                            f"port {port} bind permission denied")
                        break
    free_mb = shutil.disk_usage(Path.home()).free // (1024 * 1024)
    if free_mb < min_free_mb:
        reasons.append(f"disk free {free_mb}MB < {min_free_mb}MB")
    return reasons


def assess_verify(root_status: int, root_bytes: int,
                  catalog_status: int) -> list[str]:
    """Post-cutover surface checks; empty list means pass.

    Health alone once passed while root 404'd (console not built)
    and Hughes could not click anything. Root must serve the
    workbench body; real-jobs catalog route must exist (200 when
    authed, 401 behind the human gate; 404 means route missing).
    """
    reasons: list[str] = []
    if root_status != 200:
        reasons.append(f"root status {root_status} != 200")
    elif root_bytes < 100_000:
        reasons.append(f"root body {root_bytes}B too small for workbench")
    if catalog_status not in (200, 401):
        reasons.append(f"catalog status {catalog_status} not in (200, 401)")
    return reasons


def assess_pin(actual_commit: str, expected_commit: str,
               requirements: Path, expected_sha256: str,
               python_version: tuple[int, ...] = sys.version_info[:3],
               required_python: tuple[int, int] = (3, 12),
               dirty_entries: list[str] | None = None,
               sparse_entries: list[str] | None = None,
               ignored_code_entries: list[str] | None = None,
               ) -> list[str]:
    """Fail-closed pin checks; empty list means pass.

    The executable checklist pins the CI-green head, requirements
    sha256 and Python 3.12, but nothing verified them: a wrong
    tree or drifted requirements would only surface after the
    resident switch. Verify before stopping anything.
    """
    reasons: list[str] = []
    actual = (actual_commit or "").strip()
    expected = (expected_commit or "").strip()
    if not expected:
        reasons.append("pin commit missing")
    elif not actual:
        reasons.append("actual commit missing")
    elif not _commit_matches(actual, expected):
        reasons.append(f"commit {actual} != pin {expected}")
    if not requirements.is_file():
        reasons.append(f"requirements missing: {requirements}")
    elif not (expected_sha256 or "").strip():
        reasons.append("requirements sha256 pin missing")
    elif not _sha_matches(sha256_file(requirements),
                          expected_sha256):
        reasons.append("requirements sha256 != pin")
    if tuple(python_version[:2]) != required_python:
        reasons.append(
            f"python {'.'.join(map(str, python_version[:3]))} "
            f"!= {required_python[0]}.{required_python[1]}")
    # The pin names HEAD, but the gateway runs the working tree:
    # uncommitted edits ride a green pin into the cutover.
    if dirty_entries:
        reasons.append(
            f"working tree dirty ({len(dirty_entries)} entries); "
            "pin covers HEAD only, not uncommitted code")
    if sparse_entries:
        reasons.append(
            f"sparse/hidden worktree ({len(sparse_entries)} "
            "skip-worktree/assume-unchanged files); pin tree "
            "is not verified on disk")
    if ignored_code_entries:
        reasons.append(
            f"ignored code rides the pin "
            f"({len(ignored_code_entries)} entries, e.g. "
            f"{ignored_code_entries[0]}); status cannot see it")
    return reasons


def assess_backup(archive: Path | None,
                  expected_sha256: str | None) -> list[str]:
    """Fail-closed backup verification; empty list means pass.

    Backup existed as a separate step outside the gate: a missing
    or corrupt archive would only surface during rollback, when
    it is too late. Verify existence, sha256 pin and tar
    readability (member names only, never contents) beforehand.
    """
    reasons: list[str] = []
    if archive is None:
        return ["backup archive missing"]
    if not archive.is_file():
        return [f"backup archive not a file: {archive}"]
    if not (expected_sha256 or "").strip():
        reasons.append("backup sha256 pin missing")
    elif not _sha_matches(sha256_file(archive),
                          expected_sha256):
        reasons.append("backup sha256 != pin")
    try:
        with tarfile.open(archive, "r:gz") as tar:
            members = tar.getmembers()
            if not members:
                reasons.append("backup archive empty")
            elif not any(m.isfile() for m in members):
                # Directory-only archive: member list non-empty
                # but rollback restores an empty data dir.
                reasons.append(
                    "backup archive has no file members (no data)")
            seen_names: set[str] = set()
            for member in members:
                if _member_key(member.name) in seen_names:
                    reasons.append(
                        f"backup duplicate member: {member.name}")
                seen_names.add(_member_key(member.name))
                # Gate-pre green must mean restorable: restore
                # refuses link/unsafe members, so an archive
                # carrying them is not a rollback archive.
                if member.issym() or member.islnk():
                    reasons.append(
                        f"backup link member refused: {member.name}")
                elif not (member.isfile() or member.isdir()):
                    reasons.append(
                        f"backup special member refused: {member.name}")
                if _member_unsafe(member):
                    reasons.append(
                        f"backup unsafe path member: {member.name}")
            for name in _member_conflicts(members):
                reasons.append(
                    f"backup parent-file conflict member: {name}")
            # Gate-pre green must mean rollback can land: the
            # uncompressed total was never compared to free
            # space here, so extract died ENOSPC mid-rollback
            # (restore checks its destination, but by then the
            # resident is already stopped).
            total = sum(m.size for m in members if m.isfile())
            try:
                free = shutil.disk_usage(Path.home()).free
            except OSError:
                reasons.append("free space check failed")
            else:
                if total > free:
                    reasons.append(
                        f"backup restore needs {total}B > "
                        f"free space {free}B")
            _verify_gzip_stream(archive)
    except Exception:
        reasons.append("backup archive unreadable")
    return reasons


def assess_gate_pre(actual_commit, expected_commit, requirements,
                    expected_sha256,
                    python_version=sys.version_info[:3],
                    modules=REQUIRED_MODULES, port=19052,
                    env=None, min_free_mb=1024,
                    backup_archive=None,
                    expected_backup_sha256=None,
                    dirty_entries=None, sparse_entries=None,
                    ignored_code_entries=None):
    """One pre-cutover gate: pin + preflight + backup, none skippable.

    The checks lived as separate commands; an operator could run
    pin, forget preflight or backup, and stop the resident on a
    venv missing pieces or with no verified rollback archive.
    Gate lists every stage's reasons prefixed, fail-closed:
    empty list is the only pass.
    """
    reasons = ["pin: " + r for r in assess_pin(
        actual_commit, expected_commit, requirements,
        expected_sha256, python_version,
        dirty_entries=dirty_entries,
        sparse_entries=sparse_entries,
        ignored_code_entries=ignored_code_entries)]
    reasons += ["preflight: " + r for r in assess_preflight(
        modules=modules, port=port, env=env,
        min_free_mb=min_free_mb)]
    reasons += ["backup: " + r for r in assess_backup(
        backup_archive, expected_backup_sha256)]
    return reasons


def assess_gate_post(health_status, payload, expected_commit,
                     root_status, root_bytes, catalog_status):
    """One post-cutover gate: health + verify, neither skippable.

    Health green with root 404 once left Hughes unable to click;
    checking only one surface is how that shipped. Empty list is
    the only pass, anything else is a rollback trigger.
    """
    reasons = ["health: " + r for r in assess_health(
        health_status, payload, expected_commit)]
    reasons += ["verify: " + r for r in assess_verify(
        root_status, root_bytes, catalog_status)]
    return reasons


def git_head(repo: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=30)
    except Exception:
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def _read_capped(response, cap: int) -> bytes:
    # Unbounded read(): a broken/huge gateway body OOMs the
    # gate instead of failing closed with a reason.
    chunks, total = [], 0
    while total <= cap:
        chunk = response.read(min(1024 * 1024, cap + 1 - total))
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks)


def fetch_verify(base_url: str, timeout: float = 30.0):
    base = base_url.rstrip("/")
    try:
        with urllib.request.urlopen(base + "/", timeout=timeout) as r:
            root_status, root_bytes = r.status, len(_read_capped(r, 64 * 1024 * 1024))
    except urllib.error.HTTPError as exc:
        # Report the real code (404 console-not-built), not a
        # fake 0: rollback reasons must name what happened.
        root_status, root_bytes = exc.code, 0
    except Exception:
        root_status, root_bytes = 0, 0
    try:
        with urllib.request.urlopen(
                base + "/v1/real-jobs/catalog", timeout=timeout) as r:
            catalog_status = r.status
    except urllib.error.HTTPError as exc:
        catalog_status = exc.code
    except Exception:
        catalog_status = 0
    return root_status, root_bytes, catalog_status


def fetch_health(base_url: str, timeout: float = 10.0):
    url = base_url.rstrip("/") + "/v1/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status, json.loads(
                _read_capped(response, 1024 * 1024).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # A 503 degraded gateway is not "status 0": rollback
        # reasons must name the real code (and payload if JSON).
        try:
            payload = json.loads(_read_capped(exc, 1024 * 1024).decode("utf-8"))
        except Exception:
            payload = {"error": "HTTPError"}
        return exc.code, payload if isinstance(payload, dict) \
            else {"error": "HTTPError"}
    except Exception as exc:  # fail-closed: unreachable = rollback
        return 0, {"error": type(exc).__name__}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    health = sub.add_parser("health")
    health.add_argument("--base-url", required=True)
    health.add_argument("--expected-commit")
    backup = sub.add_parser("backup")
    backup.add_argument("--source", required=True, type=Path)
    backup.add_argument("--archive", required=True, type=Path)
    restore = sub.add_parser("restore")
    restore.add_argument("--archive", required=True, type=Path)
    restore.add_argument("--destination", required=True, type=Path)
    restore.add_argument("--expected-sha256")
    preflight = sub.add_parser("preflight")
    preflight.add_argument("--port", type=int, default=19052)
    preflight.add_argument("--module", action="append", dest="modules")
    verify = sub.add_parser("verify")
    verify.add_argument("--base-url", required=True)
    pin = sub.add_parser("pin")
    pin.add_argument("--repo", required=True, type=Path)
    pin.add_argument("--expected-commit", required=True)
    pin.add_argument("--requirements", required=True, type=Path)
    pin.add_argument("--expected-sha256", required=True)
    gate_pre = sub.add_parser("gate-pre")
    gate_pre.add_argument("--repo", required=True, type=Path)
    gate_pre.add_argument("--expected-commit", required=True)
    gate_pre.add_argument("--requirements", required=True, type=Path)
    gate_pre.add_argument("--expected-sha256", required=True)
    gate_pre.add_argument("--backup-archive", required=True, type=Path)
    gate_pre.add_argument("--expected-backup-sha256", required=True)
    gate_pre.add_argument("--port", type=int, default=19052)
    gate_pre.add_argument("--module", action="append", dest="modules")
    gate_post = sub.add_parser("gate-post")
    gate_post.add_argument("--base-url", required=True)
    # The post gate without a pin passes any tree that serves;
    # the pin is the point of the gate.
    gate_post.add_argument("--expected-commit", required=True)
    args = parser.parse_args(argv)
    if args.command == "health":
        code, payload = fetch_health(args.base_url)
        reasons = assess_health(code, payload, args.expected_commit)
        print(json.dumps({"status": code, "payload": payload,
                          "rollback_reasons": reasons},
                         ensure_ascii=False))
        return 1 if reasons else 0
    if args.command == "verify":
        root_status, root_bytes, catalog_status = fetch_verify(
            args.base_url)
        reasons = assess_verify(root_status, root_bytes, catalog_status)
        print(json.dumps({"root_status": root_status,
                          "root_bytes": root_bytes,
                          "catalog_status": catalog_status,
                          "rollback_reasons": reasons},
                         ensure_ascii=False))
        return 1 if reasons else 0
    if args.command == "pin":
        reasons = assess_pin(
            actual_commit=git_head(args.repo),
            expected_commit=args.expected_commit,
            requirements=args.requirements,
            expected_sha256=args.expected_sha256,
            dirty_entries=_dirty_or_sentinel(args.repo),
            sparse_entries=_entries_or_sentinel(
                repo_skip_worktree_entries(args.repo)),
            ignored_code_entries=_entries_or_sentinel(
                repo_ignored_code_entries(args.repo)))
        print(json.dumps({"pin_reasons": reasons},
                         ensure_ascii=False))
        return 1 if reasons else 0
    if args.command == "gate-pre":
        reasons = assess_gate_pre(
            actual_commit=git_head(args.repo),
            expected_commit=args.expected_commit,
            requirements=args.requirements,
            expected_sha256=args.expected_sha256,
            modules=effective_modules(args.modules),
            port=args.port,
            backup_archive=args.backup_archive,
            expected_backup_sha256=args.expected_backup_sha256,
            dirty_entries=_dirty_or_sentinel(args.repo),
            sparse_entries=_entries_or_sentinel(
                repo_skip_worktree_entries(args.repo)),
            ignored_code_entries=_entries_or_sentinel(
                repo_ignored_code_entries(args.repo)))
        print(json.dumps({"gate_pre_reasons": reasons},
                         ensure_ascii=False))
        return 1 if reasons else 0
    if args.command == "gate-post":
        code, payload = fetch_health(args.base_url)
        root_status, root_bytes, catalog_status = fetch_verify(
            args.base_url)
        reasons = assess_gate_post(
            code, payload, args.expected_commit,
            root_status, root_bytes, catalog_status)
        print(json.dumps({"health_status": code,
                          "root_status": root_status,
                          "root_bytes": root_bytes,
                          "catalog_status": catalog_status,
                          "rollback_reasons": reasons},
                         ensure_ascii=False))
        return 1 if reasons else 0
    if args.command == "preflight":
        reasons = assess_preflight(
            modules=effective_modules(args.modules),
            port=args.port)
        print(json.dumps({"preflight_reasons": reasons},
                         ensure_ascii=False))
        return 1 if reasons else 0
    if args.command == "backup":
        print(create_backup(args.source, args.archive))
        return 0
    restore_backup(args.archive, args.destination, args.expected_sha256)
    print("restored")
    return 0


if __name__ == "__main__":
    sys.exit(main())
