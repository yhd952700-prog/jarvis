"""Failure shape judgement sole authority (failure-check 2026-12-27).

Residual model-failure surfaces took tampered shapes straight
through: a container space id stringified (secret fields
included) into the IPC envelope, an unhashable method crashed
``build_request``, bare-string params crashed, secret-named
params rode into the request, non-mapping responses/errors
crashed ``unwrap_response`` while container error name/message
rode repr into the raised error, transport/sidecar exceptions
echoed their raw text (secrets included), a non-mapping
sidecar outcome crashed, and the llm_support adapters returned
container label/advice reprs to the user, crashed on a
non-mapping verdict or missing label, echoed the whole drifted
verdict, and char-split a bare-string ``failed`` list (one bad
row also poisoned the transient fact). Garbage now fails
closed: only bounded real text, real mappings and judged
params cross; nothing echoes. Params cleaning delegates to
the log_value secret-key segment judgement.
Gateway-failure classification (exit-check), error shapes
(error-check) and failover (failover-check) are not redone.
"""
from __future__ import annotations

import math as _math
import unicodedata
from typing import Any, Dict, Optional


__all__ = [
    "failure_error_parts",
    "fallback_error_parts",
    "labelled_error_parts",
    "failure_multiline_text_or_empty",
    "failure_record_rows",
    "failure_record_text",
    "failure_method_or_none",
    "failure_params_or_none",
    "failure_params_judged",
    "failure_space_or_none",
    "failure_text_or_empty",
    "failure_verdict_text",
]

_MAX_SPACE_CHARS = 128
_MAX_TEXT_CHARS = 2000
_MAX_RAW_CHARS = 8192
_MAX_ROWS_SCAN = 1000000
_MAX_ROWS_OUT = 10000
# failure-check-d: total judged params budget, not only
# per-container caps (10k x 1k ints rode 49MB / 17s).
_MAX_PARAMS_NODES = 200000
_MAX_PARAMS_TEXT_CHARS = 8000000
_DROP = object()


def _fold_fullwidth_alnum(text: str) -> str:
    """Fold fullwidth ASCII letters/digits only.

    Identity spellings (fullwidth ``hello``) are the one canonical
    spelling, but prose punctuation is content, not identity:
    NFKC rewrote exact refusal texts (fullwidth comma/colon to
    halfwidth) and broke every exact-text contract (ci33-misc).
    """
    return "".join(
        chr(ord(c) - 0xFEE0)
        if 0xFF10 <= ord(c) <= 0xFF19
        or 0xFF21 <= ord(c) <= 0xFF3A
        or 0xFF41 <= ord(c) <= 0xFF5A else c
        for c in text)


def _judged_text(value: Any, limit: int, *, body: bool = False) -> str:
    """Canonical text; invisible/split-secret garbage empty.

    Fullwidth letter/digit spellings are the one canonical
    spelling, never a second identity; filler/bidi/noncharacter
    shapes and separator-split secrets never ride
    (failure-check-c). CJK punctuation stays verbatim.
    """
    if type(value) is not str \
            or len(value) > max(_MAX_RAW_CHARS, limit):
        return ""
    from src.common.audit_value import _split_secret, _unsafe
    if any(_unsafe(c, body=body) for c in value):
        return ""
    text = _fold_fullwidth_alnum(
        unicodedata.normalize("NFC", value))
    if body is True:
        text = "\n".join(
            " ".join(line.split()) for line in text.splitlines())
        text = text.strip()
    else:
        text = " ".join(text.split())
    if not text or len(text) > limit or _split_secret(text):
        return ""
    return text


def failure_text_or_empty(value: Any,
                          limit: int = _MAX_TEXT_CHARS) -> str:
    """Bounded single-line real text only; garbage reads empty."""
    if type(limit) is not int:
        return ""
    return _judged_text(value, limit)


def failure_space_or_none(value: Any) -> Optional[str]:
    """Canonical single-token Space id; shadow shapes read None."""
    # reasoning-check-b: the exact global_legacy sentinel is
    # the dual-engine global envelope; upstream token
    # tightening refused it, failing every CoT/deductive
    # sidecar op closed.  Shadow spellings still refuse.
    if type(value) is str and value == "global_legacy":
        return "global_legacy"
    from src.common.audit_value import token_or_none
    return token_or_none(value, _MAX_SPACE_CHARS)


