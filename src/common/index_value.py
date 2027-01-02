"""Index record shape sole authority (index-check 20261226, -b/-c/-d 20261227).

Covers artifact write-observation index records and scoped
full-text index documents/meta. Tokenisation stays in
search_tokens, chunk/vector shapes stay in chunk_value /
vector_value, path containment stays in ai.workspace.
Garbage is never str()-ified into a valid identity, and a
legacy bad row never poisons the whole index read.
"""
from __future__ import annotations

from src.common.policy_value import WINDOWS_RESERVED_STEMS, JOINER_CHARS
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import CONTROL_FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import PATH_TYPE_NAMES

import math
import re
import unicodedata
from itertools import islice
from typing import Any, Dict, List, Optional

MAX_ID = 512
MAX_DOC_ID = 1024
MAX_TASK_NAME = 1000
MAX_SOURCE = 64
MAX_PATH_KEY = 4096
MAX_VERSION = 1_000_000_000
MAX_SEQ = 2**63 - 1
MAX_LIMIT = 1000
MAX_TITLE = 10_000
MAX_BODY = 2_000_000
MAX_META_KEY = 64
MAX_META_TEXT = 512
MAX_DOCS = 1_000_000
MAX_FINGERPRINT_PARTS = 10_000
MAX_FINGERPRINT_TEXT = 100_000
MAX_META_ENTRIES = 64
MAX_FINGERPRINT = 512
MAX_QUERY = 10_000
MAX_FINGERPRINT_TOTAL = 1_000_000
MAX_DOCS_TOTAL_TEXT = 256_000_000
MAX_SCHEMA = 10_000
MAX_META_FLOAT = 1e12
MAX_HIT_SCORE = 1e9

_SOURCE_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_META_KEY_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")
RESERVED_META_KEYS = frozenset({"schema", "scope_id", "fingerprint"})
_DOS_RESERVED = WINDOWS_RESERVED_STEMS


_FORMAT_KEEP = frozenset(JOINER_CHARS)


_UNSAFE_CHAR_CACHE: dict = {}


def _unsafe_char(text: str, index: int) -> bool:
    char = text[index]
    code = ord(char)
    # Per-char verdict memo (database-8290c5d42630): the
    # category scan repeats for every character of every
    # document body in a cold rebuild, while real text reuses
    # a small alphabet. The verdict is a pure function of the
    # char except variation selectors, whose verdict depends
    # on neighbours -- those are never memoised. Bounded.
    if not (0xFE00 <= code <= 0xFE0F
            or 0xE0100 <= code <= 0xE01EF):
        cached = _UNSAFE_CHAR_CACHE.get(char)
        if cached is not None:
            return cached
        verdict = _unsafe_char_uncached(char, code)
        if len(_UNSAFE_CHAR_CACHE) < 65536:
            _UNSAFE_CHAR_CACHE[char] = verdict
        return verdict
    return _unsafe_char_uncached(char, code, text, index)


def _unsafe_char_uncached(char: str, code: int,
                          text: str = "", index: int = 0) -> bool:
    if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF:
        return True
    # Noncharacters never name an identity (shadow spellings).
    if 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:
        return True
    if char == "\u034f":
        return True
    if unicodedata.category(char) in CONTROL_FORMAT_SEPARATOR_CATEGORIES \
            and char not in _FORMAT_KEEP:
        return True
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        neighbours = text[max(0, index - 1):index] \
            + text[index + 1:index + 2]
        if any(c.isascii() and c.isalnum() for c in neighbours):
            return True
    return False


_CONTROL_RE = None


def _control_re():
    global _CONTROL_RE
    if _CONTROL_RE is None:
        import regex

        # Unsafe set of _unsafe_char_uncached as one scan
        # (database-6b7a49c9c0c1): Cc/Cf/Zl/Zp minus the two
        # joiners, U+034F, noncharacters (FDD0-FDEF and every
        # plane xFFFE/xFFFF), surrogates. Equivalence checked
        # over every codepoint except variation selectors
        # (neighbour-dependent, never regex-judged below):
        # zero mismatches vs the per-char authority.
        nonchar = "".join(
            chr(plane * 0x10000 + 0xFFFE)
            + chr(plane * 0x10000 + 0xFFFF)
            for plane in range(17))
        # One scan: a variation-selector match before any
        # control match falls back to the neighbour scan; a
        # control match first is already the verdict.
        _CONTROL_RE = regex.compile(
            r"(?![\u200c\u200d])"
            r"[\p{Cc}\p{Cf}\p{Zl}\p{Zp}\u034f\ufdd0-\ufdef"
            r"\ud800-\udfff" + regex.escape(nonchar)
            + r"\ufe00-\ufe0f\U000e0100-\U000e01ef]")
    return _CONTROL_RE


