"""Executor shape judgement sole authority (executor-check 20261226).

The kernel ActionExecutor is the last gate before a capability really
runs.  A wrong shape reading there is fail-open in the worst places:
an executor returning ``{"success": "false"}`` bool()-read as a
successful action, a garbage scope raising out of ``execute()``
instead of an honest failed result, non-mapping inputs handed to the
capability anyway, ``agent_claimed="false"`` truthy-flagging
attribution, and timeout garbage crashing or reading as 1 second.
This module only judges shapes, fail-closed, delegating label/bool
judgement to ``catalog_value``/``policy_value``: containers are never
str()-ified into repr identities and only the true boolean ``True``
reports success.  Scope/ledger/attribution policy stays with the
execution kernel.
"""
from __future__ import annotations
from .enum_value import canonical_enum_or_none

import copy
import math as _math
import re as _re
import unicodedata as _unicodedata
from datetime import datetime as _datetime
from datetime import timedelta as _timedelta
from datetime import timezone as _timezone
from typing import Any, Dict, Optional

from .catalog_value import (
    label_or_empty, label_or_none, registry_label_or_none)
from .log_value import judged_jsonable as _judged_jsonable
from .policy_value import strict_bool, strict_int, true_bool, DOT_SEGMENTS
from .org_value import _shadow_text, _split_secret
from .path_value import (
    _windows_alias_stem, filler_or_noncharacter, mixed_homoglyph)
from .principal_names import (
    _INVISIBLE_FILLERS, reserved_principal_identity, shadow_fold_text)
from .redaction import contains_secret as _contains_secret
from .redaction import redact_text as _redact_text_raw

_ENCODED_SHADOW = _re.compile(r"%[0-9a-fA-F]{2}")

MAX_LABEL = 200
MAX_ERROR = 2000
SCOPES = ("L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7")
DEFAULT_TIMEOUT = 300
MAX_TIMEOUT = 86400
MAX_ATTEMPT = 10000
MAX_SCAN = 100000


def _decoded_vocab_text(value: Any) -> str:
    """Encoded/filler vocabulary spelling reads the true word.

    Continuation e: ``L&#49;`` scope, ``parall&#101;l`` plan
    mode and ``compl&#101;ted`` status read phantom, and an
    encoded capability read as not-listed so a hard side
    effect ran unjournalled.  Decoding delegates to the
    protocol authority (via ``_decoded_key_text``, QP
    included); filler glyphs fold away.  Garbage stays
    garbage for the caller's exact vocabulary check.
    """
    if type(value) is not str:
        return ""
    # Case is preserved: scope/enum exact-case contracts keep
    # (shadow_fold_text would casefold L1 to l1).
    text = _unicodedata.normalize(
        "NFKC", _decoded_key_text(
            str.__getitem__(value, slice(256))))
    return "".join(
        ch for ch in text if ch not in _INVISIBLE_FILLERS).strip()


def _pure_filler_text(text: str) -> bool:
    return bool(text) and all(
        ch in _INVISIBLE_FILLERS or ch.isspace() for ch in text)


def _wrapped_text(text: str) -> bool:
    return len(text) >= 2 and _unicodedata.category(
        text[0]) == "Ps" and _unicodedata.category(text[-1]) == "Pe"


def _spaced_identity_refused(text: str) -> bool:
    # Spaced-token second identity (continuation f):
    # ``teacher account:alice`` / ``team nu11`` rode executor
    # labels, input keys, artifact segments and criteria keys
    # beside the bare identity; judgement delegates to the
    # mascot authority (report/member/space parity).
    from .mascot_value import _space_token_identity_refused
    return _space_token_identity_refused(text)


_LEET_FOLDS = (
    str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a",
                   "5": "s", "7": "t", "@": "a", "$": "s"}),
    str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a",
                   "5": "s", "7": "t", "@": "a", "$": "s"}),
)


def _vocab_copies(value: Any) -> set:
    """Wrapped/leet/dot-slash vocabulary judgement copies.

    Continuation f: ``【failed】``/``f41led``/``f.ailed``
    beside a success verdict, ``【parallel】``/``parall3l``
    plan mode and ``【completed】`` enum read phantom while
    encoded spellings already read the true word.  Copies
    only judge; stored text is never rewritten.  Case is
    preserved for the scope contract (``L1`` stays ``L1``;
    the 1-as-i copy keeps it, 1-as-l is the other copy).
    """
    text = _decoded_vocab_text(value)
    if not text:
        return set()
    copies = {text}
    stripped = text.strip(" \u3002.;\u00b7")
    copies.add(stripped)
    while _wrapped_text(stripped) and len(stripped) > 2:
        stripped = stripped[1:-1].strip()
        copies.add(stripped)
    for base in list(copies):
        squashed = _re.sub(r"[./\\_-]+", "", base)
        copies.add(squashed)
        for fold in _LEET_FOLDS:
            copies.add(base.translate(fold))
            copies.add(squashed.translate(fold))
    return copies


def _vocab_match(value: Any, vocab: Any) -> Optional[str]:
    copies = _vocab_copies(value)
    for word in vocab:
        if word in copies:
            return word
    return None


def executor_label_or_none(value: Any) -> Optional[str]:
    """Action/task/capability/agent id shape or None (never repr).

    Continuation d: ``agent:alice``/``human/alice``/``CON``/
    ``alice:ads``/``alice%3aads`` rode beside the bare identity as
    a second executor/task; namespace/reserved judgement delegates
    to ``principal_names``, Windows stems to ``path_value``,
    shadow/split-secret to ``org_value``.  ``llama3:8b`` /
    ``read:docs`` / cafe / Chinese / ``agent-alice`` keep.
    """
    label = label_or_none(value, MAX_LABEL)
    if label is None:
        return None
    # Continuation e: injection separators rode as a second
    # executor/task identity beside the bare name.
    if _wrapped_text(label) or _spaced_identity_refused(label) \
            or any(ch in ";|,?#" for ch in label) \
            or reserved_principal_identity(label) \
            or _windows_alias_stem(label) \
            or _windows_alias_stem(label.split(":", 1)[0]) \
            or _ENCODED_SHADOW.search(label) \
            or "\\" in label or label.startswith("../") \
            or label in DOT_SEGMENTS or label.endswith(".") \
            or ":$" in label or label.casefold().endswith(":ads") \
            or _shadow_text(label) or mixed_homoglyph(label) \
            or _split_secret(label):
        return None
    return label


def executor_label_or_empty(value: Any) -> str:
    """Read-surface label: garbage reads empty, never repr."""
    return label_or_empty(value, MAX_LABEL)


