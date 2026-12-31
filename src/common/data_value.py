"""Dataset shape judgement sole authority (data-check/dataset-check 20261227).

DatasetSample / DatasetService / DatasetBuilder previously
stored container fields verbatim (secret dicts included),
accepted NaN/bool/string quality scores and unbounded text,
crashed on non-UUID ids, silently overwrote duplicate ids,
iterated bare-string feedback character by character and
crashed on tampered sample tables. This module judges every
dataset shape fail-closed; callers raise neutral ValueError
without echoing garbage. Stock bad rows are skipped on read,
never rewritten or deleted here.
"""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from collections.abc import Mapping
from typing import Any, Optional
from uuid import UUID

from .catalog_value import _encoded_variant_refused
from .compliance_value import _contains_secret_joined, _namespace_rest
from .mascot_value import (
    _labelled_bad_text, _leet_reserved,
    _synonym_namespace_refused)
from .grant_value import _named_entity_shadow, _split_secret
from .org_value import _shadow_text
from .path_value import (
    _windows_alias_stem, filler_or_noncharacter,
    mixed_homoglyph)
from .principal_names import (
    identity_shape_refused, reserved_principal_identity,
    shadow_fold_text)
from .redaction import contains_secret, pii_violations
from .policy_value import JOINER_CHARS
from .policy_value import UTC_Z_SUFFIXES
from .policy_value import FORMAT_SEPARATOR_CATEGORIES
from .policy_value import NEWLINE_TAB_CHARS

__all__ = [
    "MAX_DATASET_BATCH", "MAX_DATASET_SAMPLES",
    "MAX_DATASET_TEXT",
    "dataset_batch_or_none", "dataset_fields_or_none",
    "dataset_id_or_none", "feedback_fields_or_none",
    "sample_batch_or_none", "sample_fields_or_none",
]

MAX_DATASET_TEXT = 20000
MAX_DATASET_LABEL = 200
MAX_DATASET_STAMP = 64
MAX_DATASET_BATCH = 10000
MAX_DATASET_SAMPLES = 100000

_MISSING = object()
_STAMP = re.compile(
    r"\d{4}-\d{2}-\d{2}"
    r"(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?"
    r"(?:[Zz]|[+-]\d{2}:\d{2})?)?\Z")


_UUID_TEXT = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z")
# Bidi/zero-width controls ride training text invisibly and
# reorder/forge what a reviewer reads (dataset-check-b).
# ZWNJ/ZWJ stay: Persian text and emoji sequences need them.
_INVISIBLE = frozenset(
    "\u200b\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2060\u2066\u2067\u2068\u2069\ufeff\u061c\u00ad")
_ENCODED = re.compile(r"%(?:2e|2f|3a|5c|00)", re.IGNORECASE)


def dataset_id_or_none(value: Any) -> Optional[str]:
    """Sample id: exact UUID or canonical hyphenated UUID text.

    Braced/urn/no-hyphen/padded spellings are second spellings
    of one identity (dataset-check-b); uppercase canonical text
    still normalises so stock rows keep reading.
    """
    if type(value) is UUID:
        return None if value.int == 0 else str(value)
    if type(value) is not str or not _UUID_TEXT.match(value):
        return None
    parsed = UUID(value)
    return None if parsed.int == 0 else str(parsed)


