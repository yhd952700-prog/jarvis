"""Simulation shape judgement sole authority (simulation-check 20261226).

Scenario/causal/twin batches judged the Monte-Carlo core, gateway
models and twin rows; the simulated-provider surfaces still read
shapes raw: bare-string messages crashed per character, container
content/prompt crashed on ``split``, embedding dimension
``True``/negative/string read 1/0/crash, embeddings returned one
vector regardless of text count, and the mock provider claimed
every capability and ``healthy`` with unlabelled fabricated
payloads.  This module only judges shapes, fail-closed.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import int_in_range_or_none

import math
from types import MappingProxyType as _MappingProxyType
from typing import Any, List, Optional
from src.common.policy_value import SPACE_FAILURE_REASONS
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES
from src.common.policy_value import WHITESPACE_JOINER_CHARS
from src.common.policy_value import FORMAT_MARK_CATEGORIES, CONTROL_FORMAT_SURROGATE_PRIVATE_SEPARATOR_CATEGORIES

MAX_MESSAGES = 256
MAX_TEXTS = 256
MAX_TEXT = 100_000
MAX_TOTAL_TEXT = 1_000_000
MAX_DIMENSION = 8192
MAX_EMBEDDING_CELLS = 1_000_000
CAPABILITIES = frozenset({"chat", "generate", "embeddings", "streaming"})


def _identity_refused(value: str) -> bool:
    """Entity/injection/variant/secret identity second spelling.

    simulation-check-e: a message name or simulation Space
    spelled ``alice&ampbob`` / ``alice;bob`` / ``alice。bob`` /
    ``=61lice`` / fullwidth posed beside the bare identity, and
    a plain/QP secret rode as the name. Shape/edge delegates
    principal_names, secret shape delegates distill.
    """
    import unicodedata
    from .catalog_value import _encoded_variant_refused
    from .distill_value import secret_shaped
    from .path_value import mixed_homoglyph
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        overlay_mark_refused, reserved_principal_identity)
    # simulation-check-f: variant punctuation (alice•bob /
    # alice⁄bob), homoglyph/IPA mixed ASCII, combining overlay
    # and synonym-namespace (subject:/human•) spellings posed
    # beside the bare identity on name/Space faces; variant
    # delegates catalog, homoglyph path, overlay/namespace
    # principal_names.
    # simulation-check-h: synonym/non-ASCII namespace and
    # leet-reserved message names (account:/worker:/human密
    # alice, nu11/gl0bal_legacy) rode beside the bare identity
    # while Space/evidence already refused them; shape
    # delegates grant (read:docs/llama3:8b/key1/café keep).
    from .grant_value import _identity_shape_refused
    return (_identity_shape_refused(value)
            or identity_shape_refused(value)
            or identity_edge_refused(value)
            or _encoded_variant_refused(value)
            or mixed_homoglyph(value)
            or overlay_mark_refused(value)
            or reserved_principal_identity(value)
            or unicodedata.normalize("NFKC", value) != value
            or any(ch in value for ch in
                   ";|<>?#,。｡․‥…‐‑‒–—―−·・∶꞉／＼．－")
            or secret_shaped(value))


def text_or_none(value: Any) -> Optional[str]:
    # simulation-check-c: lone surrogates / NUL and other Cc
    # controls crashed utf-8/JSON downstream of the echo;
    # ordinary multiline prompt whitespace stays legal.
    if type(value) is not str or len(value) > MAX_TEXT:
        return None
    # simulation-check-d: empty/whitespace-only text read as a
    # successful simulated echo/embedding, and bidi/ZWSP/PUA/
    # noncharacter dressing rode the echo invisible. Emoji
    # ZWJ/ZWNJ and variation selectors stay legal.
    if not value.strip():
        return None
    # simulation-check-e: invisible filler glyphs (Hangul/
    # Braille blank, object replacement, Khmer filler) read as
    # a successful simulated echo/embedding whole or mixed;
    # the filler set delegates principal_names.
    from .principal_names import _INVISIBLE_FILLERS
    if any(ch in _INVISIBLE_FILLERS for ch in value):
        return None
    import unicodedata
    for ch in value:
        if ch in WHITESPACE_JOINER_CHARS:
            continue
        code = ord(ch)
        if code == 0x034F or 0xE0100 <= code <= 0xE01EF \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            return None
        if unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_PRIVATE_SEPARATOR_CATEGORIES:
            return None
    return value


def last_content_or_none(messages: Any) -> Optional[str]:
    """Last message content, or None for any garbage shape."""
    if type(messages) not in (list, tuple) or not messages:
        return None
    if len(messages) > MAX_MESSAGES:
        return None
    # simulation-check-c: garbage earlier messages were ignored
    # and a missing content read as an empty successful echo;
    # every message is judged, content must be present text.
    content = None
    total = 0
    for message in messages:
        # simulation-check-d: garbage/shadow role and extra
        # (secret-named) keys were silently ignored beside the
        # judged content, and 256 x 100k message text rode
        # unbounded while embedding texts were total-capped.
        if type(message) is not dict or "content" not in message \
                or any(type(key) is not str for key in message) \
                or not set(message) <= {"role", "content", "name"}:
            return None
        role = message.get("role")
        if role is not None and not (
                type(role) is str and role in (
                    "system", "developer", "user", "assistant",
                    "tool")):
            return None
        name = message.get("name")
        if name is not None and (
                text_or_none(name) is None or len(name) > 128
                or any(ch.isspace() for ch in name)
                or _identity_refused(name)):
            return None
        content = text_or_none(message["content"])
        if content is None:
            return None
        total += len(content)
        if total > MAX_TOTAL_TEXT:
            return None
    return content


def prompt_or_none(value: Any) -> Optional[str]:
    return text_or_none(value)


def texts_or_none(value: Any) -> Optional[List[str]]:
    if type(value) not in (list, tuple) or not value:
        return None
    if len(value) > MAX_TEXTS:
        return None
    out = []
    total = 0
    for item in value:
        clean = text_or_none(item)
        if clean is None:
            return None
        # simulation-check-c: 256 x 100k texts rode unbounded.
        total += len(clean)
        if total > MAX_TOTAL_TEXT:
            return None
        out.append(clean)
    return out


def dimension_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 1, MAX_DIMENSION)


def temperature_ok(value: Any) -> bool:
    # simulation-check-c: math.isfinite(10**400) crashed.
    if type(value) is int:
        return 0 <= value <= 2
    return (type(value) is float and math.isfinite(value)
            and 0 <= value <= 2)


def embeddings_bounded(count: Any, dimension: Any) -> bool:
    """Output cells bound (simulation-check-c): 256 texts at
    dimension 8192 fabricated a 2M-float payload."""
    return (type(count) is int and type(dimension) is int
            and 1 <= count <= MAX_TEXTS
            and 1 <= dimension <= MAX_DIMENSION
            and count * dimension <= MAX_EMBEDDING_CELLS)


def max_tokens_ok(value: Any) -> bool:
    return value is None or (
        type(value) is int
        and 1 <= value <= 1_000_000)


def capability_ok(value: Any) -> bool:
    return type(value) is str and value in CAPABILITIES


# --- simulation-check 20261227: chaos drill adapter + verdict refill ---
# The dual-engine chaos drill adapter took tampered shapes straight
# through: container space repr into the IPC envelope, unhashable /
# unknown method echo, bare-string/secret params, non-mapping
# response, container error repr, transport/sidecar exception echo,
# garbage envelopes touching the sidecar, and tampered verdict
# backfill (a fake ok passed a refused drill check, unknown failure
# KeyError, scenario error_keep/duration garbage, fake report
# counts/tier). Judgement only: the TS core stays the authority;
# envelope judgement delegates failure_value, verdicts only accept
# the shape the TS core emits and that agrees with the facts sent.
# Garbage fails closed.

_CHAOS_REASONS = frozenset(SPACE_FAILURE_REASONS)
_CHAOS_FAILURES = {
    "spawn_ready": frozenset({"not_ready"}),
    "process_count": frozenset({"count"}),
    "network_outage": frozenset({"reachable", "queue_lost"}),
    "network_recovered": frozenset({"not_recovered"}),
    "disk": frozenset({"not_classified", "damaged"}),
    "db_busy": frozenset({"not_busy"}),
    "db_recovered": frozenset({"rows_integrity"}),
}


def judged_simulation_space(value: Any) -> Optional[str]:
    """Exact bounded single-token Space; None/blank unbound."""
    if value is None:
        return "global_legacy"
    if type(value) is not str:
        return None
    if not value.strip():
        return "global_legacy"
    # simulation-check-h: the exact global_legacy sentinel
    # itself read refused after the upstream failure-space
    # judgement tightened; the sentinel is the unbound bucket,
    # never a namespace pose (simulation-check-f contract).
    if value.strip() == "global_legacy":
        return "global_legacy"
    from .failure_value import failure_space_or_none
    judged = failure_space_or_none(value)
    # simulation-check-e: entity/injection/variant/QP Space
    # spellings posed beside the bare Space identity.
    # simulation-check-f: the global_legacy sentinel itself
    # (the TS judge's GLOBAL_SPACE) is not a namespace pose.
    if judged is None or (judged != "global_legacy"
                          and _identity_refused(judged)):
        return None
    return judged


def judged_simulation_method(value: Any, methods: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    from .failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def _scrub_qp_secret(value: Any) -> Any:
    """Drop QP/encoded secret strings from judged params.

    simulation-check-e: failure params dropped plain/entity
    secret values but a quoted-printable secret rode the chaos
    envelope (and error params) whole; secret shape delegates
    distill, the split-secret sole authority.
    """
    from .distill_value import secret_shaped
    from .privacy_value import _is_plaintext_field
    # simulation-check-f: synonym secret keys (magic_link /
    # invite_code / session_token) rode params whole while
    # plain secret-named keys dropped, and a variant-separator
    # synonym secret value rode beside them; key judgement
    # delegates privacy (token_count stays), value judgement
    # the joined-secret scan below.

    def _drop(item):
        return type(item) is str and (
            secret_shaped(item) or _contains_secret_joined(item))
    if type(value) is dict:
        # simulation-check-h: a shadow key (4uthor/【author】/
        # author# beside author, nested included) rode params
        # and error params as a second identity while member/
        # report params already dropped it; first spelling
        # wins, shadow judgement delegates retention.
        from .retention_value import shadow_word
        out = {}
        seen = set()
        for key, item in value.items():
            if type(key) is str and (
                    secret_shaped(key)
                    or _is_plaintext_field(key)):
                continue
            if _drop(item):
                continue
            if type(key) is str:
                folded = shadow_word(key)
                folded_i = shadow_word(key.replace("1", "i"))
                if folded in seen or folded_i in seen:
                    continue
                seen.add(folded)
                seen.add(folded_i)
            out[key] = _scrub_qp_secret(item)
        return out
    if type(value) is list:
        return [_scrub_qp_secret(item) for item in value
                if not _drop(item)]
    return value


def judged_simulation_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks."""
    from .failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, _MappingProxyType):
        return None
    judged = failure_params_or_none(value)
    return None if judged is None else _scrub_qp_secret(judged)