def optional_label_or_none(value: Any) -> Optional[str]:
    """Absent (None/empty) reads None; garbage label is the sentinel
    ``False`` so callers can refuse instead of silently dropping it."""
    if value is None:
        return None
    if type(value) is str and not value.strip():
        return None
    label = executor_label_or_none(value)
    return label if label is not None else False  # type: ignore[return-value]


def scope_or_none(value: Any) -> Optional[str]:
    """Capability scope L0-L7 (enum value or exact string) or None.

    Encoded/filler spellings (``L&#49;``) read the true scope;
    unknown scopes still refuse.
    """
    if type(value) is str:
        matched = _vocab_match(value, SCOPES)
        if matched is not None:
            return matched
        value = _decoded_vocab_text(value)
    return canonical_enum_or_none(value, SCOPES, strip=True)


def timeout_or_none(value: Any) -> Optional[int]:
    """Action timeout seconds.

    Absent/0 keeps the historical default; a true int in
    [1, MAX_TIMEOUT] passes; bool/str/float/negative/huge is garbage
    (None), never int()-truncated or read as 1 second.
    """
    # Exact shapes only (continuation d): an evil __eq__ object and
    # float 0.0/-0.0 read as the default timeout.
    if value is None or (type(value) is int and value == 0):
        return DEFAULT_TIMEOUT
    number = strict_int(value)
    if number is None or not 1 <= number <= MAX_TIMEOUT:
        return None
    return number


def inputs_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Capability inputs: a str-keyed mapping, deep-copied.

    The copy breaks the live alias so an executor mutating its inputs
    cannot rewrite the caller's action (and vice versa mid-flight).
    Content size is not capped here: file-write payloads are legitimately
    large; shape, not size, is this gate.
    """
    # Exact dict only (continuation d): an evil dict subclass
    # __iter__ crashed the pure judge, PATH/path/fullwidth-PATH
    # shadow keys rode as three inputs, and 50k entries scanned
    # unbounded.  Keys are exact str, shadow-fold unique, capped.
    if type(value) is not dict or len(value) > MAX_ENTRIES:
        return None
    seen = set()
    for key in dict.keys(value):
        if type(key) is not str or filler_or_noncharacter(key):
            return None
        # Continuation e: encoded shadow keys (PATH beside
        # P&#65;TH / =50ATH) rode as two inputs; decode before
        # the shadow-fold duplicate check.
        # Continuation f: shadow keys (4uthor / wrapped
        # author beside author) and spaced-token identity
        # keys rode as two inputs; shadow judgement delegates
        # to retention, spaced identity to mascot.
        if _wrapped_text(key.strip()) \
                or _spaced_identity_refused(key):
            return None
        from .retention_value import shadow_word
        fold = shadow_word(key) or _criteria_fold(key)
        if fold in seen:
            return None
        seen.add(fold)
    try:
        return copy.deepcopy(value)
    except Exception:
        return None


def action_shape_or_none(action: Any) -> Optional[Dict[str, Any]]:
    """Judged Action fields or None when any shape is garbage.

    Refusing here means the capability never runs on a shape nobody
    can attribute, scope-check or time out honestly.
    """
    if action is None:
        return None
    # Evil property hooks must read as a refused shape, never crash
    # execute() (continuation d).
    try:
        return _action_shape_judged(action)
    except Exception:
        return None


def _action_shape_judged(action: Any) -> Optional[Dict[str, Any]]:
    fields: Dict[str, Any] = {}
    for name in ("id", "task_id", "correlation_id"):
        label = executor_label_or_none(getattr(action, name, None))
        if label is None:
            return None
        fields[name] = label
    # Capability names are registry ids, not principals: dotted
    # names (system.status, jarvis.file.read) must execute.
    for name in ("capability_id", "capability_namespace"):
        label = capability_label_or_none(getattr(action, name, None))
        if label is None:
            return None
        fields[name] = label
    scope = scope_or_none(getattr(action, "scope", None))
    if scope is None:
        return None
    fields["scope"] = scope
    inputs = inputs_or_none(getattr(action, "inputs", None))
    if inputs is None:
        return None
    fields["inputs"] = inputs
    timeout = timeout_or_none(getattr(action, "timeout_seconds", None))
    if timeout is None:
        return None
    fields["timeout_seconds"] = timeout
    claimed = strict_bool(getattr(action, "agent_claimed", False), False)
    if claimed is None:
        return None
    fields["agent_claimed"] = claimed
    for name in ("assigned_agent", "execution_id", "avatar_agent_id"):
        label = optional_label_or_none(getattr(action, name, None))
        if label is False:
            return None
        fields[name] = label
    return fields


def success_verdict(value: Any) -> Optional[bool]:
    """Executor success verdict: only true True/False judge; anything
    else (``"false"``, 1, a list) is unconfirmed, never bool()-read."""
    if isinstance(value, bool):
        return value
    return None


def error_text_or_none(value: Any) -> Optional[str]:
    """Bounded error text; containers read None, never repr.

    Continuation d: an evil str subclass strip() fabricated the
    error, and secret / separator-split secret / PUA shadow text
    rode verbatim onto the result surface.
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or _pure_filler_text(text) \
            or _shadow_text(text) or mixed_homoglyph(text):
        return None
    return _redact_text(text[:MAX_ERROR * 4])[:MAX_ERROR] or None


def error_code_or_none(value: Any) -> Optional[str]:
    """Structured error code label or None (never repr)."""
    return executor_label_or_none(value)


def attempt_or_zero(value: Any) -> int:
    """Idempotency attempt counter: true int in range, else 0."""
    number = strict_int(value)
    if number is None or not 0 <= number <= MAX_ATTEMPT:
        return 0
    return number


def non_negative_int_or_zero(value: Any) -> int:
    """Duration/retry read surface: true non-negative int or 0."""
    number = strict_int(value)
    if number is None or number < 0:
        return 0
    return min(number, 10 ** 12)


def retryable_or_none(value: Any) -> Optional[bool]:
    """Retryable flag: true bool passes, absent/garbage reads None."""
    return value if isinstance(value, bool) else None


def flag_or_false(value: Any) -> bool:
    """Only the true boolean True is on."""
    return true_bool(value)


# --- execution-check residual faces (2026-12-27) ---------------------
# Ledger gate / attribution / result text / Goal-Task-Plan shapes.
# Same rule as above: garbage never bool()-reads as on, a bare string
# is one entry (never its characters / a substring claim), containers
# never repr-ride, secret-named keys never ride stored shapes.


MAX_TEXT = 20000
MAX_NAME = 500
MAX_DESCRIPTION = 10000
MAX_ENTRIES = 10000


