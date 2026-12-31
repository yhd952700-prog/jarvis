"""Task judgement sole authority (task-check 2026-12-27).

Residual task-API shapes took tampered values straight through:
container task_id/status/title rode by repr (secret included) into
lifecycle events, a container goal-exception status crashed the HTTP
translation while 99999 passed, a non-dict task crashed retry-claim
settlement, a bare-string owner subtree split into single letters
(widening visibility), a container principal crashed owners, and a
container task_id echoed by repr in the 404 body. Garbage now fails
closed and never echoes. Text judgement delegates to
``catalog_value.label_or_none`` (exact/NFC/secret/invisible/cap),
HTTP status/code to ``registry_value``, principal sets to
``catalog_value.principals_or_empty``.

task-check-c: evil str subclasses fabricated "admin" via strip(),
secret/bidi text rode title/error/id, garbage caps crashed and
astronomical caps widened, evil Mapping get() fabricated rows and
the judged mapping aliased the caller's dict, evil int/float
hooks and giant ints crashed count/number, Arabic/underscore
number text silently parsed, secret/container fallbacks rode
key/error parts, and goal-exception property hooks crashed with
the secret in the error.
"""
from __future__ import annotations
from src.common.policy_value import JOINER_CHARS, int_in_range_or_default
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES

import re as _re
import unicodedata
from typing import Any, Mapping, Optional

from .catalog_value import label_or_none, principals_or_empty
from .registry_value import error_code_or_none, http_status_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
task_contract_method = _failure_method_or_none
from src.common.failure_value import failure_params_or_none as _failure_params_or_none
task_contract_params = _failure_params_or_none
from src.common.policy_value import index_or_none as _index_or_none
task_index_or_none = _index_or_none
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES

__all__ = [
    "goal_http_parts",
    "owners_list",
    "task_contract_error_parts",
    "task_contract_method",
    "task_contract_params",
    "task_contract_space",
    "task_count",
    "task_index_or_none",
    "task_id_text",
    "task_key_text",
    "task_mapping",
    "task_number_or_none",
    "task_text",
]

_MAX_ID = 256
_MAX_TITLE = 500

_BARE_EMAIL = _re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _unwrap(text: str) -> str:
    """Wrapped/variant-tail spelling reads the bare word."""
    pairs = {"[": "]", "«": "»", "【": "】", "(": ")",
             "{": "}"}
    changed = True
    while changed and len(text) > 2:
        changed = False
        if text[0] in pairs and text[-1] == pairs[text[0]]:
            text = text[1:-1]
            changed = True
        stripped = text.rstrip("。｡·・•")
        if stripped != text:
            text = stripped
            changed = True
    return text


def task_text(value: Any, max_chars: int = _MAX_TITLE) -> str:
    """Bounded exact single-line text, else empty.

    Delegates to the catalog label authority: evil subclasses,
    secret-shaped/bidi/invisible text and garbage/astronomical
    caps refuse instead of fabricating, riding or widening (c).
    """
    text = label_or_none(value, max_chars) or ""
    if text and _BARE_EMAIL.fullmatch(text):
        # Bare email identity (task-check-k): the catalog
        # authority keeps it, but the de-marked secret shape
        # below refused it, so email task ids read empty
        # beside the owners face.  A bare email is PII, not
        # a credential; labelled email text still judges.
        return text
    if text:
        # A combining mark inserted into a secret split it past
        # the exact secret shape (task-check-d); judge the
        # de-marked compact spelling too. Accented prose whose
        # de-marked form is not secret-shaped stays.
        from src.common.session_value import secret_shaped_text
        demarked = "".join(
            ch for ch in unicodedata.normalize("NFD", text)
            if not unicodedata.category(ch).startswith("M"))
        if secret_shaped_text(demarked.replace(" ", "")):
            return ""
        # Separator-split secret / leading mark (task-check-e):
        # ``sk_-``/``sk@-``/``s@k-`` spellings and a mark with no
        # base letter rode task text/id while grant faces already
        # refused them; judgement delegates to the grant
        # authority, no second separator table.
        from src.common.grant_value import _leading_mark, _split_secret
        # Split scan only where a long token could hide one;
        # plain prose never pays the join scan (high-load host).
        import re
        if _leading_mark(text) or (
                re.search(r"[A-Za-z0-9]{16,}", text)
                and _split_secret(text)):
            return ""
        # Synonym secret label + spaced value (task-check-j):
        # ``magic_link <v>``/``invite_code <v>`` rode task
        # text while compliance faces refused them; judgement
        # delegates to the compliance joined-secret authority,
        # ``password manager``/``token count`` prose keeps.
        if "_" in text:
            from src.common.compliance_value import (
                _contains_secret_joined)
            if _contains_secret_joined(text):
                return ""
    return text