def _text_or_none(value: Any, limit: int,
                  single_line: bool = False) -> Any:
    if value is None:
        return None
    # Exact str: an evil subclass __len__ crashed judgement
    # and echoed (dataset-check-b).
    if type(value) is not str or len(value) > limit:
        return _MISSING
    if not value.strip():
        return None
    for ch in value:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF or 0x7F <= code <= 0x9F:
            return _MISSING
        if code < 32 and ch not in NEWLINE_TAB_CHARS:
            return _MISSING
        if single_line and ch in NEWLINE_TAB_CHARS:
            return _MISSING
        if ch in _INVISIBLE:
            return _MISSING
        # Other invisible format glyphs rode the same way:
        # interlinear annotation, tag characters, U+2064,
        # U+180E (Cf), line/paragraph separators (Zl/Zp) and
        # CGJ reorder/forge reviewed text (sample-check-c).
        # ZWNJ/ZWJ keep: Persian text and emoji sequences.
        if ch not in JOINER_CHARS and (
                unicodedata.category(ch) in FORMAT_SEPARATOR_CATEGORIES
                or ch == "\u034f"):
            return _MISSING
    # Secret / separator-split secret must never enter training
    # text or a label; PUA/unassigned/leading-mark shadow
    # glyphs are not reviewable text (org authority).  The
    # exact scan is the caller's job (_split_secret only judges
    # split spellings): plain ghp_/AKIA/Bearer/private-key
    # shapes rode training text, and fullwidth/homoglyph
    # spellings rode past both scans (sample-check-b).
    # Leet/synonym/QP secret labels (p@ssword:/reset_code=/
    # invite_code <v>/=73k-...) likewise rode while the
    # distill/payload/compliance faces refused them: delegate
    # to the compliance joined-secret authority (exact + split
    # + leet/synonym label + spaced synonym value + QP),
    # keeping the NFKC/shadow-fold scans (sample-check-c).
    # Labelled PII (证件/手机/银行卡/取件码/voter id/email)
    # rode training text verbatim while the redaction face
    # masked it: delegate to the pii_violations authority;
    # format prose and redacted placeholders keep
    # (dataset-check-d).
    # Reversed / rot13 / base64 / hex secret shapes are the
    # same secret any downstream decoder recovers; the
    # encoded-blob views live in the threat authority
    # (data-check-b).
    # Labelled bank/pin/PII text (bank_account-<digits> /
    # pin code 1234 / my pin is 1234 / credit-score-750 /
    # magic.link.<value>) rode training text while sibling
    # text faces refused it; judgement delegates to the
    # mascot labelled-text authority, prose keeps
    # (sample-check-d).  Format prose (the phone number
    # format is 11 digits, dataset-check-d keep) is about
    # the shape, not a labelled value: the marker gate
    # keeps it while every other scan below still runs.
    labelled = _labelled_bad_text(value) and not (
        " " in value and any(
            marker in value.casefold() for marker in
            ("format", "explained", "格式", "说明")))
    from .threat_value import threat_evasion_fold
    if filler_or_noncharacter(value) \
            or _shadow_text(value.strip()) \
            or labelled \
            or pii_violations(value) \
            or _contains_secret_joined(value) \
            or contains_secret(
                unicodedata.normalize("NFKC", value)) \
            or contains_secret(shadow_fold_text(value)) \
            or contains_secret(threat_evasion_fold(value)):
        return _MISSING
    return value


def _label_or_none(value: Any) -> Any:
    """Class label: one canonical identity, or missing.

    Padded/fullwidth/case-shadow spellings split one class
    into two; namespace/ADS/encoded/Windows spellings pose
    as a second label (dataset-check-b).  Multiword and
    Chinese/café labels keep, folded to the one spelling.
    """
    text = _text_or_none(value, MAX_DATASET_LABEL, True)
    if text is None or text is _MISSING:
        return text
    folded = " ".join(
        unicodedata.normalize("NFKC", text).split()).casefold()
    # Edge punctuation / double dot split one class into two
    # (``.alice`` / ``alice.`` / ``a..b`` beside ``alice``,
    # sample-check-b); inner single dot (``v1.2``) keeps.
    # Variant/QP single-token spellings (alice。bob / alice‐bob /
    # agent∶alice / alice=20bob) split one class beside the
    # canonical label while entity/percent already refused:
    # delegate to the catalog encoded-variant authority
    # (sample-check-c).
    # Mixed Latin+Cyrillic/Greek homoglyphs (аlice beside
    # alice) and ZWJ/ZWNJ between letters split one class
    # invisibly; pure-script/accented/Chinese labels and
    # emoji ZWJ sequences keep (dataset-check-d).
    # Mixed homoglyphs (Cyrillic/Greek/small-caps/Cherokee/
    # Lisu lookalikes inside an ASCII run) split one class
    # beside the bare label; judgement delegates to the
    # path authority, pure-script/accented labels keep
    # (data-check-b; Cyrillic/Greek-only copy deleted).
    if mixed_homoglyph(folded):
        return _MISSING
    if any(c in JOINER_CHARS and 0 < i < len(folded) - 1
           and folded[i - 1].isalnum()
           and folded[i + 1].isalnum()
           for i, c in enumerate(folded)):
        return _MISSING
    # Synonym/non-ASCII namespace labels (account<non-ascii>
    # alice / human<non-ascii>alice) split one class beside
    # the bare label while identity faces refused them;
    # judgement delegates to the compliance namespace and
    # mascot synonym authorities, alice<non-ascii>bob and
    # café keep (sample-check-d).
    if not folded or any(c in folded for c in ":/\\;|,?#<>") \
            or _namespace_rest(folded) is not None \
            or _synonym_namespace_refused(folded) \
            or _named_entity_shadow(folded) \
            or _encoded_variant_refused(folded) \
            or not folded[0].isalnum() \
            or not folded[-1].isalnum() or ".." in folded \
            or _ENCODED.search(folded) \
            or _windows_alias_stem(folded) \
            or _shadow_text(folded) or _split_secret(folded):
        return _MISSING
    return folded