def _redact_text(text: str) -> str:
    """Redact only secret-shaped text; benign text stays verbatim.

    redact_text normalises full-width punctuation and masks emails --
    right for diagnostics, wrong for a user-visible task result
    ("三条要点：" must not become "三条要点:").
    """
    if _contains_secret(text):
        text = _redact_text_raw(text)
    # Separator-split secret (continuation d): redact_text does
    # not mask ``s.k-<token>``, and the whole-text compact check
    # misses it behind a benign prefix, so judge token by token;
    # keep the benign context, whole-text placeholder when the
    # secret is split across tokens.
    parts = text.split(" ")
    if _split_secret(text) or any(_split_secret(part) for part in parts):
        masked = [
            "[redacted]" if _split_secret(part) else part
            for part in parts
        ]
        text = " ".join(masked)
        if _split_secret(text) or any(
                _split_secret(part) for part in text.split(" ")):
            return "[redacted]"
    return text


def bounded_text_or_empty(value: Any, cap: int = MAX_TEXT) -> str:
    """Bounded exact text; containers/evil hooks read empty.

    Continuation d: PUA shadow text and separator-split secret
    rode name/result/natural-language surfaces verbatim.
    """
    if type(cap) is not int:
        return ""
    if type(value) is not str:
        return ""
    text = str.__getitem__(value, slice(cap))
    # Continuation e: pure filler-glyph text read as a real
    # result/name beside the empty reading.
    if text and (_pure_filler_text(text) or _shadow_text(text)
                 or mixed_homoglyph(text)):
        return ""
    return _redact_text(text)


def redacted_text_or_empty(value: Any, cap: int = MAX_ERROR) -> str:
    """Bounded redacted text for error/feedback read surfaces."""
    if type(cap) is not int or cap < 0:
        return ""
    text = bounded_text_or_empty(value, cap * 4).strip()
    if not text:
        return ""
    return _redact_text(text)[:cap]


def clean_mapping_or_empty(value: Any) -> Dict[str, Any]:
    """Stored metadata/details: secret keys drop, shapes bounded.

    Continuation f: shadow-duplicate keys (4uthor beside
    author) and bank/pin/magic-link keys rode judged output
    while params faces already dropped them; shadow
    judgement delegates to retention, sensitive keys to the
    mascot/log/privacy/redaction authorities.  First
    spelling wins, author/token_count keep.
    """
    if not isinstance(value, dict):
        return {}
    cleaned = _judged_jsonable(value, _redact_text)
    if not isinstance(cleaned, dict):
        return {}
    from .mascot_value import _secret_key
    from .retention_value import shadow_word

    def _clean(item: Any, depth: int = 0) -> Any:
        if depth > 64:
            return None
        if type(item) is dict:
            out: Dict[str, Any] = {}
            seen = set()
            for key, sub in item.items():
                if type(key) is str and _secret_key(key, sub):
                    continue
                fold = shadow_word(key) if type(key) is str else ""
                if fold and fold in seen:
                    continue
                if fold:
                    seen.add(fold)
                out[key] = _clean(sub, depth + 1)
            return out
        if type(item) is list:
            return [_clean(sub, depth + 1) for sub in item]
        return item

    result = _clean(cleaned)
    return result if isinstance(result, dict) else {}


def clean_value_or_none(value: Any) -> Any:
    """Replay/result payload: secret keys drop, garbage reads None."""
    return _judged_jsonable(value, _redact_text)


def label_list_or_empty(value: Any) -> list:
    """Dependency/id list: a bare string is ONE entry, never split."""
    if type(value) is str:
        label = executor_label_or_none(value)
        return [label] if label else []
    if type(value) not in (list, tuple, set, frozenset):
        return []
    out: list = []
    seen = set()
    scanned = 0
    for item in value:
        scanned += 1
        if scanned > MAX_SCAN or len(out) >= MAX_ENTRIES:
            break
        label = executor_label_or_none(item)
        if not label:
            continue
        # Case/fullwidth shadow duplicates are one dependency
        # (continuation d: alice/ALICE each carried a row).
        fold = shadow_fold_text(label).casefold()
        if fold not in seen:
            seen.add(fold)
            out.append(label)
    return out


def label_set_or_empty(value: Any) -> set:
    return set(label_list_or_empty(value))


def enum_or_default(value: Any, enum_cls: Any, default: Any) -> Any:
    """Exact enum member or exact value text; garbage reads default.

    A stored ``"completed"`` is a real status; ``"bogus"``/containers
    must never read as a finished/verified state, so callers pass the
    fail-closed member (pending/draft/unverified) as ``default``.
    """
    if isinstance(value, enum_cls):
        return value
    if type(value) is str:
        # Encoded/filler/wrapped/leet spelling reads the true
        # member; garbage still reads the fail-closed default.
        copies = _vocab_copies(value)
        for member in enum_cls:
            if member.value in copies:
                return member
    return default


def score_or_zero(value: Any) -> float:
    """Verification score: finite number clamped to [0, 1], else 0."""
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int:
        # Huge int crashed float() in the sole authority
        # (continuation d); range-judge before converting.
        return 1.0 if value >= 1 else 0.0
    number = float.__float__(value)
    if not _math.isfinite(number):
        return 0.0
    return min(1.0, max(0.0, number)) + 0.0


def datetime_or_none(value: Any) -> Optional[_datetime]:
    """Exact datetime, not far-future (continuation d: a year-5138
    created/completed stamp read fresh forever).  Seven-day skew
    horizon like the other epoch faces; naive stamps compare as
    UTC so the judge never crashes on tz mixing."""
    if type(value) is not _datetime:
        return None
    # Continuation e: an ancient (year-0001/1999) created or
    # completed stamp read as a real execution time.
    if value.year < 2000:
        return None
    stamp = value if value.tzinfo is not None else value.replace(
        tzinfo=_timezone.utc)
    try:
        if stamp > _datetime.now(_timezone.utc) + _timedelta(days=7):
            return None
    except Exception:
        return None  # broken tzinfo hooks read garbage (a27)
    return value


def finite_float_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int:
        if not -(10 ** 15) <= value <= 10 ** 15:
            return None
        return float(value)
    number = float.__float__(value)
    if not _math.isfinite(number):
        return None
    return number + 0.0  # -0.0 reads canonical 0.0


def bounded_count_or_default(value: Any, default: int,
                             low: int, high: int) -> int:
    number = strict_int(value)
    if number is None or type(low) is not int \
            or type(high) is not int or not low <= number <= high:
        return default
    return number


# --- executor-check-b residual faces (2026-12-27) -------------------
# Injected executor/journal/resolver shapes, claim verdict, raw
# output judgement, replay verdict, artifact proof. A truthy garbage
# journal must never read as a wired ledger (hard side effects ran
# with journal=object() when no execution_id meant no claim call),
# an evil dict subclass must never forge success via get(), and raw
# executor output never rides secret/unbounded/spoofed into results.

