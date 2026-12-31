"""Mutex shape judging — sole authority for mutex keys/stems/lock objects.

A mutex keyed by garbage either crashes (unhashable), silently shares one
lock across principals (empty/None/bool==1), or splits one identity into
two locks (whitespace spellings) — all exclusion failures. Judged here,
delegating text/root shapes to lock_value.
"""
from __future__ import annotations

import hashlib
import os
import posixpath
import re
import threading
import unicodedata
from pathlib import Path
from typing import Any, Optional

from .lock_value import lock_root_or_none

__all__ = [
    "mutex_key_or_none", "mutex_stem_or_none", "mutex_name_stem",
    "mutex_root_or_none", "is_real_lock", "clean_key_part",
    "mutex_path_key_or_none", "mutex_instance_digest",
]

_STEM = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,127}$")
_LOCK_TYPES = (type(threading.Lock()), type(threading.RLock()))


def _secret_shaped(text: str) -> bool:
    """Exact/split/encoded secret (distill authority judges all).

    mutex-check-d: a quoted-printable secret (``=73k-...``)
    rode verbatim into the lease lock filename and the session
    composite key while entity/percent spellings refused; the
    distill secret authority already judges QP/decoded copies,
    delegate instead of carrying a narrower copy here.
    """
    from .distill_value import secret_shaped

    return secret_shaped(text)


# Variant punctuation spellings of the ASCII separators lock
# identities are built from (mutex-check-d): ideographic dot,
# unicode hyphen/minus, ratio/modifier colon and middle dots
# minted a second lock/lease/session beside the ASCII spelling
# (semaphore/pool scope folds already read them as one).
_VARIANT_PUNCT = str.maketrans({
    "\u3002": ".", "\uff61": ".", "\u00b7": ".", "\u30fb": ".",
    "\u2010": "-", "\u2011": "-", "\u2212": "-",
    "\u2236": ":", "\ua789": ":",
})


def _fold_variants(text: str) -> str:
    return text.translate(_VARIANT_PUNCT)


def _entity_shaped(text: str) -> bool:
    """Named-entity identity spelling (grant authority judges).

    mutex-check-d: ``alice&ampbob`` / ``alice&copybob`` rode
    the lease name and session key beside bare ``alice`` while
    every identity face refused them; bare ``AT&T`` prose keeps.
    """
    from .grant_value import _named_entity_shadow

    return _named_entity_shadow(text)


def _shadow_shaped(text: str) -> bool:
    from .approval_value import _invisible
    from .grant_value import _encoded_shadow, _leading_mark, _shadow_glyph

    return (_invisible(text) or _shadow_glyph(text)
            or _leading_mark(text) or _encoded_shadow(text))


def mutex_key_or_none(value: Any) -> Optional[str]:
    """Keyed-lock identity, judged by the grant identity authority.

    mutex-check-c: fullwidth/human: spellings split one bot/run/
    principal into two locks (exclusion silently off), while
    namespace/ADS/percent-encoded/shadow/secret spellings rode as
    second identities beside the bare name.  The grant authority
    already folds/refuses every one of those shapes; edge
    punctuation and double dots are label shadows on top.
    Overlong keys are rejected, never truncated: truncation made
    two distinct long ids sharing a prefix collide on one lock.
    """
    from .grant_value import grant_id_or_none

    # Fold variant punctuation BEFORE grant judgement so a
    # ratio-colon namespace (``agent∶alice``) cannot smuggle
    # past the reserved-namespace refusal, while ``human∶alice``
    # and ``alice。bob`` read the one ASCII identity.
    if type(value) is str:
        value = _fold_variants(value)
    judged = grant_id_or_none(value)
    if judged is None or ".." in judged:
        return None
    if not (judged[0].isalnum() or judged[0] == "_") \
            or not (judged[-1].isalnum() or judged[-1] == "_"):
        return None
    return judged


def mutex_stem_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not _STEM.match(value):
        return None
    if ".." in value or value.endswith("."):
        return None
    if value.split(".")[0].upper() in _WINDOWS_RESERVED:
        return None
    # A secret-shaped stem rides verbatim into the lock filename.
    if _secret_shaped(value):
        return None
    return value


