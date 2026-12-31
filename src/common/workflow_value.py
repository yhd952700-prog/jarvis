"""Workflow judgement (workflow check 2026-12-26).

Single authority for the store shape of a workflow as
``src/workflow/store.py`` owns it: definitions, runs and
triggers (write faces refuse, read faces clean stored rows
and never rewrite them).  Definition *graph* judgement
(nodes/edges/conditions/trigger normalisation) stays with
the TS core ``sidecar/src/workflow-definition.ts``; this
module judges only the shape around it, so a definition the
core normalised always passes, while a direct store caller
can no longer land a list name (sqlite bind crash), an
``enabled="false"`` that reads enabled, a garbage interval
that crashes ``sync_triggers`` *after* the definition row
landed (half-created definition), a daily ``99:99`` that
crashes ``_next_daily_due``, an unknown trigger type that
lands as a dead row, list inputs/payloads, a string
``def_version``, list owners/space (repr identity), or a
bare-string owners filter split per character (``"alice"``
invisible, owner ``"a"`` visible).  Stored bad rows
(``enabled='false'``, non-dict JSON, garbage version /
segment / timestamps) crashed or rode out verbatim into
consumers that call ``.get`` on them.

Primitive shape judgement (id/label/text/int/epoch) is
delegated to ``src/common/step_value.py`` -- one authority,
no second copy.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES

import json
import math
import re
import time
import unicodedata
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from src.common.catalog_value import label_or_none as _catalog_label
from src.common.step_value import step_int_or_none
from src.common.policy_value import safe_attr as _safe_attr
from src.common.policy_value import exact_str_or_none
from src.common.grant_value import _named_entity_shadow
from src.common.path_value import filler_or_noncharacter
from src.common.policy_value import is_noncharacter
from src.common.policy_value import stored_flag_or_none as _stored_flag_or_none
from src.common.policy_value import WHITESPACE_JOINER_CHARS

WORKFLOW_NAME_MAX_CHARS = 500
WORKFLOW_VERSION_MAX = 1000000
WORKFLOW_TRIGGERS_MAX = 200
WORKFLOW_INTERVAL_MAX_SECONDS = 7 * 24 * 3600
WORKFLOW_PAYLOAD_MAX_CHARS = 2000000
WORKFLOW_SEGMENT_MAX = 1000000
WORKFLOW_MAX_STEPS_MAX = 100000
WORKFLOW_TIMEOUT_MAX_SECONDS = 86400

TRIGGER_TYPES = ("manual", "interval", "daily", "event")
DURABLE_STATES = ("", "active", "no_space", "invalid_space")
RUN_STATUSES = (
    "pending", "running", "waiting_approval",
    "completed", "failed", "cancelled")
NODE_TYPES = (
    "start", "end", "task", "agent", "approval", "review",
    "notify", "archive", "parallel", "join")
GOAL_STATES = (
    "pending", "queued", "running", "waiting_approval",
    "completed", "failed", "cancelled", "interrupted",
    "error", "stopped")
WORKFLOW_EPOCH_MAX = 4102444800.0  # 2100-01-01 UTC
WORKFLOW_FUTURE_TOLERANCE_SECONDS = 300.0

_TIME_PATTERN = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")

WORKFLOW_OWNERS_MAX = 1000
WORKFLOW_PAYLOAD_DEPTH_MAX = 64
WORKFLOW_PAYLOAD_NODES_MAX = 200000


_exact_str = exact_str_or_none  # sole authority (ci-other-cluster-a18)


_is_noncharacter = is_noncharacter


def _is_invisible_identity(char: str) -> bool:
    if char in JOINER_CHARS:
        return False
    return unicodedata.category(char) in UNSAFE_TEXT_CATEGORIES or char == "\u034f" or (
        "\ufe00" <= char <= "\ufe0f") or (
        "\U000e0100" <= char <= "\U000e01ef") or _is_noncharacter(char)


def _secret_shaped(text: str) -> bool:
    # Recipient email in approval reason prose is identity,
    # not a credential (ci45 inbox triage workflow inputs).
    import re as _re
    text = _re.sub(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        "对方", text)
    from src.common.compliance_value import _contains_secret_joined
    from src.common.protocol_value import decoded_identity_text
    from src.common.redaction import contains_secret
    # Leet/synonym/QP secret (workflow-check-h): "p@ssword <v>" /
    # "magic_link <v>" / "token\u2236 <v>" / "=73k-..." /
    # "sk_-..." rode description/error/payload values while
    # compliance/session faces already refused them; judgement
    # delegates the joined-secret authority, no local copy.
    if _contains_secret_joined(text):
        return True
    if contains_secret(text):
        return True
    # Encoded / unicode-hyphen secret (workflow-check-g):
    # ``%73k-...`` / ``sk&#45;...`` / ``sk\u2010...`` rode
    # description/error/summary while the plain spelling was
    # refused; decoding delegates to the protocol authority.
    decoded = decoded_identity_text(text)
    folded = "".join(
        "-" if char in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uff0d"
        else char for char in decoded)
    if contains_secret(folded):
        return True
    # A secret split by spaces / Zs / invisible inserts still
    # reads secret once compacted (workflow-check-f).
    compact = "".join(
        char for char in folded
        if not char.isspace()
        and unicodedata.category(char) != "Zs"
        and not _is_invisible_identity(char))
    return compact != text and contains_secret(compact)


_entity_shadow = _named_entity_shadow  # sole authority (ci-other-cluster-a18)


_filler = filler_or_noncharacter  # sole authority (ci-other-cluster-a18)


_LABELLED_HINTS = (
    "pin", "bank", "credit", "magic", "tax", "ssh", "invite",
    "reset", "account", "score", "code", "link", "secret",
    "password", "token", "身份证", "信用", "手机", "银行卡")


def _space_or_labelled(text: str) -> bool:
    """Space-token / labelled second identity (workflow-i).

    ``teacher account:alice`` / ``team nu11`` /
    ``lead human<CJK>alice`` rode label/name/text/payload
    beside the bare identity while report/member/executor
    faces already refused them; judgement delegates to the
    mascot authority, prose (``token count 5`` / ``bank
    account explained`` / ``password manager notes``) keeps.
    Hint prescreen keeps long body text linear.
    """
    if " " not in text and not any(
            hint in text.casefold() for hint in _LABELLED_HINTS):
        return False
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    if " " in text and _space_token_identity_refused(text):
        return True
    return any(hint in text.casefold()
               for hint in _LABELLED_HINTS) \
        and _labelled_bad_text(text)


def _namespace_identity(text: str) -> bool:
    """Namespace/reserved identity (workflow-i): ``account:`` /
    ``tenant:`` / ``human:alice`` posed beside the bare id on
    id/label/space/owner/attribution/receipt while member/
    metrics faces already refused them; ``read:docs`` /
    ``llama3:8b`` keep.  Delegates to mascot/principal."""
    if ":" not in text:
        return False
    from src.common.mascot_value import _synonym_namespace_refused
    from src.common.principal_names import (
        reserved_principal_identity)
    return _synonym_namespace_refused(text) \
        or reserved_principal_identity(text)


def _sensitive_key(key: str) -> bool:
    """Sensitive payload key (workflow-i): bank_account /
    pin_code / nested ssh_key / magic_link / credit_score
    rode inputs/variables/node config beside the secret
    values already refused; judgement delegates to the
    privacy plaintext-field authority, author/token_count/
    country_code keep."""
    if key == "token":
        return False  # g/h定版: {"token": "t"} keeps
    if key == "value":
        # Structural condition key ({"field","op","value"}):
        # refusing it killed every conditional edge in
        # normalise_definition (CI shard41).  The value itself
        # is still secret-shape judged as a payload string.
        return False
    from src.common.privacy_value import _is_plaintext_field
    return _is_plaintext_field(key) \
        or _namespace_identity(key) or _space_or_labelled(key)


_VARIANT_PUNCT = {
    "\u3002": ".", "\uff0e": ".", "\u2024": ".", "\u00b7": ".",
    "\u2022": ".", "\u2219": ".", "\u22c5": ".",
    "\u2044": "/", "\uff0f": "/", "\u29f8": "/", "\u2571": "/",
    "\u2236": ":", "\uff1a": ":", "\u02f8": ":", "\ua789": ":",
    "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-",
    "\u2014": "-", "\u2015": "-", "\u2212": "-", "\uff0d": "-",
    "\uff3c": "\\", "\u29f5": "\\",
}
_LEET = {"0": "o", "1": "l", "3": "e", "4": "a", "5": "s",
         "7": "t", "@": "a", "$": "s"}


def _qp_decode(text: str) -> str:
    """QP ``=XX`` decoding (workflow-check-h).

    The protocol authority covers entity/percent/escape; QP
    is the one encoding it does not cover (same contract as
    catalog ``decoded_squashed_key``), so ``compl=65ted`` /
    ``f=61lse`` / ``=73k-...`` read their true spelling.
    Judgement only, bounded like the catalog helper.
    """
    if "=" not in text or len(text) > 4096:
        return text
    return re.sub(
        r"=([0-9a-fA-F]{2})",
        lambda m: chr(int(m.group(1), 16)), text)


def _variant_fold(text: str) -> str:
    return "".join(_VARIANT_PUNCT.get(char, char) for char in text)


def _leet_fold(text: str) -> str:
    return "".join(_LEET.get(char, char) for char in text)


def _has_visible_base(text: str) -> bool:
    return any(
        not unicodedata.category(char).startswith("M")
        and char not in JOINER_CHARS
        and not char.isspace()
        and unicodedata.category(char) != "Zs"
        for char in text)


def _judged_label(
        value: Any, *, descriptive: bool = False) -> Optional[str]:
    """Canonical label via the catalog authority.

    NFC/Zs spellings are one identity; CGJ / variation
    selectors / Zl/Zp / noncharacters / pure combining marks
    and split secrets are refused.  "" stays a valid label.
    Named-entity spellings (``alice&ampbob`` / ``caf&eacute;``)
    are a second identity beside the bare name and refuse on
    every label face (workflow-check-g; entity judgement
    delegates to the grant authority).  Identity labels also
    refuse injection separators and edge punctuation
    (``alice;bob`` / ``[alice]`` / ``-alice``); a descriptive
    workflow name keeps its punctuation.
    """
    text = _exact_str(value)
    if text is None or len(text) > 500 + 1024:
        return None
    if not text.strip():
        return ""
    judged = _catalog_label(text, 500)
    if judged is None or _entity_shadow(judged) \
            or _space_or_labelled(judged) \
            or _namespace_identity(judged):
        return None
    if descriptive is not True and judged:
        from src.common.principal_names import identity_edge_refused
        if any(char in ";|?#,<>" for char in judged) \
                or identity_edge_refused(judged):
            return None
    return judged


def workflow_id_or_none(value: Any) -> Optional[str]:
    text = _exact_str(value)
    if text is None or len(text) > 200 + 1024:
        return None
    judged = _catalog_label(text, 200)
    if not judged or " " in judged or _entity_shadow(judged) \
            or _namespace_identity(judged) \
            or _space_or_labelled(judged):
        return None
    from src.common.principal_names import identity_edge_refused
    if any(char in ";|?#,<>[]{}()" for char in judged) \
            or identity_edge_refused(judged):
        return None
    return judged


def workflow_label_or_none(value: Any) -> Optional[str]:
    """Bounded single-line label; "" is a valid empty label."""
    return _judged_label(value)


def workflow_name_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    return _judged_label(value, descriptive=True)


def workflow_text_or_none(value: Any) -> Optional[str]:
    """Canonical bounded body text; secret/invisible refused.

    Emoji variation selectors and ZWNJ/ZWJ names stay
    legitimate body text; Zl/Zp, CGJ, noncharacters, other
    format/control characters and split secrets do not ride
    into descriptions, comments, reasons or errors.
    """
    if value is None:
        return ""
    text = _exact_str(value)
    if text is None or len(text) > 20000:
        return None
    text = unicodedata.normalize("NFC", text)
    for char in text:
        if char in WHITESPACE_JOINER_CHARS:
            continue
        if "\ufe00" <= char <= "\ufe0f" or \
                "\U000e0100" <= char <= "\U000e01ef":
            continue
        if _is_invisible_identity(char):
            return None
    if text.strip() and not _has_visible_base(text):
        return None
    # Filler glyphs (Hangul/braille blank, object replacement)
    # posed as a visible description/error (workflow-check-g;
    # judgement delegates to the path authority).
    if _filler(text):
        return None
    if _space_or_labelled(text):
        return None
    if _secret_shaped(text):
        return None
    return text


workflow_bool_or_none = _stored_flag_or_none  # sole authority (ci-other-cluster-b13)


def workflow_version_or_none(value: Any) -> Optional[int]:
    return step_int_or_none(value, 1, WORKFLOW_VERSION_MAX) \
        if type(value) is int else None


def workflow_max_steps_or_none(value: Any) -> Optional[int]:
    """True bounded step cap; NaN/str/huge never disable the loop guard."""
    return step_int_or_none(value, 1, WORKFLOW_MAX_STEPS_MAX) \
        if type(value) is int else None


def workflow_now_or_none(value: Any) -> Optional[float]:
    """Bounded epoch; huge ints refuse instead of crashing.

    A near-future simulation clock stays legitimate (expiry
    scans), but year-9999 / astronomical stamps never pin a
    row fresh forever.
    """
    if type(value) is int:
        if not 0 <= value <= WORKFLOW_EPOCH_MAX:
            return None
        return float(value)
    if type(value) is float:
        if not math.isfinite(value) \
                or not 0 <= value <= WORKFLOW_EPOCH_MAX:
            return None
        return value + 0.0
    return None


def _past_epoch_or_none(
        value: Any, *, future_seconds: float =
        WORKFLOW_FUTURE_TOLERANCE_SECONDS) -> Optional[float]:
    judged = workflow_now_or_none(value)
    if type(future_seconds) not in (int, float) \
            or not math.isfinite(future_seconds):
        return None
    if judged is None or judged > time.time() + future_seconds:
        return None
    return judged


def workflow_timeout_or_none(
        value: Any, *, default: int, low: int = 1) -> int:
    """Node timeout seconds: garbage value/default/low judged."""
    judged_low = low if type(low) is int else 1
    judged_low = max(0, min(WORKFLOW_TIMEOUT_MAX_SECONDS, judged_low))
    judged_default = default if type(default) is int else 600
    judged_default = max(
        judged_low,
        min(WORKFLOW_TIMEOUT_MAX_SECONDS, judged_default))
    judged = step_int_or_none(value, -10 ** 9, 10 ** 12) \
        if type(value) is int else None
    if judged is None:
        return judged_default
    return max(judged_low,
               min(WORKFLOW_TIMEOUT_MAX_SECONDS, judged))


def workflow_segment_or_none(value: Any) -> int:
    judged = step_int_or_none(value, 0, WORKFLOW_SEGMENT_MAX) \
        if type(value) is int else None
    return judged if judged is not None else 0


def workflow_segment_strict_or_none(value: Any) -> Optional[int]:
    """Write-face segment: true bounded int only, garbage None."""
    return step_int_or_none(value, 0, WORKFLOW_SEGMENT_MAX) \
        if type(value) is int else None


def _payload_key_or_none(key: Any) -> Optional[str]:
    if type(key) is not str or len(key) > 1000:
        return None
    if key == "":
        return ""
    canonical = " ".join(
        "".join(
            " " if unicodedata.category(char) == "Zs" else char
            for char in unicodedata.normalize("NFC", key)).split())
    if not canonical or len(canonical) > 1000:
        return None
    if any(_is_invisible_identity(char) for char in canonical):
        return None
    if _filler(canonical) or _entity_shadow(canonical):
        return None
    if not _has_visible_base(canonical):
        return None
    if _secret_shaped(canonical) or _sensitive_key(canonical):
        return None
    return canonical


def _payload_string_or_none(value: str) -> Optional[str]:
    text = unicodedata.normalize("NFC", value)
    for char in text:
        if char in WHITESPACE_JOINER_CHARS:
            continue
        if "\ufe00" <= char <= "\ufe0f" or \
                "\U000e0100" <= char <= "\U000e01ef":
            continue
        if _is_invisible_identity(char):
            return None
    if _filler(text):
        return None
    if _space_or_labelled(text):
        return None
    # Secret-shaped payload values (workflow-check-h): inputs /
    # variables / definition node labels stored the secret
    # verbatim and echoed it on read, while graph variables
    # already cleaned it; one judgement for every payload.
    if _secret_shaped(text):
        return None
    return text


def workflow_payload_or_none(
        value: Any) -> Optional[Dict[str, Any]]:
    """Judged copy of a bounded strict-JSON dict; None reads empty.

    Evil subclasses, NaN/Infinity, surrogates, invisible /
    shadow-duplicate keys and unbounded depth/nodes/chars
    never land.  The returned copy is canonical (NFC keys
    and strings, Zs-folded keys, -0.0 normalised), so a
    caller mutating its dict after judgement cannot refill
    the accepted payload.
    """
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    budget = {"nodes": 0, "chars": 0}

    def judged(item: Any, depth: int) -> Tuple[bool, Any]:
        budget["nodes"] += 1
        if budget["nodes"] > WORKFLOW_PAYLOAD_NODES_MAX \
                or depth > WORKFLOW_PAYLOAD_DEPTH_MAX:
            return False, None
        kind = type(item)
        if item is None or kind is bool:
            return True, item
        if kind is int:
            # Beyond JS safe integer the sidecar reads back a
            # different number (workflow-check-g).
            return (abs(item) <= 9007199254740991), item
        if kind is float:
            return math.isfinite(item), item + 0.0
        if kind is str:
            if len(item) > WORKFLOW_PAYLOAD_MAX_CHARS:
                return False, None
            budget["chars"] += len(item)
            if budget["chars"] > WORKFLOW_PAYLOAD_MAX_CHARS:
                return False, None
            text = _payload_string_or_none(item)
            return text is not None, text
        if kind is list:
            if len(item) > WORKFLOW_PAYLOAD_NODES_MAX \
                    - budget["nodes"]:
                return False, None
            out_list: List[Any] = []
            for child in item:
                ok, copied = judged(child, depth + 1)
                if not ok:
                    return False, None
                out_list.append(copied)
            return True, out_list
        if kind is dict:
            if len(item) > WORKFLOW_PAYLOAD_NODES_MAX \
                    - budget["nodes"]:
                return False, None
            out_dict: Dict[str, Any] = {}
            seen_folds = set()
            for key, child in item.items():
                canonical = _payload_key_or_none(key)
                if canonical is None or canonical in out_dict:
                    return False, None
                # Encoded/fullwidth/case shadow duplicate key
                # (``&#97;`` / ``%61`` / fullwidth ``enabled``
                # beside the exact key) is a second identity
                # for the same field (workflow-check-g;
                # decoding delegates to protocol, folding to
                # principal shadow fold).
                from src.common.catalog_value import \
                    decoded_squashed_key
                # QP/variant shadow duplicate key (workflow-
                # check-h): "enabl=65d" / "enabled\u3002" beside
                # the exact key was a second identity the
                # entity/percent fold never saw; key identity
                # delegates to the catalog authority.  Pure
                # punctuation keys keep their exact identity.
                fold = decoded_squashed_key(canonical) or canonical
                # Leet shadow duplicate key (workflow-i):
                # "4uthor" beside "author" / "en4bled" beside
                # "enabled" was a second identity the decoded
                # fold never saw; folding delegates to the
                # retention shadow authority.
                from src.common.retention_value import shadow_word
                shadow = shadow_word(canonical)
                if fold in seen_folds or shadow in seen_folds:
                    return False, None
                seen_folds.add(fold)
                if shadow:
                    seen_folds.add(shadow)
                budget["chars"] += len(canonical)
                if budget["chars"] > WORKFLOW_PAYLOAD_MAX_CHARS:
                    return False, None
                ok, copied = judged(child, depth + 1)
                if not ok:
                    return False, None
                out_dict[canonical] = copied
            return True, out_dict
        return False, None

    ok, copied = judged(value, 0)
    if not ok or type(copied) is not dict:
        return None
    try:
        encoded = json.dumps(copied, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return None
    if len(encoded) > WORKFLOW_PAYLOAD_MAX_CHARS:
        return None
    return copied


def owners_or_none(value: Any) -> Optional[List[str]]:
    """Owner filter: bare string is one owner, never split.

    None means the filter shape itself is invalid (callers
    read empty, fail-closed); a judged list may be empty.
    Exact containers only, capped, secret-shaped identities
    refused (evil list iteration fabricated owners).
    """
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or len(value) > 100000:
        return None
    # Empty/duplicate prefix rows never hide a true owner
    # behind the cap (workflow-check-g): bounded scan,
    # collect distinct judged owners to the cap.
    owners: List[str] = []
    for item in value:
        label = _judged_label(item)
        if label is None:
            return None
        if label and label not in owners:
            owners.append(label)
            if len(owners) > WORKFLOW_OWNERS_MAX:
                return None
    return owners


def _next_daily_due(at: str, now: float) -> float:
    hour, minute = (int(part) for part in at.split(":", 1))
    current = datetime.fromtimestamp(now)
    candidate = current.replace(
        hour=hour, minute=minute, second=0, microsecond=0)
    if candidate.timestamp() <= now:
        candidate = candidate + timedelta(days=1)
    return candidate.timestamp()


def trigger_rows_or_none(
        raw: Any, *, now: float
) -> Optional[List[Tuple[int, str, Dict[str, Any], Optional[float]]]]:
    """Judged non-manual trigger rows, None invalid.

    Bounds mirror the TS definition core (interval seconds
    1..7 days, daily HH:MM, event name bounded); the store
    refuses what the core would never emit instead of
    crashing in ``int()`` / ``datetime.replace`` after the
    definition already landed.
    """
    judged_now = workflow_now_or_none(now)
    if judged_now is None:
        return None
    if raw is None:
        return []
    if type(raw) is not list \
            or len(raw) > WORKFLOW_TRIGGERS_MAX:
        return None
    rows: List[Tuple[int, str, Dict[str, Any],
                     Optional[float]]] = []
    for index, raw_trigger in enumerate(raw):
        trigger = workflow_payload_or_none(raw_trigger)
        if trigger is None:
            return None
        # Shadow trigger type (workflow-check-h): an encoded
        # "interv&#97;l" refused the whole definition while a
        # shadow node type / stored trigger type already read
        # its true word; one vocabulary judgement.
        kind = _shadow_word(trigger.get("type", "manual"))
        if kind not in TRIGGER_TYPES:
            return None
        trigger["type"] = kind
        if kind == "manual":
            continue
        next_due: Optional[float] = None
        if kind == "interval":
            raw_seconds = trigger.get("every_seconds")
            seconds = step_int_or_none(
                raw_seconds, 1, WORKFLOW_INTERVAL_MAX_SECONDS) \
                if type(raw_seconds) is int else None
            if seconds is None:
                return None
            next_due = judged_now + seconds
        elif kind == "daily":
            at = trigger.get("at")
            if type(at) is not str:
                return None
            at = _variant_fold(unicodedata.normalize(
                "NFKC", at.strip()))
            match = _TIME_PATTERN.fullmatch(at)
            if match is None:
                return None
            trigger["at"] = f"{int(match.group(1)):02d}:{match.group(2)}"
            next_due = _next_daily_due(trigger["at"], judged_now)
        elif kind == "event":
            event = _judged_label(trigger.get("event"))
            if not event or len(event) > 128:
                return None
            trigger["event"] = event
            filters = trigger.get("filters")
            if filters is not None:
                if type(filters) is not dict or len(filters) > 100:
                    return None
                judged_filters: Dict[str, str] = {}
                for key, item in filters.items():
                    judged_key = _judged_label(key)
                    judged_item = _judged_label(item)
                    if not judged_key or judged_item is None \
                            or judged_key in judged_filters:
                        return None
                    judged_filters[judged_key] = judged_item
                trigger["filters"] = judged_filters
        rows.append((index, kind, trigger, next_due))
    return rows


def _shadow_word(value: Any) -> str:
    """Recognisable shadow spelling of a vocabulary word.

    Encoded/filler/homoglyph spellings (``&#99;ompleted`` /
    ``completed``+filler) read the true word, never a phantom
    unknown status (workflow-check-g; decoding delegates to
    protocol, folding to principal shadow fold).
    """
    if type(value) is not str or len(value) > 128:
        return ""
    from src.common.principal_names import shadow_fold_text
    from src.common.protocol_value import decoded_identity_text
    # QP/variant/wrapped/leet spelling (workflow-check-h):
    # "compl=65ted" / "completed\u3002" / "[completed]" /
    # "c0mpleted" read unknown/running while the bare word
    # read completed; judgement spelling only.
    text = _variant_fold(_qp_decode(decoded_identity_text(value)))
    text = shadow_fold_text(text)
    text = "".join(
        " " if unicodedata.category(char) == "Zs" else char
        for char in text if not _is_invisible_identity(char))
    text = " ".join(text.split()).casefold()
    text = text.strip("[](){}<>\u00ab\u00bb\"\'`.,;:!?")
    return _leet_fold(text)


def workflow_shadow_word(value: Any) -> str:
    """Public shadow-word judgement for workflow vocabularies."""
    return _shadow_word(value)


def _clean_label(
        item: Dict[str, Any], key: str, *,
        descriptive: bool = False) -> None:
    if key in item:
        item[key] = _judged_label(
            item.get(key), descriptive=descriptive) or ""


def _clean_id(item: Dict[str, Any], key: str) -> None:
    if key in item:
        item[key] = workflow_id_or_none(item.get(key)) or ""


def _clean_body(item: Dict[str, Any], key: str) -> None:
    if key in item:
        item[key] = workflow_text_or_none(item.get(key)) or ""


def _clean_enum(
        item: Dict[str, Any], key: str, allowed: Tuple[str, ...],
        *, keep_unknown: bool = False) -> None:
    if key not in item:
        return
    word = _shadow_word(item.get(key))
    if word in allowed:
        item[key] = word
    elif keep_unknown is True:
        item[key] = _judged_label(item.get(key)) or ""
    else:
        item[key] = ""


def _clean_epoch(
        item: Dict[str, Any], key: str, *,
        future_seconds: float =
        WORKFLOW_FUTURE_TOLERANCE_SECONDS) -> None:
    if key in item:
        item[key] = _past_epoch_or_none(
            item.get(key), future_seconds=future_seconds)


def _clean_dict(item: Dict[str, Any], key: str) -> None:
    judged = workflow_payload_or_none(item.get(key))
    item[key] = judged if judged is not None else {}


def _clean_unknown_value(value: Any, depth: int = 0) -> Any:
    if depth > 16:
        return None
    if type(value) is str:
        return workflow_text_or_none(value) or ""
    if type(value) is dict:
        judged = workflow_payload_or_none(value)
        return judged if judged is not None else {}
    if type(value) in (list, tuple):
        return [_clean_unknown_value(item, depth + 1)
                for item in value[:1000]]
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 9007199254740991 else None
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    return None


def _clean_unknown(item: Dict[str, Any], known: Any) -> None:
    """Unknown stored keys never ride out verbatim (workflow-i).

    ``evil={"note": "my pin is 1234"}`` / ``bank_account`` /
    ``note="teacher account:alice"`` rode definition/run/
    trigger/graph/goal presentation beside the cleaned known
    fields; sensitive keys drop, other values clean by the
    same text/payload judgement, clean facts keep.
    """
    for key in list(item):
        if key in known:
            continue
        if type(key) is not str or _sensitive_key(key):
            del item[key]
        else:
            item[key] = _clean_unknown_value(item[key])


def workflow_definition_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_defs row; never rewrites."""
    item = dict(row) if type(row) is dict else {}
    item["enabled"] = workflow_bool_or_none(
        item.get("enabled")) is True
    version = workflow_version_or_none(item.get("version"))
    item["version"] = version if version is not None else 1
    _clean_dict(item, "definition")
    _clean_id(item, "def_id")
    _clean_label(item, "name", descriptive=True)
    for key in ("owner_account_id", "created_by"):
        _clean_label(item, key)
    _clean_body(item, "description")
    for key in ("created_at", "updated_at"):
        _clean_epoch(item, key)
    if item.get("created_at") is not None \
            and item.get("updated_at") is not None \
            and item["updated_at"] < item["created_at"]:
        item["updated_at"] = None
    _clean_unknown(item, {
        "enabled", "version", "definition", "def_id", "name",
        "owner_account_id", "created_by", "description",
        "created_at", "updated_at"})
    return item