def simulation_error_parts(error: Any) -> dict:
    """Judged error parts; a refusal reason only from the TS set,
    message text never echoes (reason carries the refusal)."""
    fallback = "chaos drill core refused"
    if type(error) not in (dict, _MappingProxyType):
        return {"name": "Error", "message": fallback,
                "reason": None, "params": {}}
    from .failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["name"] != "ChaosDrillCoreError" \
            or parts["reason"] not in _CHAOS_REASONS:
        parts["name"] = "Error"
        parts["reason"] = None
    parts["message"] = fallback
    parts["params"] = _scrub_qp_secret(parts.get("params") or {})
    return parts


def _exact_keys(value: Any, keys: Any) -> bool:
    # chaos-check-c: evil str-subclass keys ran eq/hash hooks in
    # set comparison; keys are exact str only, checked first.
    return (type(value) is dict
            and all(type(key) is str for key in value)
            and set(value) == set(keys))


def _exact_text_is(value: Any, expected: Any) -> bool:
    # chaos-check-c: evil objects ran eq hooks against the
    # expected label; only exact str can equal it.
    return type(value) is str and type(expected) is str \
        and value == expected


def _compact_text(text: str) -> str:
    """Text with invisible/space/accent insertions removed.

    chaos-check-c: a secret split by a variation selector,
    combining mark, NBSP or plain space rode detail/evidence/
    error text because the exact secret scan never saw it
    joined; the compact form is scanned as well.
    """
    import unicodedata
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text)
        if unicodedata.category(ch) not in ("Mn", "Me", "Cf", "Zs")
        and not ch.isspace())