def _has_control(value: str) -> bool:
    # Per-char Python scan of every document body was the
    # largest validated-docs term in the cold rebuild
    # (local 20k bodies 367ms; regex scan 92ms, same
    # verdict). Short strings and any variation selector
    # (neighbour-dependent verdict) keep the exact per-char
    # authority scan above.
    if len(value) >= 32:
        match = _control_re().search(value)
        if match is None:
            return False
        char = match.group()
        if not ("\ufe00" <= char <= "\ufe0f"
                or "\U000e0100" <= char <= "\U000e01ef"):
            return True
    return any(_unsafe_char(value, i) for i in range(len(value)))


def _secret_shaped(text: str) -> bool:
    # Canonical-decimal gate (database-8290c5d42630): a bare
    # decimal integer spelling (no leading zero, <=10 digits)
    # cannot be a secret shape -- the authority's bare-digit
    # shapes start at 11 digits (CN mobile 1[3-9]xxxxxxxxx,
    # 852+8 HK) and 13-19 digit Luhn bank cards; labelled
    # shapes need a label. Conversation doc_ids are exactly
    # str(seq), all unique, so the per-id authority scan
    # (~0.39ms/id local, memo never hits) was ~88% of the
    # residual tantivy cold rebuild (144619.1ms at 500k rows,
    # run 53317326507). Leading-zero spellings (0-prefixed
    # phone shape), >=11 digits, and every non-digit spelling
    # still take the full authority judgement below.
    if len(text) <= 10 and text.isascii() and text.isdigit() \
            and (len(text) == 1 or text[0] != "0"):
        return False
    from .session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    # Whitespace-split secret ("sk- <token>", NBSP variant)
    # compacts back to the plain secret; judge that spelling too.
    compact = "".join(ch for ch in text if not ch.isspace())
    return compact != text and secret_shaped_text(compact)


def _canonical(text: str) -> str:
    """One identity spelling: NFC, Zs folded to space, runs of
    space collapsed -- NFD/NBSP spellings are not shadow ids."""
    folded = unicodedata.normalize("NFC", text)
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in folded)
    return " ".join(part for part in folded.split(" ") if part)


def _has_substance(text: str) -> bool:
    """Visible base character present: pure combining marks or
    pure joiners are not an identity."""
    return any(
        unicodedata.category(ch)[0] in "LNSP" for ch in text)


def _judged_text(value: Any, max_len: int) -> Optional[str]:
    """Exact bounded identity text: raw length judged before
    strip (giant padding never scanned), secret-shaped and
    unsafe (bidi/zero-width/surrogate) never an identity."""
    if type(value) is not str or len(value) > max_len + 1024:
        return None
    text = _canonical(str.strip(value))
    if not text or len(text) > max_len or _has_control(text) \
            or not _has_substance(text) or _secret_shaped(text):
        return None
    return text


def identity_or_none(value: Any, *, max_len: int = MAX_ID) -> Optional[str]:
    if type(max_len) is not int or not 1 <= max_len <= MAX_PATH_KEY:
        return None
    return _judged_text(value, max_len)


def optional_identity_or_none(value: Any) -> Optional[str]:
    """None stays None; garbage also reads None (read surfaces)."""
    if value is None:
        return None
    return identity_or_none(value)


def require_optional_identity(value: Any, field: str) -> Optional[str]:
    """Write surfaces: garbage identity is refused, never bound."""
    if value is None:
        return None
    judged = identity_or_none(value)
    if judged is None:
        raise ValueError(f"{field} shape invalid")
    return judged