def workflow_run_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_runs row; never rewrites.

    A recognisable shadow status reads its true status; an
    unknown stored status rides as its judged string
    (honest, not invented); summary counts only known ones.
    """
    item = dict(row) if type(row) is dict else {}
    for key in ("definition", "inputs", "variables",
                "trigger_payload"):
        _clean_dict(item, key)
    version = workflow_version_or_none(item.get("def_version"))
    item["def_version"] = version if version is not None else 1
    raw_segment = item.get("durable_segment")
    segment = step_int_or_none(
        raw_segment, 0, WORKFLOW_SEGMENT_MAX) \
        if type(raw_segment) is int else None
    item["durable_segment"] = segment if segment is not None else 0
    for key in ("run_id", "def_id", "durable_segment_start"):
        _clean_id(item, key)
    _clean_label(item, "name", descriptive=True)
    for key in ("owner_account_id", "submitted_by", "outcome"):
        _clean_label(item, key)
    _clean_enum(item, "status", RUN_STATUSES, keep_unknown=True)
    _clean_enum(item, "trigger_type", TRIGGER_TYPES)
    _clean_enum(item, "durable_state", DURABLE_STATES)
    if "space_id" in item:
        item["space_id"] = workflow_space_or_none(
            item.get("space_id")) or ""
    if "current_node_id" in item:
        item["current_node_id"] = workflow_id_or_none(
            item.get("current_node_id"))
    if "error" in item:
        item["error"] = workflow_text_or_none(item.get("error")) \
            if item.get("error") is not None else None
        if item["error"] == "":
            item["error"] = None
    if "error_code" in item:
        item["error_code"] = _judged_label(item.get("error_code")) \
            or None
    for key in ("created_at", "started_at", "finished_at",
                "updated_at"):
        _clean_epoch(item, key)
    created = item.get("created_at")
    if created is not None:
        for key in ("started_at", "finished_at", "updated_at"):
            if item.get(key) is not None and item[key] < created:
                item[key] = None
    if item.get("started_at") is not None \
            and item.get("finished_at") is not None \
            and item["finished_at"] < item["started_at"]:
        item["finished_at"] = None
    _clean_unknown(item, {
        "definition", "inputs", "variables", "trigger_payload",
        "def_version", "durable_segment", "run_id", "def_id",
        "durable_segment_start", "name", "owner_account_id",
        "submitted_by", "outcome", "status", "trigger_type",
        "durable_state", "space_id", "current_node_id", "error",
        "error_code", "created_at", "started_at", "finished_at",
        "updated_at"})
    return item


def workflow_trigger_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_triggers row; never rewrites."""
    item = dict(row) if type(row) is dict else {}
    _clean_dict(item, "config")
    if "definition" in item:
        _clean_dict(item, "definition")
    for key in ("enabled", "def_enabled"):
        if key in item:
            item[key] = workflow_bool_or_none(item.get(key)) is True
    _clean_label(item, "trigger_key")
    _clean_id(item, "def_id")
    _clean_enum(item, "trigger_type", TRIGGER_TYPES)
    _clean_epoch(item, "last_fired_at")
    _clean_epoch(
        item, "next_due_at",
        future_seconds=WORKFLOW_INTERVAL_MAX_SECONDS
        + WORKFLOW_FUTURE_TOLERANCE_SECONDS)
    _clean_epoch(item, "updated_at")
    _clean_unknown(item, {
        "config", "definition", "enabled", "def_enabled",
        "trigger_key", "def_id", "trigger_type", "last_fired_at",
        "next_due_at", "updated_at"})
    return item