def _stamp_or_none(value: Any) -> Any:
    """created_at: None or a real ISO date/datetime, else missing."""
    text = _text_or_none(value, MAX_DATASET_STAMP, True)
    if text is None or text is _MISSING:
        return text
    # Canonical ISO only: basic/week/padded/shadow-digit
    # spellings are second spellings, and a far-future or
    # ancient stamp reads fresh/real when it is neither
    # (dataset-check-b).
    if text != text.strip() or not _STAMP.match(text):
        return _MISSING
    try:
        if "T" in text or " " in text:
            moment = datetime.fromisoformat(
                text[:-1] + "+00:00"
                if text.endswith(UTC_Z_SUFFIXES) else text)
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
        else:
            day = date.fromisoformat(text)
            moment = datetime(day.year, day.month, day.day,
                              tzinfo=timezone.utc)
    except ValueError:
        return _MISSING
    now = datetime.now(timezone.utc)
    if moment < datetime(1970, 1, 1, tzinfo=timezone.utc) \
            or moment > now + timedelta(days=7):
        return _MISSING
    # One canonical spelling: space separator, lowercase z,
    # +00:00/-00:00, missing seconds, fraction zeros and
    # date-only spellings of one moment stored verbatim and
    # split sorting/dedupe (sample-check-b).
    utc = moment.astimezone(timezone.utc)
    if utc.microsecond:
        return utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return utc.strftime("%Y-%m-%dT%H:%M:%SZ")


def _quality_or_none(value: Any) -> Any:
    if value is None:
        return None
    # Exact number, range-judged before float(): a giant int
    # crashed judgement with OverflowError and an evil float
    # subclass hook echoed (dataset-check-b).
    if type(value) not in (int, float):
        return _MISSING
    if type(value) is int and not 0 <= value <= 1:
        return _MISSING
    score = float(value)
    if not math.isfinite(score) or not 0.0 <= score <= 1.0:
        return _MISSING
    return score + 0.0


def dataset_fields_or_none(sample_id: Any, input_: Any,
                           context: Any, output: Any,
                           label: Any, quality: Any,
                           created_at: Any) -> Optional[dict]:
    """Judged sample fields dict, or None on any garbage field."""
    sid = dataset_id_or_none(sample_id)
    if sid is None:
        return None
    fields = {
        "sample_id": sid,
        "input": _text_or_none(input_, MAX_DATASET_TEXT),
        "context": _text_or_none(context, MAX_DATASET_TEXT),
        "output": _text_or_none(output, MAX_DATASET_TEXT),
        "label": _label_or_none(label),
        "quality_score": _quality_or_none(quality),
        "created_at": _stamp_or_none(created_at),
    }
    if any(v is _MISSING for v in fields.values()):
        return None
    return fields


def _feedback_attr(feedback: Any, name: str) -> Any:
    # Evil mapping get must fail closed, never echo.  Object
    # values come from the instance dict, never getattr: a
    # class property shadow read clean while the stored
    # secret stayed put (dataset-check-d).
    try:
        if isinstance(feedback, Mapping):
            return feedback.get(name, _MISSING)
        stored = vars(feedback)
        if not isinstance(stored, dict):
            return _MISSING
        return stored.get(name, _MISSING)
    except Exception:  # noqa: BLE001 - judgement is fail-closed
        return _MISSING


def sample_fields_or_none(sample: Any) -> Optional[dict]:
    """Judged fields off a sample object; missing/evil attrs refuse.

    A deleted field is tampering, not None: the sentinel keeps
    missing distinct from an explicit None value.
    """
    try:
        stored = vars(sample)
    except Exception:  # noqa: BLE001 - fail-closed
        return None
    if not isinstance(stored, dict):
        return None
    # Exact key set: an api_key/error second payload beside
    # the judged fields rode the sample object and read as a
    # clean row (dataset-check-d, feedback analogue c).
    names = ("sample_id", "input", "context", "output",
             "label", "quality_score", "created_at")
    if set(stored) != set(names):
        return None
    # Judge the stored values, never getattr: a class
    # property shadow read clean while the stored secret
    # stayed in the instance dict (dataset-check-d).
    # Dataclass defaults live on the class: a deleted field
    # would silently read the default, so require the field
    # in the instance dict itself (exact set above).
    values = {name: stored[name] for name in names}
    return dataset_fields_or_none(
        values["sample_id"], values["input"], values["context"],
        values["output"], values["label"], values["quality_score"],
        values["created_at"])