def failure_envelope_space(value: Any) -> str:
    """Bounded single-token Space; garbage reads global bucket
    (sole authority, ci-other-cluster-a19)."""
    return failure_space_or_none(value) or "global_legacy"


def failure_method_or_none(value: Any, methods: Any) -> Optional[str]:
    from src.common.audit_value import token_or_none
    text = token_or_none(value, _MAX_SPACE_CHARS)
    if text is None:
        return None
    # failure-check-d: an evil methods container's __contains__
    # hook admitted anything; only exact containers of exact
    # strings judge, iterated by base access.
    if type(methods) in (set, frozenset):
        # ci-other-cluster-b12: ``text in methods`` ran an evil
        # str-subclass element's eq hook and crashed judgement
        # (the list/tuple branch already filtered exact strs);
        # membership delegates to the policy authority.
        from src.common.policy_value import exact_str_member
        return text if exact_str_member(text, methods) else None
    if type(methods) in (list, tuple):
        base = list if type(methods) is list else tuple
        for index in range(min(base.__len__(methods), 10000)):
            item = base.__getitem__(methods, index)
            if type(item) is str and item == text:
                return text
    return None


_MAX_PARAMS_STRING_CHARS = 2_000_000
_MAX_PARAMS_KEY_CHARS = 512

# Mount-path hardening (database-7cc438cf229b): params judgement
# walked a 201-row skeleton twice per history read, re-importing
# helpers per key and re-judging identical keys/role strings.
# Exact-semantics only: ASCII unsafe set is provably the Cc
# controls + DEL (no ASCII invisible fillers / Cf / Co /
# noncharacters; pinned by guard test), helpers resolve once,
# and per-call caches memoise identical key/string verdicts
# within one failure_params_or_none walk (never across calls).
import re as _re  # noqa: E402

_BODY_UNSAFE_ASCII = _re.compile(r"[\x00-\x08\x0e-\x1f\x7f]")
_KEY_UNSAFE_ASCII = _re.compile(r"[\x00-\x1f\x7f]")
_BARE_EMAIL = _re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PARAMS_HELPERS = None


def _params_helpers():
    global _PARAMS_HELPERS
    if _PARAMS_HELPERS is None:
        from src.common.audit_value import _unsafe
        from src.common.log_value import _secret_key
        from src.common.protocol_value import _decoded_fold_key
        _PARAMS_HELPERS = (_unsafe, _secret_key, _decoded_fold_key)
    return _PARAMS_HELPERS


def _params_string_ok(value: str, *, scan_secrets: bool = True) -> bool:
    """Content strings cross verbatim; only garbage drops.

    Params carry real payloads (HTML, markdown, capability maps,
    license/invoice text): multiline and long strings are the
    content, not log metadata. The old single-line/8192 judgement
    plus the log cleaner's 20000 truncation and ASCII-token keys
    silently dropped/truncated those payloads, so TS cores
    refused ``text must be a string`` / malformed verdicts
    (ci33-misc). Invisible/bidi/noncharacter shapes and
    split-secret strings still drop (failure-check-c).
    """
    if len(value) > _MAX_PARAMS_STRING_CHARS:
        return False
    from src.common.grant_value import _split_secret
    from src.common.redaction import contains_secret
    if value.isascii():
        if _BODY_UNSAFE_ASCII.search(value):
            return False
    else:
        _unsafe = _params_helpers()[0]
        if any(_unsafe(c, body=True) and c not in "\x0b\x0c"
               for c in value):
            return False
    # Bare email value (model-check-l): author=
    # alice@example.com dropped as split-secret,
    # contradicting the identity keep list; a bare email
    # is PII, not a credential. Labelled email still drops.
    if _BARE_EMAIL.fullmatch(value.strip()):
        return True
    # ci49: params carry documents (SKILL.md frontmatter
    # ``name: learned-<hash>``); labelled-name judgement
    # silently dropped the whole document and the TS core
    # refused it as empty.  Only actual credential values drop.
    return scan_secrets is False or not value.strip() \
        or not (contains_secret(value) or _split_secret(value))