MAX_ARTIFACT_PATH = 4096
_JOURNAL_METHODS = (
    "claim_idempotency", "idempotent_result",
    "remember_idempotent_result", "release_idempotency",
)
_FAILURE_STATUSES = frozenset({
    "failed", "failure", "error", "timeout", "timed_out",
    "unconfirmed", "unwired", "simulated", "refused", "cancelled",
})
_SUCCESS_STATUSES = frozenset({
    "executed", "success", "succeeded", "ok", "completed", "done",
})


def callable_or_none(value: Any) -> Any:
    """Injected executor/resolver: callable or None (unwired).

    A non-callable injection must read as not wired, never as a
    present executor that only fails when invoked.
    """
    try:
        return value if callable(value) else None
    except Exception:
        return None


def journal_or_none(value: Any) -> Any:
    """Idempotency journal: full ledger interface or None.

    Presence alone proves nothing: ``journal=object()`` / ``"false"``
    satisfied the ledger gate, and with no execution_id (hence no
    claim call to crash on) a hard side effect executed with no
    ledger at all. All four ledger methods must be callable; evil
    property hooks read as no journal.
    """
    if value is None:
        return None
    try:
        for name in _JOURNAL_METHODS:
            if not callable(getattr(value, name, None)):
                return None
    except Exception:
        return None
    return value


def claim_verdict(value: Any) -> Optional[bool]:
    """Journal claim verdict: only true True/False judge.

    ``"false"``/1/a list from a broken journal must never read as
    "claimed, execute the side effect".
    """
    return value if isinstance(value, bool) else None


def judged_output_or_empty(value: Any) -> Dict[str, Any]:
    """Raw executor dict output: cleaned mapping, evil-proof.

    Secret keys drop, secret-shaped text redacts, strings/items
    bound, non-token keys drop, and subclass hooks never run
    (judged_jsonable reads via unbound base-class access), so an
    evil dict cannot forge ``success`` through ``get()``.
    """
    return clean_mapping_or_empty(value)


def reconcile_output_status(output: Dict[str, Any], ok: bool) -> Dict[str, Any]:
    """Output status/executed must not contradict the verdict.

    An executor reporting success with ``status="failed"`` /
    ``executed=False`` (or failure dressed as executed) leaves
    consumers two opposite answers; the judged verdict wins.
    Custom statuses that do not contradict it are kept.
    """
    output["executed"] = bool(ok)
    status = output.get("status")
    # Fullwidth status spelling contradicted the verdict beside it
    # (continuation d); encoded/filler/variant spellings did too
    # (continuation e: f&#97;iled beside success).  Decode and
    # fold before judging, custom statuses keep.
    copies = {copy.lower() for copy in _vocab_copies(status)} \
        if type(status) is str else set()
    if ok and copies & _FAILURE_STATUSES:
        output["status"] = "executed"
    elif not ok and copies & _SUCCESS_STATUSES:
        output["status"] = "failed"
    elif not copies or copies == {""}:
        output["status"] = "executed" if ok else "failed"
    return output


def artifact_path_or_none(value: Any) -> Optional[str]:
    """Declared artifact path: bounded exact text, no controls."""
    if type(value) is not str:
        return None
    text = str.__getitem__(value, slice(MAX_ARTIFACT_PATH + 1))
    if not text or len(text) > MAX_ARTIFACT_PATH:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    # Continuation d: PUA/secret/split-secret/ADS/Windows-stem/
    # trailing-dot/percent-encoded traversal spellings rode as
    # artifact proof beside the real path.  Continuation e:
    # variant-slash/dot traversal (..⁄evil, 。。/evil),
    # double-encoded traversal and entity filenames did too;
    # entity judgement delegates to grant.
    from .grant_value import _named_entity_shadow
    if _shadow_text(text) or mixed_homoglyph(text) \
            or _named_entity_shadow(text) \
            or _split_secret(text) or ":$" in text \
            or text.casefold().endswith(":ads") \
            or any(ch in "⁄∕⧸⧵╱∖／。．‥…" for ch in text) \
            or _re.search(r"%(?:25)?(?:2e|2f|5c|00)",
                          text, _re.IGNORECASE):
        return None
    for component in _re.split(r"[/\\]", text):
        if component.endswith(".") and component not in DOT_SEGMENTS:
            return None
        if component and _windows_alias_stem(component):
            return None
        # Continuation f: wrapped / spaced-token / glued-
        # labelled segments (docs/【alice】.txt, team nu11.txt,
        # magiclink<value>.txt) rode as artifact proof beside
        # the bare path; labelled judgement delegates to
        # mascot, spaced identity likewise.
        stem = component.rsplit(".", 1)[0] if "." in component \
            else component
        from .mascot_value import _labelled_bad_text
        if component and (
                any(ch in component for ch in
                    "[](){}\u00ab\u00bb\u2039\u203a"
                    "\u300c\u300d\u300e\u300f"
                    "\u3008\u3009\u300a\u300b\u3010\u3011"
                    "\u3014\u3015\u3016\u3017")
                or _spaced_identity_refused(component)
                or _spaced_identity_refused(stem)
                or _labelled_bad_text(component)
                or _labelled_bad_text(stem)):
            return None
    return text


# --- execution-check-b residual faces (2026-12-28) -------------------
# Verifier verdict / plan mode / action-id key / capability lists.
# A verdict is only as honest as its comparison: evil __eq__ and
# bool==int forged matches, a huge int crashed verify(), garbage
# plan mode silently parallelised dependent tasks, separator-
# ambiguous action ids collided in the idempotency ledger, and a
# case-shadow capability spelling read as no hard side effect.

PLAN_MODES = ("sequential", "parallel", "auto")


def plan_mode_or_default(value: Any) -> str:
    """Plan mode token; shadow spellings fold, garbage fails closed.

    ``"SEQUENTIAL"``/fullwidth/trailing-space read as no mode at
    all, so dependent tasks silently ran in parallel.  Unknown
    modes chain sequentially -- slower, never racy.
    """
    if type(value) is str:
        copies = {copy.lower() for copy in _vocab_copies(value)}
        for mode in PLAN_MODES:
            if mode in copies:
                return mode
    return "sequential"


