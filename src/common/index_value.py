"""Index record shape sole authority (index-check 20261226).

Covers artifact write-observation index records and scoped
full-text index documents/meta. Tokenisation stays in
search_tokens, chunk/vector shapes stay in chunk_value /
vector_value, path containment stays in ai.workspace.
Garbage is never str()-ified into a valid identity, and a
legacy bad row never poisons the whole index read.
"""
from __future__ import annotations

import math
import re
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

_SOURCE_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_META_KEY_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")
RESERVED_META_KEYS = frozenset({"schema", "scope_id", "fingerprint"})


def _has_control(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def identity_or_none(value: Any, *, max_len: int = MAX_ID) -> Optional[str]:
    if type(value) is not str:
        return None
    text = str.strip(value)
    if not text or len(text) > max_len or _has_control(text):
        return None
    return text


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
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_TASK_NAME or _has_control(text):
        return None
    return text


def require_optional_task_name(value: Any) -> Optional[str]:
    if value is None:
        return None
    judged = task_name_or_none(value)
    if judged is None:
        raise ValueError("task_name shape invalid")
    return judged


def source_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_SOURCE or not _SOURCE_RE.match(text):
        return None
    return text


def require_source(value: Any) -> str:
    judged = source_or_none(value)
    if judged is None:
        raise ValueError("source shape invalid")
    return judged


def seq_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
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
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if 1 <= value <= MAX_VERSION:
        return value
    return None


def sha256_or_none(value: Any) -> Optional[str]:
    if isinstance(value, str) and _SHA256_RE.match(value.strip()):
        return value.strip().lower()
    return None


def size_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if 0 <= value <= MAX_SEQ:
        return value
    return None


def path_key_or_none(value: Any) -> Optional[str]:
    """Workspace-relative posix path key; traversal never valid."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_PATH_KEY or _has_control(text):
        return None
    if "\\" in text or text.startswith("/") or ":" in text.split("/", 1)[0]:
        return None
    parts = text.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None
    return text


def bounded_text_or_empty(value: Any, *, max_len: int = MAX_PATH_KEY) -> str:
    if not isinstance(value, str) or _has_control(value):
        return ""
    return value[:max_len]


def scope_id_or_none(value: Any) -> Optional[str]:
    """Scope identity: exact string (legacy '' bucket kept),
    garbage types never repr-ified into a shared scope."""
    if not isinstance(value, str):
        return None
    if len(value) > MAX_ID or _has_control(value):
        return None
    if value and not value.strip():
        return None
    return value


def _doc_text(value: Any, field: str, max_len: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{field} shape invalid")
    return value[:max_len]


def validated_index_doc(doc: Any) -> Dict[str, str]:
    if not isinstance(doc, dict):
        raise ValueError("index document shape invalid")
    doc_id = identity_or_none(doc.get("doc_id"), max_len=MAX_DOC_ID)
    if doc_id is None:
        raise ValueError("doc_id shape invalid")
    group_raw = doc.get("group_id")
    if group_raw is None or group_raw == "":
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


def validated_index_docs(docs: Any) -> List[Dict[str, str]]:
    """All docs judged before any index mutation; duplicate
    doc_id in one batch keeps the first, never double-hits."""
    if docs is None or isinstance(docs, (str, bytes, dict)):
        raise ValueError("index documents shape invalid")
    out: List[Dict[str, str]] = []
    seen = set()
    for doc in docs:
        judged = validated_index_doc(doc)
        if judged["doc_id"] in seen:
            continue
        seen.add(judged["doc_id"])
        out.append(judged)
    return out


def fingerprint_bytes(parts: Any) -> bytes:
    """Length-prefixed typed encoding: ['a|b','c'] and
    ['a','b|c'] must never collide into a stale fingerprint."""
    if parts is None or isinstance(parts, (str, bytes, dict)):
        raise ValueError("fingerprint parts shape invalid")
    chunks: List[bytes] = []
    for part in parts:
        if part is None:
            tag, raw = b"n", b""
        elif isinstance(part, bool):
            tag, raw = b"b", b"1" if part else b"0"
        elif isinstance(part, int):
            tag, raw = b"i", str(part).encode("ascii")
        elif isinstance(part, float):
            if not math.isfinite(part):
                raise ValueError("fingerprint part not finite")
            tag, raw = b"f", repr(part).encode("ascii")
        elif isinstance(part, str):
            tag, raw = b"s", part.encode("utf-8")
        else:
            raise ValueError("fingerprint part shape invalid")
        chunks.append(tag + str(len(raw)).encode("ascii") + b":" + raw)
    return b"|".join(chunks)


def meta_extra_or_empty(
    extra: Any, *, allow_documents: bool = False
) -> Dict[str, Any]:
    """Caller meta can never spoof schema/scope/fingerprint."""
    if extra is None:
        return {}
    if not isinstance(extra, dict):
        raise ValueError("index meta shape invalid")
    out: Dict[str, Any] = {}
    for key, value in extra.items():
        if not isinstance(key, str) or len(key) > MAX_META_KEY:
            continue
        if not _META_KEY_RE.match(key):
            continue
        if key in RESERVED_META_KEYS:
            continue
        if key == "documents" and not allow_documents:
            continue
        if value is None or isinstance(value, bool):
            out[key] = value
        elif isinstance(value, int) and abs(value) <= MAX_SEQ:
            out[key] = value
        elif isinstance(value, float) and math.isfinite(value):
            out[key] = value
        elif isinstance(value, str) and len(value) <= MAX_META_TEXT \
                and not _has_control(value):
            out[key] = value
    return out


def clamped_limit_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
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
    if type(scope_id) is not str or not scope_id:
        return None
    if type(scopes) not in (list, tuple) or len(scopes) != 1:
        return None
    if type(scopes[0]) is not str or scopes[0] != scope_id:
        return None
    if type(doc_ids) not in (list, tuple) or not doc_ids:
        return None
    doc_id = identity_or_none(doc_ids[0], max_len=MAX_DOC_ID)
    if doc_id is None or doc_id != doc_ids[0]:
        return None
    if type(score) not in (int, float) or not math.isfinite(float(score)):
        return None
    return doc_id, float(score)