WORKFLOW_NODES_MAX = 200
WORKFLOW_EDGES_MAX = 400
WORKFLOW_SPACE_MAX_CHARS = 200


def workflow_space_or_none(value: Any) -> Optional[str]:
    """Bounded single-token Space id; "" reads unbound, garbage None."""
    if value is None:
        return ""
    text = _judged_label(value)
    if text is None or len(text) > WORKFLOW_SPACE_MAX_CHARS \
            or any(char.isspace() for char in text):
        return None
    return text


def _dict_rows(value: Any, cap: int) -> List[Dict[str, Any]]:
    """Cleaned dict rows, garbage prefix never hides true rows.

    Bounded scan (workflow-check-g): non-dict/garbage rows
    before the cap used to slice the true node/edge/trigger
    out of the presentation; scan wider and let callers cap
    on judged rows.
    """
    if type(value) is not list:
        return []
    from itertools import islice
    from src.common.export_value import clean_export_value
    rows = []
    for row in islice(value, 10000):
        if type(row) is not dict:
            continue
        cleaned = clean_export_value(row)
        if type(cleaned) is dict:
            rows.append(cleaned)
            if len(rows) >= max(cap, 10000):
                break
    return rows


def workflow_graph_out(definition: Any) -> Dict[str, Any]:
    """Clean graph presentation of a stored definition; never rewrites.

    Non-dict definition / non-list nodes crashed the gateway
    summary (``.get`` on list/str rows), garbage version /
    schema_version crashed ``int()``, and container space_id
    rode out as its repr identity.  Caps mirror the TS core.
    """
    graph = definition if type(definition) is dict else {}
    valid_nodes = []
    other_nodes = []
    node_ids = set()
    for row in _dict_rows(graph.get("nodes"), WORKFLOW_NODES_MAX):
        node = dict(row)
        judged_id = workflow_id_or_none(node.get("id"))
        if judged_id:
            if judged_id in node_ids:
                continue
            node_ids.add(judged_id)
            node["id"] = judged_id
        elif "id" in node:
            node["id"] = ""
        judged_type = _shadow_word(node.get("type"))
        node["type"] = judged_type if judged_type in NODE_TYPES else ""
        # Leet/synonym secret node text (workflow-check-h):
        # export cleaning masked the plain secret but
        # "p@ssword <v>" name / "reset_code <v>" label rode
        # the presentation verbatim.
        for text_key in ("label", "name", "description", "title"):
            if text_key in node:
                node[text_key] = workflow_text_or_none(
                    node.get(text_key)) or ""
        _clean_unknown(node, {
            "id", "type", "label", "name", "description",
            "title"})
        if judged_id and node["type"]:
            if len(valid_nodes) < WORKFLOW_NODES_MAX:
                valid_nodes.append(node)
        elif len(other_nodes) < WORKFLOW_NODES_MAX:
            other_nodes.append(node)
    nodes = (valid_nodes + other_nodes)[:WORKFLOW_NODES_MAX]
    edges = []
    seen_edges = set()
    for row in _dict_rows(graph.get("edges"), WORKFLOW_EDGES_MAX):
        if len(edges) >= WORKFLOW_EDGES_MAX:
            break
        edge = dict(row)
        source = workflow_id_or_none(edge.get("from"))
        target = workflow_id_or_none(edge.get("to"))
        if not source or not target \
                or source not in node_ids or target not in node_ids:
            continue
        edge["from"] = source
        edge["to"] = target
        for text_key in ("label", "name", "condition"):
            if text_key in edge:
                edge[text_key] = workflow_text_or_none(
                    edge.get(text_key)) or ""
        _clean_unknown(edge, {
            "from", "to", "label", "name", "condition"})
        marker = json.dumps(
            edge, ensure_ascii=False, sort_keys=True, default=str)
        if marker in seen_edges:
            continue
        seen_edges.add(marker)
        edges.append(edge)
    valid_triggers = []
    other_triggers = []
    seen_triggers = set()
    for row in _dict_rows(graph.get("triggers"), WORKFLOW_TRIGGERS_MAX):
        trigger = dict(row)
        judged_type = _shadow_word(trigger.get("type"))
        trigger["type"] = judged_type \
            if judged_type in TRIGGER_TYPES else ""
        for text_key in ("label", "name", "description", "event"):
            if text_key in trigger:
                trigger[text_key] = workflow_text_or_none(
                    trigger.get(text_key)) or ""
        if "config" in trigger:
            judged_config = workflow_payload_or_none(
                trigger.get("config"))
            trigger["config"] = judged_config \
                if judged_config is not None else {}
        _clean_unknown(trigger, {
            "type", "label", "name", "description", "event",
            "config"})
        marker = json.dumps(
            trigger, ensure_ascii=False, sort_keys=True, default=str)
        if marker in seen_triggers:
            continue
        seen_triggers.add(marker)
        if trigger["type"]:
            if len(valid_triggers) < WORKFLOW_TRIGGERS_MAX:
                valid_triggers.append(trigger)
        elif len(other_triggers) < WORKFLOW_TRIGGERS_MAX:
            other_triggers.append(trigger)
    triggers = (valid_triggers + other_triggers)[
        :WORKFLOW_TRIGGERS_MAX]
    from src.common.export_value import clean_export_value
    raw_variables = graph.get("variables")
    variables = clean_export_value(raw_variables) \
        if type(raw_variables) is dict else {}
    if type(variables) is dict:
        judged_variables = workflow_payload_or_none(variables)
        variables = judged_variables \
            if judged_variables is not None else {}
    node_types = sorted({
        judged for node in nodes
        if (judged := _judged_label(node.get("type")))
        and len(judged) <= 128})
    schema = workflow_version_or_none(graph.get("schema_version"))
    space = workflow_space_or_none(graph.get("space_id"))
    return {
        "nodes": nodes, "edges": edges, "triggers": triggers,
        "variables": variables if type(variables) is dict else {},
        "node_types": node_types,
        "schema_version": schema if schema is not None else 1,
        "space_id": space or "",
    }