def task_name_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return _judged_text(value, MAX_TASK_NAME)


def require_optional_task_name(value: Any) -> Optional[str]:
    if value is None:
        return None
    judged = task_name_or_none(value)
    if judged is None:
        raise ValueError("task_name shape invalid")
    return judged


def source_or_none(value: Any) -> Optional[str]:
    text = _judged_text(value, MAX_SOURCE)
    if text is None or not _SOURCE_RE.match(text):
        return None
    return text


def require_source(value: Any) -> str:
    judged = source_or_none(value)
    if judged is None:
        raise ValueError("source shape invalid")
    return judged


def seq_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    if 0 <= value <= MAX_SEQ:
        return value
    return None


def require_optional_seq(value: Any, field: str) -> Optional[int]:
    if value is None:
        return None
    judged = seq_or_none(value)
    if judged is None:
        raise ValueError(f"{field} shape invalid")
    return judged


def version_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    if 1 <= value <= MAX_VERSION:
        return value
    return None


def sha256_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 64 + 1024:
        return None
    text = str.strip(value)
    return text.lower() if _SHA256_RE.match(text) else None


def size_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    if 0 <= value <= MAX_SEQ:
        return value
    return None


def path_key_or_none(value: Any) -> Optional[str]:
    """Workspace-relative posix path key; traversal never valid."""
    if type(value) is not str or len(value) > MAX_PATH_KEY + 1024:
        return None
    # NFC + Zs fold: NFD/NBSP spellings are one file, not shadows.
    text = unicodedata.normalize("NFC", str.strip(value))
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text)
    if not text or len(text) > MAX_PATH_KEY or _has_control(text) \
            or _secret_shaped(text):
        return None
    if "\\" in text or text.startswith("/") or ":" in text \
            or "%" in text or any(ch in '<>"|?*' for ch in text):
        return None
    parts = text.split("/")
    if any(part in EMPTY_DOT_SEGMENTS or part != part.strip()
           or part.endswith(".") or not _has_substance(part)
           or len(part.encode("utf-8")) > 255
           or part.split(".", 1)[0].strip().upper() in _DOS_RESERVED
           for part in parts):
        return None
    return text


def bounded_text_or_empty(value: Any, *, max_len: int = MAX_PATH_KEY) -> str:
    if type(max_len) is not int or not 1 <= max_len <= MAX_BODY:
        return ""
    if type(value) is not str or _has_control(value[:max_len + 1024]):
        return ""
    text = value[:max_len]
    return "" if _secret_shaped(text) else text


def scope_id_or_none(value: Any) -> Optional[str]:
    """Scope identity: exact string (legacy '' bucket kept),
    garbage types never repr-ified into a shared scope."""
    if type(value) is not str or len(value) > MAX_ID + 1024:
        return None
    if (type(value) is str and value == ""):
        return ""
    # Padded spellings fold to one scope: " alice" and "alice"
    # must never be two isolation buckets for the same owner.
    return _judged_text(value, MAX_ID)


def _doc_text(value: Any, field: str, max_len: int) -> str:
    if value is None:
        return ""
    if type(value) is not str:
        raise ValueError(f"{field} shape invalid")
    text = value[:max_len]
    # Title is presented; body is owner content (secret shape
    # kept) but neither may carry surrogates/bidi that crash
    # the encoder or spoof the presented title.  Newline/tab
    # stay legal in both.
    probe = text.replace("\n", " ").replace("\t", " ")
    if _has_control(probe):
        raise ValueError(f"{field} shape invalid")
    if field == "title":
        if _secret_shaped(text):
            raise ValueError(f"{field} shape invalid")
        text = unicodedata.normalize("NFC", text)
    return text


