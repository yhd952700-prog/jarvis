"""Human-evaluator shape judgement sole authority.

Evaluator-check 20261227: HumanEvaluationManager overwrote
annotators on duplicate registration, crashed on container ids,
stored secret item_data verbatim, kept bare-string criteria as a
string, accepted garbage priority, let ghost/unassigned
annotators submit NaN/container ratings repeatedly (inflating
stats), accepted infinite gold ratings (inf deviation), stored
container adjudication verbatim, crashed on garbage auto-assign
counts, and crashed stats/quality/consensus on tampered rows.
This module judges those shapes fail-closed; stock bad rows are
skipped on read, never rewritten or deleted here. Secret-key
detection delegates to payload_value.secret_key (no copy).
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

from src.common.payload_value import secret_key

__all__ = [
    "annotation_row_or_none", "clean_item_data", "judged_criteria",
    "judged_id", "judged_ratings", "judged_text", "lookup_id",
    "nonneg_number", "positive_count",
]

MAX_ID = 256
MAX_TEXT = 10000
MAX_CRITERIA = 64
MAX_RATING = 1e6
MAX_ITEMS = 512
MAX_DEPTH = 6


def _bad_text(value: Any, limit: int) -> bool:
    return (type(value) is not str or len(value) > limit or any(
        ord(c) < 32 and c not in "\n\t" or 0x7F <= ord(c) <= 0x9F
        or 0xD800 <= ord(c) <= 0xDFFF for c in value))


_VARIANT_GLUED = re.compile(
    r"[^\W\d_][\u2022\u00b7\u2044\u29f5\uff1a\uff0f\uff3c"
    r"\uff0d\uff3f\uff0e][^\W\d_]")


_LABELLED_STEMS = (
    "bank", "pin", "credit", "magic", "voter", "ssh",
    "account", "national", "alarm", "passw", "secret",
    "token", "emergency", "contact", "passport", "license",
    "salary", "birth", "social", "tax", "otp", "totp",
    "mnemonic", "seed", "credential", "private", "api",
    "key", "invite", "reset", "verification", "session",
    "recovery", "backup", "client", "access", "refresh",
    "mother", "maiden", "ssn", "iban", "routing", "card",
    "phone", "email", "address", "health", "medical",
    "biometric", "身份证", "信用分", "手机号", "银行卡",
    "密码", "验证码")
_LABELLED_GATE = re.compile(
    "|".join(re.escape(stem) for stem in _LABELLED_STEMS),
    re.IGNORECASE)
_LEET_GATE = str.maketrans(
    {"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t"})


def _labelled_bad(text: str) -> bool:
    """Mascot labelled judgement behind a cheap stem gate.

    The delegated authority re-enters profile/retention/
    session copies and blows up on stem-free digit text
    (ISO timestamps in joined_at/created_at hung stats);
    no label stem (leet-folded) cannot be a labelled value,
    so those keep without the scan.  Long text judges
    bounded snippets around stem matches only.
    """
    folded = text.translate(_LEET_GATE)
    if not _LABELLED_GATE.search(folded):
        return False
    from src.common.mascot_value import _labelled_bad_text
    if len(text) <= 8192:
        return _labelled_bad_text(text)
    for index, match in enumerate(_LABELLED_GATE.finditer(folded)):
        if index >= 128:
            break
        snippet = text[max(0, match.start() - 64):
                       match.end() + 128]
        if _labelled_bad_text(snippet):
            return True
    return False


def _identity_refused(text: str, *, reserved: bool = True) -> bool:
    """Second-identity / labelled spelling (evaluator-b).

    Synonym/non-ASCII namespace (account:alice / human<CJK>alice
    / tenant:alice), leet-reserved (nu11), wrapped/edge
    (\u3010alice\u3011), variant-separator (alice\u2022bob),
    space-token (teacher account:alice) and labelled bank/pin
    spellings posed beside the bare identity while mascot/
    report already refused them; judgement delegates there.
    Alice Smith / read:docs / llama3:8b / cafe / bare email /
    docs/guide keep.
    """
    from src.common.mascot_value import (
        _leet_reserved,
        _space_token_identity_refused, _synonym_namespace_refused)
    from src.common.compliance_value import _namespace_rest
    from src.common.principal_names import (
        identity_edge_refused, reserved_principal_identity)
    return bool(
        _namespace_rest(text) is not None
        or _synonym_namespace_refused(text)
        or _space_token_identity_refused(text)
        or (any(ch.isdigit() for ch in text)
            and _leet_reserved(text))
        or _labelled_bad(text)
        or identity_edge_refused(text)
        or _VARIANT_GLUED.search(text)
        or (reserved is not False and reserved_principal_identity(text)))


def judged_id(value: Any) -> Optional[str]:
    """Exact bounded single-line non-blank id, else None."""
    if _bad_text(value, MAX_ID) or not value.strip() \
            or "\n" in value or "\t" in value:
        return None
    if _identity_refused(value):
        return None
    return value


def _judged_label(value: Any) -> Optional[str]:
    """Criterion/flag/key label: second spellings refused,
    plain reserved words (null) are labels, not identities."""
    if _bad_text(value, MAX_ID) or not value.strip() \
            or "\n" in value or "\t" in value:
        return None
    if _identity_refused(value, reserved=False):
        return None
    return value


def lookup_id(value: Any) -> Optional[str]:
    return judged_id(value)


def judged_text(value: Any, limit: int = MAX_TEXT) -> Optional[str]:
    if _bad_text(value, limit):
        return None
    # Labelled bank/pin/PII text (evaluator-b) rode comments/
    # explanation/title/content beside the mascot text face;
    # prose (token count 5 / bank account explained) and bare
    # email keep via that authority.
    if value and _labelled_bad(value):
        return None
    return value


def judged_criteria(value: Any) -> Optional[list]:
    """Criteria list: bare string is one criterion; judged,
    deduped, bounded, non-empty, else None."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or not 1 <= len(value) <= MAX_CRITERIA:
        return None
    from src.common.retention_value import shadow_word
    out = []
    seen_shadow = set()
    for item in value:
        name = _judged_label(item)
        if name is None:
            return None
        if name in out:
            continue
        # Shadow duplicate (evaluator-b): g00d / wrapped good /
        # well-done beside well done is one criterion listed
        # twice; exact duplicates keep first as before, pure
        # non-Latin labels fold empty and never collide.
        folded = shadow_word(name)
        if folded and folded in seen_shadow:
            return None
        seen_shadow.add(folded)
        out.append(name)
    return out or None


