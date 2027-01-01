"""Residual log shape judgement sole authority (log-check 2026-12-27).

Journal/bootstrap/retention shapes stay with journal_value; this
module judges the remaining log faces only: tampered LogRecord
fields, structured-event arguments, log file/config paths,
nested structured fields, and log-analysis inputs. Before this,
a tampered ``record.created`` (inf/NaN/container) crashed the JSON
formatter, container event/component/levelname rode repr (secrets
included) into the log line, cyclic extras RecursionError'd,
NaN extras emitted invalid JSON, ``log_event`` accepted container
events/messages and bool levels, garbage log paths crashed
``Path()`` (empty filename resolved to the data directory), and
log analysis split a bare string into per-character lines while
container lines/messages/timestamps rode repr to the frontend.
"""

from __future__ import annotations

import codecs as _codecs
import math
import os
import unicodedata
from pathlib import Path
from urllib.parse import unquote
from typing import Any, Callable, Optional

from .journal_value import event_type_or_none, log_field_key_or_none
from .policy_value import EMPTY_OR_DOT_SEGMENTS, plain_text_or_none, DOT_SEGMENTS
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import exact_bool_or_none
from src.common.policy_value import WINDOWS_RESERVED_STEMS_LOWER
from src.common.policy_value import MAGIC_LINK_PAIR

MAX_LOG_PATH_CHARS = 4096
MAX_LOG_MESSAGE_CHARS = 20000
MAX_JSON_DEPTH = 6
MAX_JSON_ITEMS = 1000
_LEVEL_NAMES = frozenset(
    {"DEBUG", "INFO", "WARNING", "WARN", "ERROR", "CRITICAL", "FATAL", "NOTSET"}
)
_SECRET_SEGMENTS = frozenset({
    "secret", "secrets", "password", "passwd", "credential",
    "credentials", "apikey", "privatekey", "secretkey",
    # credential-check-f synonyms: the memory stripping table
    # learned these, this table did not, so pwd/passphrase/totp
    # keys rode decision extra_inputs into run inputs
    # (redteam-check-o).
    "pwd", "passphrase", "passcode", "totp", "cvv", "mnemonic",
    # log-check-c: memory/context learned these synonyms, this
    # table did not, so jwt/cookie/authorization keys rode log
    # extras and IPC params beside the judged names.
    "jwt", "signature", "csrf", "dsn", "cookie", "authorization",
})
_SECRET_SQUASHED = frozenset({
    "databaseurl", "connectionstring", "backupcode", "accesskey",
    "masterkey", "recoverykey", "authcode", "verificationcode",
    "onetimecode",
    # log-check-d: privacy/workflow faces learned these
    # synonyms, this table did not, so bank_account/pin_code/
    # magic_link/credit_score/ssh_key rode log extras and IPC
    # params beside the judged secret names.
    "bankaccount", "pincode", "magiclink", "creditscore",
    "sshkey",
})
_SECRET_PAIRS = frozenset({
    ("api", "key"), ("private", "key"), ("secret", "key"),
    ("access", "token"), ("refresh", "token"), ("auth", "token"),
    ("bearer", "token"), ("session", "token"), ("id", "token"),
    ("client", "secret"), ("auth", "header"), ("auth", "key"),
    ("seed", "phrase"), ("recovery", "code"), ("mfa", "code"),
    ("encryption", "key"), ("signing", "key"),
    ("bank", "account"), ("pin", "code"), MAGIC_LINK_PAIR,
    ("credit", "score"), ("ssh", "key"),
})


_plain_str = plain_text_or_none


_UNSAFE_TEXT = frozenset(
    "\u00ad\u200b\u200c\u200d\u200e\u200f\u202a\u202b\u202c"
    "\u202d\u202e\u2066\u2067\u2068\u2069\ufeff\u3164\uffa0")


def _unsafe_text(text: str, allow_newline: bool = False) -> bool:
    for char in text:
        if char in _UNSAFE_TEXT:
            return True
        if ord(char) < 0x20 or ord(char) == 0x7F:
            if allow_newline is True and char in "\n\t":
                continue
            return True
    return False