def capability_in_list(value: Any, names: Any) -> bool:
    """Capability-list membership, case-shadow spellings included.

    Fullwidth ``network_bus`` already folded to the listed id but
    ``NETWORK_BUS`` read as an unknown (safe) capability, so the
    ledger gate let a hard side effect run unjournalled.
    """
    # Continuation e: an encoded spelling (network&#95;bus)
    # read as an unknown capability, so the ledger gate let a
    # hard side effect run unjournalled; decode first.
    if type(names) not in (list, tuple, set, frozenset):
        return False
    # Continuation f: leet/wrapped capability spellings
    # (n3twork_bus / 【network_bus】) read as not-listed, so
    # the ledger gate let a hard side effect run
    # unjournalled; shadow judgement delegates to retention.
    from .retention_value import shadow_word
    folds = {shadow_word(copy) for copy in _vocab_copies(value)} \
        if type(value) is str else set()
    if not folds or folds == {""}:
        label = capability_label_or_none(value)
        if label is None:
            return False
        folds = {shadow_fold_text(label).casefold()}
    return any(
        type(name) is str
        and shadow_word(_decoded_vocab_text(name)) in folds
        for name in list(names)[:MAX_ENTRIES])


def _action_id_part(value: Any) -> str:
    label = executor_label_or_none(value)
    if label is not None:
        part = "label:" + label
    elif type(value) is str:
        # Distinct garbage strings stay distinct keys; the raw text
        # only ever enters the digest, never a stored surface.
        part = "str:" + str.__getitem__(value, slice(MAX_NAME))
    else:
        part = "type:" + type(value).__name__
    return f"{len(part)}:{part}"


def action_id_key(goal_id: Any, task_name: Any) -> str:
    """Length-prefixed digest input for make_action_id.

    ``goal="a:b", task="c"`` and ``goal="a", task="b:c"`` hashed
    identically, so one task replayed another's ledger result;
    every garbage goal/task pair collapsed to one shared key.
    """
    return "v2|" + _action_id_part(goal_id) + "|" + _action_id_part(
        task_name)


#: Reserved verification keys: shadow spellings are the same
#: criterion (``Content`` is the file-content check, not an output
#: key nobody can match; ``Written`` is the claimed-artifact path).
RESERVED_CRITERIA_KEYS = ("content", "written", "path", "file")


def _decoded_key_text(key: str) -> str:
    """Entity/percent/escape + quoted-printable key decoding.

    Verifier-check-b: ``cont&#101;nt`` / ``cont%65nt`` /
    ``cont=65nt`` dodged the reserved content check and
    self-proved by output echo, and ``writ&#101;n`` claimed a
    missing file nobody checked.  Decoding delegates to the
    protocol authority; QP ``=XX`` is the one encoding it does
    not cover (a bare ``=`` without a hex pair keeps, so
    ``a=b`` stays a field name).
    """
    from .protocol_value import decoded_identity_text
    decoded = decoded_identity_text(key)
    return _re.sub(
        r"=([0-9a-fA-F]{2})",
        lambda m: chr(int(m.group(1), 16)), decoded)


def _criteria_fold(key: str) -> str:
    return shadow_fold_text(
        _unicodedata.normalize(
            "NFKC", _decoded_key_text(key))).strip().casefold()


def _namespace_rest_shadow(text: str) -> Optional[str]:
    """Rest after a namespace head, else None.

    Verifier-check-c: ``account:written`` / ``tenant:file`` /
    ``human密written`` claimed a missing artifact beside a
    matching status and verified SUCCESS, while the bare
    claim was checked.  Namespace judgement delegates to
    compliance (``_namespace_rest``) and the mascot synonym
    stems (tenant/org/workspace heads compliance does not
    carry); ``read:docs`` / ``llama3:8b`` keep.
    """
    from .compliance_value import _namespace_rest
    rest = _namespace_rest(text)
    if rest is not None:
        return rest
    from .mascot_value import (
        _SYNONYM_NAMESPACE_STEMS, _synonym_namespace_refused)
    if not _synonym_namespace_refused(text):
        return None
    head, sep, tail = text.partition(":")
    if sep and tail and head.strip(
            "[]()«»").casefold() in _SYNONYM_NAMESPACE_STEMS:
        return tail
    match = _re.match(r"[^\x00-\x7f]+", text)
    if match:
        return text[match.end():] or None
    # Leet/CJK-separator synonym head: rest is the tail after
    # the first separator run.
    match = _re.match(r"[^:/\\|：／•·\s]+[:/\\|：／•·]+(.+)$", text)
    if match:
        return match.group(1)
    match = _re.match(r"[A-Za-z0-9]+[^\x00-\x7f]+(.+)$", text)
    return match.group(1) if match else None


def _reserved_shadow_key(key: Any) -> Optional[str]:
    """Reserved criteria key a spelling poses as, else None.

    Verifier-check-c: leet/wrapped/dot/trailing-punctuation
    spellings (``writt3n`` / ``【written】`` / ``w.ritten`` /
    ``written。``) and namespace spellings
    (``account:written``) claimed missing artifacts and
    ``c0ntent`` self-proved by output echo, while exact and
    encoded spellings were already checked.  Shadow
    judgement delegates to retention (``shadow_word``);
    a spaced phrase only poses when a token itself is a
    namespace/leet reserved spelling (``teacher
    account:written``), a bare word in prose keeps.
    """
    if type(key) is not str or not key or len(key) > MAX_LABEL:
        return None
    from .retention_value import shadow_word
    decoded = _decoded_key_text(key).strip()
    while _wrapped_text(decoded) and len(decoded) > 2:
        decoded = decoded[1:-1].strip()
    # 1-as-i leet (wr1tten / f1le) folds to l in the
    # retention table; vocab copies carry both readings.
    copies = {copy.casefold() for copy in _vocab_copies(decoded)}
    copies.add(shadow_word(decoded))
    # other-b36: leading @ is a namespace prefix (@written),
    # not leet 'a'; reserved table decides both readings.
    stripped = decoded.lstrip("@\uff20")
    if stripped != decoded:
        copies.add(shadow_word(stripped))
    posed = copies & set(RESERVED_CRITERIA_KEYS)
    if posed:
        return sorted(posed)[0]
    rest = _namespace_rest_shadow(decoded)
    if rest is not None:
        while _wrapped_text(rest.strip()) and len(rest.strip()) > 2:
            rest = rest.strip()[1:-1].strip()
        copies = {copy.casefold()
                  for copy in _vocab_copies(rest.strip())}
        copies.add(shadow_word(rest.strip()))
        stripped = rest.strip().lstrip("@\uff20")
        if stripped != rest.strip():
            copies.add(shadow_word(stripped))
        posed = copies & set(RESERVED_CRITERIA_KEYS)
        if posed:
            return sorted(posed)[0]
    if any(ch.isspace() for ch in decoded):
        for token in decoded.split():
            if token.casefold() in RESERVED_CRITERIA_KEYS:
                continue
            posed = _reserved_shadow_key(token)
            if posed is not None:
                return posed
    return None