def workflow_http_error_parts(
        exc: Any) -> Tuple[int, str, str]:
    """Judged (status, code, message) for a non-coded failure.

    Garbage status_code crashed ``int()`` in the error path
    itself, a huge status rode out verbatim, and the exception
    text (secret-bearing) was echoed to the client.  Coded
    errors keep their own judged surface upstream; anything
    else reads a neutral 500 unless it carries a true bounded
    status and label code.
    """
    raw_status = _safe_attr(exc, "status_code")
    status = step_int_or_none(raw_status, 400, 599) \
        if type(raw_status) is int else None
    code = _judged_label(_safe_attr(exc, "code"))
    if not code or len(code) > 128 or any(c.isspace() for c in code):
        code = "workflow_failed"
    return (status if status is not None else 500, code,
            "工作流操作失败")


def workflow_core_definition_or_none(outcome: Any) -> Optional[Dict[str, Any]]:
    """Judged TS-core normalise outcome; garbage reads None (503).

    A dict-shaped outcome whose definition carried string nodes,
    ``enabled="false"`` or a container name was accepted as a
    normalised definition and rode into the store.  Caps mirror
    the TS core (nodes 200 / edges 400 / triggers 200).
    """
    if type(outcome) is not dict:
        return None
    definition = workflow_payload_or_none(outcome.get("definition"))
    if definition is None:
        return None
    for key, cap in (("nodes", WORKFLOW_NODES_MAX),
                     ("edges", WORKFLOW_EDGES_MAX)):
        rows = definition.get(key)
        if type(rows) is not list or len(rows) > cap or \
                any(type(row) is not dict for row in rows):
            return None
    node_ids = set()
    for node in definition["nodes"]:
        node_id = workflow_id_or_none(node.get("id"))
        node_type = _shadow_word(node.get("type"))
        if not node_id or node_id in node_ids \
                or node_type not in NODE_TYPES:
            return None
        node_ids.add(node_id)
        node["id"] = node_id
        node["type"] = node_type
    for edge in definition["edges"]:
        source = workflow_id_or_none(edge.get("from"))
        target = workflow_id_or_none(edge.get("to"))
        if not source or not target \
                or source not in node_ids or target not in node_ids:
            return None
        edge["from"] = source
        edge["to"] = target
    triggers = definition.get("triggers")
    if triggers is not None:
        if type(triggers) is not list \
                or len(triggers) > WORKFLOW_TRIGGERS_MAX \
                or any(type(row) is not dict for row in triggers):
            return None
        judged_rows = trigger_rows_or_none(triggers, now=time.time())
        if judged_rows is None:
            return None
        judged_by_index = {
            index: trigger for index, _kind, trigger, _due
            in judged_rows}
        rebuilt = []
        for index, trigger in enumerate(triggers):
            kind = _shadow_word(trigger.get("type", "manual"))
            if kind not in TRIGGER_TYPES:
                return None
            rebuilt.append(judged_by_index.get(index, trigger))
        definition["triggers"] = rebuilt
    if "enabled" in definition and \
            type(definition["enabled"]) is not bool:
        return None
    if "variables" in definition and \
            type(definition["variables"]) is not dict:
        return None
    for key in ("name", "owner_account_id", "created_by"):
        if key in definition:
            judged = _judged_label(
                definition[key], descriptive=key == "name")
            if judged is None:
                return None
            definition[key] = judged
    if "description" in definition:
        judged_text = workflow_text_or_none(definition["description"])
        if judged_text is None:
            return None
        definition["description"] = judged_text
    if "space_id" in definition:
        judged_space = workflow_space_or_none(definition["space_id"])
        if judged_space is None:
            return None
        definition["space_id"] = judged_space
    if "schema_version" in definition and \
            workflow_version_or_none(definition["schema_version"]) is None:
        return None
    return definition


