"""Space record judgement (record check 2026-12-26).

Single authority for what may enter ``space_records`` (the
company-Space record wall: space_task / space_intro rows plus
gateway-written records) and how stored rows read back.

Before this, the store judged nothing: a kind carrying a
newline was interpolated into the space-audit action
(``record.<kind>``), forging audit lines; empty and
100k-char kinds, NUL and 500k-char payloads landed verbatim;
list/None fields crashed sqlite binding or the NOT NULL
constraint instead of refusing cleanly; ``records()`` read
unbounded and returned stored blob/garbage rows raw, so one
bad row crashed the gateway JSON face.

Write faces refuse (None): kind is one bounded token, payload
is bounded multiline text preserved verbatim (JSON task
payloads must not be stripped), ids are bounded single
tokens.  Read faces clean stored bad rows: non-string fields
read "", a non-finite/non-numeric ``created_at`` reads None;
rows are never promoted or rewritten.

Record check b (2026-12-27): shadow spellings are the one
identity -- a fullwidth ``space_id`` used to pass ``get_space``
(which folds) yet land in ``space_records`` under the shadow
spelling, invisible to the canonical read; fullwidth kinds
were a second kind in store and audit.  Kind/id now NFKC-fold
to the canonical spelling, reserved/secret/invisible/
substanceless tokens refuse, evil str subclasses and megabyte
padding are judged exact/raw-length first, payload refuses
noncharacters/Zl/Zp/CGJ and stray variation selectors, and
the read face bounds/cleans stored rows (giant-int epoch
crashed ``float()``, future epochs pinned rows fresh, secret
identity fields rode back out, evil keys ran eq hooks).

Record check c (2026-12-28): mixed-script homoglyph kinds/ids
and reserved placeholders (``null``/``none``/``undefined``/
``n/a``) posed as a second record identity, joiner-suffixed
tokens split the identity, and the read face let homoglyph/
filler shadow keys, megabyte/secret keys and unbounded key
counts ride the JSON face.  Homoglyph judgement delegates to
the path authority; row keys are bounded and shadow duplicates
drop, known fields read first.
"""
from __future__ import annotations
from src.common.policy_value import CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES

from src.common.principal_names import RESERVED_SPACE_PREFIXES

import math
import time
import unicodedata
from typing import Any, Dict, Optional

from .principal_names import shadow_fold_text
from .policy_value import JOINER_CHARS
from .principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDS  # sole authority (ci-guard-value-cluster31)

RECORD_KIND_MAX_CHARS = 64
#: Gateway writes cap payload at 8000; internal task/intro
#: payloads may be larger.  This is only an anti-unbounded
#: store bound, same order as the chat content bound.
RECORD_PAYLOAD_MAX_CHARS = 100_000
RECORD_ID_MAX_CHARS = 128
#: Stored-row read bound: larger than the write cap so a stored
#: wall payload just over the write cap still parses (wall
#: judges/truncates inside), but a megabyte-scale stored blob
#: never rides the JSON face whole.
RECORD_PAYLOAD_READ_MAX_CHARS = 1_000_000

_FORMAT_KEEP = frozenset(JOINER_CHARS)
_RAW_TOKEN_MAX = 4096
_RECORD_ROW_MAX_KEYS = 128
_RECORD_KEY_MAX_CHARS = 128
_RESERVED_PREFIXES = RESERVED_SPACE_PREFIXES
_INVISIBLE_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")
_IDENTITY_FIELDS = frozenset(
    {"record_id", "space_id", "bot_id", "company_id"})


def _noncharacter(code: int) -> bool:
    return 0xFDD0 <= code <= 0xFDEF or (code & 0xFFFE) == 0xFFFE


def _unsafe(char: str, *, body: bool) -> bool:
    code = ord(char)
    if 0xD800 <= code <= 0xDFFF or _noncharacter(code):
        return True
    if body is True and char in "\n\t\r":
        return False
    if char in _INVISIBLE_FILLERS or char == "\u034f":
        return True
    category = unicodedata.category(char)
    if category in CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES:
        return True
    return category == "Cf" and char not in _FORMAT_KEEP


def _secret_variant(text: str) -> bool:
    from .session_value import secret_shaped_text
    compact = "".join(
        ch for ch in shadow_fold_text(text) if not ch.isspace())
    return secret_shaped_text(text) or secret_shaped_text(compact)