def _output_shadow_fold(key: str) -> str:
    """Shadow fold of an output key for duplicate judgement.

    Namespace spellings fold to their rest (``account:status``
    beside ``status`` is one field, not two), everything
    else delegates to retention ``shadow_word``.
    """
    from .retention_value import shadow_word
    decoded = _decoded_key_text(key).strip()
    while _wrapped_text(decoded) and len(decoded) > 2:
        decoded = decoded[1:-1].strip()
    rest = _namespace_rest_shadow(decoded)
    if rest is not None:
        decoded = rest.strip()
        while _wrapped_text(decoded) and len(decoded) > 2:
            decoded = decoded[1:-1].strip()
    return shadow_word(decoded) or _criteria_fold(decoded)


#: Never-matching row for an invalid criteria key: dropping the
#: row would inflate the score (the garbage criterion silently
#: stops counting), so it stays as one criterion nothing matches.
_INVALID_CRITERIA_KEY = "\x00invalid-criteria"


def _criteria_key_invalid(key: str, decoded: str) -> bool:
    """Filler/entity/injection/secret criteria key second identity.

    Verifier-check-b: ``staㅤtus`` / ``alice&ampbob`` /
    ``alice;bob`` / ``caf&eacute;`` echoed from output to
    SUCCESS beside the bare field every other face refuses.
    Entity judgement delegates to grant, filler to path,
    secret shape to distill.  ``system.status`` /
    ``llama3:8b`` / ``AT&T`` / café / ``a=b`` keep.
    """
    from .distill_value import secret_shaped
    from .grant_value import _named_entity_shadow
    from .path_value import filler_or_noncharacter
    return (
        filler_or_noncharacter(key)
        or _named_entity_shadow(key)
        or any(ch in ";|?#" for ch in decoded)
        or secret_shaped(key) or _split_secret(key))


def criteria_or_empty(value: Any) -> Dict[str, Any]:
    """Verification criteria: exact dict, exact bounded str keys.

    Garbage criteria crashed verify() (``dict("garbage")``) and a
    list of pairs rode in as criteria nobody declared.  Values are
    kept raw for matching; shadow-duplicate keys keep the first.
    Verifier-check: reserved keys canonicalise, so a shadow
    ``Content``/``Written`` spelling cannot dodge (or duplicate)
    the file-side-effect check.  Verifier-check-b: encoded
    spellings decode to the true field (``stat&#117;s`` is
    ``status``), and an invalid-identity key stays as one
    never-matching criterion instead of echoing to SUCCESS or
    silently dropping out of the score.
    """
    if type(value) is not dict:
        return {}
    out: Dict[str, Any] = {}
    seen = set()
    # Continuation e: a garbage prefix past the entry cap hid
    # the reserved content criterion (whole dict read as zero
    # criteria).  Wide-scan, always collect reserved keys,
    # cap ordinary rows, and keep an invalid row for any
    # unscanned remainder so the score never inflates.
    keys = list(dict.keys(value))
    if len(keys) > MAX_SCAN:
        out.setdefault(_INVALID_CRITERIA_KEY, object())
    for key in keys[:MAX_SCAN]:
        if type(key) is not str or not key or len(key) > MAX_LABEL:
            out.setdefault(_INVALID_CRITERIA_KEY, object())
            continue
        from .retention_value import shadow_word
        # Verifier-check-c: namespace/leet/wrapped reserved
        # spellings (account:content / c0ntent / 【content】)
        # canonicalise to the reserved field, so content
        # cannot self-prove by output echo under a respelling.
        reserved = _reserved_shadow_key(key)
        fold = reserved or shadow_word(key) or _criteria_fold(key)
        if fold in seen:
            continue
        seen.add(fold)
        decoded = _decoded_key_text(key).strip()
        # Continuation f: wrapped criteria key is the bare
        # field (【status】 is status, not an echoable second
        # criterion); spaced-token identity keys stay as one
        # never-matching row.
        while _wrapped_text(decoded) and len(decoded) > 2:
            decoded = decoded[1:-1].strip()
        if reserved is not None:
            out[reserved] = dict.__getitem__(value, key)
        elif _spaced_identity_refused(key):
            out.setdefault(_INVALID_CRITERIA_KEY, object())
            continue
        elif _criteria_key_invalid(key, decoded):
            out.setdefault(_INVALID_CRITERIA_KEY, object())
        elif len(out) < MAX_ENTRIES:
            out[decoded] = dict.__getitem__(value, key)
        else:
            out.setdefault(_INVALID_CRITERIA_KEY, object())
    return out


#: Output keys whose value claims a written artifact, in the
#: historical priority order.
CLAIMED_ARTIFACT_KEYS = ("written", "path", "file")


def claimed_artifacts(output: Any) -> Any:
    """Every claimed artifact path, [] none, False invalid.

    Verifier-check-b: only the exact ``written``/``path``/``file``
    spellings were checked, so ``Written`` / ``writ&#101;n`` /
    filler spellings claimed a missing file beside a matching
    status and verified SUCCESS, and a garbage-typed claim
    (list/dict/int) was ignored the same way.  Shadow/encoded
    spellings are the same claim; exact+shadow duplicates of
    one key must agree; ``None``/``""`` is the honest
    no-artifact marker and keeps.  Reads via unbound
    base-class access so an evil dict subclass cannot forge
    or hide a claim through hooks.

    Verifier-check-c: namespace/leet/wrapped spellings
    (``account:written`` / ``writt3n`` / ``【written】``) were
    still ignored the same way, and only the first alias was
    checked -- ``written`` real beside ``path`` missing
    verified SUCCESS.  Every claimed alias must prove.
    """
    if not isinstance(output, dict):
        return []
    # Continuation e: a garbage prefix past the entry cap hid
    # the claimed artifact (read as no claim, verified
    # SUCCESS).  Wide-scan; an unscanned remainder could hide
    # a claim, so it reads invalid, never no-claim.
    if len(output) > MAX_SCAN:
        return False
    claims: Dict[str, Any] = {}
    for key in list(dict.keys(output))[:MAX_SCAN]:
        if type(key) is not str or len(key) > MAX_LABEL:
            continue
        fold = _reserved_shadow_key(key)
        if fold not in CLAIMED_ARTIFACT_KEYS:
            continue
        value = dict.__getitem__(output, key)
        if value is None or (type(value) is str and not value):
            continue
        if fold in claims and claims[fold] != value:
            return False
        claims[fold] = value
    paths = []
    for name in CLAIMED_ARTIFACT_KEYS:
        if name in claims:
            judged = artifact_path_or_none(claims[name])
            if judged is None:
                return False
            if judged not in paths:
                paths.append(judged)
    return paths