_FALSE_WORDS = frozenset({"", "false", "0", "no", "off", "none", "null"})


def _canonical_condition_text(value: str) -> str:
    # Encoded/filler spellings are the same condition value
    # (workflow-check-g): ``&#102;alse`` never selects a
    # branch as truthy beside bare ``false``.
    from src.common.protocol_value import decoded_identity_text
    # QP/variant spelling (workflow-check-h): "f=61lse" /
    # "false\u3002" / "[false]" selected a branch as truthy
    # beside bare "false".
    text = _variant_fold(_qp_decode(decoded_identity_text(value)))
    text = unicodedata.normalize("NFKC", text)
    text = "".join(
        " " if unicodedata.category(char) == "Zs" else char
        for char in text
        if not _is_invisible_identity(char) and not _filler(char))
    return " ".join(text.split())


def workflow_condition_truthy(value: Any) -> bool:
    """Condition truthiness; shadow ``"false"`` never selects."""
    kind = type(value)
    if value is None or kind is bool:
        return bool(value)
    if kind is int:
        return value != 0
    if kind is float:
        return math.isfinite(value) and value != 0
    if kind is str:
        if len(value) > 20000:
            return False
        canonical = _canonical_condition_text(value).casefold()
        canonical = canonical.strip(
            "[](){}<>\u00ab\u00bb\"\'`.,;:!?")
        if canonical in _FALSE_WORDS:
            return False
        from src.common.principal_names import shadow_fold_text
        folded = shadow_fold_text(canonical).strip().strip(
            "[](){}<>\u00ab\u00bb\"\'`.,;:!?")
        # Leet false word (workflow-check-h): "f@lse" / "fa1se"
        # / "n0" / "0ff" selected a branch as truthy.
        return folded not in _FALSE_WORDS \
            and _leet_fold(folded) not in _FALSE_WORDS
    if kind in (list, tuple, set, frozenset, dict):
        return len(value) > 0
    return False