def _contains_secret_joined(text: str) -> bool:
    """Secret scan over invisible/space-split spellings.

    Removing every space joins the preceding word onto the
    secret prefix and the exact scan misses it, so adjacent
    tokens (up to four) are also scanned joined, with the
    invisible insertions removed first.
    """
    import unicodedata
    from .distill_value import secret_shaped
    from .redaction import contains_secret
    # simulation-check-d: punctuation/entity/percent-split
    # secret (s,k-... / &#115;k-...) rode chaos detail/
    # evidence/error into the ledger; distill is the split
    # secret sole authority, not a local copy.
    if secret_shaped(text):
        return True
    # simulation-check-f: variant-separator synonym labels
    # (magic•link / magic/link) rode the same faces.
    # chaos-check-e: hyphen/space synonym labels (magic-link /
    # magic link / invite-code <value>) rode detail/evidence/
    # error while the underscore spelling refused; fold the
    # label separator and delegate compliance joined-secret.
    import re as _re
    from .compliance_value import (
        _contains_secret_joined as _compliance_secret)
    if _compliance_secret(text) or _compliance_secret(_re.sub(
            r"(?i)\b(magic|invite|reset|verification|session)"
            r"[- \u2022\u2044\u29f5\u29c2\u2237\u02f8/]"
            r"(?=(?:link|code|token)\b)", r"\1_", text)):
        return True
    cleaned = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFD", text)
        if unicodedata.category(ch) not in FORMAT_MARK_CATEGORIES)
    if contains_secret(cleaned):
        return True
    tokens = cleaned.split()
    for start in range(len(tokens)):
        joined = ""
        for token in tokens[start:start + 4]:
            joined += token
            if len(joined) > 256:
                break
            if len(joined) >= 12 and contains_secret(joined):
                return True
    return False


def _num_fact_parts(value: Any):
    # chaos-check-c: inf/inf read count-ok, unicode-digit /
    # underscore / padded nums parsed, a bool num of 999 and a
    # 100k-digit float num rode; staged facts are exactly
    # str(int) / repr(float) / "0"|"1" / "" (chaos_drill
    # _num_fact), bounded like evidence ints.
    if not _exact_keys(value, {"kind", "num"}):
        return None
    kind, num = value.get("kind"), value.get("num")
    if type(kind) is not str or type(num) is not str \
            or len(kind) > 64 or len(num) > 32:
        return None
    if kind == "bool":
        return (kind, num) if num in ("0", "1") else None
    if kind == "int":
        digits = num[1:] if num.startswith("-") else num
        if not digits or (len(digits) > 1 and digits[0] == "0") \
                or any(ch not in "0123456789" for ch in digits) \
                or abs(int(num)) > 10 ** 9:
            return None
        return kind, num
    if kind == "float":
        try:
            parsed = float(num)
        except (TypeError, ValueError, OverflowError):
            return None
        if not math.isfinite(parsed) or abs(parsed) > 10 ** 9 \
                or repr(parsed) != num:
            return None
        return kind, num
    return (kind, num) if num == "" else None