def mutex_name_stem(name: Any) -> Optional[str]:
    """Lease name -> filename stem; digest always survives truncation.

    mutex-check-c: a secret-shaped lease name rode verbatim into
    the lock filename, and a fullwidth spelling minted a second
    lock file for the same lease.  Secret/shadow names refuse;
    the name folds NFKC before digesting, one identity one stem.
    """
    if type(name) is not str or len(name) > 4096 or not name.strip():
        return None
    # One lease, one stem: variant punctuation, padding and
    # repeated whitespace spellings folded before digesting
    # (mutex-check-d); QP/entity secret and entity identity
    # spellings refuse instead of riding the lock filename.
    name = " ".join(_fold_variants(
        unicodedata.normalize("NFKC", name)).split())
    if not name:
        return None
    if _secret_shaped(name) or _shadow_shaped(name) \
            or _entity_shaped(name):
        return None
    try:
        digest = hashlib.sha1(
            name.encode("utf-8"), usedforsecurity=False).hexdigest()[:10]
    except UnicodeEncodeError:
        return None
    out = "".join(ch if (ch.isalnum() or ch in "-_.") else "_" for ch in name)
    out = out.strip(" .") or "default"
    stem = f"{out[:100]}-{digest}"
    if stem.split("-")[0].upper() in _WINDOWS_RESERVED:
        stem = f"_{stem}"
    return stem


_WINDOWS_RESERVED = frozenset(
    ["CON", "PRN", "AUX", "NUL"]
    + [f"COM{i}" for i in range(1, 10)]
    + [f"LPT{i}" for i in range(1, 10)])


def mutex_root_or_none(value: Any):
    return lock_root_or_none(value)


def is_real_lock(value: Any) -> bool:
    return type(value) in _LOCK_TYPES


def clean_key_part(value: Any) -> Optional[str]:
    """Composite-key part: judged text, separator never rides in.

    mutex-check-c: NUL was stripped, merging ``a\\x00b`` with
    ``ab`` and letting a session id forge the owner segment;
    shadow/encoded/secret spellings split one session into two
    histories or rode the stored key.  Fullwidth folds to the
    one spelling; garbage refuses (callers fail closed).
    """
    if type(value) is not str or len(value) > 1024 or "\x00" in value:
        return None
    judged = " ".join(_fold_variants(
        unicodedata.normalize("NFKC", value)).split())
    if not judged:
        # An absent part is garbage (mutex-check-c): callers
        # fail closed on falsy either way, and "" minted a
        # bare-separator composite key segment.
        return None
    if _secret_shaped(judged) or _shadow_shaped(judged) \
            or _entity_shaped(judged):
        return None
    return judged


def mutex_path_key_or_none(value: Any) -> Optional[str]:
    """File-lock identity: one canonical path spelling per file.

    mutex-check-c: ``/tmp/x/a.txt`` and ``/tmp/x/./a.txt`` (and
    relative vs absolute spellings) took different write locks,
    so two writers overwrote each other; overlong paths were
    truncated into collisions.  Canonical absolute normpath,
    normcase for the host filesystem, bounded, never truncated.
    """
    if type(value) is not str or len(value) > 4096 \
            or "\x00" in value:
        return None
    # Only OWS padding folds (mutex-check-d): strip() also ate
    # NBSP/ideographic-space edges, merging a distinct
    # whitespace-edged file into the plain file's write lock.
    stripped = value.strip(" \t")
    if not stripped:
        return None
    try:
        canonical = os.path.abspath(os.path.expanduser(stripped))
    except (OSError, ValueError):
        return None
    return os.path.normcase(canonical)


def mutex_instance_digest(value: Any) -> Optional[str]:
    """Single-instance mutex digest for a data directory.

    mutex-check-c: ``C:\\Users\\Alice\\Data``, the forward-slash
    and trailing-slash spellings each minted a different named
    mutex, so two desktop shells drove one data directory; a
    garbage directory digested its repr (address included).
    Separator/dot/case spellings are one directory, one digest;
    garbage refuses instead of minting a mutex.
    """
    if isinstance(value, Path) and type(value).__module__ == "pathlib":
        text = str(value)
    elif type(value) is str:
        text = value
    else:
        return None
    # Only OWS padding folds: an NBSP-edged directory is a
    # different directory (mutex-check-d).  Fullwidth separator
    # / colon spellings and ideographic dot segments are the
    # same Windows data directory, one digest.
    text = text.strip(" \t").replace("\\", "/") \
        .replace("\uff3c", "/").replace("\uff0f", "/") \
        .replace("\uff1a", ":")
    if (not text or len(text) > 4096 or "\x00" in text
            or any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)):
        return None
    text = text.replace("/\u3002/", "/./").replace("/\uff61/", "/./")
    if text.endswith(("/\u3002", "/\uff61")):
        text = text[:-1] + "."
    if text.startswith(("\u3002/", "\uff61/")):
        text = "./" + text[2:]
    canonical = posixpath.normpath(text).casefold()
    return hashlib.sha1(
        canonical.encode("utf-8"), usedforsecurity=False).hexdigest()[:12]