def _clean_params(value: Any, depth: int, max_depth: int,
                  max_items: int, seen: set,
                  poison: list | None = None,
                  scan_secrets: bool = True,
                  budget: list | None = None,
                  cache: dict | None = None) -> Any:
    """Bounded JSON-safe copy preserving content verbatim.

    Secret-named keys drop (log_value segment judgement, on the
    fullwidth-folded key so a shadow spelling cannot smuggle
    ``api_key``); other keys keep their exact spelling (report
    column names are content). Cycles/deep/oversize read the
    drop sentinel / None like the log cleaner did; subclass
    hooks never run (exact types / unbound base access).
    """
    # Exact-type dispatch first (database-b8d47f4973ec): the
    # 201-row history skeleton is exact dict/list/str/int/float/
    # bool/None throughout, and the isinstance chain plus a
    # _params_helpers() call per node cost more than the
    # judgement. Subclasses keep the original isinstance order
    # and base-access reads below; helpers resolve only on a
    # dict key-verdict cache miss.
    if cache is None:
        cache = {"key": {}, "str": {}}

    if budget is not None:
        budget[0] -= 1
        if budget[0] < 0:
            if poison is not None:
                poison.append(True)
            return _DROP

    value_type = type(value)
    # Exact scalars first (database-530a717b55e5): ~1000 of the
    # skeleton's ~1200 nodes are exact int/float/str/None leaves;
    # the old order paid two failed isinstance checks per str
    # leaf and a tuple cache key per string. Verdicts, budget
    # and poison semantics are identical; subclasses keep the
    # isinstance order below.
    if value is None or value_type is bool:
        return value
    if value_type is int:
        if -10**18 <= value <= 10**18:
            return value
        if poison is not None:
            poison.append(True)
        return None
    if value_type is float:
        if _math.isfinite(value):
            # failure-check-d: -0.0 is the one zero, never a
            # second spelling riding into records/IPC.
            return value + 0.0
        if poison is not None:
            poison.append(True)
        return None
    if value_type is str:
        text = value
        if budget is not None:
            budget[1] -= len(text)
            if budget[1] < 0:
                if poison is not None:
                    poison.append(True)
                return _DROP
        if len(text) <= 512:
            _slot = 0 if scan_secrets else 1
            _entry = cache["str"].get(text)
            if _entry is None:
                _entry = [None, None]
                cache["str"][text] = _entry
            _ok = _entry[_slot]
            if _ok is None:
                _ok = _params_string_ok(
                    text, scan_secrets=scan_secrets)
                _entry[_slot] = _ok
        else:
            _ok = _params_string_ok(text, scan_secrets=scan_secrets)
        if _ok:
            return text
        if poison is not None:
            poison.append(True)
        return _DROP
    if isinstance(value, int):
        number = int.__int__(value)
        if -10**18 <= number <= 10**18:
            return number
        if poison is not None:
            poison.append(True)
        return None
    if isinstance(value, float):
        number = float.__float__(value)
        if not _math.isfinite(number) and poison is not None:
            poison.append(True)
        return (number + 0.0) if _math.isfinite(number) else None
    if isinstance(value, str):
        text = str.__getitem__(value, slice(None))
        if budget is not None:
            budget[1] -= len(text)
            if budget[1] < 0:
                if poison is not None:
                    poison.append(True)
                return _DROP
        if len(text) <= 512:
            _slot = 0 if scan_secrets else 1
            _entry = cache["str"].get(text)
            if _entry is None:
                _entry = [None, None]
                cache["str"][text] = _entry
            _ok = _entry[_slot]
            if _ok is None:
                _ok = _params_string_ok(
                    text, scan_secrets=scan_secrets)
                _entry[_slot] = _ok
        else:
            _ok = _params_string_ok(text, scan_secrets=scan_secrets)
        if _ok:
            return text
        if poison is not None:
            poison.append(True)
        return _DROP
    if depth > max_depth:
        if poison is not None:
            poison.append(True)
        return None
    if value_type in (list, tuple) \
            or isinstance(value, (list, tuple)):
        if id(value) in seen:
            return None
        # Stored contents via base hooks: a list/tuple subclass
        # __iter__/__getitem__ never runs (summary-check-c
        # EvilList read None beside EvilDict reading real).
        base = list if isinstance(value, list) else tuple
        seen.add(id(value))
        try:
            length = base.__len__(value)
            if length > max_items and poison is not None:
                poison.append(True)
            out = []
            for index in range(min(length, max_items)):
                if budget is not None and budget[0] < 0:
                    break
                cleaned = _clean_params(
                    base.__getitem__(value, index), depth + 1,
                    max_depth, max_items, seen, poison,
                    scan_secrets, budget, cache)
                if cleaned is not _DROP:
                    out.append(cleaned)
            return out
        finally:
            seen.discard(id(value))
    if value_type is dict or isinstance(value, dict):
        if id(value) in seen:
            return None
        seen.add(id(value))
        try:
            items = list(dict.items(value))
            if len(items) > max_items and poison is not None:
                poison.append(True)
            out = {}
            identities: dict = {}
            for key, item in items[:max_items]:
                if budget is not None and budget[0] < 0:
                    break
                if type(key) is not str \
                        and not isinstance(key, str):
                    if poison is not None:
                        poison.append(True)
                    continue
                raw_name = key if type(key) is str else \
                    str.__getitem__(key, slice(None))
                # _secret_key verdict depends on the value only
                # via bool-ness / str-ness (log_value contract);
                # cache the whole key verdict per that class.
                _item_type = type(item)
                _kind = 0 if _item_type is bool else \
                    1 if _item_type is str or (
                        _item_type not in (int, float, list, dict,
                                           tuple, type(None))
                        and isinstance(item, str)) else 2
                _slot = _kind if scan_secrets is True \
                    else _kind + 3
                _entry = cache["key"].get(raw_name)
                if _entry is None:
                    _entry = [False] * 6
                    cache["key"][raw_name] = _entry
                _verdict = _entry[_slot]
                if _verdict is False:
                    _unsafe, _secret_key, _decoded_fold_key = \
                        _params_helpers()
                    name = _fold_fullwidth_alnum(raw_name)
                    if not name or len(name) > _MAX_PARAMS_KEY_CHARS:
                        _verdict = None
                    elif (name.isascii()
                            and _KEY_UNSAFE_ASCII.search(name)) or \
                            (not name.isascii() and any(
                                _unsafe(c) for c in name)) or \
                            not _params_string_ok(
                                name, scan_secrets=scan_secrets):
                        _verdict = None
                    else:
                        # failure-check-d: encoded secret-named
                        # keys (api&lowbar;key / api%5fkey) rode
                        # their values; identity decoding
                        # delegates to protocol_value.
                        identity = _decoded_fold_key(name)
                        if _secret_key(name, item) or _secret_key(
                                identity, item):
                            _verdict = None
                        else:
                            _verdict = (name, identity)
                    _entry[_slot] = _verdict
                if _verdict is None:
                    if poison is not None:
                        poison.append(True)
                    continue
                name, identity = _verdict
                # Encoded/shadow duplicate keys beside the bare
                # name are a second identity: later drops (strict
                # fails closed); case-only content keys both ride.
                prior = identities.get(identity)
                if prior is None:
                    identities[identity] = raw_name
                elif prior.casefold() != raw_name.casefold():
                    if poison is not None:
                        poison.append(True)
                    continue
                cleaned = _clean_params(
                    item, depth + 1, max_depth, max_items, seen,
                    poison, scan_secrets, budget, cache)
                if cleaned is not _DROP:
                    out[name] = cleaned
            return out
        finally:
            seen.discard(id(value))
    return None


