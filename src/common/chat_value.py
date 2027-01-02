"""Chat message judgement (chat check 2026-12-26).

Single authority for what may enter conversation history.
History rows are fed back to the model as prior turns, so the
role judgement is a security boundary, not cosmetics: before
this, the internal store accepted any role verbatim -- an
imported or synced payload (gateway a2b import, sync
merge_append_only) could plant a ``system`` row that later
rode into the model context as a system instruction.  The
same faces accepted bool/negative turns, unbounded and
NUL-bearing content, arbitrary status strings, and str()-ified
shared-thread titles/participants/messages into reprs.

Write faces refuse (None): only ``user``/``assistant`` roles,
only known turn statuses, strict positive int turns, bounded
multiline content (newline/tab kept, other controls, lone
surrogates and bidi/format characters refused, reusing the
draft body judgement).  Read faces clean stored bad rows
without crashing and without promoting them: unknown roles
never feed the model, blob/garbage fields read empty/zero.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_IDS
from src.common.policy_value import EMPTY_OR_DOT_SEGMENTS, JOINER_CHARS, clamped_int_or_none
from src.common.policy_value import SHADOW_IL_VARIANTS, WINDOWS_ADS_SUFFIXES

import json
import math
import re
import time
import unicodedata
from typing import Any, Dict, List, Optional

from .draft_value import draft_body_or_none, draft_label_or_none
from src.common.policy_value import is_noncharacter
from src.common.policy_value import bounded_positive_int_or_none as _bounded_positive_int_or_none
from src.common.json_codec import strict_object_pairs as _strict_object, finite_parse_float
from .failure_value import (  # noqa: E402
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import USER_ASSISTANT_ROLES

CHAT_ROLES = frozenset(USER_ASSISTANT_ROLES)
CHAT_STATUSES = frozenset(
    {"completed", "truncated", "interrupted", "error", "pending"})
#: Assistant replies may far exceed the 8000-char user gate;
#: this is only an anti-unbounded store bound.
CHAT_CONTENT_MAX_CHARS = 100_000
CHAT_TURN_MAX = 1_000_000_000
CHAT_PRINCIPAL_MAX_CHARS = 512


_noncharacter = is_noncharacter


def _canonical_label(value: str) -> str:
    """NFC + Zs folding + whitespace collapse: one spelling."""
    folded = "".join(
        " " if unicodedata.category(char) == "Zs" else char
        for char in unicodedata.normalize("NFC", value))
    return " ".join(folded.split())


def _split_secret(value: str) -> bool:
    from .redaction import contains_secret
    if contains_secret(value):
        return True
    # Thread check c: a combining mark inside the secret
    # ("sk-<mark><token>") bypassed the exact scan in titles.
    demarked = "".join(
        char for char in value
        if not unicodedata.category(char).startswith("M"))
    if demarked != value and contains_secret(demarked):
        return True
    tokens = value.split()
    if len(tokens) >= 2 and any(
            contains_secret("".join(tokens[i:i + 4]))
            for i in range(len(tokens))):
        return True
    # Chat check f: separator-split spellings (``s.k-`` /
    # ``s@k-`` / ``sk_-`` / ``ghp/.`` + token) rode titles and
    # idempotency keys past the whitespace join; judgement
    # delegates to the grant split-secret authority.
    from .grant_value import _split_secret as _grant_split
    return _grant_split(value)


def _exact_view(record: Any) -> Dict[str, Any]:
    """Exact-str-key view; evil subclass keys never hash/eq."""
    if type(record) is not dict:
        return {}
    return {key: val for key, val in dict.items(record)
            if type(key) is str}


def _shadow_token(value: Any, allowed) -> str:
    # Chat check f: fullwidth/Cf shadow spellings read as
    # garbage -- a tampered ``ｅｒｒｏｒ`` status read back
    # ``completed`` (fabricated success) and a fullwidth role
    # was refused while the shared face folded it.  Canonical
    # token reads its true value, unknown still refuses.
    if type(value) is not str or len(value) > 64:
        return ""
    token = unicodedata.normalize("NFKC", value)
    token = "".join(
        char for char in token
        if unicodedata.category(char) != "Cf").strip().casefold()
    if token in allowed:
        return token
    # Chat check g: leet/wrapped/variant spellings (``err0r`` /
    # ``【error】`` / ``e.rror``) read garbage, so a tampered
    # error status read back ``completed`` (fabricated success)
    # and an event kind read as a plain message; judgement
    # delegates to the retention shadow-word authority, unknown
    # (incl. shadow ``system``) still refuses.
    from .retention_value import shadow_word
    token = shadow_word(value)
    return token if token in allowed else ""


def chat_role_or_none(value: Any) -> Optional[str]:
    return _shadow_token(value, CHAT_ROLES) or None


def chat_status_or_none(value: Any) -> Optional[str]:
    """Known status; None/blank reads the completed default."""
    if value is None:
        return "completed"
    if type(value) is not str:
        return None
    if not value.strip():
        return "completed"
    return _shadow_token(value, CHAT_STATUSES) or None


def chat_turn_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 1, CHAT_TURN_MAX, None)


def chat_content_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    if len(value) > CHAT_CONTENT_MAX_CHARS:
        return None
    # Empty assistant partials are legitimate; draft body keeps
    # newline/tab and refuses controls/surrogates/format chars.
    # Judgement only -- stored text keeps its own spacing.
    # Chat check f: PUA / line-separator / CGJ rode content
    # into model context (invisible second spelling of the
    # same turn); emoji variation selectors keep.
    if draft_body_or_none(value) is None or any(
            _noncharacter(char) or ord(char) == 0x034F
            or unicodedata.category(char) in ("Co", "Zl", "Zp")
            for char in value):
        return None
    return value.replace("\r\n", "\n").replace("\r", "\n")


# Titles participant judgement cold margin
# (database-8666671a3a89): titles bulk / has_rows judge every
# page key through chat_principal; local decomposition titles
# 155.4ms/50 keys, ~97% of it judged_participant_id's
# labelled/secret scan chain (~3.1ms per unique key, memo
# never hits a cold page). Bounded gate: an exact canonical
# session-digit key (``...-session-<1-8 digits>``, the
# titles-bulk key shape) whose preceding segments carry no
# labelled stem (leet-folded), no squashed labelled label, no
# xox secret prefix and no PII/plaintext prefix (the cheap
# authorities below) cannot be refused by the participant
# judgement -- no colon/slash/dot/pipe/space/variant
# separator, no reserved spelling (canonical gate plus the
# checks above in _chat_principal_or_none_uncached), and
# session-<digits> is an identity, not a labelled value.
# Every other spelling keeps the full participant judgement;
# equivalence sampled over gate-shaped ids (labelled/PII/
# secret/reserved segment vocabularies) with zero mismatch.
def _titles_session_gate(label: str) -> bool:
    from .session_value import _LABELLED_STEMS, _canonical_list_id
    if not _canonical_list_id(label):
        return False
    parts = label.split("-")
    if len(parts) < 2 or parts[-2] != "session" \
            or not parts[-1].isdigit():
        return False
    if label.replace("-", "").startswith((
            "magiclink", "invitecode", "resetcode", "taxid",
            "sshkey", "accesskeyid")):
        return False
    preceding = parts[:-2]
    if any(part.startswith("xox") for part in preceding):
        return False
    joined = "-".join(preceding)
    for one in SHADOW_IL_VARIANTS:
        folded = joined.translate(str.maketrans(
            {"0": "o", "1": one, "3": "e", "4": "a",
             "5": "s", "7": "t"}))
        if any(stem in folded for stem in _LABELLED_STEMS):
            return False
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key
    for cut in range(1, len(parts)):
        prefix = "_".join(parts[:cut])
        if prefix == "session":
            continue
        if _is_pii_key(prefix) or _is_plaintext_field(prefix):
            return False
    return True


def _chat_principal_or_none_uncached(value: Any) -> Optional[str]:
    # Chat check e: NBSP/multi-space/NFD spellings split one
    # principal into two histories (write trimmed, reads used
    # the raw spelling), reserved role:/principal:/global_legacy
    # and split-secret/noncharacter/pure-mark names rode.  The
    # principal is the persisted session key, so shape delegates
    # to the session-token sole authority on the NFC spelling;
    # consumers must use this judged value, never the raw input.
    if type(value) is not str or len(value) > CHAT_PRINCIPAL_MAX_CHARS + 64:
        return None
    from .session_value import chat_session_id_or_none
    label = chat_session_id_or_none(
        unicodedata.normalize("NFC", value))
    if not label:
        return None
    # Chat check f: ``human:alice`` split one history from
    # ``alice`` (owner face already folds it), and namespace /
    # ADS identities (``agent:alice`` / ``alice:ads``) posed
    # beside the bare principal.  Fold human:, refuse the
    # rest via the principal/grant authorities.
    while label[:6].casefold() == "human:":
        label = label[6:].strip()
        if not label:
            return None
    from .grant_value import _colon_shadow, _encoded_shadow
    from .principal_names import reserved_principal_identity
    if reserved_principal_identity(label) \
            or _colon_shadow(label) or _encoded_shadow(label) \
            or label.casefold().endswith(WINDOWS_ADS_SUFFIXES):
        return None
    # Chat check g: dot/speaker namespace identities
    # (``tenant.alice`` / ``speaker:alice``) posed beside the
    # bare principal while the participant authority already
    # refused them; delegate to that sole authority. Exact
    # canonical session-digit titles keys take the bounded
    # gate above (database-8666671a3a89) with the identical
    # verdict; every other spelling judges in full.
    if _titles_session_gate(label):
        return label
    from .human_value import judged_participant_id
    if judged_participant_id(label) is None:
        return None
    return label


# Session-list p95 hardening (database-e86ada291c35): the list
# face judges the same page keys repeatedly per request
# (has_rows resolve + titles bulk, ~0.25ms per judgement
# locally). Pure verdict of the exact input; memoise bounded
# like the stored_* mount hardening below. Only exact str
# within a short bound is cached; garbage judges direct.
from functools import lru_cache as _principal_lru_cache  # noqa: E402


@_principal_lru_cache(maxsize=8192)
def _chat_principal_cached(value: str) -> Optional[str]:
    return _chat_principal_or_none_uncached(value)


def chat_principal_or_none(value: Any) -> Optional[str]:
    if type(value) is str and len(value) <= 256:
        return _chat_principal_cached(value)
    return _chat_principal_or_none_uncached(value)


def chat_label_or_none(value: Any, max_chars: int) -> Optional[str]:
    if type(value) is not str or type(max_chars) is not int \
            or not 1 <= max_chars <= 65536 or len(value) > 65536:
        return None
    label = draft_label_or_none(value)
    if label is None:
        return None
    # Chat check e: noncharacters/Zl/Zp/CGJ rode labels and
    # NBSP/NFD spellings listed one title/id twice; a split
    # secret ("sk- <token>") bypassed the exact scan.
    if any(_noncharacter(char) or ord(char) == 0x034F
           or unicodedata.category(char) in ("Zl", "Zp", "Co")
           for char in label):
        return None
    label = _canonical_label(label)
    if len(label) > max_chars:
        return None
    # Thread check c: pure combining-mark / pure punctuation
    # titles rode as visible labels with no substance.
    if label and not any(
            unicodedata.category(char)[0] in "LN"
            or unicodedata.category(char) == "So"
            for char in label):
        return None
    if label and _split_secret(label):
        return None
    # Chat check g: space-token second identities
    # (``teacher account:alice`` / ``team nu11``) and labelled
    # text (``my pin is 1234`` / ``credit score750``) rode
    # titles and idempotency keys while retention/member faces
    # already refused them; judgement delegates to the mascot
    # authority.  Prose (``token count 5`` / ``bank account
    # explained`` / ``password manager notes``) keeps.
    if label:
        from .mascot_value import (
            _labelled_bad_text, _space_token_identity_refused)
        if _space_token_identity_refused(label) \
                or _labelled_bad_text(label):
            return None
    return label


# -- stored-row read cleaning (never crash, never promote) --


# Mount-path hardening (database-7cc438cf229b): stored-row
# cleaning re-judged identical role/status strings and every
# content character per row (200 rows x 20 concurrent history
# reads). All three verdicts are pure functions of their exact
# input; memoise bounded, semantics unchanged.
from functools import lru_cache as _lru_cache  # noqa: E402


@_lru_cache(maxsize=512)
def _stored_role_cached(value: str) -> str:
    return chat_label_or_none(value, 64) or ""


def stored_role(value: Any) -> str:
    """Export face: bounded honest label; garbage/secret reads empty."""
    if type(value) is str and len(value) <= 512:
        return _stored_role_cached(value)
    return chat_label_or_none(value, 64) or ""


# Unsafe-character detector for the stored_content fast path
# (database-b8d47f4973ec): ranges are exactly the codepoints
# _stored_char_kept refuses (controls except newline/tab, DEL,
# surrogates+private-use, noncharacters, Zl/Zp, Cf except the
# joiners, U+034F), derived by exhausting that predicate over
# all 0x110000 codepoints; the mount guard re-exhausts the
# equivalence so a unicodedata change fails loudly instead of
# drifting. Clean text (the mount common case, 201 rows/read)
# returns without the per-character Python walk; any hit
# falls back to the authoritative per-character clean.
_STORED_UNSAFE_RE = re.compile(
    "[\x00-\x08\x0b-\x1f\x7f\xad\u034f\u0600-\u0605\u061c"
    "\u06dd\u070f\u0890\u0891\u08e2\u180e\u200b\u200e\u200f"
    "\u2028-\u202e\u2060-\u2064\u2066-\u206f\ud800-\uf8ff"
    "\ufdd0-\ufdef\ufeff\ufff9-\ufffb\ufffe\uffff"
    "\U000110bd\U000110cd\U00013430-\U0001343f"
    "\U0001bca0-\U0001bca3\U0001d173-\U0001d17a"
    "\U0001fffe\U0001ffff\U0002fffe\U0002ffff"
    "\U0003fffe\U0003ffff\U0004fffe\U0004ffff"
    "\U0005fffe\U0005ffff\U0006fffe\U0006ffff"
    "\U0007fffe\U0007ffff\U0008fffe\U0008ffff"
    "\U0009fffe\U0009ffff\U000afffe\U000affff"
    "\U000bfffe\U000bffff\U000cfffe\U000cffff"
    "\U000dfffe\U000dffff\U000e0001\U000e0020-\U000e007f"
    "\U000efffe-\U0010ffff]")


def stored_content(value: Any) -> str:
    """Stored text cleaned for model/export faces (chat check d).

    Tampered rows bypassed the 100k write bound and rode
    unbounded, bidi/control/surrogate text into model context.
    Exact str only, truncated to the write bound, unsafe
    characters dropped (newline/tab kept).
    """
    if type(value) is not str:
        return ""
    text = value[:CHAT_CONTENT_MAX_CHARS].replace(
        "\r\n", "\n").replace("\r", "\n")
    if _STORED_UNSAFE_RE.search(text) is None:
        return text
    return "".join(char for char in text if _stored_char_kept(char))


_STORED_CHAR_KEPT: Dict[str, bool] = {}


def _stored_char_kept(char: str) -> bool:
    kept = _STORED_CHAR_KEPT.get(char)
    if kept is None:
        kept = char in "\n\t" or not (
            ord(char) < 32 or ord(char) == 127
            or 0xD800 <= ord(char) <= 0xDFFF
            or _noncharacter(char) or ord(char) == 0x034F
            or unicodedata.category(char) in ("Co", "Zl", "Zp")
            or (unicodedata.category(char) == "Cf"
                and char not in JOINER_CHARS))
        if len(_STORED_CHAR_KEPT) >= 8192:
            _STORED_CHAR_KEPT.clear()
        _STORED_CHAR_KEPT[char] = kept
    return kept


def stored_summary(value: Any, max_chars: int) -> str:
    """Persisted summary read face: exact bounded clean text."""
    if type(value) is not str or type(max_chars) is not int \
            or max_chars <= 0:
        return ""
    return stored_content(value[:max_chars])


chat_keep_or_none = _bounded_positive_int_or_none  # sole authority (ci-other-cluster-b13)


def stored_seq(value: Any) -> int:
    return int_in_range_or_default(value, 0, 2 ** 63 - 1, 0)


CHAT_CLIENT_REQUEST_ID_MAX_CHARS = 128


def chat_client_request_id_or_none(value: Any) -> Optional[str]:
    # Gateway fields cap the idempotency key at 128; the find/
    # retract face judged 512, so a key presave could never
    # store was still searchable.  One cap, canonical spelling
    # (NBSP variant previously double-executed), visible base.
    label = chat_label_or_none(
        value, CHAT_CLIENT_REQUEST_ID_MAX_CHARS)
    if not label or not any(
            not unicodedata.category(char).startswith("M")
            and unicodedata.category(char) != "Cf"
            for char in label):
        return None
    return label


def stored_turn(value: Any) -> int:
    turn = chat_turn_or_none(value)
    return turn if turn is not None else 0


@_lru_cache(maxsize=512)
def _stored_status_cached(value: str) -> str:
    status = chat_status_or_none(value)
    return status if status is not None else "completed"


def stored_status(value: Any) -> str:
    if type(value) is str and len(value) <= 512:
        return _stored_status_cached(value)
    status = chat_status_or_none(value)
    return status if status is not None else "completed"


CHAT_EPOCH_MAX = 4102444800.0  # 2100-01-01; beyond is garbage


def stored_epoch(value: Any) -> float:
    if type(value) not in (int, float):
        return 0.0
    # Chat check e: a huge int crashed float(); a future stamp
    # (up to 2100) pinned a tampered row forever-fresh in
    # activity order.  Future beyond clock skew reads 0.
    if type(value) is int and not 0 <= value <= CHAT_EPOCH_MAX:
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number < 0 \
            or number > time.time() + 300:
        return 0.0
    return number + 0.0  # -0.0 reads 0.0


def chat_limit_or_none(value: Any) -> Optional[int]:
    """Strict non-negative limit; garbage/negative reads None.

    Callers treat None as "no rows" for an explicit limit --
    sqlite ``LIMIT -1`` silently meant "all rows" before.
    """
    # Astronomical explicit limit staged an unbounded page.
    return clamped_int_or_none(value, 0, 100_000)


# -- attachments (chat check 2026-12-27 residual b) --
# Canonical stored shape is the gateway-validated triple
# path/name/size (ChatAttachment + disk-measured backfill).
# Before this the store json-dumped whatever it was handed:
# a bare string split into characters, a dict stored its keys,
# secret-named extra keys rode verbatim into the DB and back
# out to the frontend, counts/sizes were unbounded, NaN wrote
# invalid JSON and a non-serializable value crashed the write.
CHAT_ATTACHMENTS_MAX = 10
CHAT_ATTACHMENT_PATH_MAX_CHARS = 1024
CHAT_ATTACHMENT_NAME_MAX_CHARS = 255
CHAT_ATTACHMENT_SIZE_MAX = 2 ** 63 - 1


def _judged_attachment(item: Any) -> Optional[Dict[str, Any]]:
    # Chat check d: exact containers only (evil dict/list hooks
    # crashed or bypassed the cap), and the stored path is the
    # gateway logical relative path -- traversal/drive/absolute
    # shapes never store or ride back out.
    if type(item) is not dict:
        return None
    item = _exact_view(item)
    # Chat check g: shadow duplicate keys (``【name】`` /
    # ``Path`` beside the exact triple) were silently ignored,
    # a second dataset beside the judged one; refuse whole.
    from .retention_value import shadow_word
    if any(key not in ("path", "name", "size")
           and shadow_word(key) in ("path", "name", "size")
           for key in item):
        return None
    from .attachment_value import (
        attachment_name_or_none, attachment_path_or_none)
    raw_path = attachment_path_or_none(dict.get(item, "path"))
    if not raw_path:
        return None
    logical = raw_path.strip().replace("\\", "/")
    if logical.startswith("/") or (
            len(logical) >= 2 and logical[1] == ":"):
        return None
    parts = [part for part in logical.split("/")
             if part not in EMPTY_OR_DOT_SEGMENTS]
    if not parts or ".." in parts:
        return None
    # Chat check g: space-token/labelled/wrapped segments
    # (``team nu11.txt`` / ``magiclink<value>.txt`` /
    # ``docs/【alice】.txt`` / ``nu11.txt``) rode attachment
    # paths while retention segments already refused them;
    # segment+stem judgement delegates to the mascot authority.
    from .mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    from .retention_value import shadow_word as _shadow
    for part in parts:
        stem = part.rsplit(".", 1)[0] if "." in part else part
        # Leet reserved stem (nu11.txt) refuses; exact
        # null.txt keeps (archive/backup-check pattern).
        _folded = {_shadow(stem),
                   _shadow(stem.replace("1", "i"))}
        if stem.casefold() not in (
                "null", "none", "undefined", "global_legacy") \
                and _folded & {"null", "none", "undefined",
                               "global_legacy"}:
            return None
        if any(char in part for char in "【】[](){}") \
                or _labelled_bad_text(part) \
                or _labelled_bad_text(stem) \
                or _space_token_identity_refused(part) \
                or _space_token_identity_refused(stem):
            return None
    path = "/".join(parts)
    if chat_label_or_none(path, CHAT_ATTACHMENT_PATH_MAX_CHARS) != path:
        return None
    judged: Dict[str, Any] = {"path": path}
    if dict.get(item, "name") is not None:
        name = attachment_name_or_none(dict.get(item, "name"))
        if not name or "/" in name or "\\" in name or name == "..":
            return None
        if chat_label_or_none(
                name, CHAT_ATTACHMENT_NAME_MAX_CHARS) != name:
            return None
        judged["name"] = name
    if dict.get(item, "size") is not None:
        size = dict.get(item, "size")
        if type(size) is not int:
            return None
        if not 0 <= size <= CHAT_ATTACHMENT_SIZE_MAX:
            return None
        judged["size"] = size
    return judged


def chat_attachments_or_none(
        value: Any) -> Optional[List[Dict[str, Any]]]:
    """Write face: judged attachment list, None refuses.

    Extra keys (secret-named or otherwise) never survive --
    only path/name/size are stored.
    """
    if value is None:
        return []
    if type(value) not in (list, tuple):
        return None
    if len(value) > CHAT_ATTACHMENTS_MAX:
        return None
    judged: List[Dict[str, Any]] = []
    for item in list(value):
        clean = _judged_attachment(item)
        # Chat check f: case-shadow paths (a.txt/A.TXT) are
        # one file on Windows/macOS, never two attachments.
        if clean is None or clean["path"].casefold() in {
                entry["path"].casefold() for entry in judged}:
            return None
        judged.append(clean)
    return judged


def stored_attachments(raw: Any) -> List[Dict[str, Any]]:
    """Read face: stored JSON cleaned, bad rows never crash/ride.

    Bounded strict JSON: duplicate keys (path swap) and
    NaN/Infinity refuse the whole stored value.
    """
    if type(raw) is not str or not raw or len(raw) > 65536:
        return []
    if raw == "[]":
        # The overwhelmingly common stored shape; identical to
        # the strict-JSON path below (parses to an empty list).
        return []
    try:
        parsed = json.loads(
            raw, object_pairs_hook=_strict_object,
            parse_constant=lambda _c: (_ for _ in ()).throw(
                ValueError("constant")), parse_float=finite_parse_float)
    except (ValueError, TypeError, RecursionError):
        return []
    if type(parsed) is not list:
        return []
    cleaned: List[Dict[str, Any]] = []
    # Chat check g: garbage entries ate the scan slice and hid
    # real attachments behind them; garbage does not eat the
    # judged cap (examined still bounded).
    for item in parsed[:10000]:
        clean = _judged_attachment(item)
        if clean is not None and clean["path"].casefold() not in {
                entry["path"].casefold() for entry in cleaned}:
            cleaned.append(clean)
            if len(cleaned) >= CHAT_ATTACHMENTS_MAX:
                break
    return cleaned


def stored_label(value: Any, max_chars: int) -> str:
    label = chat_label_or_none(value, max_chars)
    return label if label else ""


def chat_snippet_width(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 60, 0, 500)


# -- chat navigation dual adapter (chat check c 2026-12-27) --
# Residual dual-engine chat-nav adapter + gateway verdict
# backfill were unjudged: a container space stringified
# (secret included) into the IPC envelope, an unhashable
# method crashed build, secret params rode into the request,
# non-mapping responses/errors crashed unwrap while container
# error fields rode repr, transport/sidecar exceptions echoed
# raw text, a garbage sidecar outcome crashed, and a tampered
# verdict navigated with no open intent or to a page that
# never hit. Envelope/params/error judgement delegates to
# failure_value (secret-named keys drop); the TS core remains
# the navigation authority -- this only refuses shapes it
# never emits and verdicts inconsistent with staged facts.
shared_include_unassigned = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)
stored_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)

CHAT_NAV_GLOBAL_SPACE = "global_legacy"
_CHAT_NAV_REASON_MESSAGES = {
    "space_mismatch":
        "payload space does not match the signed envelope space",
    "space_missing": "space_id is required",
    "unknown_method": "unknown chat nav method",
}


def chat_nav_envelope_space(value: Any) -> str:
    """Bounded single-token Space; garbage reads global bucket."""
    return failure_space_or_none(value) or CHAT_NAV_GLOBAL_SPACE


def chat_nav_method_or_none(value: Any,
                            methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def chat_nav_params_or_none(
        value: Any) -> Optional[Dict[str, Any]]:
    return failure_params_or_none(value)


def chat_nav_error_parts(error: Any) -> Dict[str, Any]:
    """Judged refusal parts; message is fixed per known reason.

    The TS core's unknown_method message echoes the method, so
    a supplied message never rides -- only the fixed text for
    a known reason does.
    """
    parts = failure_error_parts(error)
    reason = parts["reason"]
    if reason not in _CHAT_NAV_REASON_MESSAGES:
        return {"name": "Error",
                "message": "chat nav core refused",
                "reason": None, "params": {}}
    return {"name": parts["name"],
            "message": _CHAT_NAV_REASON_MESSAGES[reason],
            "reason": reason, "params": parts["params"]}


def chat_nav_verdict_or_none(
        verdict: Any, params: Any,
        page_order: Any) -> Optional[Dict[str, Any]]:
    """Exact TS verdict consistent with the staged facts.

    TS emits only {matched, page_id, page_index}: no text, no
    open hint or no phrase hit is {False, None, -1}; otherwise
    the first hit in catalogue order wins. Anything else --
    extra keys, a page that never hit, an index wrapping or
    mismatching page_id, bool-as-index -- is garbage.
    """
    if type(verdict) is not dict or type(params) is not dict:
        return None
    verdict = _exact_view(verdict)
    params = _exact_view(params)
    if set(verdict) != {"matched", "page_id", "page_index"}:
        return None
    if type(page_order) not in (list, tuple) \
            or not 0 < len(page_order) <= 256:
        return None
    order = list(page_order)
    if any(type(page) is not str or not page for page in order) \
            or len(set(order)) != len(order):
        return None
    has_text = params.get("has_text")
    open_hint = params.get("open_hint")
    hits = params.get("page_hits")
    if type(has_text) is not bool or type(open_hint) is not bool:
        return None
    if type(hits) is not list or len(hits) != len(order) \
            or any(type(hit) is not bool for hit in hits):
        return None
    expected: Dict[str, Any] = {
        "matched": False, "page_id": None, "page_index": -1}
    if has_text and open_hint:
        for index, hit in enumerate(hits):
            if hit:
                expected = {"matched": True,
                            "page_id": order[index],
                            "page_index": index}
                break
    matched = verdict.get("matched")
    page_id = verdict.get("page_id")
    page_index = verdict.get("page_index")
    if type(matched) is not bool or type(page_index) is not int \
            or not (page_id is None or type(page_id) is str):
        return None
    judged = {"matched": matched, "page_id": page_id,
              "page_index": page_index}
    return judged if judged == expected else None


# -- shared threads (share-check 2026-12-27) --
# Residual faces after skill_share (market-check): the shared-thread
# store/router trusted include_unassigned truthiness ("false" exposed
# the __unassigned__ quarantine to any member), split bare-string /
# dict principals into characters/keys, and echoed tampered stored
# rows verbatim (newline/5000-char title, 103 participants, ghost
# active_bot forged into the handoff event, 100k message content).
SHARED_TITLE_MAX_CHARS = 200
SHARED_BOT_MAX_CHARS = 120
SHARED_MAX_PARTICIPANTS = 20
SHARED_MESSAGE_MAX_CHARS = 8000
SHARED_THREAD_ID_MAX_CHARS = 200


def shared_thread_id_or_none(value: Any) -> Optional[str]:
    # Generated ids are single tokens (shared-<hex>); a spaced/
    # NBSP/reserved spelling previously listed as a second
    # thread get could never reach.  Session-token authority.
    if type(value) is not str \
            or len(value) > SHARED_THREAD_ID_MAX_CHARS + 64:
        return None
    from .session_value import session_id_or_none
    label = session_id_or_none(
        unicodedata.normalize("NFC", value),
        SHARED_THREAD_ID_MAX_CHARS)
    if not label or label.casefold() in RESERVED_SPACE_IDS:
        return None
    # Chat check f: namespace/ADS thread ids listed beside
    # the generated shared-<hex> shape get could never reach.
    from .grant_value import _colon_shadow, _encoded_shadow
    from .principal_names import reserved_principal_identity
    if reserved_principal_identity(label) \
            or _colon_shadow(label) or _encoded_shadow(label) \
            or label.casefold().endswith(WINDOWS_ADS_SUFFIXES):
        return None
    # Chat check g: dot/speaker namespace thread ids listed
    # beside the generated shape; participant authority judges.
    from .human_value import judged_participant_id
    if judged_participant_id(label) is None:
        return None
    return label


SHARED_UNASSIGNED_OWNER = "__unassigned__"


def _shared_identity_shadow(clean: str) -> bool:
    # Chat check f: namespace (agent:/bot:), ADS, encoded,
    # traversal, Windows-device and PUA spellings posed as a
    # second participant/owner beside the bare name; the
    # participant authority only refused role:/principal:.
    from .grant_value import _colon_shadow, _encoded_shadow
    from .path_value import _windows_alias_stem
    from .principal_names import reserved_principal_identity
    if reserved_principal_identity(clean) \
            or _colon_shadow(clean) or _encoded_shadow(clean) \
            or clean.casefold().endswith(WINDOWS_ADS_SUFFIXES):
        return True
    if any(unicodedata.category(char) == "Co" for char in clean):
        return True
    parts = clean.replace("\\", "/").split("/")
    if ".." in parts:
        return True
    return _windows_alias_stem(clean)


def _shared_substance(clean: str) -> bool:
    # Share-check-c: pure-punctuation names ("!!!") posed as a
    # participant/owner identity; a letter/digit/symbol (★/emoji
    # bot names keep working) is the minimum substance.
    return any(unicodedata.category(c)[0] in "LNS" for c in clean)


def shared_owner_or_none(value: Any) -> Optional[str]:
    """Shared-thread owner judgement (thread check b).

    Before this the owner was only normalize_principal()-folded:
    role:admin, secret-shaped, newline, bidi and 5000-char owners
    stored and rode back verbatim, and a secret-shaped owner was
    listable by presenting that secret as a principal.  Only a
    judged principal (principal_names authority, human: folded)
    or the exact unassigned quarantine marker survives.
    """
    if type(value) is str and value == SHARED_UNASSIGNED_OWNER:
        return SHARED_UNASSIGNED_OWNER
    # Participant-check-c: NBSP/multi-space shadow owners split
    # from the canonical owner, and split-secret/noncharacter/
    # pure-mark owners rode; participant identity is judged by
    # the human_value sole authority, principal cap kept.
    from .human_value import judged_participant_id
    owner = judged_participant_id(value)
    if not owner or len(owner) > 128 \
            or not _shared_substance(owner) \
            or _shared_identity_shadow(owner):
        return None
    return owner


def stored_shared_owner(value: Any) -> str:
    return shared_owner_or_none(value) or ""


def shared_visible_principals(value: Any):
    """Visibility set in owner-canonical spelling (thread c).

    Owner judgement folds NBSP/multi-space to one space, but
    principals_or_empty kept the raw spacing, so an
    NBSP-spelled principal could not see its own thread in
    list or get.  Same canonicalisation on both sides.
    """
    from .principal_names import principals_or_empty
    out = set()
    for principal in principals_or_empty(value):
        owner = shared_owner_or_none(principal)
        if owner and owner != SHARED_UNASSIGNED_OWNER:
            out.add(owner)
    return frozenset(out)


def shared_bot_name_or_none(value: Any) -> Optional[str]:
    """Shared-thread participant identity (participant-check-b).

    "bot"/"human:bot" and NFD/NFC spellings are one participant,
    never two gate entries; the reserved ``role:`` namespace and
    the ``__unassigned__`` quarantine marker never pose as a bot.
    """
    # Participant-check-c: the draft-label face let NBSP shadow
    # spellings list one bot twice and split-secret/noncharacter/
    # CGJ/VS/pure-mark names ride; delegate to the participant
    # identity sole authority, shared cap kept.
    from .human_value import judged_participant_id
    clean = judged_participant_id(value)
    if not clean or len(clean) > SHARED_BOT_MAX_CHARS \
            or not _shared_substance(clean) \
            or _shared_identity_shadow(clean):
        return None
    # ci35/thread-c: a bot name is a display name -- the
    # fullwidth spelling is the name as chosen, not a shadow
    # to fold to ASCII.  Validation above still judges the
    # folded identity (reserved/shadow/secret); only the
    # presentation keeps NFC + Zs-collapsed original spelling
    # (human: prefix stripped, as one participant).
    display = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in unicodedata.normalize(
                    "NFC", str.__str__(value))).split())
    while display[:6].casefold() == "human:":
        display = display[6:].strip()
    # Participant-check-d: the fullwidth human： prefix folded
    # to alice in judgement but displayed as a second
    # namespace identity beside her.
    if unicodedata.normalize("NFKC", display).casefold() \
            .startswith("human:"):
        return clean
    if display and len(display) <= SHARED_BOT_MAX_CHARS \
            and judged_participant_id(display) == clean:
        return display
    return clean


def shared_participants_or_empty(value: Any) -> List[str]:
    """Stored participants JSON/list -> clean bounded participant list.

    Exact list only (a bare string/dict never splits), each entry a
    bounded single-line label, duplicates folded, capped at the
    create-face maximum.  Garbage entries drop, never ride.
    """
    if type(value) is str:
        if len(value) > 65536:
            return []
        try:
            value = json.loads(value)
        except (json.JSONDecodeError, ValueError, RecursionError):
            return []
    if type(value) is not list:
        return []
    out: List[str] = []
    seen = set()
    # Participant-check-d: 1000 garbage entries ate the scan
    # slice and hid real participants behind them; garbage
    # does not eat the judged cap (examined still bounded).
    for item in list.__getitem__(value, slice(10000)):
        name = shared_bot_name_or_none(item)
        if name:
            from .human_value import judged_participant_id
            key = judged_participant_id(name) or name
            if key not in seen:
                seen.add(key)
                out.append(name)
            if len(out) >= SHARED_MAX_PARTICIPANTS:
                break
    return out


def shared_participant_names_or_none(
        value: Any,
        max_participants: Any = SHARED_MAX_PARTICIPANTS,
) -> Optional[List[str]]:
    """Participants argument for gates: bare string is ONE name.

    None reads empty (no participants to gate); dict/container-entry
    garbage reads None so callers fail closed instead of iterating
    keys/characters through a membership gate.
    """
    if type(max_participants) is not int \
            or not 1 <= max_participants <= 1000:
        return None
    if value is None:
        return []
    if type(value) is str:
        name = shared_bot_name_or_none(value)
        return [name] if name else None
    if type(value) not in (list, tuple):
        return None
    if len(value) > 1000:
        return None
    out = []
    seen = set()
    for item in value:
        name = shared_bot_name_or_none(item)
        if not name:
            return None
        from .human_value import judged_participant_id
        key = judged_participant_id(name) or name
        if key not in seen:
            seen.add(key)
            out.append(name)
    # Gate lists obey the participant cap; duplicates fold
    # instead of inflating the gate scan.  The create face passes
    # its raw cap so an over-cap create is space-checked whole
    # and refused by the store count, not a gate 404
    # (share-check-c).
    return out if len(out) <= max_participants else None


def stored_shared_title(value: Any) -> str:
    return chat_label_or_none(value, SHARED_TITLE_MAX_CHARS) or ""


def stored_shared_active_bot(value: Any, participants: List[str]) -> str:
    name = shared_bot_name_or_none(value)
    return name if name and name in participants else ""


def _shared_token(value: Any, allowed) -> str:
    # Thread check c / chat check f: one shadow-token
    # authority for role/status/kind spellings.
    return _shadow_token(value, allowed)


def stored_shared_message(
        row: Any, participants: Any = None) -> Dict[str, Any]:
    # Chat check e: a short/garbage row crashed unpacking and
    # bot_name used the label face, so role:admin and NBSP
    # shadow bots rode; participant identity is the shared-bot
    # authority.  Garbage rows read an empty message.
    if type(row) not in (list, tuple) or len(row) != 6:
        return {"seq": 0, "bot_name": "", "role": "",
                "kind": "message", "content": "",
                "created_at": 0.0}
    seq, bot_name, role, kind, content, created_at = row
    clean_kind = _shared_token(kind, ("message", "event")) \
        or "message"
    clean_role = _shared_token(
        role, ("bot", "event", "user", "assistant"))
    clean_bot = shared_bot_name_or_none(bot_name) or ""
    # Thread check c: a ghost non-participant bot message rode
    # attributed; unattributed when participants are known.
    if participants is not None and clean_bot not in participants:
        clean_bot = ""
    text = content if type(content) is str else ""
    if chat_content_or_none(text) is None:
        text = text[:SHARED_MESSAGE_MAX_CHARS]
        if chat_content_or_none(text) is None:
            text = ""
    return {
        "seq": stored_turn(seq),
        "bot_name": clean_bot,
        "role": clean_role,
        "kind": clean_kind,
        "content": text[:SHARED_MESSAGE_MAX_CHARS],
        "created_at": stored_epoch(created_at),
    }


# -- thread check 2026-12-27 --
# Residual shared-thread faces: evil str subclasses crashed
# create/append/handoff/get through draft strip hooks (secret-
# bearing errors), stored kind/role __eq__ hooks ran, and the
# exact-type rule now covers role/status/turn/content/label/
# epoch/limit so subclass hooks never run on any chat face.


# assistant-ui audit (20261229, MIT, design learned, no code
# taken): chat primitives offer edit/regenerate with message
# branching -- editing a past user message or regenerating an
# assistant reply forks a new branch, the original branch stays
# viewable.  Jarvis had no sole authority naming when a fork may
# happen; in-place history rewrite would silently change what
# the human saw and what downstream tool calls rested on.
_BRANCH_ACTIONS = ("edit", "regenerate")
MAX_MESSAGE_BRANCHES = 100
MAX_BRANCH_ID = 128


def judged_message_branch(action, *, role, message_id, parent_id,
                          preserve_original, run_in_progress,
                          branch_count):
    if type(action) is not str or action not in _BRANCH_ACTIONS:
        return None
    if type(role) is not str or role not in USER_ASSISTANT_ROLES:
        return None
    if type(preserve_original) is not bool \
            or type(run_in_progress) is not bool:
        return None
    if type(branch_count) is not int \
            or not 0 <= branch_count <= MAX_MESSAGE_BRANCHES:
        return None
    for value in (message_id, parent_id):
        if type(value) is not str or not value.strip() \
                or len(value) > MAX_BRANCH_ID:
            return None
    if parent_id != message_id:
        return "refuse_parent_mismatch"
    if not preserve_original:
        return "refuse_in_place_history_rewrite"
    if action == "edit" and role != "user":
        return "refuse_edit_assistant"
    if action == "regenerate" and role != "assistant":
        return "refuse_regenerate_user"
    if run_in_progress:
        return "refuse_run_in_progress"
    if branch_count >= MAX_MESSAGE_BRANCHES:
        return "refuse_branch_limit"
    return "fork_branch"


def message_branch_may_fork(action, **kwargs) -> bool:
    return judged_message_branch(action, **kwargs) == "fork_branch"


# Zulip audit (20261229, queue 123, Apache-2.0, design learned,
# no code taken): topic-based threading binds every message to a
# named stream + topic so conversations stay findable instead of
# scattering.  Jarvis had no sole authority naming when a topic
# message may route; cross-Space mentions and unapproved external
# sends must never ride a topic.


MAX_TOPIC_NAME = 128


def judged_topic_message_route(*, space_id, topic,
                               sender_is_member, mentions,
                               space_members, external, approved,
                               history_kept):
    for value in (sender_is_member, external, approved,
                  history_kept):
        if type(value) is not bool:
            return None
    if type(space_id) is not str or not space_id.strip() \
            or len(space_id) > MAX_TOPIC_NAME:
        return None
    if type(topic) is not str or len(topic) > MAX_TOPIC_NAME:
        return None
    if type(mentions) not in (tuple, list) \
            or type(space_members) not in (tuple, list):
        return None
    for group in (mentions, space_members):
        if any(type(item) is not str or not item.strip()
               for item in group):
            return None
        if len(set(group)) != len(group):
            return None
    if not topic.strip():
        return "refuse_no_topic"
    if topic.strip() in ("*", "#", "all"):
        return "refuse_wildcard_topic"
    if not sender_is_member:
        return "refuse_sender_not_member"
    if any(item not in space_members for item in mentions):
        return "refuse_mention_outside_space"
    if external and not approved:
        return "refuse_external_needs_approval"
    if not history_kept:
        return "refuse_history_not_kept"
    return "route_to_topic"


def topic_message_may_route(**kwargs) -> bool:
    return judged_topic_message_route(**kwargs) == "route_to_topic"


# Rocket.Chat audit (queue 124, 20261229, MIT outside ee/ and
# apps/meteor/ee/, design learned, no code taken): omnichannel
# brings website/WhatsApp/SMS customer conversations into the
# team workspace, routed to departments and agents.  Jarvis had
# messaging rules (owner sees incoming and reply basis, auto-
# reply only by owner rules and pausable, outbound always asks)
# but no sole authority naming when an external conversation may
# be routed to a Bot.  Stricter than upstream: hidden incoming
# or hidden reply basis refuses, auto-reply without owner rules
# or without a pause switch refuses, unapproved external send
# refuses, unnamed department/agent refuses, garbage reads None
# and never routes.


_OMNICHANNEL_SOURCES = ("website", "whatsapp", "sms", "email",
                        "telegram")


def judged_omnichannel_conversation(*, source, space_id, department,
                                    agent, owner_sees_incoming,
                                    reply_basis_visible, auto_reply,
                                    auto_reply_rules,
                                    auto_reply_pausable,
                                    external_send_approved):
    if type(source) is not str or source not in _OMNICHANNEL_SOURCES:
        return None
    if type(space_id) is not str or not space_id.strip() \
            or len(space_id) > MAX_BRANCH_ID:
        return None
    for flag in (owner_sees_incoming, reply_basis_visible, auto_reply,
                 auto_reply_rules, auto_reply_pausable,
                 external_send_approved):
        if type(flag) is not bool:
            return None
    if type(department) is not str or type(agent) is not str:
        return None
    if not department.strip():
        return "refuse_unnamed_department"
    if not agent.strip():
        return "refuse_unnamed_agent"
    if not owner_sees_incoming:
        return "refuse_owner_cannot_see_incoming"
    if not reply_basis_visible:
        return "refuse_reply_basis_hidden"
    if auto_reply and not auto_reply_rules:
        return "refuse_auto_reply_without_owner_rules"
    if auto_reply and not auto_reply_pausable:
        return "refuse_auto_reply_not_pausable"
    if not external_send_approved:
        return "refuse_external_send_unapproved"
    return "route_conversation"


def omnichannel_conversation_may_route(**kwargs) -> bool:
    return judged_omnichannel_conversation(**kwargs) == \
        "route_conversation"