def _expected_failure(method: str, params: dict):
    """(ok, failure, error_kind, error_before_kind) the TS core
    emits for these facts; used only to reject a tampered verdict
    that disagrees with the facts sent."""
    def fact(key):
        return params.get(key) is True
    if method == "spawn_ready":
        return (True, None, None, None) if fact("ready_present") \
            else (False, "not_ready", None, None)
    if method == "network_outage":
        if not fact("error_present"):
            return False, "reachable", None, None
        if not fact("queue_preserved"):
            return False, "queue_lost", None, None
        return True, None, None, None
    if method == "network_recovered":
        return (True, None, None, None) if fact("ok_is_true") \
            else (False, "not_recovered", None, None)
    if method == "disk":
        if not fact("classified"):
            return False, "not_classified", None, None
        if not fact("intact"):
            return False, "damaged", None, None
        return True, None, None, None
    if method == "db_busy":
        return (True, None, None, None) if fact("busy") \
            else (False, "not_busy", None, None)
    if method == "process_count":
        before = _num_fact_parts(params.get("before"))
        after = _num_fact_parts(params.get("after"))
        if before is None or after is None:
            return None
        b_kind, b_num = before
        a_kind, a_num = after
        if b_kind not in ("int", "bool", "float"):
            return False, None, "TypeError", b_kind
        try:
            if b_kind in ("int", "bool") and a_kind in ("int", "bool"):
                equal = int(a_num or "0") == int(b_num or "0") + 1
            elif a_kind in ("int", "bool", "float"):
                equal = float(a_num) == float(b_num) + 1
            else:
                equal = False
        except (TypeError, ValueError, OverflowError):
            return None
        return (True, None, None, None) if equal \
            else (False, "count", None, None)
    if method == "db_recovered":
        rows_fact = _num_fact_parts(params.get("rows"))
        if rows_fact is None:
            return None
        r_kind, r_num = rows_fact
        try:
            rows_ok = (int(r_num or "0") == 2
                       if r_kind in ("int", "bool")
                       else r_kind == "float" and float(r_num) == 2)
        except (TypeError, ValueError, OverflowError):
            return None
        ok = rows_ok and fact("integrity_ok")
        return (True, None, None, None) if ok \
            else (False, "rows_integrity", None, None)
    return None


def chaos_verdict_or_none(value: Any, method: Any,
                          params: Any) -> Optional[dict]:
    """TS chaos verdict: exact emitted shape, agreeing with facts."""
    if type(value) is not dict or type(method) is not str \
            or type(params) is not dict:
        return None
    # simulation-check-c: evil str-subclass keys ran eq/hash
    # hooks in set comparison; keys are exact str only, and
    # the judged verdict is a copy (caller refill after
    # judgement mutated the accepted verdict before).
    if any(type(key) is not str for key in value) \
            or any(type(key) is not str for key in params):
        return None
    if value.get("error") is not None or value.get("code") is not None:
        return None
    # simulation-check-d: extra/shadow fact params beside the
    # staged facts were silently ignored; staged facts are
    # exactly the producer key set per method, bool facts exact.
    _fact_keys = {
        "spawn_ready": {"ready_present"},
        "process_count": {"before", "after"},
        "network_outage": {"error_present", "queue_preserved"},
        "network_recovered": {"ok_is_true"},
        "disk": {"classified", "intact"},
        "db_busy": {"busy"},
        "db_recovered": {"rows", "integrity_ok"},
        "scenario": {"failed", "detail_present", "error_len",
                     "elapsed_ms"},
        "report": {"statuses"},
    }
    if method not in _fact_keys or set(params) != _fact_keys[method]:
        return None
    _bool_facts = {
        "spawn_ready": ("ready_present",),
        "network_outage": ("error_present", "queue_preserved"),
        "network_recovered": ("ok_is_true",),
        "disk": ("classified", "intact"),
        "db_busy": ("busy",),
        "db_recovered": ("integrity_ok",),
    }.get(method, ())
    if any(type(params.get(key)) is not bool
           for key in _bool_facts):
        return None
    if method in _CHAOS_FAILURES:
        expected = _expected_failure(method, params)
        if expected is None:
            return None
        ok, failure, error_kind, before_kind = expected
        keys = {"error", "code", "ok", "failure", "error_kind"}
        if error_kind is not None:
            keys.add("error_before_kind")
        if set(value) != keys or value.get("ok") is not ok \
                or not (value.get("failure") is None
                        and failure is None
                        or _exact_text_is(
                            value.get("failure"), failure)) \
                or not (value.get("error_kind") is None
                        and error_kind is None
                        or _exact_text_is(
                            value.get("error_kind"), error_kind)):
            return None
        if error_kind is not None and not _exact_text_is(
                value.get("error_before_kind"), before_kind):
            return None
        return dict(value)
    if method == "scenario":
        if set(value) != {"error", "code", "status",
                          "detail_source", "error_keep",
                          "duration_ms"}:
            return None
        # chaos-check-b: staged facts are exact shapes; a
        # "false" failed flag, negative error_len, or a huge
        # elapsed (duration the report judge would reject whole)
        # never passes the verdict.
        if type(params.get("failed")) is not bool \
                or type(params.get("detail_present")) is not bool:
            return None
        failed = params["failed"]
        status = "failed" if failed else "passed"
        source = "failed" if failed else (
            "evidence" if params["detail_present"] else "default")
        error_len = params.get("error_len")
        if type(error_len) is not int or not 0 <= error_len <= 1_000_000:
            return None
        keep = min(error_len, 300)
        # simulation-check-c: a bool elapsed fact parsed as
        # 1.0; the producer stages repr(float) text, so exact
        # numerics and canonical numeric text only (no spaces,
        # underscores, nan/inf spellings).
        raw_elapsed = params.get("elapsed_ms")
        if type(raw_elapsed) is str:
            if not raw_elapsed or len(raw_elapsed) > 32 or any(
                    ch not in "0123456789.eE+-"
                    for ch in raw_elapsed):
                return None
        elif type(raw_elapsed) not in (int, float):
            return None
        try:
            elapsed = float(raw_elapsed)
        except (TypeError, ValueError, OverflowError):
            return None
        if not math.isfinite(elapsed) \
                or not 0 <= elapsed <= 3_600_000:
            return None
        # simulation-check-e: non-canonical numeric spellings
        # ("1e3" / "+1000" / "01000" / "1000.") posed beside
        # the producer's repr(float) staging.
        if type(raw_elapsed) is str and repr(elapsed) != raw_elapsed \
                and not (elapsed == int(elapsed)
                         and raw_elapsed == str(int(elapsed))):
            return None
        duration = round(elapsed)
        if not _exact_text_is(value.get("status"), status) \
                or not _exact_text_is(
                    value.get("detail_source"), source) \
                or type(value.get("error_keep")) is not int \
                or value.get("error_keep") != keep \
                or type(value.get("duration_ms")) is not int \
                or value.get("duration_ms") != duration \
                or duration < 0:
            return None
        return dict(value)
    if method == "report":
        if set(value) != {"error", "code", "counts", "tier"}:
            return None
        statuses = params.get("statuses")
        # chaos-check-b: non-empty known statuses only; an empty
        # list read tier ready and a bogus status silently
        # counted failed before. (The report judge separately
        # requires exactly the four emitted scenarios.)
        if type(statuses) is not list or not statuses \
                or len(statuses) > 1000 \
                or any(type(s) is not str
                       or s not in ("passed", "failed")
                       for s in statuses):
            return None
        passed = sum(1 for s in statuses if s == "passed")
        total = len(statuses)
        counts = {"total": total, "passed": passed,
                  "failed": total - passed}
        tier = "ready" if passed == total else "degraded"
        got = value.get("counts")
        if not _exact_keys(got, counts) \
                or any(type(v) is not int for v in got.values()) \
                or got != counts \
                or not _exact_text_is(value.get("tier"), tier):
            return None
        return {**value, "counts": dict(got)}
    return None