def validated_index_doc(doc: Any) -> Dict[str, str]:
    if type(doc) is not dict \
            or any(type(key) is not str for key in doc):
        raise ValueError("index document shape invalid")
    doc_raw = doc.get("doc_id")
    doc_id = identity_or_none(doc_raw, max_len=MAX_DOC_ID)
    if doc_id is None:
        raise ValueError("doc_id shape invalid")
    group_raw = doc.get("group_id")
    if group_raw is None or (type(group_raw) is str and group_raw == ""):
        group_id = doc_id
    elif type(group_raw) is str and group_raw == doc_raw:
        # Identical spelling, identical judgement: identity
        # judgement is a pure function of (value, max_len), so
        # re-judging the same string cannot change the verdict.
        # Conversation docs carry group_id == doc_id == seq for
        # every row; the duplicate secret-shaped delegated scan
        # was half the 500k-doc cold rebuild cost
        # (tantivy_build_ms=251122, run 53314108802).
        group_id = doc_id
    else:
        group_id = identity_or_none(group_raw, max_len=MAX_DOC_ID)
        if group_id is None:
            raise ValueError("group_id shape invalid")
    return {
        "doc_id": doc_id,
        "group_id": group_id,
        "title": _doc_text(doc.get("title"), "title", MAX_TITLE),
        "body": _doc_text(doc.get("body"), "body", MAX_BODY),
    }


def validated_index_docs(
    docs: Any, *, max_docs: int = MAX_DOCS
) -> List[Dict[str, str]]:
    """All docs judged before any index mutation; duplicate
    doc_id in one batch keeps the first, never double-hits.
    Iteration is bounded: an endless/evil iterable is refused
    neutrally, never hangs the rebuild or echoes its error."""
    if docs is None or type(docs) in (str, bytes, dict):
        raise ValueError("index documents shape invalid")
    if type(max_docs) is not int or not 0 <= max_docs <= MAX_DOCS:
        raise ValueError("index documents shape invalid")
    out: List[Dict[str, str]] = []
    seen = set()
    total_text = 0
    try:
        iterator = iter(docs)
    except Exception:
        raise ValueError("index documents shape invalid") from None
    count = 0
    while True:
        try:
            doc = next(iterator)
        except StopIteration:
            break
        except Exception:
            raise ValueError("index documents shape invalid") from None
        count += 1
        if count > max_docs:
            raise ValueError("index documents too many")
        judged = validated_index_doc(doc)
        total_text += len(judged["title"]) + len(judged["body"])
        if total_text > MAX_DOCS_TOTAL_TEXT:
            raise ValueError("index documents too large")
        if judged["doc_id"] in seen:
            continue
        seen.add(judged["doc_id"])
        out.append(judged)
    return out


def fingerprint_bytes(parts: Any) -> bytes:
    """Length-prefixed typed encoding: ['a|b','c'] and
    ['a','b|c'] must never collide into a stale fingerprint."""
    if parts is None or type(parts) in (str, bytes, dict):
        raise ValueError("fingerprint parts shape invalid")
    try:
        iterator = iter(parts)
    except Exception:
        raise ValueError("fingerprint parts shape invalid") from None
    chunks: List[bytes] = []
    count = 0
    total = 0
    while True:
        try:
            part = next(iterator)
        except StopIteration:
            break
        except Exception:
            raise ValueError("fingerprint parts shape invalid") from None
        count += 1
        if count > MAX_FINGERPRINT_PARTS:
            raise ValueError("fingerprint parts too many")
        if part is None:
            tag, raw = b"n", b""
        elif type(part) is bool:
            tag, raw = b"b", b"1" if part else b"0"
        elif type(part) is int:
            if abs(part) > MAX_SEQ:
                raise ValueError("fingerprint part shape invalid")
            tag, raw = b"i", str(part).encode("ascii")
        elif type(part) is float:
            if not math.isfinite(part):
                raise ValueError("fingerprint part not finite")
            tag, raw = b"f", repr(part + 0.0).encode("ascii")
        elif type(part) is str:
            if len(part) > MAX_FINGERPRINT_TEXT or _has_control(part) \
                    or _secret_shaped(part):
                raise ValueError("fingerprint part shape invalid")
            tag, raw = b"s", unicodedata.normalize(
                "NFC", part).encode("utf-8")
        else:
            raise ValueError("fingerprint part shape invalid")
        total += len(raw) + 16
        if total > MAX_FINGERPRINT_TOTAL:
            raise ValueError("fingerprint parts too large")
        chunks.append(tag + str(len(raw)).encode("ascii") + b":" + raw)
    return b"|".join(chunks)