def failure_params_or_none(
        value: Any, *, max_depth: int = 6,
        max_items: int = 1000,
        strict: bool = False,
        scan_secrets: bool = True) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None.

    ``None`` params read as the empty mapping (existing contract);
    a bare string or container is garbage, never char-split.
    Only an exact dict crosses: evil mapping hooks never run.
    Content strings/keys cross verbatim (see _params_string_ok).
    ``strict`` fails the whole params closed when any value/key
    would drop as secret/unsafe/oversize (audio/steward facts
    never carry one and refuse whole, ci33-misc).  Faces whose
    contract is drop-and-keep-clean-facts (decision/forecast/
    verdict/model) call without ``strict``: secret-named keys
    and split-secret values drop, clean facts cross (ci43 --
    strict there refused every params carrying an api_key). ``scan_secrets=False``
    is for typed fact tables whose strings are hashes/identities
    by design (a sha256 tag hash reads secret-shaped and was
    dropped, breaking html facts, ci33-misc); callers must
    whitelist keys and verify facts unchanged themselves.
    """
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    poison: list = []
    cleaned = _clean_params(
        # verdict-check-d: dict(value) hashed evil str-subclass
        # keys and ran their hooks; _clean_params iterates
        # dict.items with exact-name copies and never mutates.
        value, 0, max_depth, max_items, set(),
        poison if strict else None, scan_secrets is not False,
        [_MAX_PARAMS_NODES, _MAX_PARAMS_TEXT_CHARS])
    if strict and poison:
        return None
    return cleaned if isinstance(cleaned, dict) else None


def failure_params_judged(value: Any) -> Optional[Dict[str, Any]]:
    """Narrow judged-params face: default bounds only.

    The 52 judged_*_params slice faces alias this, never
    failure_params_or_none directly: the wide authority takes
    keyword-only bounds (max_depth/max_items/strict/
    scan_secrets) the slice faces must not expose, or a caller
    could widen cleaning / disable secret scanning per slice
    (ci-check-a23).
    """
    return failure_params_or_none(value)


def failure_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error envelope parts; garbage reads neutral defaults.

    Shadow-spelled fields are those fields; exact+shadow
    conflict or an evil mapping reads neutral (failure-check-c).
    """
    neutral = {"name": "Error",
               "message": "model failure core refused",
               "reason": None, "params": {}}
    from src.common.audit_value import _shadow_fields
    from src.common.policy_value import ERROR_PART_FIELDS
    fields = _shadow_fields(
        error, ERROR_PART_FIELDS)
    if fields is None:
        return neutral
    return {
        "name": failure_text_or_empty(fields.get("name"), 128)
        or "Error",
        "message": failure_text_or_empty(fields.get("message"))
        or "model failure core refused",
        "reason": failure_text_or_empty(fields.get("reason"), 128)
        or None,
        "params": failure_params_or_none(fields.get("params")) or {},
    }