def _canonical_condition_value(
        value: Any, depth: int = 0,
        budget: Optional[List[int]] = None) -> Tuple[bool, Any]:
    if budget is None:
        budget = [0]
    budget[0] += 1
    if budget[0] > 10000 or depth > 64:
        return False, None
    kind = type(value)
    if value is None or kind is bool:
        return True, value
    if kind is int:
        return abs(value) <= 9007199254740991, value
    if kind is float:
        return math.isfinite(value), value + 0.0
    if kind is str:
        if len(value) > 20000:
            return False, None
        return True, _canonical_condition_text(value)
    if kind in (list, tuple):
        if len(value) > 10000 - budget[0]:
            return False, None
        out = []
        for child in value:
            ok, copied = _canonical_condition_value(
                child, depth + 1, budget)
            if not ok:
                return False, None
            out.append(copied)
        return True, out if kind is list else tuple(out)
    if kind in (set, frozenset):
        if len(value) > 10000 - budget[0]:
            return False, None
        out_set = set()
        for child in value:
            ok, copied = _canonical_condition_value(
                child, depth + 1, budget)
            if not ok:
                return False, None
            try:
                out_set.add(copied)
            except TypeError:
                return False, None
        return True, out_set if kind is set else frozenset(out_set)
    if kind is dict:
        if len(value) > 10000 - budget[0]:
            return False, None
        out_dict: Dict[str, Any] = {}
        for key, child in value.items():
            canonical_key = _payload_key_or_none(key)
            if canonical_key is None or canonical_key in out_dict:
                return False, None
            ok, copied = _canonical_condition_value(
                child, depth + 1, budget)
            if not ok:
                return False, None
            out_dict[canonical_key] = copied
        return True, out_dict
    return False, None


def workflow_condition_eq(actual: Any, expected: Any) -> bool:
    """Canonical equality; bool/int and evil __eq__ never match."""
    if type(actual) in (int, float) \
            and type(expected) in (int, float) \
            and type(actual) is not bool \
            and type(expected) is not bool:
        if type(actual) is float and not math.isfinite(actual):
            return False
        if type(expected) is float and not math.isfinite(expected):
            return False
        if type(actual) is int \
                and abs(actual) > 9007199254740991:
            return False
        if type(expected) is int \
                and abs(expected) > 9007199254740991:
            return False
        return actual == expected
    if type(actual) is not type(expected):
        return False
    ok_actual, canonical_actual = _canonical_condition_value(actual)
    ok_expected, canonical_expected = _canonical_condition_value(expected)
    return ok_actual and ok_expected \
        and canonical_actual == canonical_expected