def meta_extra_or_empty(
    extra: Any, *, allow_documents: bool = False
) -> Dict[str, Any]:
    """Caller meta can never spoof schema/scope/fingerprint,
    carry secret-named/secret-shaped values into the meta file,
    or grow unbounded.  ``documents`` (when allowed) is only a
    judged non-negative count, never a false-string."""
    if extra is None:
        return {}
    if type(extra) is not dict:
        raise ValueError("index meta shape invalid")
    from .redaction import _is_secret_key, contains_secret

    out: Dict[str, Any] = {}
    for key, value in islice(extra.items(), MAX_META_ENTRIES):
        if type(key) is not str or len(key) > MAX_META_KEY:
            continue
        if not _META_KEY_RE.match(key):
            continue
        if key.lower() in RESERVED_META_KEYS or _is_secret_key(key):
            continue
        if key == "documents":
            if allow_documents is True and type(value) is int \
                    and 0 <= value <= MAX_DOCS:
                out[key] = value
            continue
        if value is None or type(value) is bool:
            out[key] = value
        elif type(value) is int and abs(value) <= MAX_SEQ:
            # Count/seq facts never negative (false watermark).
            if value < 0 and (key.endswith(("_seq", "_count"))
                              or key.startswith("watermark")):
                continue
            out[key] = value
        elif type(value) is float and math.isfinite(value) \
                and abs(value) <= MAX_META_FLOAT:
            out[key] = value + 0.0
        elif type(value) is str and len(value) <= MAX_META_TEXT \
                and not _has_control(value) \
                and not contains_secret(value) \
                and not _secret_shaped(value):
            out[key] = value
    return out


def fingerprint_text_or_none(value: Any) -> Optional[str]:
    """Stored fingerprint token: exact bounded text, no
    whitespace/control/secret shape riding into the meta file."""
    if type(value) is not str or not value:
        return None
    if len(value) > MAX_FINGERPRINT or _has_control(value):
        return None
    if any(ch.isspace() for ch in value):
        return None
    from .redaction import contains_secret

    if contains_secret(value):
        return None
    return value


def judged_index_meta(data: Any, scope_id: Any = None) -> Dict[str, Any]:
    """Meta-file presentation: allowlist only.  A tampered meta
    (duplicate keys are refused by the strict parser upstream)
    never rides secret/unknown keys or false-string counts into
    callers that trust ``documents``/``watermark_seq``."""
    if type(data) is not dict:
        return {}
    # Exact-str keys only: an evil key eq hook never runs on get.
    data = {key: value for key, value in islice(data.items(), 10000)
            if type(key) is str}
    out = meta_extra_or_empty(data, allow_documents=True)
    schema = data.get("schema")
    if type(schema) is int and 0 <= schema <= MAX_SCHEMA:
        out["schema"] = schema
    judged_scope = scope_id_or_none(data.get("scope_id"))
    if judged_scope is not None and (
            scope_id is None or judged_scope == scope_id):
        out["scope_id"] = judged_scope
    fingerprint = fingerprint_text_or_none(data.get("fingerprint"))
    if fingerprint is not None:
        out["fingerprint"] = fingerprint
    return out


def recorded_at_or_empty(value: Any) -> str:
    """Legacy recorded_at presentation: ISO-shaped only, a
    secret-shaped or garbage stamp reads empty, never rides."""
    if type(value) is not str or len(value) > 64:
        return ""
    match = re.match(
        r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})"
        r"(?::(\d{2}))?(?:\.\d{1,6})?"
        r"(?:Z|([+-])(\d{2}):?(\d{2}))?)?$",
        value)
    if not match:
        return ""
    from datetime import datetime, timedelta, timezone

    groups = match.groups()
    parts = [int(g) if g else 0 for g in groups[:6]]
    if not 2000 <= parts[0] <= 2100:
        return ""
    offset = timedelta(0)
    if groups[6]:
        off_h, off_m = int(groups[7]), int(groups[8])
        if off_h > 14 or off_m > 59 or (off_h == 14 and off_m):
            return ""
        offset = timedelta(hours=off_h, minutes=off_m)
        if groups[6] == "-":
            offset = -offset
    try:
        stamp = datetime(parts[0], parts[1], parts[2],
                         parts[3], parts[4], parts[5],
                         tzinfo=timezone.utc) - offset
    except ValueError:
        return ""
    # Future stamps never present as a real recording time
    # (300s clock-skew tolerance, same as other value judges).
    if stamp > datetime.now(timezone.utc) + timedelta(seconds=300):
        return ""
    return value


