"""Metrics shape sole authority (metrics-check 20261226).

Covers Prometheus label / flag / duration / count / status shapes for
``src.observability.metrics``. Garbage is never str()-ified into a
label (a dict provider must not become ``"{'token': ...}"`` in the
exposition, and unbounded garbage labels are a cardinality leak),
``"false"`` never reads as up/installed/failed/probe, and NaN/inf/
negative/string durations never poison a histogram or the alert
snapshot. Judgement only: counting/aggregation stays with callers.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

MAX_LABEL = 128
MAX_ENDPOINT = 256
MAX_DURATION = 7 * 24 * 3600.0
MAX_COUNT = 1e12
MAX_GROUPS = 1000
MAX_ROWS = 100000
MAX_TEXT = 1000000


def _invisible(ch: str, *, variation: bool = True) -> bool:
    """Invisible/shadow spelling characters: format/control/
    surrogate/line-paragraph separators, combining grapheme
    joiner, variation selectors (identity faces), tag and
    noncharacters. ZWNJ/ZWJ legitimate name joiners stay."""
    code = ord(ch)
    if ch in ("\u200c", "\u200d"):
        return False
    if code == 0x034F or 0xFDD0 <= code <= 0xFDEF \
            or (code & 0xFFFE) == 0xFFFE \
            or 0xE0000 <= code <= 0xE007F:
        return True
    if variation and (0xFE00 <= code <= 0xFE0F
                      or 0xE0100 <= code <= 0xE01EF):
        return True
    return unicodedata.category(ch) in (
        "Cc", "Cf", "Cs", "Zl", "Zp")


def _canonical(text: str) -> str:
    """NFC + space-separator fold: NFD/NBSP spellings are
    the same identity, never shadow duplicates."""
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text)
    return unicodedata.normalize("NFC", folded)


def _shadow_or_split(text: str, *, gated: bool = False) -> bool:
    """Shadow glyphs / separator-split secret (metric-check
    20261228): PUA/unassigned/leading-mark text and
    ``s.k-<token>`` spellings rode labels/text/presentation
    beside the bare identity / past the exact secret scan.
    Judgement delegates org/grant authorities, no copy.
    ``gated`` bounds the split scan on megabyte prose to
    texts carrying a secret-prefix hint."""
    from src.common.org_value import _shadow_text
    if _shadow_text(text):
        return True
    if gated:
        import re
        if not re.search(
                r"(?i)(s[^A-Za-z0-9]?k|ghp|gho|github|akia|"
                r"xox|begin [a-z ]*private)", text):
            return False
    from src.common.grant_value import _split_secret
    return _split_secret(text)


def _second_identity_or_labelled(text: str) -> bool:
    """presentation-check-d: space-token namespace/leet
    (``teacher account:alice`` / ``team nu11``), synonym
    namespace (``actor:alice``), leet reserved (``nu11``),
    wrapped (``【alice】``), variant-separator
    (``alice\u2022bob``) second identities and labelled
    bank/pin/PII (``credit score 750`` / ``magiclink<value>``)
    rode label/text/presentation beside the mascot/report
    faces that already refused them.  Judgement delegates
    to the mascot authority; prose (``Alice Smith`` /
    ``token count 5`` / ``bank account explained``), bare
    email, ``read:docs guide`` and ``llama3:8b`` keep."""
    import re
    if text == "unassigned":
        return False  # producer bucket, not a labelled value
    if text[:1] in "([{\u00ab\u2039\u300c\u300e\u3008\u300a\u3010\u3014\u3016" \
            or text[-1:] in ")]}" + \
            "\u00bb\u203a\u300d\u300f\u3009\u300b\u3011\u3015\u3017":
        return True
    if re.search(r"[^\W\d_][\u2022\u2044\u00b7\u0589\u0964"
                 r"\u2237][^\W\d_]", text):
        return True
    # metric-check-d: slash/dot namespace spellings
    # (tenant/alice, tenant.alice, 租户/alice) posed beside
    # the colon spelling; stems delegate to the mascot
    # authority, read/docs and docs/guide keep.
    from src.common.mascot_value import (
        _SYNONYM_NAMESPACE_STEMS, _labelled_bad_text,
        _leet_reserved, _space_token_identity_refused,
        _synonym_namespace_refused)
    from src.common.retention_value import _LEET_WORD
    for token in text.split():
        parts = re.split(r"[/.:]", token.strip(
            "[](){}\u00ab\u00bb"), maxsplit=1)
        if len(parts) == 2 and parts[1]:
            head = parts[0].casefold()
            folded = head.translate(_LEET_WORD)
            if head in _SYNONYM_NAMESPACE_STEMS \
                    or folded in _SYNONYM_NAMESPACE_STEMS \
                    or folded.replace("l", "i", 1) \
                    in _SYNONYM_NAMESPACE_STEMS:
                return True
    return (_synonym_namespace_refused(text)
            or _space_token_identity_refused(text)
            or (any(ch.isdigit() for ch in text)
                and _leet_reserved(text))
            or _labelled_bad_text(text)
            or ("_" in text
                and _labelled_bad_text(text.replace("_", " "))))


# metric-check-d: labelled/namespace hints for long text.
# The full judgement on megabyte prose is superlinear, so
# past 20000 chars only hint tokens judge, in a local
# window; clean long prose keeps without the full scan.
_LONG_TEXT_HINTS = (
    "pin", "bank", "credit", "magic", "tax", "ssh",
    "invite", "reset", "passw", "secret", "code",
    "passport", "license", "voter", "social", "driver",
    "national", "birth", "salary", "medical",
    "身份证", "信用", "银行", "密码", "验证码", "账户",
    "租户", "空间", "公司", "nu11", "n0ne", "gl0bal",
    "undef1ned")


def _second_identity_text(text: str) -> bool:
    """Second-identity/labelled judgement for body text:
    full judgement to 20000 chars, hint-window judgement
    beyond (a labelled value past a garbage/prose prefix
    rode text/presentation verbatim)."""
    if len(text) <= 20000:
        return _second_identity_or_labelled(text)
    import re
    if text[:1] in "([{\u00ab\u2039\u300c\u300e\u3008\u300a\u3010\u3014\u3016" \
            or text[-1:] in ")]}" + \
            "\u00bb\u203a\u300d\u300f\u3009\u300b\u3011\u3015\u3017":
        return True
    for match in re.finditer(r"\S+", text):
        token = match.group()
        lowered = token.casefold()
        suspicious = (
            ":" in token
            or any(ch in token for ch in
                   "\u2022\u2044\u00b7\u0589\u0964\u2237"
                   "【《「『〈〔〖】》」』〉〕〗")
            or any(hint in lowered
                   for hint in _LONG_TEXT_HINTS)
            or (not token.isascii()
                and any(ch.isascii() and ch.isalpha()
                        for ch in token)))
        if not suspicious:
            continue
        snippet = text[max(0, match.start() - 80):
                       match.end() + 80]
        if _second_identity_or_labelled(snippet):
            return True
    return False


def _label_text(value: Any, max_len: int) -> Optional[str]:
    if type(value) is not str or len(value) > max_len + 64:
        return None
    # metric-check 20261228: compatibility spellings
    # (fullwidth ALICE) are the same label identity, never
    # a second cardinality series beside the bare name.
    # Identity face only -- prose canonical stays NFC so
    # fullwidth punctuation in basis text never folds.
    text = unicodedata.normalize(
        "NFKC", _canonical(value)).strip()
    if not text or len(text) > max_len:
        return None
    if any(_invisible(ch) for ch in text):
        return None
    if not any(unicodedata.category(ch) not in ("Mn", "Me")
               for ch in text):
        return None  # pure combining marks: invisible name
    from src.common.redaction import contains_secret
    if contains_secret(text) or _shadow_or_split(text) \
            or _second_identity_or_labelled(text):
        return None
    # metric-check 20261228: namespace/reserved/Windows/
    # ADS/encoded spellings are second label identities
    # (agent:alice beside alice, CON/con.txt device stems,
    # alice:ads stream, alice%3aads encoded separator);
    # llama3:8b model scope and /api endpoints keep.
    from src.common.grant_value import (
        _colon_shadow, _encoded_shadow)
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import (
        reserved_principal_identity)
    lowered = text.casefold()
    if reserved_principal_identity(text) \
            or _windows_alias_stem(text) \
            or _colon_shadow(text) or _encoded_shadow(text) \
            or lowered.endswith((":ads", "::$data")) \
            or (text.endswith(".") and text.count(".") == 1):
        return None
    return text


def label(value: Any, default: str = "unknown",
          max_len: int = MAX_LABEL) -> str:
    """Exact single-line text only; evil-subclass hooks never run,
    secret-shaped/bidi/format/container/overlong garbage folds
    into one bounded ``default`` bucket (never exposition).
    presentation-check-c: Zl/Zp/CGJ/variation-selector/tag/
    noncharacter shadow spellings and pure-mark names fold
    too, NFD/NBSP canonicalize, and a garbage/secret default
    itself reads the neutral bucket."""
    if type(max_len) is not int or not 1 <= max_len <= 4096:
        max_len = MAX_LABEL
    judged_default = _label_text(default, 256)
    if judged_default is None:
        judged_default = "" if default == "" else "unknown"
    judged = _label_text(value, max_len)
    return judged if judged is not None else judged_default


def flag(value: Any) -> bool:
    """Only a real True counts; ``"false"``/1/containers read False."""
    return value is True


def _finite(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:  # astronomical int: garbage, never crash
        return None
    # metric-check 20261228: -0.0 is non-canonical zero
    # on every numeric face, never a second spelling.
    return number + 0.0 if math.isfinite(number) else None


def finite_or_none(value: Any) -> Optional[float]:
    """Finite real number (signed); garbage/NaN/inf reads None."""
    return _finite(value)


def duration_or_none(value: Any) -> Optional[float]:
    """Finite non-negative duration (capped); garbage reads as no
    observation, never a NaN histogram sample."""
    number = _finite(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_DURATION)


def count_or_zero(value: Any) -> float:
    """Finite non-negative count (tokens/sizes); garbage reads 0."""
    number = _finite(value)
    if number is None or number < 0:
        return 0.0
    return min(number, MAX_COUNT)


def gauge_or_none(value: Any) -> Optional[float]:
    """Finite non-negative gauge value; garbage reads as do-not-set."""
    number = _finite(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_COUNT)


def rate_or_none(value: Any) -> Optional[float]:
    """Success-rate percent clamped 0..100; garbage do-not-set."""
    number = _finite(value)
    if number is None:
        return None
    return max(0.0, min(100.0, number))


def status_code_or_none(value: Any) -> Optional[int]:
    """Only a real int HTTP status counts; ``"500"``/500.9/True
    never fabricate a 5xx."""
    if type(value) is not int:
        return None
    return value if 100 <= value <= 599 else None


def audit_health(value: Any) -> tuple[float, float]:
    """(lag_seconds, failing) from an audit-health mapping; a
    non-dict/garbage age reads no-lag and only real True is failing.
    metric-check-d: shadow spellings (【failing】/f4iling/
    account:failing) read healthy beside the exact key; a
    shadow key judges as the same field, conflict fails
    closed (any True failing, largest judged lag)."""
    if type(value) is not dict:
        return 0.0, 0.0
    from src.common.retention_value import shadow_word
    lag = 0.0
    failing = 0.0
    for key, item in value.items():
        if type(key) is not str:
            continue
        tail = key.replace("/", ":").replace(".", ":") \
            .rsplit(":", 1)[-1]
        judged_key = shadow_word(tail)
        if judged_key == "failing" and flag(item):
            failing = 1.0
        elif judged_key == "oldestinflightageseconds":
            age = duration_or_none(item)
            if age is not None and age > lag:
                lag = age
    return lag, failing


def text_or_empty(value: Any) -> str:
    """Real text only; container/None/number garbage reads empty,
    never str()-ified into a metric input.
    presentation-check-c: secret-shaped/invisible text reads
    empty too (emoji variation selectors stay legitimate)."""
    if type(value) is not str or len(value) > MAX_TEXT:
        return ""
    if any(_invisible(ch, variation=False)
           and ch not in "\n\t" for ch in value):
        return ""
    from src.common.redaction import contains_secret
    if contains_secret(value) \
            or _shadow_or_split(value, gated=True) \
            or _second_identity_text(value):
        return ""
    return _canonical(value)


def groups_or_empty(value: Any) -> list[str]:
    """Group-name list judgement: exact types only, a bare string
    is ONE group (never char-split), scan capped, secret-shaped
    items drop."""
    if type(value) is str:
        judged = label(value, default="")
        return [judged] if judged else []
    if type(value) not in (list, tuple):
        return []
    # metric-check 20261228: case/fullwidth/homoglyph
    # spellings are one group, never shadow duplicates
    # each carrying its own share.
    from src.common.principal_names import shadow_fold_text
    seen: set[str] = set()
    groups = []
    # metric-check-d: exact repeats / wrapped garbage are
    # cheap and never eat the scan budget (1000 duplicates
    # hid the true group behind them); scan until
    # MAX_GROUPS distinct judged groups, bounded examined.
    raw_seen: set[str] = set()
    judged_count = 0
    for item in value[:1000000]:
        if len(groups) >= MAX_GROUPS:
            break
        if type(item) is str:
            if item in raw_seen:
                continue
            raw_seen.add(item)
            if item[:1] in "([{\u00ab\u2039\u300c\u300e\u3008\u300a\u3010\u3014\u3016" \
                    or item[-1:] in ")]}" + \
                    "\u00bb\u203a\u300d\u300f\u3009\u300b\u3011\u3015\u3017":
                continue
        judged_count += 1
        if judged_count > 10000:
            break
        judged = label(item, default="")
        key = shadow_fold_text(judged) if judged else ""
        if judged and key not in seen:
            seen.add(key)
            groups.append(judged)
    return groups


def rows_or_raise(value: Any, name: str) -> list[dict]:
    """Ledger-row sequence judgement: list/tuple of dict rows only.
    A bare string/dict/None container is a neutral ValueError (never
    char/keys iteration); non-dict rows drop, never crash a table."""
    if type(value) not in (list, tuple) or len(value) > MAX_ROWS:
        raise ValueError(
            f"{label(name, default='rows', max_len=64)}"
            " must be a list of row dicts")
    # metrics-check-f: judged rows are copies, never a live
    # alias the caller can refill after judgement.
    # metric-check 20261228: a shallow copy still aliased
    # nested dict/list cells; copy exact containers
    # recursively, bounded (a cyclic row is garbage, never
    # a RecursionError crash).
    budget = [1000000]

    def _copy(item: Any, depth: int) -> Any:
        budget[0] -= 1
        if budget[0] < 0 or depth > 32:
            raise ValueError("rows nested too deep")
        if type(item) is dict:
            return {key: _copy(val, depth + 1)
                    for key, val in item.items()}
        if type(item) is list:
            return [_copy(val, depth + 1) for val in item]
        if type(item) is tuple:
            return tuple(_copy(val, depth + 1) for val in item)
        if type(item) in (set, frozenset):
            return type(item)(
                _copy(val, depth + 1) for val in item)
        return item

    return [_copy(row, 0) for row in value
            if type(row) is dict]


def counter_or_zero(value: Any) -> int:
    """Real non-negative int counter; tampered str/container/NaN/
    negative state reads 0, never crashes a snapshot sum."""
    if type(value) is not int:
        return 0
    return value if 0 <= value <= 10**15 else 0


def audit_count_or_none(value: Any) -> Optional[int]:
    """Audit-store count judgement: real int in [0, 10**15] only.
    Astronomical tampered counts read garbage (None), never an
    OverflowError crashing the scrape into a false missing."""
    if type(value) is not int:
        return None
    return value if 0 <= value <= 10**15 else None


def verdict_action_label(value: Any) -> str:
    """Verdict action for error text: judged label only, a container
    action never repr()-rides (secrets included) into the error."""
    return label(value, default="unknown", max_len=64)


def mapping_or_empty(value: Any) -> dict:
    """Exact dict only, bounded cleaned copy (never a live alias):
    sensitive keys/secret-shaped values stripped via the
    experiment bounded-clean authority."""
    if type(value) is not dict:
        return {}
    from src.common.experiment_value import bounded_clean
    cleaned = bounded_clean(value)
    if type(cleaned) is not dict:
        return {}
    # metric-check-d: shadow/sensitive keys and labelled
    # values rode details/metadata beside the params face
    # that already dropped them; clean via the report
    # params authority (first spelling wins).
    from src.common.report_value import _report_params_clean
    return _report_params_clean(cleaned)


# -- metric-check-c 20261227: dual-engine metric contracts --
# Residual faces: agreement/evaluation/system envelope/build/
# unwrap/transport echoed container reprs (secrets included),
# crashed on unhashable method / bare params / non-mapping
# response, error or sidecar outcome, and echoed transport/
# sidecar exception raw text. Judgement delegates to
# failure_value; no second copy.

def judged_metric_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_metric_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_metric_params(value: Any) -> Optional[dict]:
    # presentation-check-d: shadow/sensitive keys and
    # labelled values rode params; clean via the report
    # params authority (first spelling wins).
    from src.common.failure_value import failure_params_or_none
    from src.common.report_value import _report_params_clean
    judged = failure_params_or_none(value)
    return None if judged is None \
        else _report_params_clean(judged)


def metric_error_parts(error: Any, refused: str) -> dict:
    # metrics-check-f: failure text judgement does not screen
    # secret-shaped/bidi text (presentation-check-b fixed
    # only the presentation face), and a garbage/secret/
    # container refused rode verbatim. Screen every text
    # face; garbage refused reads the neutral bucket.
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    name = _presentation_text(parts.get("name"), cap=128)
    message = _presentation_text(parts.get("message"))
    reason = _presentation_text(parts.get("reason"), cap=128)
    judged_refused = _presentation_text(refused, cap=256)
    if not judged_refused or not judged_refused.strip():
        judged_refused = "metrics core refused"
    if not message or not message.strip() \
            or message == "model failure core refused":
        message = judged_refused
    return {
        "name": name if name and name.strip() else "Error",
        "message": message,
        "reason": reason if reason and reason.strip() else None,
        "params": judged_metric_params(
            parts.get("params")) or {},
    }


# -- presentation-check 20261227: forecast presentation --
# Residual dual-engine forecast-presentation adapter echoed
# container space/method/error reprs (secrets included),
# crashed on unhashable method / bare params / non-mapping
# response, error, verdict or sidecar outcome, rode secret
# params, echoed transport/sidecar exception raw text,
# touched the sidecar on a garbage envelope, char-split a
# bare-string projected, rode container sample/note/trend/
# label, accepted unknown status, ran the injected
# forecaster on proceed="false", and captured secret-bearing
# error/steps reprs into IPC facts. Envelope judgement
# delegates failure_value; verdict backfill only accepts
# the shape the TS core really emits.

_PRESENTATION_STATUSES = frozenset(
    {"ok", "insufficient_sample", "unavailable"})
_PRESENTATION_ERRORS = frozenset({
    "ValueError", "TypeError", "OverflowError",
    "AttributeError", "ZeroDivisionError", "IndexError",
    "KeyError"})
_MAX_PRESENTATION_ITEMS = 100000


def judged_presentation_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_presentation_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_presentation_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    from src.common.report_value import _report_params_clean
    judged = failure_params_or_none(value)
    return None if judged is None \
        else _report_params_clean(judged)


def presentation_error_parts(error: Any) -> dict:
    # presentation-check-b: failure text judgement does not
    # screen secret-shaped/bidi text, so a plain-string
    # secret message/reason rode the raised error verbatim.
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    name = _presentation_text(parts.get("name"), cap=128)
    message = _presentation_text(parts.get("message"))
    reason = _presentation_text(parts.get("reason"), cap=128)
    return {
        "name": name if name and name.strip() else "Error",
        "message": message if message and message.strip()
        and message != "model failure core refused"
        else "forecast presentation core refused",
        "reason": reason if reason and reason.strip() else None,
        "params": judged_presentation_params(
            parts.get("params")) or {},
    }


def presentation_refill_text(value: Any, cap: int = 2000) -> str:
    """Local label/trend refill: exact bounded secret/bidi-free
    text only; garbage (incl. evil-len subclasses) reads ""."""
    text = _presentation_text(value, cap=cap)
    return text if text is not None else ""


def presentation_name_or(value: Any, default: str) -> str:
    """Dotted identifier name (type/module) for IPC facts:
    exact bounded identifier segments only, secret-shaped
    class/module names read the neutral default.
    presentation-check-c: a garbage/secret default itself
    reads the neutral "object", never rides the facts."""
    import re
    pattern = (r"[A-Za-z_][A-Za-z0-9_]*"
               r"(\.[A-Za-z_][A-Za-z0-9_]*)*")
    from src.common.redaction import contains_secret

    from src.common.principal_names import (
        reserved_principal_identity)

    def _ok(candidate: Any) -> bool:
        # metric-check-d: glued labelled / leet-reserved
        # identifiers (magiclink<value>, nu11,
        # global_legacy) rode IPC facts as type/module
        # names; judge the whole name and each segment.
        return type(candidate) is str \
            and len(candidate) <= 256 \
            and re.fullmatch(pattern, candidate) is not None \
            and not contains_secret(candidate) \
            and not reserved_principal_identity(candidate) \
            and not _second_identity_or_labelled(candidate) \
            and not any(
                reserved_principal_identity(segment)
                or _second_identity_or_labelled(segment)
                for segment in candidate.split("."))

    if _ok(value):
        return value
    return default if _ok(default) else "object"


def _presentation_count(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if 0 <= value <= 10**15 else None


def _presentation_decimal(value: Any,
                          digits: int = 6) -> Optional[float]:
    """Canonical roundDecimal text (incl. nan/inf) or None
    marker handled by caller; garbage reads None here and
    the caller distinguishes via _presentation_decimal_ok.
    presentation-check-c: canonical form only -- trailing
    zeros stripped, no exponent/leading zeros, at most
    ``digits`` fraction places (confidence 4, rest 6)."""
    import re
    # metrics-check-f: garbage digits crashed/widened.
    if type(digits) is not int or not 1 <= digits <= 15:
        return None
    if type(value) is not str or len(value) > 64:
        return None
    if value in ("nan", "inf", "-inf"):
        return float(value)
    if value == "-0":
        return None  # metric-check: non-canonical zero
    if not re.fullmatch(
            r"-?(0|[1-9]\d*)(\.\d*[1-9])?", value):
        return None
    if "." in value and len(value.split(".", 1)[1]) > digits:
        return None
    try:
        decoded = float(value)
    except ValueError:
        return None
    # presentation-check-b: finite text overflowing to inf
    # ("1e999") is not canonical roundDecimal output (that
    # emits "inf"); garbage reads None, fail closed.
    return decoded if math.isfinite(decoded) else None


def _presentation_text(value: Any, cap: int = 2000) -> Optional[str]:
    # presentation-check-c: garbage cap crashed/widened;
    # Zl/Zp/CGJ/noncharacter shadow text rode, NFD/NBSP
    # spellings split. Cap judged, text canonicalized.
    if type(cap) is not int or not 1 <= cap <= 100000:
        cap = 2000
    if type(value) is not str or len(value) > cap:
        return None
    if any(_invisible(ch, variation=False)
           and ch not in "\n\t" for ch in value):
        return None
    from src.common.redaction import contains_secret
    if contains_secret(value) or _shadow_or_split(value) \
            or _second_identity_text(value):
        return None
    return _canonical(value)


def presentation_verdict_or_none(value: Any) -> Optional[dict]:
    """TS forecast-presentation verdict backfill: only the
    emitted shape; tampered sample/status/projected/
    interval/note/trend/basis read None (fail closed)."""
    if type(value) is not dict:
        return None
    error = dict.get(value, "error")
    if error is not None:
        # presentation-check-c: exact emitted key sets;
        # extra tampered keys fail closed.
        if set(value) != {"error", "message"}:
            return None
        if type(error) is not str \
                or error not in _PRESENTATION_ERRORS:
            return None
        message = _presentation_text(dict.get(value, "message", ""))
        if message is None:
            return None
        return {"error": error, "message": message}
    status = dict.get(value, "status")
    sample = _presentation_count(dict.get(value, "sample"))
    if type(status) is not str \
            or status not in _PRESENTATION_STATUSES \
            or sample is None:
        return None
    # presentation-check-b: sample/status consistency the TS
    # core really emits (MIN_FORECAST_SAMPLE=4); a tampered
    # ok verdict on 0 samples is a fake presentation.
    if status == "ok" and sample < 4:
        return None
    if status in ("insufficient_sample", "unavailable"):
        # presentation-check-c: exact keys and the core's
        # exact sample-bound note; unavailable only after
        # the gate's minimum sample. A fabricated note or
        # a 0-sample unavailable is a fake presentation.
        expected = {"error", "status", "sample", "projected",
                    "interval", "note"}
        if status == "insufficient_sample":
            expected.add("required_sample")
        if set(value) != expected \
                or dict.get(value, "projected") is not None \
                or dict.get(value, "interval") is not None:
            return None
        note = _presentation_text(dict.get(value, "note"))
        if note is None:
            return None
        cleaned = {"error": None, "status": status,
                   "sample": sample, "note": note}
        if status == "insufficient_sample":
            required = _presentation_count(
                dict.get(value, "required_sample"))
            if sample >= 4 or required != 4 or note != (
                    f"样本 {sample} 个，少于 4 个，"
                    "不给假预测"):
                return None
            cleaned["required_sample"] = required
        else:
            prefix = "预测核心不可用："
            if sample < 4 or not note.startswith(prefix) \
                    or presentation_name_or(
                        note[len(prefix):], "") != \
                    note[len(prefix):]:
                return None
        return cleaned
    if set(value) != {"error", "status", "sample", "trend",
                      "confidence", "historical_avg",
                      "projected", "interval", "basis"}:
        return None
    trend = value.get("trend")
    if trend is not None:
        # metrics-check-f: the core emits exactly three trend
        # labels (injected forecaster reads null); a fabricated
        # or shadow-spelled trend is a fake presentation.
        if type(trend) is not str or trend not in (
                "increasing", "decreasing", "stable"):
            return None
    confidence_raw = value.get("confidence")
    confidence = (None if confidence_raw is None
                  else _presentation_decimal(
                      confidence_raw, digits=4))
    if confidence_raw is not None and confidence is None:
        return None
    # metric-check-d: confidence is a 0..1 forecast score
    # (forecast authority); 999/nan/inf/-0.1 fabricated
    # verdicts rode beside the range-checked faces.
    if confidence is not None and not (
            math.isfinite(confidence)
            and 0.0 <= confidence <= 1.0):
        return None
    historical = _presentation_decimal(value.get("historical_avg"))
    if historical is None:
        return None
    projected_raw = value.get("projected")
    interval_raw = value.get("interval")
    if (type(projected_raw) is not list
            or type(interval_raw) is not list
            or len(projected_raw) > _MAX_PRESENTATION_ITEMS
            or len(interval_raw) != len(projected_raw)):
        return None
    projected = []
    for item in projected_raw:
        if item is None:
            projected.append(None)
            continue
        decoded = _presentation_decimal(item)
        if decoded is None:
            return None
        projected.append(decoded)
    interval = []
    for index, point in enumerate(interval_raw):
        if type(point) is not dict or set(point) != {
                "step", "projected", "low", "high"}:
            return None
        step = _presentation_count(point.get("step"))
        low = _presentation_decimal(point.get("low"))
        high = _presentation_decimal(point.get("high"))
        point_projected_raw = point.get("projected")
        point_projected = (
            None if point_projected_raw is None
            else _presentation_decimal(point_projected_raw))
        if (step != index + 1 or low is None or high is None
                or (point_projected_raw is not None
                    and point_projected is None)):
            return None
        # presentation-check-c: interval projected is the
        # same rounded value as the projected list; a
        # mismatch is a tampered/fabricated interval.
        listed = projected[index]
        if (listed is None) != (point_projected is None) or (
                listed is not None
                and listed != point_projected
                and not (math.isnan(listed)
                         and math.isnan(point_projected))):
            return None
        # metrics-check-f: producer interval invariants --
        # low = max(0, projected - half) is never negative
        # or NaN; high = projected + half (half >= 0 or NaN)
        # never sits below a finite projected; NaN/-inf
        # projected clamps low to exactly 0. Rounding to
        # 6 places allows 2e-6 slack.
        if math.isnan(low) or low < 0:
            return None
        if point_projected is not None:
            if math.isnan(point_projected) \
                    or point_projected == float("-inf"):
                if low != 0.0:
                    return None
            elif point_projected == float("inf"):
                if low not in (0.0, float("inf")):
                    return None
            elif math.isfinite(point_projected):
                if low > max(0.0, point_projected) + 2e-6:
                    return None
                if math.isfinite(high) \
                        and high < point_projected - 2e-6:
                    return None
        interval.append({"step": step,
                         "projected": point_projected,
                         "low": low, "high": high})
    basis = _presentation_text(value.get("basis"))
    # presentation-check-c: basis is the core's exact
    # sample-bound text, never a fabricated explanation.
    if basis != (f"{sample} 个时间点最小二乘趋势投影"
                 "（forecast 单出口）；区间=投影±1.96×"
                 "残差σ 预测区间，下限钳 0"):
        return None
    return {"error": None, "status": status, "sample": sample,
            "trend": trend, "confidence": confidence,
            "historical_avg": historical,
            "projected": projected, "interval": interval,
            "basis": basis}


def presentation_gate_or_none(value: Any) -> Optional[dict]:
    """Gate verdict: proceed is an exact bool; "false" never
    runs the injected forecaster."""
    if type(value) is not dict:
        return None
    if value.get("error") is not None:
        return presentation_verdict_or_none(value)
    proceed = value.get("proceed")
    sample = _presentation_count(value.get("sample"))
    if type(proceed) is not bool or sample is None:
        return None
    if proceed and set(value) != {"error", "proceed", "sample"}:
        return None
    if not proceed and set(value) != {
            "error", "status", "sample", "required_sample",
            "projected", "interval", "note", "proceed"}:
        return None
    if proceed and sample < 4:
        return None
    if proceed:
        return {"error": None, "proceed": True, "sample": sample}
    verdict = presentation_verdict_or_none(
        {k: v for k, v in value.items() if k != "proceed"})
    if verdict is None or verdict.get("status") != \
            "insufficient_sample":
        return None
    return {**verdict, "proceed": False}


# -- metrics-check-d 20261227: verdict backfill --
# Agreement/evaluation consumers float()-ed tampered verdicts
# ("0.5"/999/NaN/True accepted, container/non-dict crashed,
# majority code 999 IndexError / -5 fake None / confidence
# 2/inf accepted); system clamped="false" read clamped and
# raise source container secret echoed. Only the shape the
# TS cores really emit; garbage reads None, fail closed.

def _exact_number(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    return _finite(value)


def metric_value_verdict_or_none(
        value: Any, low: Optional[float],
        high: Optional[float]) -> Optional[float]:
    """{value: finite number in [low, high]} exactly.
    metrics-check-f: garbage/NaN/evil-subclass bounds
    crashed or silently widened the gate; bounds are
    judged exact finite numbers (None stays open)."""
    if type(value) is not dict or set(value) != {"value"}:
        return None
    number = _exact_number(value["value"])
    if number is None:
        return None
    judged_low = None if low is None else _exact_number(low)
    judged_high = None if high is None else _exact_number(high)
    if (low is not None and judged_low is None) \
            or (high is not None and judged_high is None):
        return None
    if judged_low is not None and judged_high is not None \
            and judged_low > judged_high:
        return None
    if judged_low is not None and number < judged_low:
        return None
    if judged_high is not None and number > judged_high:
        return None
    return number


def majority_verdict_or_none(
        value: Any, label_count: int) -> Optional[tuple[int, float]]:
    """{code, confidence}: code -1 (empty, confidence 0) or a
    real label index; confidence finite in [0, 1].
    metrics-check-f: garbage label_count crashed/widened;
    it is a judged exact count."""
    if type(value) is not dict or set(value) != {"code", "confidence"}:
        return None
    if type(label_count) is not int \
            or not 0 <= label_count <= 1000000:
        return None
    code = value["code"]
    confidence = _exact_number(value["confidence"])
    if type(code) is not int or confidence is None:
        return None
    if not 0.0 <= confidence <= 1.0:
        return None
    if code == -1:
        # normalize -0.0: empty confidence reads plain 0
        return (code, 0.0) if confidence == 0.0 else None
    if not 0 <= code < label_count:
        return None
    return code, confidence


def prf_verdict_or_none(value: Any) -> Optional[dict]:
    """{precision, recall, f1} each finite in [0, 1] exactly."""
    if type(value) is not dict or set(value) != {
            "precision", "recall", "f1"}:
        return None
    cleaned = {}
    for key in ("precision", "recall", "f1"):
        number = _exact_number(value[key])
        if number is None or not 0.0 <= number <= 1.0:
            return None
        cleaned[key] = number
    # metrics-check-f: producer consistency -- binary f1 is
    # the harmonic mean, macro f1 the mean of per-class f1;
    # both satisfy f1 <= (precision + recall) / 2, and a
    # zero precision or recall forces f1 == 0. A fabricated
    # f1 above that bound is a fake score.
    if cleaned["f1"] > (cleaned["precision"]
                        + cleaned["recall"]) / 2 + 1e-9:
        return None
    if (cleaned["precision"] == 0.0
            or cleaned["recall"] == 0.0) \
            and cleaned["f1"] != 0.0:
        return None
    return cleaned


_SYSTEM_ACTIONS = {
    "interval": {"none", "raise_interval_type",
                 "raise_interval_range", "ok"},
    "pid": {"none", "raise_pid_type", "raise_pid_positive", "ok"},
    "percent": {"raise_not_numeric", "raise_invalid", "ok"},
    "rss": {"raise_rss_invalid", "raise_rss_not_integer",
            "raise_rss_negative", "ok"},
    "rss_total": {"raise_pair_invalid", "raise_pair_not_integer",
                  "raise_pair_sign", "raise_pair_overflow", "ok"},
    "sample": {"raise_sample", "continue"},
}
_SAMPLE_LABELS = {"cpu_percent", "cpu_memory", "rss",
                  "process_memory"}


def _js_number_text(number: float) -> str:
    """JS String(number) canonical form for a finite float:
    shortest round-trip digits, no trailing ".0", exponent
    without leading zeros below 1e-6."""
    if number == 0:
        return "0"
    if 1e-6 <= abs(number) < 1e-4:
        # JS stays decimal down to 1e-6; Python repr does not
        from decimal import Decimal
        return format(Decimal(repr(number)).normalize(), "f")
    text = repr(number)
    if "e" in text or "E" in text:
        mantissa, _, exponent = text.lower().partition("e")
        if mantissa.endswith(".0"):
            mantissa = mantissa[:-2]
        return f"{mantissa}e{int(exponent)}"
    if text.endswith(".0"):
        text = text[:-2]
    return text


def system_verdict_or_none(
        value: Any, phase: Any) -> Optional[dict]:
    """System-metrics verdict for one phase: exact action set
    and keys; clamped exact bool, value_text a bounded
    percent number, raise source a bounded label."""
    if type(value) is not dict or type(phase) is not str:
        return None
    action = value.get("action")
    if type(action) is not str:
        return None
    if action == "raise":
        source = value.get("source")
        if set(value) != {"action", "source"}:
            return None
        if label(source, default="") != source or not source:
            return None
        return {"action": action, "source": source}
    if action not in _SYSTEM_ACTIONS.get(phase, set()):
        return None
    if phase == "percent" and action == "ok":
        if set(value) != {"action", "clamped"}:
            return None
        if type(value["clamped"]) is not bool:
            return None
        return {"action": action, "clamped": value["clamped"]}
    if phase == "rss_total" and action == "ok":
        if set(value) != {"action", "value_text"}:
            return None
        text = value["value_text"]
        if type(text) is not str or len(text) > 32:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
        if not math.isfinite(number) or not 0.0 <= number <= 100.0:
            return None
        # metrics-check-f: canonical producer form only --
        # JS String(percent) ("25", "33.33333333333333",
        # "1e-7") or the "100.0" clamp. Non-canonical
        # spellings float() accepts ("050", "5_0", unicode
        # digits, "-0") are tampered verdicts.
        if text != "100.0" and text != _js_number_text(number):
            return None
        return {"action": action, "value_text": text,
                "value": number}
    if phase == "sample" and action == "raise_sample":
        if set(value) != {"action", "source", "label"}:
            return None
        source = value["source"]
        if label(source, default="") != source or not source:
            return None
        # metrics-check-f: exact str first -- an evil-subclass
        # label ran hash/eq hooks in set membership.
        if type(value["label"]) is not str \
                or value["label"] not in _SAMPLE_LABELS:
            return None
        return {"action": action, "source": source,
                "label": value["label"]}
    if set(value) != {"action"}:
        return None
    return {"action": action}

# Prometheus audit (queue 109): metrics scrape admission.
# Prometheus pull-scrapes /metrics targets on an interval,
# stores time series in a local TSDB (default retention
# 15d), evaluates recording/alerting rules, and can
# remote_write to long-term storage; unbounded label
# cardinality (user_id/request_id) is what kills it.
# Jarvis is stricter -- a scrape target must be
# owner-approved and bound to one Space, high-cardinality
# labels refuse outright, remote_write is outbound and
# refuses without its own owner approval, and series /
# interval / retention are bounded.  Garbage shapes read
# None and never scrape.  This judges admission only; it
# is not a second TSDB or alerting authority.


MAX_SCRAPE_SERIES = 100_000
MIN_SCRAPE_INTERVAL_SECONDS = 5
MAX_SCRAPE_INTERVAL_SECONDS = 3600
MAX_SCRAPE_RETENTION_DAYS = 90


def judged_metrics_scrape(
        *, target_owner_approved: Any, space_bound: Any,
        high_cardinality_labels: Any, remote_write: Any,
        remote_write_owner_approved: Any,
        series_limit: Any, scrape_interval_seconds: Any,
        retention_days: Any) -> Optional[str]:
    flags = (target_owner_approved, space_bound,
             high_cardinality_labels, remote_write,
             remote_write_owner_approved)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(series_limit) is not int \
            or type(scrape_interval_seconds) is not int \
            or type(retention_days) is not int:
        return None
    if not target_owner_approved:
        return "refuse_target_not_owner_approved"
    if not space_bound:
        return "refuse_not_space_bound"
    if high_cardinality_labels:
        return "refuse_high_cardinality_labels"
    if remote_write and not remote_write_owner_approved:
        return "refuse_remote_write_unapproved"
    if not 1 <= series_limit <= MAX_SCRAPE_SERIES:
        return "refuse_unbounded_series"
    if not MIN_SCRAPE_INTERVAL_SECONDS \
            <= scrape_interval_seconds \
            <= MAX_SCRAPE_INTERVAL_SECONDS:
        return "refuse_unbounded_interval"
    if not 1 <= retention_days <= MAX_SCRAPE_RETENTION_DAYS:
        return "refuse_unbounded_retention"
    return "allow_scrape"


def metrics_scrape_may_run(**kwargs: Any) -> bool:
    return judged_metrics_scrape(**kwargs) == "allow_scrape"