def _decoded_identity(text: Any) -> Any:
    """Encoded identity/vocabulary spelling reads the true word
    (task-check-i): ``compl&#101;ted`` read not-completed and a
    lone ``n&#97;me`` mapping key read absent while other faces
    decoded. Entity/percent/escape decoding delegates to the
    protocol authority; bounded quoted-printable only where the
    result stays one identity token, so ``a=20b`` prose keeps.
    """
    if type(text) is not str or len(text) > 1024:
        return text
    # Named-entity spellings stay refused identities (h), never
    # decode into a bare-& owner/key.
    from src.common.grant_value import _named_entity_shadow
    if _named_entity_shadow(text):
        return text
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(text)
    if "=" in decoded:
        import quopri
        try:
            qp = quopri.decodestring(
                decoded.encode("utf-8", "ignore")).decode(
                    "utf-8", "ignore")
        except Exception:
            qp = ""
        if qp and qp != decoded and not any(
                ch.isspace() for ch in qp) and all(
                ch.isalnum() or ch in "_-.:/" for ch in qp):
            decoded = decoded_identity_text(qp)
    return decoded


def _judged_key(key: Any) -> Optional[str]:
    if type(key) is not str:
        return None
    text = _decoded_identity(key)
    if type(text) is str:
        # Wrapped/variant-tail key (task-check-j): ``[enabled]``
        # /``«enabled»``/``enabled。`` beside ``enabled`` was a
        # second identity and a lone spelling read no field,
        # while invite faces read the true field. Normalize to
        # the bare key; first wins in the caller.
        text = _unwrap(text)
    return label_or_none(text, 256)


def _key_identity(key: str) -> str:
    """Leet shadow keys are one identity (task-check-k):
    ``4uthor``/``auth0r`` beside ``author`` presented twice
    while definition faces fold them.  Leet translation
    delegates to the retention authority table; separators
    stay, so ``my-key``/``my_key`` remain distinct."""
    from src.common.retention_value import _LEET_WORD
    return key.casefold().translate(_LEET_WORD)


def _identity_refused(text: str) -> bool:
    """Entity/legacy/injection identity spellings (task-check-h).

    ``alice&ampbob``/``alice&copybob``/``alice;bob`` rode task
    ids, grouping keys and visible owners beside the bare
    identity while profile/context faces refused them. Named
    entities delegate to the grant authority; a bare ``&``
    (AT&T) and unknown entity names keep.
    """
    from src.common.grant_value import _named_entity_shadow
    return _named_entity_shadow(text) \
        or any(ch in text for ch in ";|<>?#,")


def task_id_text(value: Any) -> str:
    """Bounded single-token id text, else empty (NFC-folded).

    Namespace/reserved/Windows-alias/encoded/ADS spellings are
    second identities beside the bare id (task-check-e):
    ``agent:alice``/``human/alice``/``CON``/``alice%3aads``
    rode task/run/space/assignee ids while principal faces
    refused them. Judgement delegates to the principal/path/
    grant authorities; ``llama3:8b``/email/café ids keep.
    """
    text = task_text(value, _MAX_ID)
    if not text or any(ch.isspace() for ch in text):
        return ""
    from src.common.grant_value import _colon_shadow, _encoded_shadow
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import reserved_principal_identity
    if _identity_refused(text) \
            or reserved_principal_identity(text) \
            or _windows_alias_stem(text.split(":", 1)[0]) \
            or text.endswith(".") or "/" in text or "\\" in text \
            or _colon_shadow(text) or _encoded_shadow(text) \
            or not text[0].isalnum() or not text[-1].isalnum() \
            or ".." in text:
        # Edge-punctuation / double-dot ids (task-check-f):
        # ``.alice``/``-alice``/``alice..bob``/``alice-`` were
        # second identities beside the bare id.
        return ""
    return text


