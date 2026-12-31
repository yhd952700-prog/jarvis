"""Installer-gate shape judging sole authority (installer-check).

The installer residual surfaces trusted their inputs as-is: PS1 stamp
values (rebuild/packaging head, built-at) were substituted into a
double-quoted PowerShell literal unjudged, so a crafted head broke out
of the string and ran as installer code; a multiline/duplicate
APP_VERSION injected NSIS commands; the upgrade trust anchor accepted
credential-bearing/fragment manifest URLs, empty hosts and non-key
public keys; the backup root accepted ``D:\\..`` and system dirs;
signing output could overwrite the private key itself, a failed sign
deleted a pre-existing output file, TSA credentials rode into the
record, verify accepted any output merely containing the ok phrase,
and garbage env shapes crashed with container reprs; the payload
hygiene gate was case-sensitive on a Windows target (DATA/,
Auth_Secrets.json, DEVELOPMENT.YAML all passed), missed .env.local /
id_rsa, let symlinks and FIFOs through, trusted a prune manifest with
``enabled="false"``/bare-string paths, read secret-scan files whole,
and pointed its licenses gate at repo-root/licenses (absent) instead
of packaging/licenses, so it never ran.  Everything here is
exact-type, bounded and fail-closed.  Stdlib only: these gates run
before the release venv exists.
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, DOT_SEGMENTS

from src.common.policy_value import WINDOWS_RESERVED_STEMS_LOWER

import base64
import os
import binascii
import re
from datetime import date
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit

MAX_TEXT = 4096
MAX_SCAN_BYTES = 8 * 1024 * 1024
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_OUTPUT_CHARS = 4000
MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024

_VERSION_RE = re.compile(r"^\d{1,6}\.\d{1,6}\.\d{1,6}$")
_HEAD_RE = re.compile(r"^[0-9a-f]{7,64}$")
_BUILT_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_BACKUP_ROOT_RE = re.compile(r"^([A-Za-z]):\\(.+)$")
_SYSTEM_DIRS = {
    "windows", "program files", "program files (x86)", "programdata",
    "system volume information", "$recycle.bin", "recovery",
}


def exact_text(value: Any, limit: int = MAX_TEXT) -> Optional[str]:
    if type(limit) is not int:
        return None
    if type(value) is not str or len(value) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def judged_version(value: Any) -> Optional[str]:
    text = exact_text(value, 32)
    return text if text and _VERSION_RE.match(text) else None


def judged_head(value: Any) -> Optional[str]:
    text = exact_text(value, 64)
    return text if text and _HEAD_RE.match(text) else None


def judged_built_at(value: Any) -> Optional[str]:
    text = exact_text(value, 10)
    if not text or not _BUILT_AT_RE.match(text):
        return None
    try:
        date.fromisoformat(text)
    except ValueError:
        return None
    return text


def judged_public_key(value: Any) -> Optional[str]:
    """Ed25519 public key: canonical base64 of exactly 32 bytes."""
    text = exact_text(value, 128)
    if not text:
        return None
    try:
        from src.common.base64_codec import b64_decode
        raw = b64_decode(text)
    except (binascii.Error, ValueError):
        return None
    if len(raw) != 32 or base64.b64encode(raw).decode() != text:
        return None
    return text


def judged_https_url(value: Any) -> Optional[str]:
    text = exact_text(value, 2048)
    if not text or any(ch.isspace() or ch in "\"'`$;" for ch in text):
        return None
    try:
        parts = urlsplit(text)
        _ = parts.port
    except ValueError:
        return None
    if parts.scheme != "https" or not parts.hostname:
        return None
    if parts.username or parts.password or parts.fragment:
        return None
    return text


def judged_tsa_url(value: Any) -> Optional[str]:
    """TSA endpoint: http(s), real host, no credentials/fragment."""
    text = exact_text(value, 2048)
    if not text or any(ch.isspace() or ch in "\"'`$;" for ch in text):
        return None
    try:
        parts = urlsplit(text)
        _ = parts.port
    except ValueError:
        return None
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname:
        return None
    if parts.username or parts.password or parts.fragment:
        return None
    return text


def judged_backup_root(value: Any) -> Optional[str]:
    text = exact_text(value, 512)
    if not text or any(ch in text for ch in "\"'`$%"):
        return None
    match = _BACKUP_ROOT_RE.match(text)
    if not match:
        return None
    segments = [seg for seg in match.group(2).split("\\") if seg]
    if not segments:
        return None
    if any(seg in DOT_SEGMENTS or seg != seg.strip() or seg.endswith(".")
           for seg in segments):
        return None
    if segments[0].lower() in _SYSTEM_DIRS:
        return None
    return text


def env_text(env: Any, name: str) -> Optional[str]:
    """Exact env value or None when absent; garbage reads as '' sentinel
    via the caller distinguishing presence.  Returns None if absent or
    not exact text."""
    if type(name) is not str:
        return None
    if type(env) is dict:
        # unbound get: evil dict subclasses must not run hooks
        value = dict.get(env, name)
    elif type(env) is type(os.environ):
        value = os.environ.get(name) if env is os.environ else env.get(name)
    else:
        return None
    return exact_text(value, MAX_TEXT)


def bounded_output(value: Any) -> str:
    if type(value) is not str:
        return ""
    return value[:MAX_OUTPUT_CHARS]


def verify_ok(output: Any) -> bool:
    """Only an exact ok line counts, never a substring of a failure."""
    if type(output) is not str or len(output) > 1024 * 1024:
        return False
    return any(line.strip() == "Signature verification: ok"
               for line in output.splitlines())


def same_path(a: Any, b: Any) -> bool:
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        return Path(a).resolve() == Path(b).resolve()
    except (OSError, RuntimeError, ValueError, TypeError):
        return True  # unjudgeable: treat as collision, fail closed


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_ARCHIVE_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+\-]{0,254}$")
_WINDOWS_DEVICE_STEMS = WINDOWS_RESERVED_STEMS_LOWER


def judged_sha256(value: Any) -> Optional[str]:
    """Pinned sha256: canonical lowercase hex only, never echoed raw."""
    text = exact_text(value, 64)
    return text if text and _SHA256_RE.match(text) else None


def judged_archive_file(value: Any) -> Optional[str]:
    """Archive name: one plain segment, no traversal/ADS/device alias.

    The fetch scripts join this onto the staging dir and the source
    URL, so separators, ``..``, drive/ADS colons, trailing dots and
    Windows device stems would write outside staging on the target.
    """
    text = exact_text(value, 255)
    if not text or not _ARCHIVE_FILE_RE.match(text):
        return None
    if ".." in text or text.endswith("."):
        return None
    if text.split(".", 1)[0].lower() in _WINDOWS_DEVICE_STEMS:
        return None
    return text


def judged_fetch_entry(manifest: Any, platform_key: Any) -> Optional[dict]:
    """Judge a fetch manifest entry; returns {url, file, sha256} or None.

    Manifest/archive garbage (non-dict, missing keys, unjudged source
    or sha) reads None so callers refuse with one readable message
    instead of crashing or echoing raw manifest values.
    """
    if type(manifest) is not dict or type(platform_key) is not str:
        return None
    archives = dict.get(manifest, "archives")
    if type(archives) is not dict:
        return None
    archive = dict.get(archives, platform_key)
    if type(archive) is not dict:
        return None
    source = judged_https_url(dict.get(manifest, "source"))
    file = judged_archive_file(dict.get(archive, "file"))
    sha256 = judged_sha256(dict.get(archive, "sha256"))
    if source is None or file is None or sha256 is None:
        return None
    if not source.endswith("/"):
        return None
    return {"url": source + file, "file": file, "sha256": sha256}


def read_bounded(response: Any, cap: int = MAX_DOWNLOAD_BYTES) -> Optional[bytes]:
    """Chunked download read with a hard cap; None when over cap.

    ``response.read()`` unbounded lets a hostile/redirected endpoint
    exhaust build-machine memory before the sha gate ever runs.
    """
    chunks = []
    total = 0
    while True:
        chunk = response.read(1024 * 1024)
        if not chunk:
            break
        if type(chunk) is not bytes:
            return None
        total += len(chunk)
        if total > cap:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


def judged_final_url(response: Any) -> Optional[str]:
    """Post-redirect URL must still be judged https (no downgrade)."""
    geturl = getattr(response, "geturl", None)
    if geturl is None:
        return None
    try:
        return judged_https_url(geturl())
    except Exception:
        return None
