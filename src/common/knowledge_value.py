"""知识形状判定唯一权威（knowledge-check 20261226）。

KnowledgeScope 的 include_unowned/owns_legacy/unowned_writes
``"false"`` 绝不真值读成放行无归属文档、owners 裸串绝不子串
匹配、容器 principal/space 绝不 repr 匹配、scoped id 容器
owner/space 绝不铸 repr 命名空间、命中文本容器绝不 repr 骑行、
对外 metadata 敏感键绝不骑行、S2 平台模型直构垃圾绝不照存、
mock 发送绝不假报 sent。

knowledge-check-g: the authority itself judged with isinstance, so
evil str/list/dict/int/float subclasses fabricated identities,
labels, owners, tags, rosters and metadata, secret-shaped and
bidi text rode every face, owners/metadata/tags/DAG shapes were
unbounded, garbage caps crashed comparisons and giant ints
crashed float conversion. Exact types only, raw length before
any scan, secret shape delegated to session_value (redaction
authority), every container/count bounded.

knowledge-check-h: CGJ/variation-selector shadow identities,
legitimate ZWNJ/ZWJ rejected, zero tag caps fabricated tags,
unjudged roster defaults, shallow store copies aliasing the
registry with secret values riding, unbounded/garbage version
meta fields, garbage max-chars defaults. Fixed here only.

knowledge-check-l: synonym/leet sensitive metadata keys
(magic_link/p@ssword) rode, overlay-mark identities were a
second scope beside the bare principal, wrapped/leet
visibility and enum spellings read private/unknown, garbage
prefixes hid the true metadata key/roster entry/index, and
shadow row keys ([doc_id]) read empty. Sensitive keys
delegate to the privacy plaintext-field authority, overlay
to principal, shadow words to retention, row-key identity
to catalog decoded squash; no local copies.

knowledge-check-j: fullwidth/human:/namespace/ADS/encoded/
Windows/traversal spellings were second scope identities beside
the bare principal (a shadow owner never matched, a shadow
Space addressed a second namespace), fullwidth/homoglyph
sensitive metadata keys and shadow duplicate keys rode,
split-secret text rode labels/metadata/hits, -0.0 rode scores
and metadata. Identity delegates to the grant authority,
Space to the space authority, sensitive/duplicate key
judgement to the principal shadow fold; no local copies.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import WINDOWS_ADS_SUFFIXES

import math
import unicodedata
from typing import Any, Optional
from src.common.policy_value import true_bool
from src.common.policy_value import exact_text_within_cap as _exact_text_within_cap
from src.common.policy_value import int_in_range_or_none
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_knowledge_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_knowledge_method = _failure_method_or_none
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_knowledge_params = _failure_params_judged
_exact_text = _exact_text_within_cap  # sole authority: policy_value.exact_text_within_cap (ci-other-cluster-a20)

__all__ = [
    "clean_metadata",
    "judged_content",
    "judged_enum",
    "judged_label",
    "judged_optional_label",
    "judged_owners",
    "judged_page",
    "judged_scope_flag",
    "judged_scope_text",
    "scope_text_or_raise",
    "judged_tags",
    "judged_text_or_empty",
    "judged_confidence",
    "judged_db_flag",
    "judged_identity_or_empty",
    "judged_score_or_none",
    "judged_count_or_zero",
    "judged_qualified_indices",
    "clean_knowledge_source",
    "clean_knowledge_hit",
    "judged_knowledge_space",
    "judged_knowledge_method",
    "judged_knowledge_params",
    "knowledge_error_parts",
    "judged_roster",
    "judged_store_copy",
    "judged_version_or_none",
    "judged_max_chars",
    "judged_visibility_or_private",
    "clean_version_meta",
    "judged_knowledge_space_id",
    "knowledge_space_text_or_raise",
]
_SENSITIVE = {
    "token", "approvalid", "password", "passwd", "secret",
    "apikey", "authorization", "credential", "credentials",
    "privatekey", "accesstoken", "refreshtoken", "authtoken",
    "sessiontoken", "clientsecret",
}
_RAW_SLACK = 1024
_TEXT_RAW_CAP = 210000


def _secret(text: str) -> bool:
    from src.common.grant_value import _split_secret
    from src.common.session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    # Split-secret spellings (``s.k-<token>``) are the secret
    # itself (knowledge-check-j; grant/memory shape). Long
    # text is window-scanned so a split secret past the first
    # window never rides a label/metadata/hit face.
    if len(text) <= 20000:
        return _split_secret(text)
    return any(_split_secret(text[i:i + 20000])
               for i in range(0, len(text), 10000))


def _unsafe(text: str, *, multiline: bool = False) -> bool:
    for ch in text:
        if multiline is True and ch in "\n\t\r":
            continue
        # ZWNJ/ZWJ are legitimate in names and emoji sequences.
        if ch in JOINER_CHARS:
            continue
        # CGJ and variation selectors split one visual identity
        # into shadow identities; VS stays legal in body text
        # (emoji presentation) but never in a label/identity.
        if ch == "\u034f":
            return True
        if multiline is not True and (
                "\ufe00" <= ch <= "\ufe0f"
                or "\U000e0100" <= ch <= "\U000e01ef"):
            return True
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES:
            return True
    return False


def _judged_cap(cap: Any, default: int, maximum: int) -> Optional[int]:
    if type(cap) is not int or type(maximum) is not int \
            or not 0 <= cap <= maximum:
        return None
    return cap


def _field_name(what: Any) -> str:
    """Error field names are judged too: a secret-shaped or evil
    ``what`` never rides into an exception message."""
    return _clean_label_text(what, 64) or "field"


def _clean_label_text(value: Any, cap: int) -> Optional[str]:
    """Exact bounded non-secret single-line text, stripped."""
    if type(cap) is not int:
        return None
    text = _exact_text(value, cap + _RAW_SLACK)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > cap or _unsafe(text) or _secret(text):
        return None
    # Private-use/unassigned/enclosing/noncharacter glyphs are
    # invisible shadow padding on a label/identity.
    if any(unicodedata.category(ch) in UNASSIGNED_PRIVATE_MARK_CATEGORIES
           or "\u20d0" <= ch <= "\u20f0"
           or 0xFDD0 <= ord(ch) <= 0xFDEF
           or (ord(ch) & 0xFFFE) == 0xFFFE for ch in text):
        return None
    return text


judged_scope_flag = true_bool  # sole authority (ci-other-cluster-a18)


def _identity_canonical(value: Any, cap: int = 256) -> Optional[str]:
    """One identity: principal authority folds fullwidth/human:
    spellings and refuses namespace/encoded/Windows/
    traversal/reserved/overlay second identities
    (knowledge-check-j/l; grant single-line judgement read a
    bare email as secret-shaped PII and refused the identity
    principal-check-o keeps). ADS suffix, edge/double dots
    and the ``*`` wildcard are not knowledge identities
    either. Case is preserved (accounts are case-sensitive);
    cafe/llama3:8b/emails keep."""
    if type(value) is not str or len(value) > 4096:
        return None
    from src.common.principal_names import principal_or_none

    canonical = principal_or_none(value)
    if canonical is None or len(canonical) > cap \
            or canonical == "*" or canonical.startswith(".") \
            or canonical.endswith(".") or ".." in canonical \
            or canonical.casefold().endswith(WINDOWS_ADS_SUFFIXES):
        return None
    return canonical


def judged_scope_text(value: Any) -> Optional[str]:
    """Principal/owner identity, canonical or None."""
    if value is None:
        return None
    return _identity_canonical(value)


def judged_knowledge_space_id(value: Any) -> Optional[str]:
    """Space identity: space authority folds fullwidth and
    refuses namespace/ADS/encoded/Windows/reserved spellings;
    ``global_legacy`` is the empty scope, never a Space id."""
    if value is None:
        return None
    from src.common.space_value import space_id_or_none

    return space_id_or_none(value)


def knowledge_space_text_or_raise(value: Any, what: str) -> str:
    if value is None:
        return ""
    if type(value) is str and len(value) <= _RAW_SLACK \
            and not value.strip():
        return ""
    judged = judged_knowledge_space_id(value)
    if judged is None:
        raise ValueError(f"invalid knowledge {_field_name(what)}")
    return judged


def scope_text_or_raise(value: Any, what: str) -> str:
    if value is None:
        return ""
    text = _clean_label_text(value, 4096)
    if text is None:
        # An exact empty/blank string is the unset shape.
        if type(value) is str and len(value) <= _RAW_SLACK \
                and not value.strip():
            return ""
        raise ValueError(f"invalid knowledge {_field_name(what)}")
    return text


def judged_owners(value: Any) -> Optional[tuple]:
    if value is None:
        return None
    if type(value) not in (tuple, list):
        return ()
    out = []
    # Prefix masking (viewer-check): 1000 garbage rows hid the
    # real subtree behind them.  Scan the principal authority's
    # bound, collect its valid cap.
    for item in value[:100000]:
        if len(out) >= 1000:
            break
        text = judged_scope_text(item)
        if text and text not in out:
            out.append(text)
    return tuple(out)


def judged_label(value: Any, what: str, cap: int = 200) -> str:
    judged_cap = _judged_cap(cap, 200, 200000)
    text = _clean_label_text(value, judged_cap) \
        if judged_cap else None
    if text is None:
        raise ValueError(f"invalid knowledge {_field_name(what)}")
    return text


def judged_optional_label(value: Any, what: str,
                          cap: int = 200) -> Optional[str]:
    if value is None:
        return None
    return judged_label(value, what, cap)


def judged_content(value: Any, cap: int = 200000) -> str:
    """Document body: exact bounded text. Secret-shaped body text
    is the owner's document content and stays; surrogates and
    control characters that crash encoders never do."""
    judged_cap = _judged_cap(cap, 200000, 2000000)
    text = _exact_text(value, judged_cap) \
        if judged_cap is not None else None
    if text is None or not text.strip() \
            or _unsafe(text, multiline=True):
        raise ValueError("invalid knowledge content")
    return text


def judged_enum(value: Any, enum_cls: Any, what: str) -> Any:
    if isinstance(value, enum_cls) and type(value) is enum_cls:
        return value
    text = _clean_label_text(value, 128)
    if text is not None:
        # Wrapped/leet spellings ([active]/act1ve) are the one
        # vocabulary word (knowledge-check-l; shadow word
        # delegates to retention).
        from src.common.retention_value import shadow_word

        candidates = [text, shadow_word(text),
                      shadow_word(_leet_fold(text))]
        for candidate in dict.fromkeys(candidates):
            if not candidate:
                continue
            try:
                return enum_cls(candidate)
            except Exception:
                pass
    raise ValueError(f"invalid knowledge {_field_name(what)}")


def judged_page(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 1, 100000)


def _key_canonical(key: str) -> str:
    """Shadow-fold judgement spelling of a metadata key:
    fullwidth/homoglyph/case/separator spellings are one key
    (knowledge-check-j; principal shadow-fold authority)."""
    from src.common.principal_names import shadow_fold_text

    folded = shadow_fold_text(key.strip())
    return "".join(ch for ch in folded if ch.isalnum())


def _leet_fold(text: str) -> str:
    return text.translate(str.maketrans(
        {"@": "a", "$": "s", "3": "e", "0": "o", "1": "i",
         "5": "s", "7": "t", "!": "i"}))


def _sensitive_key(key: str) -> bool:
    if _key_canonical(key) in _SENSITIVE:
        return True
    # Synonym/leet plaintext fields (magic_link/invite_code/
    # p@ssword/s3cret) are the same sensitive key
    # (knowledge-check-l; privacy authority, token_count and
    # country_code keep there).
    from src.common.privacy_value import _is_plaintext_field

    return _is_plaintext_field(key)


def _row_field(data: Any, name: str) -> Any:
    """One row field, one identity: a shadow spelling
    ([doc_id]/doc_id。/encoded) reads the true field, the
    exact key wins beside it (knowledge-check-l; key
    identity delegates to catalog decoded squash)."""
    if type(data) is not dict:
        return None
    if name in data:
        return data[name]
    from src.common.catalog_value import decoded_squashed_key

    target = decoded_squashed_key(name)
    for key in list(data)[:10000]:
        if type(key) is str and len(key) <= 256 \
                and decoded_squashed_key(key) == target:
            return data[key]
    return None


def _clean(value: Any, depth: int, budget: list) -> Any:
    if depth > 6 or budget[0] <= 0:
        return None
    budget[0] -= 1
    if type(value) is dict:
        out = {}
        seen_keys = set()
        # Garbage keys never eat the judged cap: wide-scan raw
        # rows, collect at most 1000 judged keys
        # (knowledge-check-l prefix masking).
        for k, v in list(value.items())[:100000]:
            if budget[0] <= 0 or len(out) >= 1000:
                break
            if type(k) is not str or len(k) > 256 or not k.strip() \
                    or _unsafe(k) or _secret(k) or _sensitive_key(k):
                continue
            # "a"/" a "/"GPU"/"gpu"/fullwidth are one key; the
            # later shadow row never silently overwrites or
            # duplicates the earlier judgement (first wins).
            key = k.strip()
            canonical = _key_canonical(key)
            if not canonical or canonical in seen_keys:
                continue
            seen_keys.add(canonical)
            out[key] = _clean(v, depth + 1, budget)
        return out
    if type(value) in (list, tuple):
        return [_clean(v, depth + 1, budget) for v in value[:100]]
    if type(value) is str:
        if len(value) > 20000 or budget[1] < len(value) \
                or _unsafe(value, multiline=True) or _secret(value):
            return None
        budget[1] -= len(value)
        return value
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else None
    if type(value) is float:
        # -0.0 is a second spelling of zero; canonical +0.0.
        return value + 0.0 if math.isfinite(value) \
            and abs(value) <= 10 ** 15 else None
    return None


def clean_metadata(value: Any) -> dict:
    if value is None:
        return {}
    if type(value) is not dict:
        raise ValueError("invalid knowledge metadata")
    # Node + character budgets: a shared DAG or a 200k-key dict
    # can never expand unbounded into a stored/returned row.
    return _clean(value, 0, [10000, 100000])


def judged_text_or_empty(value: Any) -> str:
    """Exact bounded text stripped; garbage/secret/unsafe reads
    empty (never a container repr, never a fabricated label)."""
    text = _exact_text(value, _TEXT_RAW_CAP)
    if text is None:
        return ""
    text = text.strip()
    if not text or _unsafe(text, multiline=True) or _secret(text):
        return ""
    return text


def judged_tags(value: Any, cap: int = 50, chars: int = 64) -> list:
    """Tags only as exact container of exact bounded labels.

    tag-check-c: delegate to the one tag authority (the local
    copy scanned only 1000 raw rows, so a garbage prefix hid
    the real tag, and truncation/case dedupe were a second
    judgement beside the authority).
    """
    judged_cap = _judged_cap(cap, 50, 1000)
    judged_chars = _judged_cap(chars, 64, 4096)
    if type(value) not in (list, tuple) \
            or not judged_cap or not judged_chars:
        return []
    from src.common.tag_value import tags_or_empty as _judged
    return _judged(value, cap=judged_cap, chars=judged_chars,
                   containers=(list, tuple), truncate=True)


def judged_confidence(value: Any) -> float:
    """Confidence only as exact finite number, clamped 0..1;
    a giant int clamps without float conversion."""
    if type(value) is int:
        return 1.0 if value > 1 else (
            0.0 if value < 0 else float(value))
    if type(value) is not float or not math.isfinite(value):
        raise ValueError("invalid knowledge confidence")
    return max(0.0, min(value, 1.0))


def judged_identity_or_empty(value: Any, cap: int = 256) -> str:
    """Identity only as the canonical grant identity."""
    judged_cap = _judged_cap(cap, 256, 4096)
    if not judged_cap:
        return ""
    return _identity_canonical(value, judged_cap) or ""


def judged_score_or_none(value: Any) -> Optional[float]:
    """Score only as exact finite bounded number."""
    if type(value) is int:
        return float(value) if abs(value) <= 10 ** 15 else None
    if type(value) is not float or not math.isfinite(value) \
            or abs(value) > 10 ** 15:
        return None
    return value + 0.0


def judged_count_or_zero(value: Any, cap: int = 1000000) -> int:
    judged_cap = _judged_cap(cap, 1000000, 10 ** 18)
    if type(value) is not int or judged_cap is None:
        return 0
    return value if 0 <= value <= judged_cap else 0


def judged_qualified_indices(value: Any, total: int) -> list:
    """Qualified indices only as exact list of exact in-range
    ints; a garbage total qualifies nothing."""
    if type(value) is not list or type(total) is not int \
            or not 0 <= total <= 1000000:
        return []
    out = []
    for item in value[:100000]:
        if len(out) >= 100:
            break
        if type(item) is int and 0 <= item < total \
                and item not in out:
            out.append(item)
    return out


def _clean_hit_text(value: Any, cap: int) -> str:
    if type(cap) is not int or cap <= 0:
        return ""
    text = _exact_text(value, _TEXT_RAW_CAP)
    if text is None or _unsafe(text, multiline=True) \
            or _secret(text):
        return ""
    return text if len(text) <= cap else \
        text[:cap].rstrip() + "\u2026"


def clean_knowledge_source(hit: Any, preview_chars: int = 200) -> dict:
    """Citation projection: exact hit/metadata shapes only,
    secret-shaped ids/snippets never ride into a prompt."""
    if type(hit) is not dict:
        hit = {}
    raw_metadata = _row_field(hit, "metadata")
    metadata = raw_metadata if type(raw_metadata) is dict else {}
    chunk_id = judged_identity_or_empty(_row_field(hit, "doc_id")) \
        or judged_identity_or_empty(_row_field(hit, "chunk_id"))
    document_id = judged_identity_or_empty(
        _row_field(metadata, "document_id")) \
        or judged_identity_or_empty(_row_field(hit, "document_id")) \
        or chunk_id.split("#", 1)[0]
    index = _row_field(metadata, "chunk_index")
    if index is None:
        index = _row_field(hit, "chunk_index")
    judged_preview = _judged_cap(preview_chars, 200, 10000)
    raw_text = _row_field(hit, "text")
    snippet = _clean_hit_text(
        raw_text if type(raw_text) is str
        else _row_field(hit, "snippet"),
        judged_preview if judged_preview is not None else 200)
    return {
        "document_id": document_id,
        "chunk_id": chunk_id,
        "chunk_index": index if type(index) is int
        and 0 <= index <= 1000000 else None,
        "score": judged_score_or_none(_row_field(hit, "score")),
        "snippet": snippet,
    }


def clean_knowledge_hit(hit: Any) -> dict:
    """Tool-face hit: exact shapes, secret text/ids dropped,
    metadata sensitive keys stripped."""
    if type(hit) is not dict:
        return {}
    metadata = _row_field(hit, "metadata")
    clean_meta = clean_metadata(metadata) \
        if type(metadata) is dict else {}
    doc_id = judged_identity_or_empty(
        _row_field(hit, "doc_id")) or None
    text = _exact_text(_row_field(hit, "text"), _TEXT_RAW_CAP)
    if text is None or _unsafe(text, multiline=True) \
            or _secret(text):
        text = ""
    return {
        "chunk_id": doc_id,
        "document_id": judged_identity_or_empty(
            _row_field(clean_meta, "document_id")) or doc_id,
        "score": judged_score_or_none(_row_field(hit, "score")),
        "text": text,
        "metadata": clean_meta,
    }


# knowledge-check-d: knowledge dual-engine contract adapters
# (abstention/chunk/filetype/gate) took tampered shapes straight
# through: container space secret repr into the IPC envelope, huge
# space rode, unhashable method crashed, unknown method echoed,
# bare params crashed, secret params rode, non-mapping
# response/error crashed unwrap while container error repr rode,
# transport/sidecar exceptions echoed raw, garbage envelopes
# touched the sidecar, non-mapping outcome crashed. Judgement
# delegates to failure_value; garbage fails closed, no echo.


judged_db_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)


def knowledge_error_parts(error: Any, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{_field_name(label)} core refused"
    return parts


# knowledge-check-e: authority registry returned live dicts (caller
# mutation rewrote the registry), garbage store id echoed into
# KeyError, pii/security rosters tampered to a bare string matched
# by substring (user "ali" passed an "alice" roster), dict rosters
# matched by key, evil user.id property crashed with raw echo,
# tampered default pii policy crashed redaction, subclass policy
# faked redaction. Roster judgement is the sole authority here.


def judged_roster(value: Any, default: Any = ()) -> list:
    """Roster only as exact text entries; a bare string is ONE
    entry (never substring-matchable), dict/garbage reads the
    judged default, non-text/secret entries dropped, bounded."""

    def judged_entries(raw: Any) -> list:
        # A bare string is ONE entry, never its characters; the
        # default roster is judged exactly like a live one, so a
        # secret-shaped default entry never rides either.
        if type(raw) is str:
            entry = _identity_canonical(raw)
            return [entry] if entry else []
        if type(raw) in (list, tuple, set, frozenset):
            items = []
            for v in list(raw)[:100000]:
                entry = _identity_canonical(v)
                if entry and entry not in items:
                    items.append(entry)
                if len(items) >= 1000:
                    break
            return items
        return []

    items = judged_entries(value)
    if items:
        return items
    # Garbage shape (dict/container): default None = fail closed.
    return None if default is None else judged_entries(default)


def judged_store_copy(store: Any) -> dict:
    """Registry row copy: callers can never mutate the registry;
    evil containers/secret keys never fabricate a store."""
    if type(store) is not dict:
        return {}
    # Deep plain copy under the metadata budgets: a shallow copy
    # let callers mutate nested registry rows, and secret-shaped
    # values rode straight out of the registry.
    return _clean(store, 0, [10000, 100000])


# knowledge-check-f: enterprise service residual shapes -- version
# views leaked the on-disk file_path, garbage version/days/category
# shapes crashed int()/.strip()/SQL binding, clear_expiry="false"
# cleared expiry, tampered current_version/counts crashed readers,
# tampered text fields rode raw. Judgement lives here only.


def judged_version_or_none(value: Any) -> Optional[int]:
    """Document version only as exact int in [1, 1_000_000];
    bool/str/container/float/negative read None (neutral 404)."""
    return int_in_range_or_default(value, 1, 1000000, None)


def judged_max_chars(value: Any, default: int = 20000) -> int:
    """Text cap only as exact int in [0, 2_000_000]; a negative
    cap reads 0 (never a negative slice dropping the tail),
    garbage reads the default."""
    if type(value) is int:
        return max(0, min(value, 2000000))
    # The default is judged too: a garbage/negative/astronomical
    # default never becomes the cap downstream.
    if type(default) is int:
        return max(0, min(default, 2000000))
    return 20000


def judged_visibility_or_private(value: Any, allowed: Any) -> str:
    """Stored visibility only as a known exact text; tampered
    rows read the narrowest level, never ride raw."""
    if type(allowed) not in (tuple, list, set, frozenset, dict):
        return "private"
    # A rank dict's keys are the vocabulary; an evil mapping's
    # __contains__ never fabricates a wider visibility.
    allowed_texts = {
        unicodedata.normalize("NFKC", v.strip()).casefold()
        for v in list(allowed)[:100]
        if type(v) is str and len(v) <= 128
    }
    # Encoded/filler spellings fold to the one level too
    # (viewer-check-b: an entity/percent/filler enterprise row
    # read private beside the shadow spelling that folded true;
    # decoding delegates to protocol, shadow fold to principal).
    from src.common.principal_names import (
        shadow_fold_text, strip_shadow_glyphs)
    from src.common.protocol_value import decoded_identity_text

    raw = judged_text_or_empty(value)
    text = unicodedata.normalize(
        "NFKC", strip_shadow_glyphs(shadow_fold_text(
            decoded_identity_text(raw)))).strip().casefold()
    if text in allowed_texts:
        return text
    # Wrapped/leet spellings ([enterprise]/enterpr1se) are
    # the one level (knowledge-check-l; shadow word
    # delegates to retention, garbage still reads private).
    from src.common.retention_value import shadow_word

    for candidate in (shadow_word(text),
                      shadow_word(_leet_fold(text))):
        if candidate in allowed_texts:
            return candidate
    return "private"


def clean_version_meta(row: Any) -> dict:
    """Version row projection: extracted_text and the on-disk
    file_path never leave the service; counts/text judged."""
    data = row if type(row) is dict else {}
    return {
        "id": judged_identity_or_empty(_row_field(data, "id")),
        "document_id": judged_identity_or_empty(
            _row_field(data, "document_id")),
        "version": judged_version_or_none(_row_field(data, "version")) or 0,
        "content_hash": _clean_label_text(
            _row_field(data, "content_hash"), 256) or "",
        "chunk_count": judged_count_or_zero(_row_field(data, "chunk_count")),
        "origin_filename": _clean_label_text(
            _row_field(data, "origin_filename"), 512) or "",
        "mime": _clean_label_text(_row_field(data, "mime"), 128) or "",
        "size_bytes": judged_count_or_zero(
            _row_field(data, "size_bytes"), cap=10 ** 15),
        "text_source": _clean_label_text(
            _row_field(data, "text_source"), 128) or "",
        "note": judged_text_or_empty(_row_field(data, "note"))[:2000],
        "created_by": judged_identity_or_empty(_row_field(data, "created_by")),
        "created_at": _judged_created_at(_row_field(data, "created_at")),
    }


def _judged_created_at(value: Any) -> Optional[str]:
    """Stored timestamps only as real past ISO text; a tampered
    ``banana``/future date never rides as a creation time."""
    text = _clean_label_text(value, 64)
    if text is None:
        return None
    # Only canonical extended ISO timestamps ride: basic/week/
    # shadow-digit/ancient spellings are tampered rows, never a
    # creation time (knowledge-check-j).
    import re

    if not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
            r"(\.\d{1,6})?(Z|[+-]\d{2}:\d{2})?", text) \
            or not text.isascii() or int(text[:4]) < 2000:
        return None
    from datetime import datetime, timedelta, timezone

    try:
        parsed = datetime.fromisoformat(
            text[:-1] + "+00:00" if text.endswith("Z") else text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed > datetime.now(timezone.utc) + timedelta(seconds=300):
        return None
    return text


# Haystack audit (20261229, Apache-2.0 design): a RAG pipeline is
# typed components wired by explicit connections, validated at
# connect time -- not discovered broken at run time. Indexing runs
# converter -> splitter -> embedder -> writer; querying runs
# retriever -> ranker -> prompt_builder -> generator. A generator
# fed raw documents, or a writer fed a prompt, is a type mismatch
# refused before anything runs; garbage component names never wire.
RAG_COMPONENTS = ("converter", "splitter", "embedder", "writer",
                  "retriever", "ranker", "prompt_builder", "generator")
_RAG_EDGES = frozenset({
    ("converter", "splitter"),
    ("splitter", "embedder"),
    ("embedder", "writer"),
    ("embedder", "retriever"),
    ("retriever", "ranker"),
    ("retriever", "prompt_builder"),
    ("ranker", "prompt_builder"),
    ("prompt_builder", "generator"),
})


def judged_rag_connection(source: Any, target: Any) -> Optional[str]:
    if type(source) is not str or type(target) is not str \
            or source not in RAG_COMPONENTS \
            or target not in RAG_COMPONENTS:
        return None
    if (source, target) in _RAG_EDGES:
        return "connect"
    return "refuse_type_mismatch"


def rag_connection_may_wire(source: Any, target: Any) -> bool:
    return judged_rag_connection(source, target) == "connect"