def workflow_condition_in(actual: Any, expected: Any) -> bool:
    """Membership by canonical equality; evil containers refuse."""
    if type(expected) not in (list, tuple, set, frozenset) \
            or len(expected) > 10000:
        return False
    return any(workflow_condition_eq(actual, item)
               for item in expected)


def workflow_condition_contains(actual: Any, expected: Any) -> bool:
    """Contains by canonical equality / canonical substring."""
    if type(actual) in (list, tuple, set, frozenset):
        return workflow_condition_in(expected, actual)
    if type(actual) is str and type(expected) is str \
            and len(actual) <= 20000 and len(expected) <= 20000:
        canonical_expected = _canonical_condition_text(expected)
        # Empty contains (workflow-check-h) matched every
        # actual and selected the branch unconditionally.
        return bool(canonical_expected) and canonical_expected in \
            _canonical_condition_text(actual)
    return False


def workflow_store_like(value: Any) -> bool:
    """True approval store shape; garbage injection reads no store."""
    return callable(_safe_attr(value, "create_approval"))


def workflow_retry_policy(retry: Any) -> Tuple[int, int]:
    """Exact retry config -> (attempts 1..5, backoff 0..120)."""
    if type(retry) is not dict:
        return 1, 0
    # ci35: a fractional field makes the whole policy malformed
    # (workflow-check-f: inf attempts + 1.9 backoff reads the
    # default policy, never a half-judged mix); inf alone still
    # clamps to the ceiling (retry-sweep contract).
    for _key in ("max_attempts", "backoff_seconds"):
        _value = retry.get(_key)
        if type(_value) is float and _value == _value \
                and _value not in (float("inf"), float("-inf")) \
                and _value != int(_value):
            return 1, 0

    def bounded(key: str, default: int, lo: int, hi: int) -> int:
        value = retry.get(key)
        if type(value) is int:
            return max(lo, min(hi, value))
        if type(value) is float:
            # inf clamps to the ceiling (retry-sweep contract);
            # NaN and fractional floats are garbage shapes and
            # read the default, never truncate 2.9 attempts to 2
            # (workflow-check-f).
            if value != value:
                return default
            if value == float("inf"):
                return hi
            if value == float("-inf"):
                return lo
            if value != int(value):
                return default
            return max(lo, min(hi, int(value)))
        return default

    return (bounded("max_attempts", 1, 1, 5),
            bounded("backoff_seconds", 0, 0, 120))


def workflow_goal_result(result: Any) -> Optional[Dict[str, Any]]:
    """Judged execution-layer goal result; garbage reads None."""
    if type(result) is not dict:
        return None
    goal_id = workflow_id_or_none(result.get("id")) or \
        workflow_id_or_none(result.get("goal_id"))
    if not goal_id:
        return None
    state = _shadow_word(result.get("state"))
    return {"goal_id": goal_id,
            "state": state if state in GOAL_STATES else "running"}


def workflow_goal_outcome(
        result: Any, goal_id: str) -> Optional[Dict[str, Any]]:
    """Judged completed-goal outcome; secret/container fields stripped."""
    if type(result) is not dict:
        return None
    state = _shadow_word(result.get("state"))
    state = state if state in GOAL_STATES else ""
    summary = workflow_text_or_none(result.get("summary"))
    if not summary:
        summary = workflow_text_or_none(result.get("result")) or ""
    artifacts = result.get("artifacts")
    clean_artifacts: List[Any] = []
    if type(artifacts) is list:
        from itertools import islice
        from src.common.export_value import clean_export_value
        # Garbage prefix (workflow-check-h): 10000 null rows
        # ate the scan slice and hid the true artifact;
        # bounded wider scan, collect judged to the cap.
        for item in islice(artifacts, 100000):
            if len(clean_artifacts) >= 20:
                break
            if type(item) is str:
                judged = workflow_text_or_none(item)
                if judged:
                    clean_artifacts.append(judged[:2000])
            elif type(item) is dict:
                cleaned = clean_export_value(item)
                if type(cleaned) is dict and cleaned:
                    _clean_unknown(cleaned, set())
                    if any(cleaned.values()):
                        clean_artifacts.append(cleaned)
    tasks = result.get("tasks")
    return {
        "goal_id": goal_id, "state": state,
        "summary": summary[:2000], "artifacts": clean_artifacts,
        "task_count": min(len(tasks), 100000)
        if type(tasks) is list else 0,
    }


def workflow_receipt(event: Any) -> Dict[str, Any]:
    """Judged audit receipt; property/evil-dict hooks never run."""
    if type(event) is dict:
        raw = event
        getter = raw.get
    else:
        raw = {}
        getter = lambda key: _safe_attr(event, key)  # noqa: E731
    out: Dict[str, Any] = {}
    for key in ("event_id", "event_hash", "link_hash", "hash_alg",
                "correlation_id"):
        out[key] = workflow_id_or_none(getter(key))
    seq = getter("seq") if type(event) is dict else None
    out["seq"] = seq if type(seq) is int and 0 <= seq <= 10 ** 12 else None
    out["timestamp"] = _past_epoch_or_none(getter("timestamp"))
    return out


def workflow_attribution(run: Any) -> Dict[str, Any]:
    """Judged avatar attribution from run inputs; secret ids refused."""
    inputs = run.get("inputs") if type(run) is dict else None
    if type(inputs) is not dict:
        return {}
    out: Dict[str, Any] = {}
    for key in ("from_bot", "bot_id", "agent_id", "employee_id"):
        judged = workflow_id_or_none(inputs.get(key))
        if judged:
            out["agent_id"] = judged
            out["employee_id"] = judged
            break
    task_id = workflow_id_or_none(inputs.get("task_id"))
    if task_id:
        out["task_id"] = task_id
    return out


_WORKFLOW_RESUMABLE = frozenset({"failed", "paused", "timed_out"})
_WORKFLOW_TERMINAL = frozenset({"completed", "cancelled"})
_WORKFLOW_WAITING = frozenset({"waiting_human", "waiting_timer"})


def judged_workflow_resume(status: Any,
                           definition_version: Any,
                           run_version: Any,
                           completed_steps: Any,
                           total_steps: Any) -> Optional[str]:
    """Durable-resume verdict (Conductor audit 2026-12-29).

    Sole authority for resuming a workflow run: completed
    steps are saved and never rerun, so a failed/paused/
    timed-out run resumes at the first incomplete step
    (``resume:<completed>``) only on the exact definition
    version it started with -- resuming a versioned graph
    on a newer definition reads
    ``refuse_version_mismatch``. Terminal runs read
    ``refuse_terminal``, a live run ``refuse_running``
    (never double-run), and human/timer waits
    ``hold_wait`` (waits hold no worker and never resume
    early). Garbage (shadow bool/string version, step
    counts out of range, unknown status) reads None and
    never resumes.
    """
    if type(status) is not str \
            or type(definition_version) is not int \
            or type(run_version) is not int \
            or type(completed_steps) is not int \
            or type(total_steps) is not int \
            or definition_version < 1 or run_version < 1 \
            or total_steps < 1 \
            or not 0 <= completed_steps <= total_steps:
        return None
    if status in _WORKFLOW_TERMINAL:
        return "refuse_terminal"
    if status == "running":
        return "refuse_running"
    if status in _WORKFLOW_WAITING:
        return "hold_wait"
    if status not in _WORKFLOW_RESUMABLE:
        return None
    if completed_steps == total_steps:
        return "refuse_terminal"
    if definition_version != run_version:
        return "refuse_version_mismatch"
    return f"resume:{completed_steps}"


def workflow_may_resume(status: Any,
                        definition_version: Any,
                        run_version: Any,
                        completed_steps: Any,
                        total_steps: Any) -> bool:
    """True only for an exact durable-resume verdict."""
    verdict = judged_workflow_resume(
        status, definition_version, run_version,
        completed_steps, total_steps)
    return type(verdict) is str and verdict.startswith("resume:")