def task_mapping(value: Any) -> Mapping[str, Any]:
    """Exact bounded dict copy or empty; garbage reads no fields.

    An evil Mapping get() fabricated "admin" rows and the old
    return aliased the caller's dict (judged rows could be
    refilled after judgement) (c). Only exact-str keys survive.
    """
    if type(value) is not dict:
        return {}
    # Shadow keys (NFD/NBSP spellings, secret/invisible keys)
    # presented twice and nested rows aliased the caller, so a
    # judged row could be refilled after judgement (d).
    # Canonical judged keys, first wins, plain bounded copy.
    # Garbage-prefix rows hid real keys (task-check-h): a dict
    # over 10000 raw rows read wholly empty and 10000 secret
    # list items ate the node budget, so the real key after
    # them vanished. Raw scanning stays bounded (100000 keys)
    # and only accepted nodes spend the node budget.
    budget = [10000]
    scan = [100000]

    def take() -> bool:
        if budget[0] <= 0:
            return False
        budget[0] -= 1
        return True

    def plain(item: Any, depth: int) -> Any:
        if depth > 8:
            return None
        if item is None or type(item) is bool:
            return item if take() else None
        if type(item) is int:
            if item.bit_length() > 1024:
                return None
            return item if take() else None
        if type(item) is float:
            import math
            if not math.isfinite(item):
                return None
            if not take():
                return None
            return 0.0 if item == 0 else item
        if type(item) is str:
            if len(item) > 100000:
                return None
            # Secret values rode judged rows verbatim, nested
            # included (task-check-e); exact + separator-split
            # shapes drop, prose keeps verbatim.
            from src.common.redaction import contains_secret
            if contains_secret(item):
                return None
            # Labelled PII rode mapping values verbatim, nested
            # and list included, while task_text refused it
            # (task-check-k); judgement delegates to the
            # redaction PII authority.  A bare email value is
            # an identity, not a credential, and keeps.  The
            # digit/colon gate keeps plain prose off the
            # heavy scan on this high-load host.
            if not _BARE_EMAIL.fullmatch(item.strip()) and any(
                    ch.isdigit() or ch in ":：" for ch in item):
                from src.common.redaction import pii_violations
                if pii_violations(item):
                    return None
            # Synonym secret label + spaced value rode mapping
            # values verbatim, long text included (task-check-j);
            # delegate to the compliance joined-secret authority.
            if "_" in item:
                from src.common.compliance_value import (
                    _contains_secret_joined)
                if _contains_secret_joined(item):
                    return None
            # Quoted-printable/entity secret rode mapping values
            # verbatim (task-check-i); encoded-shape judgement
            # delegates to the distill authority, prose keeps.
            if any(ch in item for ch in "=%&\\") and len(item) <= 8192:
                from src.common.distill_value import secret_shaped
                if secret_shaped(item):
                    return None
            import re
            if len(item) <= 10000 and re.search(
                    r"[A-Za-z0-9]{8,}", item):
                from src.common.grant_value import _split_secret
                if _split_secret(item):
                    return None
            # Shadow glyphs rode mapping text verbatim while
            # task_text refused them (task-check-f): PUA/bidi/
            # invisible/unassigned + leading mark drop; café/
            # Chinese/emoji ZWJ/multiline prose keeps.
            from src.common.grant_value import _leading_mark
            from src.common.principal_names import _INVISIBLE_FILLERS
            # Blank glyphs (Hangul filler/Braille blank/object
            # replacement) have visible categories and rode
            # mapping text while task_text refused them (h);
            # the filler set delegates to the principal
            # authority, no second table.
            if _leading_mark(item) or any(
                    ch in _INVISIBLE_FILLERS
                    or unicodedata.category(ch) in UNASSIGNED_PRIVATE_CATEGORIES
                    or unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
                    or (unicodedata.category(ch) == "Cf"
                        and ch not in JOINER_CHARS)
                    for ch in item):
                return None
            return item if take() else None
        if type(item) is dict:
            if not take():
                return None
            out = {}
            seen = set()
            for k, v in dict.items(item):
                if scan[0] <= 0 or len(out) >= 10000:
                    break
                scan[0] -= 1
                key = _judged_key(k)
                if key and _key_identity(key) not in seen \
                        and not _reserved_key(key) \
                        and not _sensitive_key(key):
                    seen.add(_key_identity(key))
                    out[key] = plain(v, depth + 1)
            return out
        if type(item) in (list, tuple):
            if not take():
                return None
            # Garbage-prefix rows hid the real row (task-check-i):
            # 10000 secret items ate the raw cap. Scan bounded
            # wide and collect judged rows to the cap; a judged
            # None from garbage does not count, a stored None
            # keeps its place.
            if len(item) <= 10000:
                # Within cap, garbage keeps its place as None
                # (e/h index contract).
                return [plain(v, depth + 1) for v in item]
            out_list = []
            for v in item[:100000]:
                if len(out_list) >= 10000:
                    break
                judged_item = plain(v, depth + 1)
                if judged_item is None and v is not None:
                    continue
                out_list.append(judged_item)
            return out_list
        return None

    # Two passes: garbage rows do not count toward the judged
    # cap, but a genuinely oversized judged mapping still
    # reads empty whole (task-check-c contract kept).
    rows: list[tuple[str, Any]] = []
    seen = set()
    for key, item in dict.items(value):
        if scan[0] <= 0:
            break
        scan[0] -= 1
        judged = _judged_key(key)
        # Case-shadow duplicate keys (Vision/VISION) presented
        # twice and csrf/jwt/cookie synonym keys rode values
        # (task-check-f); first wins, sensitive judgement
        # delegates to the auth authority, author keeps.
        if judged and _key_identity(judged) not in seen \
                and not _reserved_key(judged) \
                and not _sensitive_key(judged):
            seen.add(_key_identity(judged))
            rows.append((judged, item))
            if len(rows) > 10000:
                return {}
    return {judged: plain(item, 0) for judged, item in rows}