def query_text_or_none(value: Any) -> Optional[str]:
    """Search query: exact bounded text; evil/huge reads empty."""
    if type(value) is not str or len(value) > MAX_QUERY:
        return None
    if _has_control(value) or _secret_shaped(value):
        return None
    text = _canonical(value)
    return text or None


def clamped_limit_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return max(1, min(MAX_LIMIT, value))


def fulltext_hit_or_none(scopes: Any, doc_ids: Any, scope_id: Any,
                         score: Any):
    """One tantivy hit judged against its isolation scope.

    A hit with NO scope_id used to pass the recheck (``if scopes
    and mismatch``), so a ghost/cross-scope row entered results
    and inflated the count.  Only an exact single scope equal to
    this index, an exact bounded doc_id and a finite score pass.
    """
    # Legacy '' bucket is a real isolation scope (scope_id_or_none
    # keeps it); rejecting it filtered every legacy hit and the
    # knowledge search fell back to LIKE (ci28). Exact single
    # scope equality below is the isolation check.
    if type(scope_id) is not str or len(scope_id) > MAX_ID:
        return None
    if type(scopes) not in (list, tuple) or len(scopes) != 1:
        return None
    if type(scopes[0]) is not str or scopes[0] != scope_id:
        return None
    if type(doc_ids) not in (list, tuple) or len(doc_ids) != 1:
        return None
    doc_id = identity_or_none(doc_ids[0], max_len=MAX_DOC_ID)
    if doc_id is None or doc_id != doc_ids[0]:
        return None
    if type(score) is int:
        if not 0 <= score <= MAX_HIT_SCORE:
            return None
        return doc_id, float(score)
    if type(score) is not float or not math.isfinite(score) \
            or not 0 <= score <= MAX_HIT_SCORE:
        return None
    return doc_id, score + 0.0


def path_text_or_none(value: Any) -> Optional[str]:
    """Filesystem path text: exact str or a real pathlib path;
    an evil PathLike (even module-spoofed) never redirects."""
    if type(value) is str:
        text = value
    elif type(value).__name__ in PATH_TYPE_NAMES \
            and type(value).__module__ == "pathlib":
        from pathlib import Path, PosixPath, WindowsPath

        if type(value) not in (Path, PosixPath, WindowsPath):
            return None
        text = str(value)
    else:
        return None
    if type(text) is not str or not text or len(text) > MAX_PATH_KEY:
        return None
    if _has_control(text):
        return None
    return text


# --- XERJ audit 20261229: local-index claim judgement ---
# XERJ (Apache-2.0 public engine; release binaries bundle
# proprietary Query-1/1.5 model crates and differ from the
# public source) autoindexes a folder into one local binary
# with memory namespaces. Jarvis sole authority for when an
# index may wear the "indexed locally" claim: scope is
# owner-specified, the data dir never sits inside the indexed
# source (no indexing itself), the memory namespace is bound
# to Space+user, the embedder is local (a neural embedder
# download needs owner consent with size shown, a remote
# embedder is egress), auth-disabled never wears the clean
# claim and exposed beyond loopback refuses outright, and a
# release binary that is not the public source is never
# authority. Garbage reads None and never claims indexed.


INDEX_EMBEDDERS = frozenset(
    {"lexical_local", "neural_local", "remote"})
INDEX_SOURCES = frozenset({"public_source", "release_binary"})