# --- chaos-check 20261227: ops ledger chaos report judgement ---
# Simulation-check judged the adapter envelope/verdict; the ledger
# record/read/facts faces still took tampered shapes raw: a fake
# ready report with a secret key rode into the ledger and the
# status facts, tampered counts crashed the facts probe, garbage
# rows inflated the count, and a shallow copy let the caller
# poison the stored row. Judgement only: a report is accepted
# exactly in the shape run_chaos_drill emits, counts/tier must
# agree with the scenarios, and the judged copy is deep.
CHAOS_SCENARIOS = (
    ("process_kill", "杀进程恢复"),
    ("network_outage", "断网恢复"),
    ("disk_full", "磁盘满恢复"),
    ("db_lock", "数据库锁恢复"),
)
CHAOS_HISTORY_CAP = 20
_CHAOS_REPORT_KEYS = frozenset({
    "schema", "drill_id", "started_at", "finished_at", "isolated",
    "real_data_touched", "isolation", "scenarios", "counts", "tier"})
_CHAOS_SCENARIO_KEYS = frozenset({
    "id", "label", "status", "detail", "evidence", "duration_ms"})


def _chaos_text(value: Any, limit: int,
                *, identity: bool = False) -> Optional[str]:
    # drill-check-c: a garbage limit crashed the comparison and
    # an astronomical limit widened the bound whole; invisible
    # (bidi/CGJ/ZWSP/noncharacter/Zl) text rode detail/evidence
    # and NFD/NBSP spellings split one visual name in two.
    if type(limit) is not int or not 1 <= limit <= 100_000:
        return None
    if type(value) is not str or not value or len(value) > limit + 1024:
        return None
    import unicodedata
    text = unicodedata.normalize("NFC", "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in value.strip()))
    if not text or len(text) > limit:
        return None
    # drill-check-e: invisible filler glyphs (Hangul/Braille
    # blank, object replacement) rode detail/evidence text and
    # keys whole; the filler set delegates principal_names.
    from .principal_names import _INVISIBLE_FILLERS
    if any(ch in _INVISIBLE_FILLERS for ch in text):
        return None
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        code = ord(ch)
        if code == 0x034F or 0xE0000 <= code <= 0xE007F \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            return None
        if identity and (0xFE00 <= code <= 0xFE0F
                         or 0xE0100 <= code <= 0xE01EF):
            return None
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES:
            return None
    if not any(unicodedata.category(ch) not in NONSPACING_ENCLOSING_MARK_CATEGORIES
               and ch not in JOINER_CHARS for ch in text):
        return None
    # chaos-check-b: secret-shaped text content (not just secret
    # key names) never rides detail/evidence into the ledger;
    # contains_secret is the redaction sole authority.
    # chaos-check-e: identity text (evidence keys, drill_id)
    # skips the secret/PII content scan -- a digit-heavy hex
    # drill_id read as a card/secret; key names judge by the
    # secret-key tables, drill_id by its exact hex shape.
    if not identity and _contains_secret_joined(text):
        return None
    # chaos-check-e: labelled PII (身份证号/手机号/voter id)
    # rode detail/evidence text into the ledger while dataset/
    # job/retention faces refused it; PII judgement delegates
    # redaction.
    from .redaction import pii_violations
    # drill-check-h: a bare email identity was refused as
    # PII while drill evidence kept it (principal keep
    # list); labelled email still refuses above.
    import re as _re
    if not identity and pii_violations(text) and not _re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return None
    return text


def _chaos_evidence(value: Any) -> Optional[dict]:
    if type(value) is not dict or len(value) > 16:
        return None
    out = {}
    seen = set()
    for key, item in value.items():
        clean_key = _chaos_text(key, 64, identity=True)
        # drill-check-c: canonical duplicate keys ("a"/"a ",
        # NFD/NFC) silently overwrote; a 1e308 float rode while
        # ints were capped at 1e9.
        # chaos-check-c: shadow secret keys ("api\u200dkey",
        # "api key", accented) bypassed the exact secret-key
        # scan; the compact key is scanned as well.
        # simulation-check-d: shadow duplicate keys ("a" beside
        # fullwidth-a or a+ZWJ) were two evidence identities.
        import unicodedata as _ud
        canon = _compact_text(
            _ud.normalize("NFKC", clean_key)).casefold().translate(
                str.maketrans({"@": "a", "3": "e", "0": "o",
                               "1": "i", "5": "s", "7": "t",
                               "$": "s", "4": "a"})) \
            if clean_key is not None else None
        # drill-check-d: edge/encoded/injection evidence keys
        # (``.a`` / ``%61`` / ``%65rror``) posed beside the
        # bare key, and an encoded error key read as passed
        # evidence; identity shape/edge delegates
        # principal_names.
        from .principal_names import (
            identity_edge_refused, identity_shape_refused)
        # drill-check-e: variant punctuation (``a。b`` /
        # ``a‐b`` / ``a·b``) was a second evidence key beside
        # the ASCII spelling, and sensitive synonym keys
        # (``connection_string`` / ``database_url``) rode past
        # the payload secret-key table; synonym judgement
        # delegates event.
        from .event_value import _sensitive_key
        # drill-check-f: leet sensitive keys (``p@ssword`` /
        # ``passw0rd`` / ``s3cret``) rode chaos evidence beside
        # the event synonym table; plaintext-field judgement
        # delegates privacy, no second copy.
        from .privacy_value import _is_plaintext_field
        # chaos-check-e: homoglyph (Cyrillic аuthor) and
        # synonym-namespace (subject:/login:) evidence keys
        # posed beside the bare key; homoglyph delegates path,
        # namespace delegates principal_names.
        from .catalog_value import _encoded_variant_refused
        from .path_value import mixed_homoglyph
        from .principal_names import (
            overlay_mark_refused, reserved_principal_identity)
        # simulation-check-f: variant punctuation / overlay
        # evidence keys posed beside the bare key.
        # drill-check-g: synonym/non-ASCII namespace and
        # leet-reserved evidence keys (``account:author`` /
        # ``human密author`` / ``nu11``) posed beside the bare
        # key while drill evidence already refused them;
        # synonym/leet judgement delegates mascot, non-ASCII
        # namespace shape delegates grant.
        from .mascot_value import (
            _leet_reserved, _synonym_namespace_refused)
        # drill-check-h: a space-token namespace/leet key
        # (``teacher account:alice`` / ``team nu11``) and a
        # labelled key (``magic link <value>``) rode chaos
        # evidence while the drill record already refused
        # them; extra-identity judgement delegates restore.
        from .restore_value import _extra_identity_refused
        namespace_refused = clean_key is not None and (
            _extra_identity_refused(clean_key)
            or _synonym_namespace_refused(clean_key)
            or any(ch in "013457@$!" for ch in clean_key)
            and _leet_reserved(clean_key))
        if clean_key is not None and not namespace_refused \
                and not clean_key.isascii() and any(
                    ch.isascii() and ch.isalpha()
                    for ch in clean_key):
            from .grant_value import _identity_shape_refused
            namespace_refused = _identity_shape_refused(clean_key)
        if clean_key is not None and (
                namespace_refused
                or mixed_homoglyph(clean_key)
                or _encoded_variant_refused(clean_key)
                or overlay_mark_refused(clean_key)
                or reserved_principal_identity(clean_key)
                or identity_shape_refused(clean_key)
                or identity_edge_refused(clean_key)
                or any(ch in clean_key for ch in
                       ";|<>?#,。｡․‥…‐‑‒–—―−·・∶꞉／＼．－")):
            return None
        # simulation-check-h: count keys (token_count/
        # pin_count) read refused evidence whole while params
        # and member/report faces kept them; secret-key
        # judgement delegates mascot (api key/bank_account/
        # pin_code/magic_link still refuse, count keys keep).
        from .mascot_value import _secret_key as _mascot_secret
        if clean_key is None or clean_key in out or canon in seen \
                or _mascot_secret(clean_key, item) \
                or _sensitive_key(clean_key) \
                or _is_plaintext_field(clean_key):
            return None
        if type(item) is bool or item is None:
            out[clean_key] = item
        elif type(item) is int and abs(item) <= 10 ** 9:
            out[clean_key] = item
        elif type(item) is float and math.isfinite(item) \
                and abs(item) <= 10 ** 9:
            # simulation-check-d: -0.0 rode the judged copy.
            out[clean_key] = 0.0 if item == 0 else item
        else:
            clean_item = _chaos_text(item, 512)
            if clean_item is None:
                return None
            out[clean_key] = clean_item
        seen.add(canon)
    return out


def chaos_text_or_none(value: Any, limit: int) -> Optional[str]:
    """Public judged chaos text (sole authority, drill-check-b)."""
    return _chaos_text(value, limit)


def chaos_evidence_or_none(value: Any) -> Optional[dict]:
    """Public judged chaos evidence (sole authority, drill-check-b)."""
    return _chaos_evidence(value)


def _is_error_key(key: str) -> bool:
    # drill-check-e: small-caps/fullwidth ``error`` beside the
    # bare key read as passed evidence; shadow folding
    # delegates principal_names, the one shadow authority.
    from .principal_names import shadow_fold_text
    # simulation-check-f: leet error keys (3rror / err0r) read
    # as passed evidence beside the bare key.
    # simulation-check-h: separator error keys (e.rror /
    # e/rror / err-or) read passed the same way; shadow-word
    # judgement delegates retention (error_count keeps).
    from .retention_value import shadow_word
    leet = str.maketrans({"3": "e", "0": "o", "1": "i",
                          "4": "a", "5": "s", "7": "t",
                          "@": "a", "$": "s"})
    return _compact_text(
        shadow_fold_text(key)).casefold().translate(
            leet) == "error" or shadow_word(key).translate(
                leet) == "error"


def chaos_passed_evidence_or_none(value: Any) -> Optional[dict]:
    """Evidence a passed scene may emit (simulation-check-b).

    Empty evidence (or detail only) and an error key read passed
    before, then the report judge rejected the whole report and
    recording crashed instead of failing one scene. A passed
    scene carries non-empty evidence with no error key, exactly
    the shape chaos_report_or_none accepts.
    """
    judged = _chaos_evidence(value)
    # chaos-check-c: shadow error keys ("error\u200d", "Error")
    # bypassed the exact error check on a passed scene.
    if not judged or any(
            _is_error_key(key) for key in judged):
        return None
    return judged


def chaos_error_text(value: Any) -> str:
    """Single-line error text (simulation-check-b).

    A newline/control char in an exception message rode into
    evidence.error, which the report judge rejects whole; the
    scene fails, the report survives. Control chars read as a
    space; secret judgement stays with the caller/redaction.
    """
    if type(value) is not str:
        return "Error: [redacted]"
    # drill-check-c: unbounded secret error text rode whole;
    # scan a bounded window, secret-shaped reads redacted, and
    # the result fits the evidence text bound (512).
    import unicodedata
    # simulation-check-c: noncharacters and combining-mark-only
    # text survived here then the evidence judge rejected the
    # whole report; strip them, no visible substance redacts.
    from .principal_names import _INVISIBLE_FILLERS
    text = "".join(
        ch if unicodedata.category(ch) not in UNSAFE_TEXT_CATEGORIES
        and ord(ch) != 0x034F
        and ch not in _INVISIBLE_FILLERS
        and not (0xFDD0 <= ord(ch) <= 0xFDEF
                 or ord(ch) & 0xFFFE == 0xFFFE) else " "
        for ch in value[:4096]).strip()
    from .redaction import pii_violations
    # simulation-check-h: a bare email identity read redacted
    # error text while chaos text kept it (drill-check-h);
    # labelled email still redacts.
    import re as _re
    bare_email = bool(_re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text))
    if not text or _contains_secret_joined(text[:1024]) \
            or (pii_violations(text[:1024])
                and not bare_email) or not any(
            unicodedata.category(ch) not in NONSPACING_ENCLOSING_MARK_CATEGORIES
            and ch not in JOINER_CHARS for ch in text):
        return "Error: [redacted]"
    return text[:512]