def labelled_error_parts(error: Any, label: Any) -> Dict[str, Any]:
    """Error parts; neutral refusal carries the bounded core label.

    Sole authority for the 8 per-family ``*_error_parts`` faces
    that copied this body (other-cluster-b9): an evil str-subclass
    label crashed the f-string, a giant label rode unbounded.
    Garbage label keeps the neutral message.
    """
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        text = failure_text_or_empty(label, 128)
        if text:
            parts["message"] = f"{text} core refused"
    return parts


def fallback_error_parts(error: Any, fallback: Any) -> Dict[str, Any]:
    """Error parts; neutral refusal reads the bounded fallback.

    Sole authority for the 15 per-family ``*_error_parts`` faces
    that copied this body (other-cluster-b9): an evil str-subclass
    fallback rode straight into the envelope. Garbage fallback
    keeps the neutral message.
    """
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        text = failure_text_or_empty(fallback, 128)
        if text:
            parts["message"] = text
    return parts


def failure_verdict_text(verdict: Any, key: str) -> str:
    """Bounded label/advice text from a judged verdict; else empty."""
    if type(key) is not str:
        return ""
    from src.common.audit_value import _shadow_fields
    fields = _shadow_fields(verdict, (key,))
    if fields is None:
        return ""
    return failure_text_or_empty(fields.get(key))


def failure_multiline_text_or_empty(value: Any,
                                    limit: int = 10000) -> str:
    """Bounded real prose (newlines kept); garbage reads empty."""
    if type(limit) is not int:
        return ""
    return _judged_text(value, limit, body=True)


def failure_record_rows(records: Any) -> list:
    """Only exact-dict rows survive, bounded scan/output.

    A bare string/dict/container is garbage and reads as no
    rows; evil mapping subclasses never run hooks and one bad
    row never poisons (failure-check-c).
    """
    if type(records) not in (list, tuple):
        return []
    # failure-check-d: scan collects judged rows past a garbage
    # prefix to the output cap (100k junk hid the real row);
    # keys copy as exact plain strings so evil subclass hooks
    # never run downstream.
    base = list if type(records) is list else tuple
    out = []
    for index in range(min(base.__len__(records), _MAX_ROWS_SCAN)):
        row = base.__getitem__(records, index)
        if type(row) is dict:
            out.append({
                str.__getitem__(key, slice(None)): item
                for key, item in dict.items(row)
                if type(key) is str or isinstance(key, str)})
            if len(out) >= _MAX_ROWS_OUT:
                break
    return out


def failure_record_text(record: Any, key: str, default: str = "",
                        limit: int = 200) -> str:
    """Judged bounded text field of a record; garbage reads default."""
    if type(key) is not str:
        return default if type(default) is str else ""
    from src.common.audit_value import _shadow_fields
    fields = _shadow_fields(record, (key,))
    if fields is None:
        return default
    return failure_text_or_empty(fields.get(key), limit) or default