def judged_level_no(value: Any) -> Optional[int]:
    # int subclass stored value reads via int.__int__; hooks
    # (comparison) never run, bool is not a level.
    if not isinstance(value, int) or isinstance(value, bool):
        return None
    number = int.__int__(value)
    return number if 0 <= number <= 100 else None


def _labelled_or_space_token(text: str) -> bool:
    """Labelled/space-token second identity (log-check-d).

    ``my pin is 1234`` / ``teacher account:alice`` rode message,
    ts and extra values -- redact_text does not catch labelled
    text, and the mascot authority already refuses both shapes
    on every identity face. Prose (token count / bank account
    explained / password manager notes) keeps."""
    from .mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    return _labelled_bad_text(text) \
        or _space_token_identity_refused(text)


def judged_level_name(value: Any) -> str:
    text = _plain_str(value)
    if text is not None:
        # log-check-c: fullwidth ERROR read INFO (shadow enum);
        # evil str subclass upper() hook ran.
        folded = unicodedata.normalize("NFKC", text).upper()
        if folded in _LEVEL_NAMES:
            return folded
        # log-check-d: leet/wrapped ERR0R/【ERROR】 read INFO,
        # silently downgrading severity; shadow spelling reads
        # its true word (retention authority).
        from .retention_value import shadow_word
        shadow = shadow_word(text).upper()
        if shadow in _LEVEL_NAMES:
            return shadow
    return "INFO"


def judged_event_or_none(value: Any) -> Optional[str]:
    return event_type_or_none(value)


def judged_component_or_none(value: Any) -> Optional[str]:
    return event_type_or_none(value)


def judged_message_or_none(value: Any) -> Optional[str]:
    text = _plain_str(value)
    if (text is None or len(text) > MAX_LOG_MESSAGE_CHARS
            or _unsafe_text(text, allow_newline=True)
            or _labelled_or_space_token(text)):
        return None
    return text


_DEVICE_NAMES = WINDOWS_RESERVED_STEMS_LOWER


def _bad_path_component(piece: str) -> bool:
    """Windows alias component: ADS colon, device name, trailing
    dot/space, bidi/invisible, encoded or fullwidth traversal
    (log-check-c: all rode judged_log_path/log_tail_parts)."""
    if not piece or _unsafe_text(piece):
        return True
    if piece != piece.strip() or piece.endswith("."):
        return True
    if ":" in piece:
        return True
    if piece.split(".")[0].lower() in _DEVICE_NAMES:
        return True
    decoded = piece
    for _ in range(3):
        nxt = unquote(decoded)
        if nxt == decoded:
            break
        decoded = nxt
    folded = unicodedata.normalize("NFKC", decoded)
    if folded in DOT_SEGMENTS and piece not in DOT_SEGMENTS:
        return True
    if "/" in decoded or "\\" in decoded:
        return True
    # log-check-d: variant/wrapped components (alice•bob,
    # 【alice】) rode beside the bare name. Judge ONLY that
    # shape here: delegating the whole archive-member judgement
    # also refused real filesystem dirs (pytest tmp
    # test_retention_age_and_cap_nev0 read as namespace-leet,
    # ci53068395721) -- a log dir is not a zip member.
    from .archive_value import _variant_wrapped_overlay
    if _variant_wrapped_overlay(piece):
        return True
    return False


def judged_log_path(value: Any) -> Path:
    """Log filename/config path; garbage raises neutral ValueError."""
    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except Exception:
            raise ValueError("invalid log path") from None
    text = _plain_str(value)
    if (
        text is None
        or not text.strip()
        or len(text) > MAX_LOG_PATH_CHARS
        or _unsafe_text(text)
    ):
        raise ValueError("invalid log path")
    pieces = text.replace("\\", "/").split("/")
    for index, piece in enumerate(pieces):
        if piece in EMPTY_DOT_SEGMENTS:
            continue
        if index == 0 and len(piece) == 2 and piece[1] == ":" \
                and piece[0].isalpha():
            continue
        if _bad_path_component(piece):
            raise ValueError("invalid log path")
    return Path(text)