def chaos_report_or_none(value: Any) -> Optional[dict]:
    """Judged deep copy of a chaos drill report, or None.

    Exact emitted shape only: extra keys (secret riding), fake
    counts/tier disagreeing with the scenarios, string booleans
    for isolated/real_data_touched, and garbage scenario rows
    all fail closed.
    """
    if not _exact_keys(value, _CHAOS_REPORT_KEYS):
        return None
    if not _exact_text_is(value.get("schema"),
                          "jarvis.chaos-drill/v1") \
            or value.get("isolated") is not True \
            or value.get("real_data_touched") is not False \
            or not _exact_text_is(
                value.get("isolation"),
                "temporary directory stand-ins only"):
        return None
    drill_id = _chaos_text(value.get("drill_id"), 64, identity=True)
    started = _chaos_text(value.get("started_at"), 64)
    finished = _chaos_text(value.get("finished_at"), 64)
    if drill_id is None or started is None or finished is None:
        return None
    # chaos-check-b: emitted drill_id is uuid hex[:16] and the
    # stamps are tz-aware ISO with finished >= started; garbage
    # or reversed stamps and secret-text ids rode in before.
    if len(drill_id) != 16 or any(
            ch not in "0123456789abcdef" for ch in drill_id):
        return None
    from datetime import datetime, timedelta
    try:
        started_dt = datetime.fromisoformat(started)
        finished_dt = datetime.fromisoformat(finished)
    except ValueError:
        return None
    # chaos-check-c: ancient (year 0001) and non-emitted stamp
    # spellings (space separator, basic format, Z, +09:00) rode
    # as a fake ready report; emitted stamps are exactly
    # datetime.now(timezone.utc).isoformat(), year >= 2000.
    if started_dt.tzinfo is None or finished_dt.tzinfo is None \
            or started_dt.year < 2000 \
            or started_dt.utcoffset() != timedelta(0) \
            or finished_dt.utcoffset() != timedelta(0) \
            or started_dt.isoformat() != started \
            or finished_dt.isoformat() != finished \
            or not timedelta(0) <= finished_dt - started_dt \
            <= timedelta(days=1):
        return None
    # drill-check-c: future-dated reports pinned a fake ready
    # tier; stamps must be past (300s clock-skew tolerance).
    from datetime import timezone
    if finished_dt > datetime.now(timezone.utc) + timedelta(seconds=300):
        return None
    raw_scenarios = value.get("scenarios")
    if type(raw_scenarios) is not list \
            or len(raw_scenarios) != len(CHAOS_SCENARIOS):
        return None
    scenarios = []
    passed = 0
    for raw, (sid, label) in zip(raw_scenarios, CHAOS_SCENARIOS):
        # chaos-check-e: wrapped status ([passed]/passed。)
        # rejected the whole stock report; shadow vocab
        # delegates retention, garbage still refuses.
        from .retention_value import shadow_word
        status = shadow_word(raw.get("status")) \
            if type(raw.get("status")) is str else None
        if not _exact_keys(raw, _CHAOS_SCENARIO_KEYS) \
                or not _exact_text_is(raw.get("id"), sid) \
                or not _exact_text_is(raw.get("label"), label) \
                or status not in ("passed", "failed"):
            return None
        detail = _chaos_text(raw.get("detail"), 512)
        evidence = _chaos_evidence(raw.get("evidence"))
        duration = raw.get("duration_ms")
        if detail is None or evidence is None \
                or type(duration) is not int \
                or not 0 <= duration <= 3_600_000:
            return None
        # chaos-check-b: status/evidence/detail agree with the
        # emitted shape -- passed carries non-empty evidence and
        # no error, failed carries exactly the error evidence
        # and the fixed failed detail.
        if status == "passed":
            # chaos-check-c: shadow error keys and a shadow
            # failed detail (joiner insertion) read passed.
            if not evidence or any(
                    _is_error_key(key)
                    for key in evidence) or _compact_text(detail) \
                    == _compact_text("演练未通过，见 evidence.error"):
                return None
        elif set(evidence) != {"error"} \
                or detail != "演练未通过，见 evidence.error":
            return None
        passed += status == "passed"
        scenarios.append({
            "id": sid, "label": label, "status": status,
            "detail": detail, "evidence": evidence,
            "duration_ms": duration})
    # drill-check-c: scenarios run sequentially, so their
    # durations cannot exceed the report window (5s rounding
    # slack); inflated durations fabricated a long drill.
    elapsed_ms = (finished_dt - started_dt).total_seconds() * 1000
    if sum(row["duration_ms"] for row in scenarios) > elapsed_ms + 5000:
        return None
    counts = {"total": len(scenarios), "passed": passed,
              "failed": len(scenarios) - passed}
    tier = "ready" if passed == len(scenarios) else "degraded"
    got_counts = value.get("counts")
    from .retention_value import shadow_word as _shadow_tier
    if not _exact_keys(got_counts, counts) \
            or any(type(v) is not int
                   for v in got_counts.values()) \
            or got_counts != counts \
            or _shadow_tier(value.get("tier")) != tier:
        return None
    return {
        "schema": "jarvis.chaos-drill/v1", "drill_id": drill_id,
        "started_at": started, "finished_at": finished,
        "isolated": True, "real_data_touched": False,
        "isolation": "temporary directory stand-ins only",
        "scenarios": scenarios, "counts": counts, "tier": tier}