def claimed_artifact(output: Any) -> Any:
    """First claimed artifact path, None for no claim, False invalid."""
    paths = claimed_artifacts(output)
    if paths is False:
        return False
    return paths[0] if paths else None


def merged_criteria_or_empty(base: Any, override: Any) -> Dict[str, Any]:
    """Goal criteria refined by task criteria, shadow keys once.

    Verifier-check: ``expected.update(task)`` kept goal ``Status``
    and task ``status`` as two contradictory criteria, so the
    task's documented override never overrode -- it diluted the
    score.  The override spelling wins, one row per shadow fold.
    """
    out = criteria_or_empty(base)
    for key, value in criteria_or_empty(override).items():
        fold = _criteria_fold(key)
        for existing in list(out):
            if _criteria_fold(existing) == fold:
                del out[existing]
        out[key] = value
    return out


def criteria_actual_or_empty(output: Any) -> Dict[str, Any]:
    """Output judged for criteria matching, shadow-safe.

    Verifier-check-c: ``status: ok`` beside ``Status: bad``
    (encoded/leet/namespace spellings likewise) verified
    SUCCESS -- the contradicting shadow duplicate was
    ignored, two opposite answers for one field.  A shadow
    duplicate that disagrees removes the field, so it reads
    missing and never matches; agreeing duplicates keep.
    Only exact str keys match (an evil str subclass key
    matched by hash/eq); a dict subclass still judges
    through the cleaned mapping first.
    """
    if not isinstance(output, dict):
        return {}
    if type(output) is dict:
        actual = {
            key: dict.__getitem__(output, key)
            for key in list(dict.keys(output))[:MAX_SCAN]
            if type(key) is str}
    else:
        actual = judged_output_or_empty(output)
    seen: Dict[str, Any] = {}
    conflicted = set()
    for key in list(dict.keys(output))[:MAX_SCAN]:
        if type(key) is not str or len(key) > MAX_LABEL:
            continue
        fold = _output_shadow_fold(key)
        if not fold:
            continue
        value = dict.__getitem__(output, key)
        if fold in seen:
            if not values_match(seen[fold], value):
                conflicted.add(fold)
        else:
            seen[fold] = value
    if conflicted:
        actual = {
            key: value for key, value in actual.items()
            if type(key) is str
            and _output_shadow_fold(key) not in conflicted}
    # Reserved shadow spellings read as the true field, so a
    # leet/namespace claimed key matches the canonical
    # written/path/file criterion it already proved against.
    canonical: Dict[str, Any] = {}
    for key, value in actual.items():
        reserved = _reserved_shadow_key(key) \
            if type(key) is str else None
        canonical.setdefault(reserved or key, value)
    return canonical


def _values_match_judged(expected: Any, actual: Any, depth: int) -> bool:
    if depth > 8:
        return False
    if type(expected) is bool or type(actual) is bool:
        return type(expected) is bool and type(actual) is bool \
            and expected is actual
    if type(expected) in (int, float) and type(actual) in (int, float):
        left = finite_float_or_none(expected)
        right = finite_float_or_none(actual)
        if left is None or right is None:
            # Huge ints range-judge instead of crashing float();
            # exact huge equality still matches.
            return type(expected) is int and type(actual) is int \
                and expected == actual
        return abs(left - right) < 0.001
    if type(expected) is str and type(actual) is str:
        fold = lambda text: shadow_fold_text(  # noqa: E731
            _unicodedata.normalize("NFKC", text)).casefold()
        return fold(expected) == fold(actual)
    if expected is None or actual is None:
        return expected is None and actual is None
    if type(expected) is bytes and type(actual) is bytes:
        return expected == actual
    if type(expected) in (list, tuple) and type(actual) in (list, tuple):
        return len(expected) == len(actual) \
            and len(expected) <= MAX_ENTRIES and all(
                _values_match_judged(item_e, item_a, depth + 1)
                for item_e, item_a in zip(expected, actual))
    if type(expected) is dict and type(actual) is dict:
        if len(expected) != len(actual) or len(expected) > MAX_ENTRIES:
            return False
        return all(
            type(key) is str and dict.__contains__(actual, key)
            and _values_match_judged(
                dict.__getitem__(expected, key),
                dict.__getitem__(actual, key), depth + 1)
            for key in dict.keys(expected))
    return False


def values_match(expected: Any, actual: Any) -> bool:
    """Verification value match; only exact shapes can match.

    Evil ``__eq__`` forged a match from either side, ``True``
    matched ``1``, and a huge int crashed the tolerance check
    with OverflowError.  Case/fullwidth string spellings and the
    numeric tolerance keep their historical contract.
    """
    try:
        return _values_match_judged(expected, actual, 0)
    except Exception:
        return False


def mismatch_detail(expected: Any, actual: Any) -> str:
    """Mismatch detail without raw container/secret ride-along."""
    def shown(value: Any) -> str:
        if type(value) is int and abs(value) >= 10 ** 15:
            # Continuation e: repr() of a huge int crashed the
            # mismatch detail with the digit-limit ValueError.
            return f"int({value.bit_length()} bits)"
        if type(value) in (bool, int, float) or value is None:
            return repr(value)[:64]
        if type(value) is str:
            return repr(redacted_text_or_empty(value, 120))
        return type(value).__name__

    return f"mismatch: expected {shown(expected)}, got {shown(actual)}"


def capability_label_or_none(value: Any) -> Optional[str]:
    """Capability id/namespace shape or None.

    Delegates to the one registry-face judgement in
    ``catalog_value`` (ci38-chat: the copy here and the tool
    face's principal-label judgement disagreed on dotted
    registry names, so capabilities could execute but tools
    could not register).
    """
    label = registry_label_or_none(value, MAX_LABEL)
    if label is None or _wrapped_text(label) \
            or _spaced_identity_refused(label):
        return None
    return label


def capability_label_or_empty(value: Any) -> str:
    """Read-surface capability label: garbage reads empty."""
    return capability_label_or_none(value) or ""


def agent_pool_or_empty(value: Any) -> list:
    """Injected agent pool judgement.

    Execution-check-c: a bare string pool iterated characters
    (``"alice"`` claimed agent ``"a"``) and namespace/leet/
    wrapped/garbage pool ids were assigned with
    ``agent_claimed=True`` beside the bare identity, because
    assignment after Task construction bypassed its shape
    judgement.  Only an exact list/tuple of judged labels is
    a pool; duplicates are one agent, never two distinct
    claims.  An empty judged pool reads as no pool (synthetic
    unclaimed fallback), never as a claim.
    """
    if type(value) not in (list, tuple):
        return []
    out: list = []
    seen = set()
    for item in list(value)[:MAX_SCAN]:
        label = executor_label_or_none(item)
        if label is None:
            continue
        fold = shadow_fold_text(label).casefold()
        if fold in seen:
            continue
        seen.add(fold)
        out.append(label)
        if len(out) >= MAX_ENTRIES:
            break
    return out