def _key_segments(key: str) -> list:
    segments = []
    current = ""
    for char in key:
        if char.isalnum():
            if char.isupper() and current and current[-1].islower():
                segments.append(current.lower())
                current = char
            else:
                current += char
        elif current:
            segments.append(current.lower())
            current = ""
    if current:
        segments.append(current.lower())
    return segments


def _secret_key(key: str, value: Any = None) -> bool:
    """Secret-material key name, judged by whole segments.

    Substring matching dropped legitimate typed-fact keys
    (``tokens_in`` counts, ``repo_token`` identity indices,
    ``author``) when this log cleaner was reused for IPC
    params, breaking the aggregate/intel/usage verdicts.
    Real secret names still drop: api_key, password,
    access_token, client_secret, a bare ``token``/``auth``,
    and any ``*_token`` carrying string material (an int
    ``*_token`` is an identity index, not a credential).
    """
    if isinstance(value, bool):
        # A bool is a typed fact (requires_credential /
        # credential_member), never secret material; dropping
        # it broke MCP preset credential judgement over IPC.
        return False
    segments = _key_segments(key)
    if not segments:
        return True
    if any(segment in _SECRET_SEGMENTS for segment in segments):
        return True
    if any(pair in _SECRET_PAIRS
           for pair in zip(segments, segments[1:])):
        return True
    squashed = "".join(segments)
    if squashed in _SECRET_SQUASHED:
        return True
    numbered = squashed.rstrip("0123456789")
    # billing-check-f: numbered spellings of every secret
    # segment/squashed name (jwt0, databaseurl2) rode params
    # beside the judged bare names.
    if numbered != squashed and numbered in (
            _SECRET_SEGMENTS | _SECRET_SQUASHED
            | {"apikey", "token"}):
        return True
    if segments in (["token"], ["auth"]):
        return True
    if segments[-1] == "token" and isinstance(value, str):
        return True
    return False