def _sensitive_key(key: str) -> bool:
    # token_count is a count fact, not a credential (task-check-i;
    # the event authority keeps it too).
    if key.casefold() == "token_count":
        return False
    from src.common.auth_value import _sensitive_key as judged
    return judged(key)


def _reserved_key(key: str) -> bool:
    """Namespace/reserved mapping key is a second identity (e)."""
    from src.common.principal_names import reserved_principal_identity
    return reserved_principal_identity(key)


def _exc_field(exc: Any, name: str) -> Any:
    """Plain instance/class field without running descriptors.

    A property hook on a tampered exception crashed goal HTTP
    translation with the secret in the error (c); only stored
    instance fields and plain class attributes are read.
    """
    try:
        stored = vars(exc)
    except Exception:
        stored = None
    if type(stored) is dict and name in stored:
        return dict.get(stored, name)
    for cls in type(exc).__mro__:
        fields = vars(cls)
        if name in fields:
            value = fields[name]
            if hasattr(value, "__get__"):
                return None
            return value
    return None


def goal_http_parts(exc: BaseException) -> tuple[int, str, str]:
    """(status, code, message) judged; garbage reads neutral 500."""
    raw_status = _exc_field(exc, "status_code")
    if type(raw_status) is str:
        # Fullwidth status spelling (task-check-k): a stored
        # ``４００`` read 500 while other faces fold fullwidth
        # numbers to the true value.
        folded = unicodedata.normalize("NFKC", raw_status).strip()
        if folded.isdigit() and len(folded) <= 3:
            raw_status = int(folded)
    status = http_status_or_none(raw_status) or 500
    raw_code = task_text(
        _decoded_identity(_exc_field(exc, "code")), 128)
    if raw_code:
        # Wrapped/leet code spelling (task-check-k):
        # ``[bad_request]`` read the fallback and
        # ``b4d_request`` rode as a second code beside the
        # bare one; unwrap + leet fold read the true code.
        from src.common.retention_value import _LEET_WORD
        raw_code = _unwrap(raw_code).translate(_LEET_WORD)
    code = error_code_or_none(raw_code) or "goal_action_failed"
    message = task_text(_exc_field(exc, "detail"), 2000) \
        or task_text(_exc_field(exc, "message"), 2000)
    return status, code, message