def judged_ratings(value: Any) -> Optional[dict]:
    """Ratings: exact dict, judged keys, finite exact numbers
    (bool is not a rating), bounded, non-empty, else None."""
    if type(value) is not dict or not 1 <= len(value) <= MAX_CRITERIA:
        return None
    from src.common.retention_value import shadow_word
    out = {}
    seen_shadow = set()
    for key, rating in value.items():
        name = _judged_label(key)
        if name is None or type(rating) not in (int, float):
            return None
        folded = shadow_word(name)
        if folded and folded in seen_shadow:
            return None
        seen_shadow.add(folded)
        # Giant int crashed float() before the cap check
        # (evaluator-b); bound first, -0.0 reads 0.0.
        if type(rating) is int and abs(rating) > MAX_RATING:
            return None
        number = float(rating)
        if not math.isfinite(number) or abs(number) > MAX_RATING:
            return None
        out[name] = number + 0.0
    return out


def nonneg_number(value: Any, cap: float = 1e7) -> Optional[float]:
    if type(cap) not in (int, float) or not math.isfinite(cap):
        return None
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= cap:
        return None
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= cap:
        return None
    return number + 0.0


def positive_count(value: Any, cap: int = 100) -> Optional[int]:
    if type(value) is not int or type(cap) is not int \
            or not 1 <= value <= cap:
        return None
    return value


def _clean(value: Any, depth: int, budget: list) -> Any:
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) < 10 ** 18 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        if _bad_text(value, 100000):
            return None
        return None if value and _labelled_bad(value) else value
    if type(value) in (list, tuple):
        return [_clean(v, depth + 1, budget) for v in value[:MAX_ITEMS]]
    if type(value) is dict:
        # Sensitive/shadow keys and labelled values
        # (evaluator-b): bank_account/pin_code/magic_link/
        # credit-score fields, nested material, 4uthor/wrapped/
        # namespace shadow keys beside author, and labelled
        # note values rode item_data beside report params
        # that already dropped them; judgement delegates to
        # privacy/mascot/retention, first spelling wins,
        # author/token_count/country_code/null keep.
        from src.common.mascot_value import (
            _synonym_namespace_refused)
        from src.common.privacy_value import _is_plaintext_field
        from src.common.retention_value import shadow_word
        out = {}
        seen_shadow = set()
        for key, item in list(value.items())[:MAX_ITEMS]:
            name = _judged_label(key) if type(key) is str else None
            if name is None or (secret_key(name)
                                and name.casefold() != "token_count") \
                    or _is_plaintext_field(name) \
                    or _synonym_namespace_refused(name):
                continue
            folded = shadow_word(name)
            if folded and folded in seen_shadow:
                continue
            cleaned = _clean(item, depth + 1, budget)
            if type(item) is str and cleaned is None:
                continue
            if type(cleaned) is str and _labelled_bad(cleaned):
                continue
            seen_shadow.add(folded)
            out[name] = cleaned
        return out
    return None


def clean_item_data(value: Any) -> Optional[dict]:
    """Item data: exact dict deep-cleaned, secret keys dropped at
    any depth, evil subclasses/containers never repr, else None."""
    if type(value) is not dict:
        return None
    return _clean(value, 0, [4096])


def annotation_row_or_none(value: Any) -> Optional[dict]:
    """Stored annotation row judged on read; tampered rows skip."""
    if type(value) is not dict:
        return None
    annotator = judged_id(value.get("annotator_id"))
    ratings = judged_ratings(value.get("ratings"))
    if annotator is None or ratings is None:
        return None
    return {"annotator_id": annotator, "ratings": ratings}