def judged_jsonable(
    value: Any,
    redact: Callable[[str], str] = lambda s: s,
    _depth: int = 0,
    _seen: Optional[set] = None,
    stringify: bool = False,
    *,
    max_depth: int = MAX_JSON_DEPTH,
    max_items: int = MAX_JSON_ITEMS,
    max_string_chars: int = MAX_LOG_MESSAGE_CHARS,
    _budget: Optional[list] = None,
) -> Any:
    """JSON-safe bounded copy: cycles/deep/NaN/garbage read None,
    secret-named keys drop, non-token keys drop, strings redacted.
    Log surfaces pass stringify=True: a non-JSON object field is
    rendered as its redacted str() (the log contract), never
    silently nulled; metadata surfaces keep the None default.
    Deep typed-fact params (summary-check-c project facts nest
    past the log depth) pass wider bounds explicitly; defaults
    are unchanged. IPC params pass a wider ``max_string_chars``
    (ci33-skill: the 20k log cap silently truncated skill
    documents the TS core must judge whole). Subclass hooks never run: unbound base-class
    access reads the stored value, so an evil dict/list/str
    subclass cannot crash the cleaner or throw its secret."""
    if type(max_depth) is not int or type(max_items) is not int \
            or type(max_string_chars) is not int \
            or not callable(redact):
        return None
    # log-check-c: total budget, not only per-container caps --
    # 20x1000x20k strings judged to 400MB of JSON. Wider explicit
    # bounds scale the budget so skill documents still judge whole.
    if _budget is None:
        _budget = [max(200_000, max_items * (max_depth + 1)),
                   max(8_000_000, max_string_chars * 400)]
    if _budget[0] <= 0:
        return None
    _budget[0] -= 1
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        number = int.__int__(value)
        return number if abs(number) <= 10**18 else None
    if isinstance(value, float):
        number = float.__float__(value)
        if not math.isfinite(number):
            return None
        return 0.0 if number == 0 else number
    if isinstance(value, str):
        text = str.__getitem__(value, slice(max_string_chars))
        # log-check-d: labelled/space-token values rode extras
        # and params (redact_text does not catch them); short
        # values only, long documents judge whole elsewhere.
        if len(text) <= 4096 and _labelled_or_space_token(text):
            # A caller whose redact empties secret-shaped text
            # (plugin/context metadata) owns that contract:
            # honour "" instead of overriding it with None.
            return "" if text and redact(text) == "" else None
        if len(text) > _budget[1]:
            text = text[:max(0, _budget[1])]
        _budget[1] -= len(text)
        return redact(text)
    if _depth > max_depth:
        return None
    seen = _seen if _seen is not None else set()
    if id(value) in seen:
        return None
    if type(value) in (list, tuple):
        base = list if type(value) is list else tuple
        seen.add(id(value))
        try:
            out = []
            for index in range(min(base.__len__(value), max_items)):
                if _budget[0] <= 0:
                    break
                out.append(judged_jsonable(
                    base.__getitem__(value, index), redact,
                    _depth + 1, seen, stringify,
                    max_depth=max_depth, max_items=max_items,
                    max_string_chars=max_string_chars,
                    _budget=_budget))
            return out
        finally:
            seen.discard(id(value))
    if isinstance(value, dict):
        seen.add(id(value))
        try:
            out = {}
            seen_keys = set()
            # Garbage/secret prefix must not hide real keys: scan
            # past dropped rows to collect max_items valid ones.
            scanned = 0
            scan_cap = max(10_000, max_items * 10)
            for key, item in dict.items(value):
                if len(out) >= max_items or scanned >= scan_cap \
                        or _budget[0] <= 0:
                    break
                scanned += 1
                judged = log_field_key_or_none(key)
                if judged is None:
                    continue
                judged = str.__getitem__(judged, slice(None))
                if _secret_key(judged, item):
                    continue
                # log-check-d: shadow duplicate keys (author
                # beside 4uthor/Author) rode as a second
                # dataset; first spelling wins (retention
                # shadow_word folds, diagnostics hits alike).
                from .retention_value import shadow_word
                folded_key = shadow_word(judged)
                if folded_key in seen_keys:
                    continue
                seen_keys.add(folded_key)
                out[judged] = judged_jsonable(
                    item, redact, _depth + 1, seen, stringify,
                    max_depth=max_depth, max_items=max_items,
                    max_string_chars=max_string_chars,
                    _budget=_budget)
            return out
        finally:
            seen.discard(id(value))
    if stringify:
        try:
            text = str(value)
        except Exception:
            return None
        if not text:
            return None
        text = text[:MAX_LOG_MESSAGE_CHARS]
        if len(text) > _budget[1]:
            text = text[:max(0, _budget[1])]
        _budget[1] -= len(text)
        return redact(text)
    return None


def prune_judged_none(original: Any, cleaned: Any) -> Any:
    """Drop dict fields judged_jsonable nulled (shard20/21).

    ``{"note": "my pin is 1234"}`` cleans to
    ``{"note": None}`` because judged_jsonable nulls the
    labelled/split-secret value before a caller's own
    metadata clean can drop the key, and an original None
    is indistinguishable downstream.  Comparing against
    the original drops only judged-to-None fields;
    original None fields and list slots (count preserved)
    keep.  Exact containers only: subclass hooks never run.
    """
    if type(cleaned) is dict and type(original) is dict:
        return {
            key: prune_judged_none(original.get(key), item)
            for key, item in cleaned.items()
            if not (item is None and key in original
                    and original[key] is not None)}
    if type(cleaned) is list and type(original) is list:
        return [prune_judged_none(
            original[i] if i < len(original) else None, item)
            for i, item in enumerate(cleaned)]
    return cleaned


_VARIANT_SEPARATORS = frozenset("•·⁄│┃‖❘|")


def judged_space_id_or_none(value: Any) -> Optional[str]:
    text = _plain_str(value)
    if (
        text is None
        or not text.strip()
        or text != text.strip()
        or len(text) > 256
        or _unsafe_text(text)
    ):
        return None
    # log-check-d: variant/wrapped/namespace/space-token Space
    # spellings rode beside the bare id; the global_legacy
    # sentinel is exact and keeps (cron-check-k).
    if text == "global_legacy":
        return text
    if any(char in _VARIANT_SEPARATORS for char in text):
        return None
    from .archive_value import _WRAP_CLOSE, _WRAP_OPEN
    if len(text) > 2 and text[0] in _WRAP_OPEN \
            and text[-1] in _WRAP_CLOSE:
        return None
    if _labelled_or_space_token(text):
        return None
    from src.common.mascot_value import (
        _leet_reserved, _synonym_namespace_refused)
    if _leet_reserved(text) or _synonym_namespace_refused(text):
        return None
    return text