def owners_list(principal: Any, subtree: Any,
                extra: Optional[str] = None) -> list[str]:
    """Visible owners: bare string is ONE principal, garbage nobody."""

    def decoded_input(value: Any) -> Any:
        if type(value) is str:
            return _decoded_identity(value)
        if type(value) in (list, tuple, set, frozenset):
            return [_decoded_identity(v) for v in list(value)[:10000]]
        return value
    owners = principals_or_empty(decoded_input(principal))
    owners |= principals_or_empty(decoded_input(subtree))
    if type(extra) is str and extra:
        owners |= principals_or_empty(_decoded_identity(extra))
    # Entity/injection spellings are not visible owners (h);
    # encoded spellings read the true owner (i).
    decoded = {_decoded_identity(o) for o in owners}

    def visible(owner: Any) -> bool:
        if type(owner) is not str or not owner \
                or _identity_refused(owner):
            return False
        # Non-ASCII namespace separator (task-check-k):
        # ``human密alice``/``role😀bob`` rode visible owners
        # beside the bare identity while department/mascot
        # faces refused them; folding delegates to the grant
        # authority, ``alice密bob`` keeps.
        from src.common.grant_value import (
            _nonascii_separator_copies)
        from src.common.principal_names import (
            reserved_principal_identity)
        return not any(
            reserved_principal_identity(copy)
            for copy in _nonascii_separator_copies(owner))

    return sorted(o for o in decoded if visible(o))


# ── task-check-b 20261227: dual-engine task contracts ──
# task_dimensions/task_priority envelope/build/unwrap/transport
# echoed container reprs (secrets), crashed on unhashable method,
# bare params, non-mapping response/outcome, and verdict decode
# crashed/rode tampered counts. Judgement delegates to
# failure_value; no second copy.


def task_contract_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def task_contract_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        # Secret/container fallback rode the error parts (c).
        parts["message"] = task_text(fallback, 500) \
            or "task core refused"
    return parts


def task_count(value: Any) -> int:
    """Tampered verdict count: exact int only, clamped, else 0."""
    return int_in_range_or_default(value, 0, 1000000000, 0)


def task_number_or_none(value: Any) -> Optional[float]:
    """Finite exact number only; garbage/NaN/giant -> None."""
    import math
    import re
    if type(value) is str:
        # TS roundDecimal verdict encoding: bounded ASCII numeric
        # text only (Arabic digits / underscores parsed silently).
        if len(value) > 64:
            return None
        text = value
        if not re.fullmatch(
                r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?(?:0|[1-9][0-9]*))?",
                text):
            return None
        value = float(text)
    elif type(value) is int:
        if value.bit_length() > 1024:
            return None
        value = float(value)
    elif type(value) is not float:
        return None
    if not math.isfinite(value):
        return None
    return 0.0 if value == 0 else value


def task_key_text(value: Any, fallback: str) -> str:
    """Bounded grouping key; garbage reads the judged fallback.

    A namespace/reserved key grouped beside the bare identity
    (task-check-e); it reads the fallback instead.
    """
    text = task_text(_decoded_identity(value), 128)
    if text:
        # Wrapped/variant-tail grouping key (task-check-k):
        # ``[alice]``/``alice•`` grouped beside the bare
        # identity while mapping keys already read bare.
        text = _unwrap(text)
    if text and (_reserved_key(text) or _identity_refused(text)):
        text = ""
    if text:
        return text
    judged_fallback = task_text(fallback, 128)
    if judged_fallback:
        return judged_fallback
    # Caller-chosen grouping fallback (task-check-k): the
    # production assignee fallback ``unassigned`` read empty
    # after the label authority began refusing it as a
    # reserved placeholder, grouping beside the empty key.
    # A plain bounded ASCII token fallback is the caller's
    # own label, not a tampered identity, and keeps.
    if type(fallback) is str and _re.fullmatch(
            r"[a-z][a-z0-9_]{0,127}", fallback) \
            and (not _reserved_key(fallback)
                 or fallback == "unassigned"):
        # ci-orphan-cluster42: ``unassigned`` is the producer's
        # own assignee bucket; refusing it in fallback position
        # grouped tampered keys under "" beside the documented
        # bucket. Value position still folds (above).
        return fallback
    return ""