def judged_local_index_claim(owner_scoped: Any,
                             data_dir_separate: Any,
                             namespace_bound: Any,
                             embedder: Any,
                             embedder_download_consented: Any,
                             auth_disabled: Any,
                             loopback_only: Any,
                             source: Any) -> Optional[str]:
    if type(embedder) is not str or embedder not in INDEX_EMBEDDERS \
            or type(source) is not str or source not in INDEX_SOURCES:
        return None
    for value in (owner_scoped, data_dir_separate,
                  namespace_bound, embedder_download_consented,
                  auth_disabled, loopback_only):
        if type(value) is not bool:
            return None
    if source == "release_binary":
        return "refuse_release_binary_not_public_source"
    if not owner_scoped:
        return "refuse_unscoped_index"
    if not data_dir_separate:
        return "refuse_data_dir_inside_source"
    if not namespace_bound:
        return "refuse_namespace_unbound"
    if embedder == "remote":
        return "refuse_remote_embedder"
    if embedder == "neural_local" \
            and not embedder_download_consented:
        return "refuse_embedder_download_unconsented"
    if auth_disabled and not loopback_only:
        return "refuse_insecure_exposed"
    if auth_disabled:
        return "indexed_local_insecure_loopback"
    return "indexed_local"


def local_index_may_claim(owner_scoped: Any,
                          data_dir_separate: Any,
                          namespace_bound: Any,
                          embedder: Any,
                          embedder_download_consented: Any,
                          auth_disabled: Any,
                          loopback_only: Any,
                          source: Any) -> bool:
    return judged_local_index_claim(
        owner_scoped, data_dir_separate, namespace_bound,
        embedder, embedder_download_consented, auth_disabled,
        loopback_only, source) == "indexed_local"


# --- CodeGraph audit 20261229: code-graph index judgement ---
# colbymchenry/codegraph (MIT): tree-sitter AST extraction into
# per-project local SQLite (FTS5), MCP explore tool, file-watcher
# auto-sync. Jarvis stricter: a graph served as code truth must
# be AST-deterministic (an LLM summary is not code truth),
# stored locally, bound to a named Space, fresh or honestly
# labelled stale while syncing (never silently stale), exposed
# through one explore tool or an allowlisted narrow set (never
# an unlisted wide surface), telemetry off unless consented,
# and installed from a pinned package (never curl|shell).
# Garbage reads None and never serves.
CODE_GRAPH_DERIVATIONS = frozenset(
    {"ast_deterministic", "llm_summary"})
CODE_GRAPH_STORES = frozenset({"local_sqlite", "remote_service"})
CODE_GRAPH_FRESHNESS = frozenset(
    {"fresh", "syncing_labelled_stale", "stale_unlabelled"})
CODE_GRAPH_SURFACES = frozenset(
    {"explore_only", "allowlisted_narrow", "all_tools_unlisted"})
CODE_GRAPH_TELEMETRY = frozenset(
    {"off", "on_consented", "on_unconsented"})
CODE_GRAPH_INSTALLS = frozenset(
    {"pinned_package", "curl_pipe_shell"})


def judged_code_graph_index(space_bound: Any, derivation: Any,
                            store: Any, freshness: Any,
                            tool_surface: Any, telemetry: Any,
                            install_route: Any) -> Optional[str]:
    if type(space_bound) is not bool:
        return None
    if derivation not in CODE_GRAPH_DERIVATIONS \
            or store not in CODE_GRAPH_STORES \
            or freshness not in CODE_GRAPH_FRESHNESS \
            or tool_surface not in CODE_GRAPH_SURFACES \
            or telemetry not in CODE_GRAPH_TELEMETRY \
            or install_route not in CODE_GRAPH_INSTALLS:
        return None
    if not space_bound:
        return "refuse_space_unbound"
    if derivation == "llm_summary":
        return "refuse_llm_derived_graph"
    if store == "remote_service":
        return "refuse_remote_code_store"
    if freshness == "stale_unlabelled":
        return "refuse_stale_unlabelled"
    if tool_surface == "all_tools_unlisted":
        return "refuse_unlisted_tool_surface"
    if telemetry == "on_unconsented":
        return "refuse_telemetry_unconsented"
    if install_route == "curl_pipe_shell":
        return "refuse_unpinned_installer"
    return "serve_code_graph"


def code_graph_may_serve(space_bound: Any, derivation: Any,
                         store: Any, freshness: Any,
                         tool_surface: Any, telemetry: Any,
                         install_route: Any) -> bool:
    return judged_code_graph_index(
        space_bound, derivation, store, freshness, tool_surface,
        telemetry, install_route) == "serve_code_graph"