def judged_log_lines(value: Any) -> Optional[list]:
    """Iterable of lines; bare str/bytes/dict/non-iterable read None.
    Non-string items stay as None placeholders (count preserved)."""
    if value is None:
        return []
    if isinstance(value, (str, bytes, dict)):
        return None
    # debug-check: bounded materialisation (an unbounded
    # iterable/list was fully copied before the TS take cap);
    # overlong lines truncate to the parse cap.
    items = []
    try:
        for item in value:
            if len(items) > 5000:
                break
            items.append(item[:20000]
                         if type(item) is str else None)
    except Exception:
        return None
    return items


def judged_ts_or_none(value: Any) -> Any:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = int.__int__(value)
        return number if abs(number) <= 10**18 else None
    if isinstance(value, float):
        number = float.__float__(value)
        if not math.isfinite(number):
            return None
        return 0.0 if number == 0 else number
    text = _plain_str(value)
    if (text is not None and len(text) <= 128
            and all(0x20 <= ord(c) <= 0x7E for c in text)
            and not _labelled_or_space_token(text)):
        return text
    return None


# --- log-check-b: rotation / formatter / scrub residual shapes ---

MAX_ROTATION_BYTES = 1 << 30
MAX_BACKUP_COUNT = 100
MAX_LOG_LINE_CHARS = 4000
MAX_WRITER_CHARS = 1_000_000


def judged_rotation_int_or_none(value: Any, maximum: int) -> Optional[int]:
    if type(value) is not int or type(maximum) is not int \
            or not 0 <= value <= maximum:
        return None
    return value


def judged_max_bytes_or_none(value: Any) -> Optional[int]:
    return judged_rotation_int_or_none(value, MAX_ROTATION_BYTES)


def judged_backup_count_or_none(value: Any) -> Optional[int]:
    return judged_rotation_int_or_none(value, MAX_BACKUP_COUNT)


def judged_encoding_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not value.strip() or len(value) > 64:
        return None
    try:
        codec = _codecs.lookup(value.strip())
    except (LookupError, ValueError):
        return None
    # log-check-c: base64/hex/rot13 are not text encodings;
    # open(encoding=...) crashed at emit, dropping the record.
    if not getattr(codec, "_is_text_encoding", False):
        return None
    return codec.name


judged_bool_or_none = exact_bool_or_none  # sole authority (ci-other-cluster-a18)


def judged_writer_text_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > MAX_WRITER_CHARS:
        return None
    return value


def capped_redact(text: Any, redact: Callable[[str], str],
                  cap: int = MAX_LOG_LINE_CHARS) -> str:
    """Redact at most ``cap`` chars; a 100k single-token message
    otherwise stalls the redaction regexes for over a minute."""
    if type(text) is not str:
        return "<unformattable log record>"
    if type(cap) is not int or cap < 0:
        cap = MAX_LOG_LINE_CHARS
    if len(text) > cap:
        return redact(text[:cap]) + "…<truncated>"
    return redact(text)


def judged_formatter_text_or_none(value: Any, maximum: int = 1000):
    if type(maximum) is not int:
        return False
    if value is None:
        return None
    if type(value) is not str or len(value) > maximum:
        return False
    return value


def log_tail_parts_or_none(parts) -> Optional[list]:
    """Relative log path tail; any ``..`` (either separator, so a
    Windows traversal cannot hide in a POSIX-parsed config) refuses."""
    if type(parts) not in (list, tuple):
        return None
    cleaned = []
    for part in parts:
        if type(part) not in (str, int, float):
            return None
        for piece in str(part).replace("\\", "/").split("/"):
            if piece in EMPTY_OR_DOT_SEGMENTS:
                continue
            if piece == "..":
                return None
            if _bad_path_component(piece):
                return None
            cleaned.append(piece)
    return cleaned or None