def feedback_fields_or_none(feedback: Any) -> Optional[dict]:
    """Feedback record -> judged sample fields (no id), or None.

    One conversion authority shared by builder and service;
    missing attributes and container/secret fields refuse.
    """
    # Exact key set: an error/api_key/shadow/encoded second
    # payload beside the judged fields rode conversion and
    # read as a clean sample (dataset-check-c).  The real
    # Feedback shape carries id fields beside the judged five.
    allowed = {"feedback_id", "task_id", "workflow_id",
               "agent_id", "input_context", "ai_output",
               "human_label", "score", "created_at"}
    try:
        if isinstance(feedback, Mapping):
            # Bounded scan: an evil mapping keys() returning a
            # huge range was materialised whole before the cap
            # check (data-check-b).
            from itertools import islice
            keys = list(islice(
                iter(feedback.keys()), len(allowed) + 1))
        else:
            keys = list(vars(feedback).keys())
    except Exception:  # noqa: BLE001 - fail-closed
        return None
    if len(keys) > len(allowed) or any(
            type(k) is not str or k not in allowed for k in keys):
        return None
    # Id fields beside the judged five were never judged on
    # the conversion face: a secret/container/injection id
    # rode conversion clean while construction refused it
    # (dataset-check-d).  Present ids must be exact bounded
    # single-line identity text; None keeps for the optional
    # task/workflow/agent ids.
    for name in ("feedback_id", "task_id", "workflow_id",
                 "agent_id"):
        value = _feedback_attr(feedback, name)
        if value is _MISSING:
            continue
        if value is None and name != "feedback_id":
            continue
        judged = _text_or_none(value, 500, True)
        # Bare email feedback id (sample-check-d): the text
        # face reads alice@example.com PII-shaped and refused
        # the identity whole, contrary to the house keep
        # (email is PII, not a credential); only the exact
        # bare shape re-judges, labelled email still refuses.
        if judged is _MISSING and type(value) is str \
                and re.fullmatch(
                    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+"
                    r"\.[A-Za-z]{2,}", value):
            judged = value
        # Wrapped reserved («null») and namespace-synonym
        # (subject:/login:/chief:/human:/bot:) ids pose beside
        # the bare identity; judgement delegates to the
        # principal authority (data-check-b).  Synonym/
        # non-ASCII namespace (account:/human<non-ascii>alice)
        # and leet reserved (nu11/gl0bal_legacy) ids likewise
        # rode conversion; judgement delegates to the
        # compliance namespace and mascot authorities,
        # read:docs/llama3:8b keep (sample-check-d).
        if judged is None or judged is _MISSING \
                or judged != judged.strip() \
                or _namespace_rest(judged) is not None \
                or _synonym_namespace_refused(judged) \
                or _leet_reserved(judged) \
                or _named_entity_shadow(judged) \
                or _encoded_variant_refused(judged) \
                or identity_shape_refused(judged) \
                or reserved_principal_identity(judged) \
                or any(c in judged for c in ";|,?#<>[]()") \
                or judged.startswith(".") \
                or judged.endswith(".") or ".." in judged:
            return None
    values = {}
    for name in ("input_context", "ai_output", "human_label",
                 "score", "created_at"):
        value = _feedback_attr(feedback, name)
        if value is _MISSING:
            # created_at is optional on older feedback records
            if name != "created_at":
                return None
            value = None
        values[name] = value
    fields = dataset_fields_or_none(
        "00000000-0000-0000-0000-000000000001",
        values["input_context"], values["ai_output"],
        values["ai_output"], values["human_label"],
        values["score"], values["created_at"])
    if fields is None:
        return None
    del fields["sample_id"]
    return fields


def dataset_batch_or_none(value: Any) -> Optional[list]:
    """Feedback batch: list/tuple within cap, never bare text."""
    # Exact container: an evil list subclass __iter__ crashed
    # the batch judgement and echoed (dataset-check-b).
    if type(value) not in (list, tuple):
        return None
    if len(value) > MAX_DATASET_BATCH:
        return None
    return list(value)


def sample_batch_or_none(value: Any) -> Optional[list]:
    """Sample batch: same bounded list/tuple judgement.

    add_many previously accepted unbounded batches while the
    feedback path capped at MAX_DATASET_BATCH (sample-check).
    """
    return dataset_batch_or_none(value)