def _token_or_none(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > _RAW_TOKEN_MAX:
        return None
    token = unicodedata.normalize("NFKC", value).strip()
    if not token or len(token) > cap:
        return None
    if any(char.isspace() or char in _FORMAT_KEEP
           or _unsafe(char, body=False)
           or 0xFE00 <= ord(char) <= 0xFE0F
           or 0xE0100 <= ord(char) <= 0xE01EF
           or 0xE0000 <= ord(char) <= 0xE007F for char in token):
        return None
    if not any(unicodedata.category(char)[0] in "LNS"
               for char in token):
        return None
    squashed = "".join(shadow_fold_text(token).split())
    if squashed in _RESERVED_IDS \
            or squashed.startswith(_RESERVED_PREFIXES):
        return None
    if _secret_variant(token):
        return None
    from .path_value import mixed_homoglyph
    if mixed_homoglyph(token):
        return None
    return token


def record_kind_or_none(value: Any) -> Optional[str]:
    """One bounded token kind (``space_task``), None invalid.

    Fullwidth/NFD spellings fold to the canonical kind; a
    shadow kind must not split the wall or the audit action.
    """
    return _token_or_none(value, RECORD_KIND_MAX_CHARS)


def record_payload_or_none(value: Any) -> Optional[str]:
    """Bounded multiline payload verbatim; None reads unset."""
    if value is None:
        return ""
    if type(value) is not str:
        return None
    if len(value) > RECORD_PAYLOAD_MAX_CHARS:
        return None
    prev = ""
    for char in value:
        code = ord(char)
        if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
            # Variation selector only as emoji presentation, never
            # a stray invisible suffix on plain text.
            if not prev or unicodedata.category(prev)[0] != "S":
                return None
        elif 0xE0000 <= code <= 0xE007F or _unsafe(char, body=True):
            return None
        prev = char
    return value


def record_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token id; ""/None reads unset, None invalid.

    Fullwidth/NFD spellings fold to the one identity the Space
    face uses, so a record can never land under a shadow
    space/bot spelling the canonical read cannot see.
    """
    if value is None:
        return ""
    if type(value) is str and not value.strip():
        return "" if len(value) <= _RAW_TOKEN_MAX else None
    return _token_or_none(value, RECORD_ID_MAX_CHARS)


def _payload_content_ok(value: str) -> bool:
    if len(value) <= RECORD_PAYLOAD_MAX_CHARS:
        return record_payload_or_none(value) is not None
    # Over the write cap: judge content in bounded windows.
    return all(record_payload_or_none(value[i:i + 50000]) is not None
               for i in range(0, len(value), 50000))


def _clean_text(value: Any) -> str:
    if type(value) is not str or len(value) > RECORD_PAYLOAD_MAX_CHARS:
        return ""
    if record_payload_or_none(value) is None or _secret_variant(value):
        return ""
    return value


def _epoch_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    result = float(value)
    if not math.isfinite(result) or result < 0 \
            or result > time.time() + 300:
        return None
    return result + 0.0


def record_row_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Stored record/audit row -> JSON-safe shape, never crash.

    Exact-str keys only (evil key hooks never run); a shadow
    spelling of a known field beside the exact field is
    dropped, never a second identity in the output.  Stored
    identity/kind fields re-judge canonical or read "";
    payload/text fields clean and bound; epochs judge.
    Keys are bounded (count/length, secret-shaped dropped,
    record-check-c) and shadow duplicates of any key drop;
    known fields read before unknown ones so a flood of
    garbage keys cannot push the real row out.
    """
    if type(row) is not dict and not isinstance(row, dict):
        return {}
    known = _IDENTITY_FIELDS | {
        "kind", "payload", "created_at", "action", "actor",
        "detail"}
    items = list(dict.items(row))
    ordered = [kv for kv in items
               if type(kv[0]) is str and kv[0] in known]
    ordered += [kv for kv in items
                if not (type(kv[0]) is str and kv[0] in known)]
    out: Dict[str, Any] = {}
    seen = set()
    for key, value in ordered:
        if len(out) >= _RECORD_ROW_MAX_KEYS:
            break
        if type(key) is not str or len(key) > _RECORD_KEY_MAX_CHARS:
            continue
        canonical = "".join(shadow_fold_text(key).split())
        if not canonical or canonical in seen:
            continue
        if canonical in known and key not in known:
            continue
        if key not in known and _secret_variant(key):
            continue
        seen.add(canonical)
        if key == "created_at":
            out[key] = _epoch_or_none(value)
        elif key == "kind":
            out[key] = record_kind_or_none(value) or ""
        elif key in _IDENTITY_FIELDS:
            out[key] = record_id_or_none(value) or ""
        elif key == "action":
            out[key] = _token_or_none(value, RECORD_ID_MAX_CHARS) or ""
        elif key == "payload":
            text = value[:RECORD_PAYLOAD_READ_MAX_CHARS] \
                if type(value) is str else ""
            out[key] = text if _payload_content_ok(text) else ""
        elif type(value) is str:
            out[key] = _clean_text(value)
        elif type(value) is bool or value is None:
            out[key] = value
        elif type(value) is int:
            out[key] = value if value.bit_length() <= 63 else None
        elif type(value) is float:
            out[key] = value + 0.0 if math.isfinite(value) else None
        else:
            out[key] = ""
    return out