_NEGATION_TOKENS = frozenset({
    "not", "never", "no", "without", "avoid", "stop",
    "dont", "don't", "cannot", "can't", "cant",
})
_NEGATION_CANCEL = frozenset({"forget", "fail", "only", "hesitate"})
_CJK_NEGATIONS = ("不要", "别", "勿", "禁止", "无需", "不用", "不必")


_CLAUSE_SEPARATORS = ",;.。；，！？!?\n"
_PARENTHETICAL_NEGATION = _re.compile(
    r"(?:\b(?:not|never|no|without|avoid|stop|dont|don't|"
    r"cannot|can't|cant)\b|不要|别|勿|禁止|无需|不用|不必)"
    r"\s*[,，][^,，;.。；！？!?\n]{1,60}[,，]\s*$",
    _re.IGNORECASE)


def _occurrence_negated(text: str, start: int) -> bool:
    """True when the keyword occurrence at ``start`` is negated.

    Narrow on purpose: an English negation within the three
    tokens before the keyword (``do not search`` / ``never
    write``), unless a cancelling word intervenes (``do not
    forget to search`` / ``not only search``), or a CJK
    negation immediately before it (``不要搜索``).  Anything
    wider would start refusing real instructions.

    Intent-check: a negation is spent on its own clause --
    ``do not search, plan it`` / ``no plan, just search`` /
    ``never search but plan`` negated the positive second
    instruction too, so clause separators and ``but`` reset
    the window (a parenthetical ``do not, under any
    circumstances, search`` still negates).  A hyphenated
    ``no-search`` compound negates its own head and spends
    the negation there, never on the next keyword.
    """
    prefix = text[:start]
    if prefix.casefold().endswith(("no-", "non-", "never-")):
        return True
    if _PARENTHETICAL_NEGATION.search(prefix):
        return True
    cut = max(prefix.rfind(sep) for sep in _CLAUSE_SEPARATORS)
    clause = prefix[cut + 1:]
    but = None
    for match in _re.finditer(r"\bbut\b", clause.casefold()):
        but = match
    if but is not None:
        clause = clause[but.end():]
    clause_start = start - len(clause)
    for neg in _CJK_NEGATIONS:
        idx = clause.rfind(neg)
        if idx >= 0 and start - (clause_start + idx + len(neg)) <= 2:
            return True
    tokens = _re.findall(r"[a-z']+(?:-[a-z']+)*", clause.casefold())
    window = tokens[-3:]
    if any(tok in _NEGATION_CANCEL for tok in window):
        return False
    return any(tok in _NEGATION_TOKENS for tok in window)


def intent_mentions(text: Any, keywords: Any) -> bool:
    """Whole-word keyword mention that is not negated.

    Execution-check-c: ``do not search for anything`` conjured
    a Search task and ``never write a file`` wrote the file --
    the decomposer read the keyword and ignored the negation,
    the same intent drift the whole-word rule fixed for
    substrings.  ASCII keywords match on word boundaries, CJK
    keywords keep substring semantics; a negated occurrence
    does not count, a later positive one still does.
    """
    if type(text) is not str or not text or type(keywords) not in (
            tuple, list, set, frozenset, dict):
        return False
    for kw in keywords:
        if type(kw) is not str or not kw:
            continue
        if any(ord(ch) > 0x7F for ch in kw):
            start = 0
            while True:
                idx = text.find(kw, start)
                if idx < 0:
                    break
                if not _occurrence_negated(text, idx):
                    return True
                start = idx + len(kw)
            continue
        pattern = r"\s+".join(
            _re.escape(part) for part in kw.split())
        for match in _re.finditer(
                rf"(?<![A-Za-z0-9_])(?:{pattern})(?![A-Za-z0-9_])",
                text):
            # Intent-check: ``plan-less`` / ``search-free``
            # name the absence of the keyword, never the
            # instruction itself.
            if _re.match(r"-(?:less|free)(?![A-Za-z0-9_])",
                         text[match.end():], _re.IGNORECASE):
                continue
            if not _occurrence_negated(text, match.start()):
                return True
    return False


def verb_negated(text: Any, start: int) -> bool:
    """Negation judgement for an extracted verb at ``start``."""
    return type(text) is str and type(start) is int \
        and _occurrence_negated(text, start)


PINNED_SPEC_FIELDS = (
    "id", "name", "description", "capability_id", "capability",
    "dependencies", "inputs", "max_retries", "timeout_seconds",
)


def spec_fields_or_none(spec: Any) -> Optional[Dict[str, Any]]:
    """Pinned-plan spec fields, shadow spellings same field.

    Execution-check-c: an evil dict spec crashed recovery
    with its ``get`` hook and a non-dict spec raised
    AttributeError, while a shadow ``【capability_id】`` was
    silently ignored and the task was lost.  Exact dicts
    only; shadow/namespace/leet spellings fold to the true
    field (verifier-c parity), conflicting duplicates refuse
    the whole spec (None), unknown keys never ride.
    """
    if type(spec) is not dict:
        return None
    out: Dict[str, Any] = {}
    for key in list(dict.keys(spec))[:MAX_SCAN]:
        if type(key) is not str or not key or len(key) > MAX_LABEL:
            return None
        fold = _output_shadow_fold(key)
        field = None
        for candidate in PINNED_SPEC_FIELDS:
            if fold == _output_shadow_fold(candidate):
                field = candidate
                break
        if field is None:
            continue
        value = dict.__getitem__(spec, key)
        if field in out and out[field] != value:
            return None
        out[field] = value
    return out


def task_name_or_none(value: Any) -> Optional[str]:
    """Pinned task name judgement (journal matching key).

    A namespace/wrapped/spaced-token name (``tenant:alice``)
    read back redacted or as a second identity beside the
    bare name, so journal completion could adopt the wrong
    task.  Display names with spaces (``Memory Store``) and
    CJK names keep; identity-shaped respellings refuse.
    """
    if type(value) is not str:
        return None
    name = bounded_text_or_empty(value, MAX_NAME).strip()
    if not name or name != value.strip():
        return None
    if _wrapped_text(name) or _spaced_identity_refused(name) \
            or _namespace_rest_shadow(name) is not None \
            or reserved_principal_identity(name) \
            or _shadow_text(name) or _split_secret(name):
        return None
    return name