DURABLE_HISTORY_CONTINUE_AS_NEW = 10000


def judged_durable_resume(history_events: Any,
                          history_contiguous: Any,
                          code_version_pinned: Any,
                          side_effects_recorded: Any,
                          approval_pending: Any
                          ) -> Optional[str]:
    """Durable-resume verdict (Temporal audit 2026-12-29).

    Sole authority for resuming a workflow from recorded
    history after a crash: ``resume`` only when the
    history is contiguous, the code version that wrote
    it is pinned (replay under different code diverges),
    and completed side effects are recorded so they are
    never re-run. A gap, an unpinned version, or
    unrecorded side effects refuse -- guessing a resume
    repeats real-world actions. A pending approval
    waits (durable pause, never auto-approve on
    restart). Oversized history reads
    ``continue_as_new`` instead of replaying forever.
    Garbage reads None and never resumes.
    """
    if (type(history_events) is not int
            or history_events < 0
            or type(history_contiguous) is not bool
            or type(code_version_pinned) is not bool
            or type(side_effects_recorded) is not bool
            or type(approval_pending) is not bool):
        return None
    if not history_contiguous:
        return "refuse_history_gap"
    if not code_version_pinned:
        return "refuse_unpinned_version"
    if not side_effects_recorded:
        return "refuse_unrecorded_side_effects"
    if approval_pending:
        return "wait_approval"
    if history_events > DURABLE_HISTORY_CONTINUE_AS_NEW:
        return "continue_as_new"
    return "resume"


def durable_resume_may_run(history_events: Any,
                           history_contiguous: Any,
                           code_version_pinned: Any,
                           side_effects_recorded: Any,
                           approval_pending: Any) -> bool:
    """Only an exact resume verdict runs after a crash."""
    return judged_durable_resume(
        history_events, history_contiguous,
        code_version_pinned, side_effects_recorded,
        approval_pending) == "resume"


# Kestra audit 2026-12-29: draft/published flow revision.
# A trigger (schedule/event/webhook) must only ever run
# the last published revision; a draft being edited is
# never what fires, and a disabled flow never runs.
FLOW_REVISION_MAX = 1000000


def judged_flow_revision(published, draft, disabled, requested):
    """Verdict for which flow revision a trigger may run.

    ``run_published`` only when the requested revision is
    exactly the published one and the flow is enabled;
    ``refuse_draft`` when the request targets an
    unpublished draft; ``refuse_unpublished`` when nothing
    is published; ``refuse_disabled`` when disabled;
    ``refuse_stale`` for a revision that is neither the
    published one nor the current draft.  Garbage (shadow
    bool/string/float, non-positive, draft behind
    published, over-cap) reads None, never a guess.
    """
    if type(disabled) is not bool:
        return None
    if type(requested) is not int or not (
            1 <= requested <= FLOW_REVISION_MAX):
        return None
    for value in (published, draft):
        if value is not None and (
                type(value) is not int
                or not 1 <= value <= FLOW_REVISION_MAX):
            return None
    if published is not None and draft is not None \
            and draft < published:
        return None
    if disabled:
        return "refuse_disabled"
    if published is None:
        if draft is not None and requested == draft:
            return "refuse_draft"
        return "refuse_unpublished"
    if requested == published:
        return "run_published"
    if draft is not None and draft > published \
            and requested == draft:
        return "refuse_draft"
    return "refuse_stale"


def flow_trigger_may_run(published, draft, disabled, requested):
    """True only for the enabled published revision."""
    return judged_flow_revision(
        published, draft, disabled, requested) == "run_published"


_DAG_PREVIOUS = frozenset(
    {"none", "success", "failed", "running", "skipped"})
_DAG_CATCHUP_CAP = 31


def judged_dag_schedule(catchup: Any,
                        missed_intervals: Any,
                        max_active_runs: Any,
                        active_runs: Any,
                        depends_on_past: Any,
                        previous_status: Any) -> Optional[str]:
    """DAG schedule verdict (Airflow audit 2026-12-29).

    Sole authority for creating scheduled runs: without
    catchup only the latest missed interval schedules
    (``schedule:1``); catchup schedules every missed
    interval only when bounded (cap 31) -- an unbounded
    catchup flood reads ``refuse_catchup_unbounded`` and
    needs an explicit bounded backfill instead. A full
    ``max_active_runs`` reads ``hold_max_active``;
    ``depends_on_past`` with a previous run not yet
    successful reads ``hold_depends_on_past`` (first run
    ``none`` passes). Nothing missed reads ``none_due``.
    Garbage (shadow bool counts, string flags, unknown
    previous status, out-of-range caps) reads None and
    never schedules.
    """
    if type(catchup) is not bool \
            or type(depends_on_past) is not bool \
            or type(missed_intervals) is not int \
            or type(max_active_runs) is not int \
            or type(active_runs) is not int \
            or missed_intervals < 0 \
            or not 1 <= max_active_runs <= 64 \
            or active_runs < 0 \
            or type(previous_status) is not str \
            or previous_status not in _DAG_PREVIOUS:
        return None
    if missed_intervals == 0:
        return "none_due"
    if depends_on_past and previous_status not in (
            "none", "success"):
        return "hold_depends_on_past"
    if active_runs >= max_active_runs:
        return "hold_max_active"
    if not catchup:
        return "schedule:1"
    if missed_intervals > _DAG_CATCHUP_CAP:
        return "refuse_catchup_unbounded"
    return f"schedule:{missed_intervals}"


def dag_may_schedule(catchup: Any,
                     missed_intervals: Any,
                     max_active_runs: Any,
                     active_runs: Any,
                     depends_on_past: Any,
                     previous_status: Any) -> bool:
    """True only for an exact schedule verdict."""
    verdict = judged_dag_schedule(
        catchup, missed_intervals, max_active_runs,
        active_runs, depends_on_past, previous_status)
    return type(verdict) is str and verdict.startswith(
        "schedule:")


# --- LangGraph audit 20261229: interrupt resume admission ---
# LangGraph (MIT) pauses a state graph inside a node with
# interrupt() and resumes on the same thread_id/checkpoint
# with Command(resume=...); the interrupted node restarts
# from its first line, so work before the interrupt runs
# again. Jarvis sole authority here, stricter: named Space,
# exact pending-interrupt match (a resume value aimed at a
# different interrupt never lands), pre-interrupt work must
# be idempotent, recursion bounded, owner approval required
# to resume. Garbage reads None, never resumes.
INTERRUPT_RECURSION_MAX = 1000


def judged_interrupt_resume(space: Any, thread_id: Any,
                            checkpoint_id: Any,
                            pending_interrupt_id: Any,
                            resume_interrupt_id: Any,
                            pre_interrupt_idempotent: Any,
                            recursion_limit: Any,
                            owner_approved: Any) -> Optional[str]:
    for text in (space, thread_id, checkpoint_id,
                 pending_interrupt_id, resume_interrupt_id):
        if type(text) is not str or not text:
            return None
    if type(pre_interrupt_idempotent) is not bool \
            or type(owner_approved) is not bool:
        return None
    if type(recursion_limit) is not int:
        return None
    if space == "*":
        return "refuse_wildcard_space"
    if resume_interrupt_id != pending_interrupt_id:
        return "refuse_interrupt_mismatch"
    if not pre_interrupt_idempotent:
        return "refuse_nonidempotent_pre_interrupt"
    if not 1 <= recursion_limit <= INTERRUPT_RECURSION_MAX:
        return "refuse_recursion_unbounded"
    if not owner_approved:
        return "refuse_resume_not_approved"
    return "resume_interrupt"


def interrupt_resume_may_run(**kwargs: Any) -> bool:
    return judged_interrupt_resume(**kwargs) == "resume_interrupt"
