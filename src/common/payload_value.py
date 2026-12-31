"""载荷形状判定唯一权威（payload-check 20261226，续批 b）。

input_guard 只做闸口编排；标签清洗、危险字符、严格 JSON、
回显脱敏、界限判定在此一处，禁止各调用面再写一份。
Secret 形状委托 distill 权威、影子键委托 catalog 权威，
不另立副本（payload-check-b）。
"""

from __future__ import annotations
from src.common.policy_value import FORMAT_MARK_CATEGORIES, JOINER_CODEPOINTS
import math
import re
import unicodedata
from typing import Any

# Payload-check-d: LRM/RLM (U+200E/U+200F) are bidi marks
# too and rode names/labels/keys beside the bare spelling.
_BIDI = frozenset(range(0x202A, 0x202F)) | frozenset(range(0x2066, 0x206A)) | {0xFEFF, 0x200E, 0x200F}
# Invisible/format dressing (payload-check-b): ZWSP/WJ/SHY/CGJ/
# tag chars/VS supplement/PUA/noncharacters/line-paragraph
# separators rode names, space ids and labels as a second
# invisible spelling while chat/principal faces refused them.
# Emoji ZWJ/ZWNJ and variation selectors FE00-FE0F keep.
_INVISIBLE = frozenset({
    0x00AD, 0x034F, 0x061C, 0x180E, 0x200B, 0x2028, 0x2029,
    0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0x206A, 0x206B,
    0x206C, 0x206D, 0x206E, 0x206F, 0xE0001,
    # Blank fillers (payload-check-c): Hangul/braille/Khmer
    # fillers and U+2065 posed as a visible name.
    # Guard-check-d: object-replacement U+FFFC is in the one
    # principal filler set but was missing here, so it rode
    # guard paths/URLs and name/description/label faces.
    0x115F, 0x1160, 0x17B4, 0x17B5, 0x2065, 0x2800,
    0x3164, 0xFFA0, 0xFFFC,
    # Payload-check-d: interlinear annotation format glyphs
    # are invisible dressing like the fillers above.
    0xFFF9, 0xFFFA, 0xFFFB,
})
_SECRET_KEY = re.compile(
    r"(token|secret|password|passwd|api[_-]?key|authorization|cookie|approval[_-]?id|credential|private[_-]?key)",
    re.I,
)
# Payload-check-d: variant-colon separators (ratio/modifier/
# vertical colon) rode secret labels past the ASCII class.
# Grant-check-o: sensitive-synonym assignment labels
# (connection_string/database_url/jwt/reset_code/...) rode
# grant reason/evidence beside the judged token/password
# labels; the event sensitive-key authority already lists
# the synonyms, this text pattern now names them too.
_SECRET_TEXT = re.compile(
    r"(token|secret|password|passwd|api[_-]?key|authorization|cookie|approval[_-]?id"
    r"|connection[_-]?string|database[_-]?url|dsn|jwt"
    r"|reset[_-]?code|magic[_-]?link|invite[_-]?code"
    r"|activation[_-]?code|recovery[_-]?code|backup[_-]?code"
    r"|license[_-]?key|private[_-]?key|credential"
    r"|access[_-]?token|refresh[_-]?token|session[_-]?id)"
    r"\s*[:=：∶˸꞉⦂]", re.I
)
_SECRET_SQUASHED = frozenset({
    "token", "secret", "password", "passwd", "apikey",
    "authorization", "cookie", "approvalid", "credential",
    "privatekey", "auth", "bearer", "jwt", "session",
    "sessionid", "csrf", "xsrf", "csrftoken", "xsrftoken",
})
_SECRET_SUFFIX = ("token", "secret", "password", "apikey",
                  "authorization", "credential", "privatekey")


def _invisible_code(code: int) -> bool:
    return (
        code in _INVISIBLE
        or 0xE000 <= code <= 0xF8FF          # private use
        or 0xF0000 <= code <= 0xFFFFD
        or 0x100000 <= code <= 0x10FFFD
        or 0xFDD0 <= code <= 0xFDEF          # noncharacters
        or (code & 0xFFFF) >= 0xFFFE         # xFFFE/xFFFF
        or 0xE0020 <= code <= 0xE007F        # tag chars
        or 0xE0100 <= code <= 0xE01EF        # VS supplement
    )


def is_unsafe_text(value: Any) -> bool:
    if type(value) is not str:
        return True
    for char in value:
        code = ord(char)
        if code < 0x20 and char not in "\n\r\t":
            return True
        if 0x7F <= code <= 0x9F or 0xD800 <= code <= 0xDFFF \
                or code in _BIDI or _invisible_code(code):
            return True
    return False


def has_visible_substance(value: Any) -> bool:
    """Invisible-only text (ZWJ/VS/marks) is not a name/body.

    Emoji sequences carry a visible base; a lone variation
    selector or joiner poses as content with nothing shown.
    """
    if type(value) is not str:
        return False
    for char in value:
        if char.isspace() or ord(char) in JOINER_CODEPOINTS \
                or 0xFE00 <= ord(char) <= 0xFE0F \
                or unicodedata.category(char) in FORMAT_MARK_CATEGORIES:
            continue
        return True
    return False