def judged_chaos_history(value: Any) -> list:
    """Valid ledger rows only, newest last, capped at the ledger
    cap; garbage/tampered rows are skipped, never counted."""
    if type(value) is not list:
        return []
    # chaos-check-c: cap/dedupe selected by stored position, so
    # an out-of-order newest drill dropped out of the cap and an
    # older replay copy of one drill_id won over the newer copy;
    # selection is by finished_at (later position wins a tie).
    from datetime import datetime
    by_id = {}
    positions = {}
    # simulation-check-d: the last-1000 slice let 1001 garbage
    # suffix rows hide every valid drill; scan backwards,
    # bounded, collecting judged rows to a cap instead.
    # chaos-check-e: 100 stored copies of the newest drill ate
    # the collected cap and hid every older distinct drill;
    # the cap counts distinct drill_ids.
    collected_ids = set()
    # simulation-check-e: the last-100000 window let 100001
    # garbage suffix rows hide every valid drill again; scan
    # the whole stored list backwards, collecting judged rows
    # to the same cap (garbage rows fail the exact-shape
    # check first, the list is already loaded whole).
    for offset, row in enumerate(reversed(value)):
        position = len(value) - 1 - offset
        if len(collected_ids) >= 100:
            break
        judged = chaos_report_or_none(row)
        if judged is None:
            continue
        collected_ids.add(judged["drill_id"])
        existing = by_id.get(judged["drill_id"])
        # ci41: equal finished_at ties keep stored order (later
        # position wins the dedupe, sorts last); reversed scan
        # alone made the oldest row read as the latest.
        if existing is None or (
                datetime.fromisoformat(judged["finished_at"]),
                position) >= (
                datetime.fromisoformat(existing["finished_at"]),
                positions[judged["drill_id"]]):
            by_id[judged["drill_id"]] = judged
            positions[judged["drill_id"]] = position
    out = sorted(by_id.values(), key=lambda row: (
        datetime.fromisoformat(row["finished_at"]),
        positions[row["drill_id"]]))
    return out[-CHAOS_HISTORY_CAP:]