def clean_label(value: Any, fallback: str = "该字段") -> str:
    # Labels are single-line (payload-check-c): a newline/tab
    # inside a label rode error messages as log injection
    # while is_unsafe_text allows them in free text.
    if type(fallback) is not str or not fallback.strip() \
            or any(c in fallback for c in "\n\r\t") \
            or is_unsafe_text(fallback) or secret_text(fallback):
        fallback = "该字段"
    if type(value) is str and value.strip() \
            and not any(c in value for c in "\n\r\t") \
            and has_visible_substance(value) \
            and not is_unsafe_text(value) and not secret_text(value):
        return value.strip()[:64]
    return fallback


def valid_bound(value: Any, *, allow_none: bool = False) -> bool:
    if value is None:
        return allow_none is True
    return type(value) is int and value >= 0


def strict_json_ok(value: Any) -> bool:
    """严格 JSON：键须文本、浮点须有限、exact 形状。

    Iterative and bounded (payload-check-b): recursion crashed
    ensure_json_serializable with RecursionError on deep
    nesting instead of a judged refusal, and a shared-subobject
    DAG revisited exponentially. Cycles refuse via the active
    set; shared sub-objects judge once via the done set.
    -0.0, giant ints and shadow-duplicate keys refuse.
    """
    stack: list[tuple[Any, int, bool]] = [(value, 1, False)]
    active: set[int] = set()
    done: set[int] = set()
    nodes = 0
    # Total text cap (payload-check-c): node count alone let
    # a 100MB string ride dumps/storage; align scan cap.
    chars = 0
    while stack:
        current, depth, exiting = stack.pop()
        if exiting:
            active.discard(id(current))
            done.add(id(current))
            continue
        nodes += 1
        if nodes > 262144 or depth > 512:
            return False
        kind = type(current)
        if current is None or kind is bool:
            continue
        if kind is str:
            chars += len(current)
            if chars > 4 * 1024 * 1024 \
                    or is_unsafe_text(current):
                return False
            continue
        if kind is int:
            if current.bit_length() > 14000:
                return False
            continue
        if kind is float:
            if not math.isfinite(current) \
                    or current == 0 and math.copysign(1.0, current) < 0:
                return False
            continue
        if kind is dict:
            marker = id(current)
            if marker in active:
                return False
            if marker in done:
                continue
            seen_keys: set[str] = set()
            for key in current:
                # Keys are single-line (payload-check-d):
                # newline/tab/CR keys rode storage and error
                # echoes as log injection; values keep them.
                # Secret-shaped key (input-check-b): a key
                # that is itself a credential rode strict
                # storage; ordinary keys keep.
                if type(key) is not str or is_unsafe_text(key) \
                        or secret_text(key) \
                        or any(c in key for c in "\n\r\t"):
                    return False
                chars += len(key)
                if chars > 4 * 1024 * 1024:
                    return False
                # Blank/shadow-blank keys are one identity
                # (payload-check-c; scan face fixed in
                # guard-check-c, strict face still passed).
                # Guard-check-d: entity/percent/QP shadow keys
                # beside the exact key are one identity too.
                from .catalog_value import decoded_squashed_key
                squashed = decoded_squashed_key(key) or "\x00blank"
                if squashed in seen_keys:
                    return False
                seen_keys.add(squashed)
            active.add(marker)
            stack.append((current, depth, True))
            stack.extend((item, depth + 1, False)
                         for item in current.values())
            continue
        if kind in (list, tuple):
            marker = id(current)
            if marker in active:
                return False
            if marker in done:
                continue
            active.add(marker)
            stack.append((current, depth, True))
            stack.extend((item, depth + 1, False) for item in current)
            continue
        return False
    return True


def secret_key(key: Any) -> bool:
    if type(key) is not str:
        return False
    from .catalog_value import squashed_key

    squashed = squashed_key(key)
    # Identifier metadata about a key (api_key_id) is not
    # the credential (redaction authority contract).
    if squashed.endswith(("apikeyid", "apikeyids")):
        return False
    if _SECRET_KEY.search(key):
        return True
    if squashed in _SECRET_SQUASHED \
            or squashed.endswith(_SECRET_SUFFIX):
        return True
    # Synonyms (pwd/passcode/access_key/otp/pin/private...)
    # delegate to the redaction authority (payload-check-c:
    # its token table already judged them, this face missed
    # them and secret values rode the echo unmasked).
    # Guard-check-d: connection_string/database_url and the
    # reset/magic/invite/recovery/license spellings are
    # judged by the event sensitive-key authority; delegate
    # there too instead of a local synonym copy.
    from .event_value import _sensitive_key
    from .redaction import _is_secret_key

    return _is_secret_key(key) or _sensitive_key(key)


def secret_text(value: Any) -> bool:
    if type(value) is not str:
        return False
    from src.common.redaction import memoised_judgement
    return memoised_judgement(
        'payload.secret_text', value, _secret_text_uncached)


def _secret_text_uncached(value: Any) -> bool:
    """Secret label or secret-shaped text, shadow spellings too.

    Plain/split/entity-encoded secret rode error echoes,
    field labels and translated validator messages while
    only ``token=`` labels were judged (payload-check-b).
    Shape delegates to the distill authority; the label
    pattern also judges the shadow-folded copy. Ordinary
    prose (100% coverage, fish & chips) keeps.
    """
    if type(value) is not str:
        return False
    if _SECRET_TEXT.search(value):
        return True
    from .distill_value import secret_shaped
    from .principal_names import shadow_fold_text

    if secret_shaped(value):
        return True
    folded = shadow_fold_text(value)
    return folded != value and bool(_SECRET_TEXT.search(folded))
