"""Pipeline shape judgement sole authority (pipeline-check 2026-12-27).

Residual pipeline base/builder surfaces took tampered shapes
straight through: container/huge pipeline and stage names rode
(secret fields included), a failed ``add_stage`` left the node
and partial edges registered while a bare-string ``after``
char-split, unhashable node/hook ids crashed, a non-callable
hook was accepted, ``error_count=False`` read as fake success
and a negative count as neither success nor failure, garbage
``started_at`` crashed ``elapsed``, container stage-history /
error shapes crashed or echoed secrets, encoding and stage
exceptions echoed raw secret text, ``from_stages`` char-split
a bare string, and ``connect`` duplicated edges. Garbage now
fails closed: only bounded real text, real stage objects and
judged counts cross; nothing echoes. Text judgement delegates
to ``failure_value`` (no second copy). CSV sink/source shapes
(csv-check) and transform/aggregation/validation bodies are
not redone here.

Source-check-c (2026-12-27) residual shadow/invisible/
consistency shapes: fullwidth/homoglyph/filler/pure-punctuation
names were a second identity beside the canonical one, giant
ints crashed ``float()``, evil numeric/str subclass hooks ran,
shadow config/mapping/header keys hid or duplicated real
fields, alias paths (ADS/reserved/trailing dot/fullwidth
separator) rode, node refs scanned unbounded O(n^2), and the
record deep copy expanded shared DAGs without a node budget.
Shadow folding delegates to ``principal_names`` and split-
secret/unsafe judgement to ``audit_value``; path components
delegate to ``path_value``. No second tables.

Pipeline-check-d (2026-12-28) residual shapes: namespace/
ADS/encoded/Windows/slash/edge identity spellings rode beside
the canonical node, case spellings were second nodes/variables,
and config stage types were case-sensitive second identities.

Stage-check (2026-12-28) residual shapes: a generator stage
inside Pipeline.run read COMPLETED before its stream was
consumed, tampered hooks/status crashed run/repr, and the same
stage instance could be added twice sharing status/stats.
Stream/member judgement lives here; base delegates.

Pipeline-check-e (2026-12-28) residual shapes: entity-encoded
and reserved-placeholder identities rode beside the canonical
node, diacritic/separator spellings were second nodes and
variables, config param values took giant/NaN/evil shapes, and
validation issues/reports rode raw (secret message/value,
unbounded, tampered lists reading valid, fake counts).

Pipeline-check-f (2026-12-28) residual shapes: legacy
named-entity (``alice&ampbob``) and ``?#,`` injection
identities rode beside the canonical node, encoded duplicate
keys (``a`` beside ``&#97;``) rode config/mapping/context/
records/JSON as a second identity, unknown config top keys
and an encoded ``type`` param rode as a second payload, a
garbage prefix ate the validation-issue cap hiding real
errors, and a generic unknown-index error read valid=total.

Source-check-d (2026-12-28) residual shapes: URL credentials,
underscore/inet_aton hosts and encoded traversal or split-
secret paths rode beside the canonical endpoint, percent-
encoded path traversal rode, header names took injection
shapes, deep records fell back to the shared original dict,
JSON duplicate keys last-won with NaN/Infinity and giant-int
bare crashes, and container/split-secret params rode.  Host
shape delegates to ``admin_value``; no second tables.
"""
from __future__ import annotations

import ipaddress
import json
import math
import re
import time
import unicodedata
from typing import Any, List, Optional
from urllib.parse import unquote, urlsplit, urlunsplit

from src.common.failure_value import (
    failure_multiline_text_or_empty,
)

__all__ = [
    "pipeline_count_or_none",
    "pipeline_duration_or_zero",
    "pipeline_error_text",
    "pipeline_name_or_default",
    "pipeline_label_or_none",
    "pipeline_warning_or_none",
    "pipeline_node_id_or_none",
    "pipeline_node_refs_or_none",
    "pipeline_started_at_or_none",
    "pipeline_items_or_none",
    "pipeline_config_or_none",
    "pipeline_batch_size_or_none",
    "pipeline_path_or_none",
    "pipeline_enum_or_none",
    "pipeline_flag_or_none",
    "pipeline_mapping_or_none",
    "pipeline_text_or_none",
    "pipeline_timeout_or_none",
    "pipeline_records_or_none",
    "pipeline_record_or_value",
    "pipeline_copy_records",
    "pipeline_status_ok",
    "source_url_or_none",
    "source_headers_or_none",
    "source_params_or_none",
    "source_json_loads",
    "source_record_copy",
    "sink_records_or_none",
    "pipeline_history_or_none",
    "pipeline_context_map",
    "pipeline_result_verdict",
    "pipeline_identity_fold",
    "pipeline_validation_issue_or_none",
    "pipeline_validation_list",
    "pipeline_validation_counts",
    "PIPELINE_STREAM_CAP",
    "pipeline_stream_or_none",
    "pipeline_member_or_default",
]

_MAX_NAME_CHARS = 128
_MAX_COUNT = 10 ** 9
_RESERVED_SQUASHED = frozenset({
    "global_legacy", "__unassigned__"})
_RESERVED_PREFIXES = ("role:", "principal:", "human:")


def _mixed_homoglyph(text: str) -> bool:
    """Homoglyph spelling only counts mixed with Latin letters.

    A pure non-Latin name (``Москва``) is itself, never a shadow
    of a Latin identity (label-check shape).
    """
    from src.common.audit_value import _shadow_spelling
    if not _shadow_spelling(text):
        return False
    return any("a" <= ch.lower() <= "z" and ch.isascii()
               for ch in text)


def _label_or_none(value: Any, cap: int = _MAX_NAME_CHARS
                   ) -> Optional[str]:
    """One canonical bounded label identity, else None.

    Fullwidth/NFD/NBSP spellings are the canonical label, never
    a second identity; homoglyph-mixed, filler/noncharacter,
    pure-punctuation, reserved and secret-shaped labels refuse.
    Legit café/★/Chinese/pure-non-Latin names keep.
    """
    from src.common.audit_value import _split_secret, _unsafe
    from src.common.principal_names import shadow_fold_text
    if type(value) is not str or len(value) > 4096:
        return None
    text = unicodedata.normalize("NFKC", value)
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text)
    text = re.sub(r" {2,}", " ", text).strip()
    if not text or len(text) > cap:
        return None
    if any(_unsafe(ch) or ord(ch) < 0x20 or ord(ch) == 0x7F
           for ch in text):
        return None
    if not any(ch.isalnum()
               or unicodedata.category(ch).startswith("S")
               for ch in text):
        return None
    squashed = "".join(shadow_fold_text(text).split())
    if squashed in _RESERVED_SQUASHED or squashed.startswith(
            _RESERVED_PREFIXES):
        return None
    if _mixed_homoglyph(text) or _split_secret(text):
        return None
    return text


def pipeline_label_or_none(value: Any) -> Optional[str]:
    """Canonical bounded label (data columns); garbage None."""
    return _label_or_none(value)


_DEVICE_STEMS = frozenset({
    "con", "prn", "aux", "nul", "conin$", "conout$", "clock$",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10))})


_RESERVED_FOLDS = frozenset({
    "null", "none", "undefined", "nan", "infinity",
    "globallegacy", "unassigned"})
_ENTITY_REF = re.compile(
    r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]+);")


def pipeline_identity_fold(value: Any) -> str:
    """Shadow fold: case/diacritic/separator spellings are one.

    ``álice``/``alice-bob``/``alice_bob`` were second nodes and
    variables beside ``alice``/``alice-bob`` while refs to the
    shadow spelling read ghost (pipeline-check-e).  The fold
    only decides sameness; the canonical spelling keeps.
    """
    if type(value) is not str:
        return ""
    text = unicodedata.normalize("NFKD", value.casefold())
    return "".join(
        ch for ch in text
        if ch.isalnum() and not unicodedata.combining(ch))


def _identity_or_none(value: Any) -> Optional[str]:
    """One canonical pipeline identity; second spellings refuse.

    Namespace (``agent:``), ADS (``alice:ads``/``::$DATA``),
    percent-encoded, Windows-device, slash/traversal and
    edge/double-dot spellings rode beside the canonical node
    (pipeline-check-d).  Legit café/space/model-colon
    (``llama3:8b``)/dotted-type/email/``__merge_key__`` keep.
    """
    text = _label_or_none(value)
    if text is None:
        return None
    # Entity-encoded (``a&#108;ice``/``alice&#58;ads``),
    # reserved-placeholder (``null``/``global legacy``) and
    # injection-separator (``alice;bob``) spellings rode beside
    # the canonical node (pipeline-check-e).
    from src.common.grant_value import _named_entity_shadow
    if _ENTITY_REF.search(text) or _named_entity_shadow(text) \
            or any(ch in text for ch in ';|<>"`?#,'):
        return None
    if pipeline_identity_fold(text) in _RESERVED_FOLDS:
        return None
    squashed = "".join(text.casefold().split())
    if squashed.startswith("agent:"):
        return None
    if "/" in text or "\\" in text or ".." in text:
        return None
    if re.search(r"%[0-9a-fA-F]{2}", text):
        return None
    if not (text[0].isalnum() or text[0] in "_★"
            or unicodedata.category(text[0]).startswith("S")):
        return None
    if not (text[-1].isalnum() or text[-1] == "_"):
        return None
    segments = text.split(":")
    if any(not seg or seg.casefold() == "ads"
           or seg.startswith("$") for seg in segments[1:]):
        return None
    stem = segments[0].split(".")[0].casefold()
    if stem in _DEVICE_STEMS:
        return None
    return text


def pipeline_name_or_default(value: Any, default: str) -> str:
    """Canonical bounded identity name; garbage the default."""
    return _identity_or_none(value) or default


def pipeline_node_id_or_none(value: Any) -> Optional[str]:
    """Canonical bounded identity node id; garbage None."""
    return _identity_or_none(value)


def pipeline_warning_or_none(value: Any) -> Optional[str]:
    """Bounded warning prose; secret/garbage reads None.

    Warnings are prose (``a/b error: ValueError``), never node
    identities (pipeline-check-d).
    """
    if type(value) is not str or len(value) > 512:
        return None
    text = pipeline_error_text(value)
    if text == "pipeline error" and value.strip() != text:
        return None
    return text


def pipeline_node_refs_or_none(value: Any) -> Optional[List[str]]:
    """Real list/tuple of judged node ids, deduped; else None.

    ``None`` reads as no refs (existing contract); a bare string
    is garbage, never char-split. The scan is bounded: an
    unbounded list was an O(n^2) hang (source-check-c).
    """
    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > 10000:
        return None
    refs: List[str] = []
    seen = set()
    for item in value:
        ref = pipeline_node_id_or_none(item)
        if ref is None:
            return None
        folded = pipeline_identity_fold(ref)
        if folded not in seen:
            seen.add(folded)
            refs.append(ref)
    return refs


def pipeline_count_or_none(value: Any) -> Optional[int]:
    """Exact non-negative bounded count; bool/garbage None."""
    if type(value) is not int:
        return None
    return value if 0 <= value <= _MAX_COUNT else None


def _exact_number(value: Any) -> Optional[float]:
    """Exact int/float within float range; hooks never run."""
    if type(value) is int:
        if not -(10 ** 15) <= value <= 10 ** 15:
            return None
        return float(value)
    if type(value) is float and math.isfinite(value) \
            and abs(value) <= 1e15:
        return value + 0.0 if value else 0.0
    return None


def pipeline_duration_or_zero(value: Any) -> float:
    """Finite non-negative duration; garbage reads 0.0."""
    number = _exact_number(value)
    if number is None or number < 0:
        return 0.0
    return number


def pipeline_started_at_or_none(value: Any) -> Optional[float]:
    """Real past epoch only; garbage/future reads None.

    A future start pinned elapsed negative/fresh forever and a
    giant int crashed ``float()`` (source-check-c).
    """
    number = _exact_number(value)
    if number is None or number <= 0:
        return None
    return number if number <= time.time() + 300 else None


def pipeline_error_text(value: Any) -> str:
    """Bounded real error prose; garbage reads a neutral label."""
    from src.common.audit_value import _split_secret, _unsafe
    text = failure_multiline_text_or_empty(value)
    if not text or any(_unsafe(ch, body=True) for ch in text) \
            or _split_secret(text):
        return "pipeline error"
    return text


_MAX_ITEMS = 1000
_MAX_PARAMS = 64


def pipeline_items_or_none(value: Any) -> Optional[List[Any]]:
    """Exact bounded list/tuple only; bare string/garbage None."""
    if type(value) not in (list, tuple) or len(value) > _MAX_ITEMS:
        return None
    return list(value)


def _exact_key_view(value: Any) -> Optional[dict]:
    """Exact dict with exact-str keys; evil hooks never run."""
    if type(value) is not dict:
        return None
    out = {}
    for key in dict.keys(value):
        if type(key) is not str:
            return None
        out[key] = dict.__getitem__(value, key)
    return out


def _encoded_duplicate(keys) -> bool:
    """Encoded spelling beside its plain twin is one identity.

    ``a`` beside ``&#97;``/``%61`` rode as a second key
    (pipeline-check-f); plain case-distinct data keys and a
    lone encoded-looking key keep.  Decoded fold delegates to
    the protocol authority; no second decode table.
    """
    plain_folds, encoded_folds = set(), set()
    return any(_encoded_conflict(key, plain_folds, encoded_folds)
               for key in keys)


def _encoded_conflict(key, plain_folds, encoded_folds) -> bool:
    """Incremental encoded-duplicate check (bounded, no O(n^2))."""
    from src.common.protocol_value import _decoded_fold_key
    if type(key) is not str:
        return False
    if any(ch in key for ch in "&%\\"):
        fold = _decoded_fold_key(key)
        if fold in plain_folds or fold in encoded_folds:
            return True
        encoded_folds.add(fold)
    else:
        fold = pipeline_identity_fold(key)
        if fold in encoded_folds:
            return True
        plain_folds.add(fold)
    return False


def _canonical_keys(view: dict, cap: int) -> Optional[dict]:
    """Canonical label keys; shadow duplicates refuse."""
    if _encoded_duplicate(view.keys()):
        return None
    out = {}
    for key, item in view.items():
        judged = _label_or_none(key, cap)
        if judged is None or judged in out:
            return None
        out[judged] = item
    return out


def _judged_data_value(value: Any, depth: int, budget: list,
                       *, secret_refuse: bool) -> Any:
    """Bounded exact data copy; garbage raises ValueError.

    Config param values took giant ints (crashing float()),
    NaN/Infinity, evil subclasses and unbounded strings/depth
    straight into stage constructors (pipeline-check-e).
    Validation issue values additionally refuse secret-shaped
    strings and sensitive-key containers: a report stored in
    context variables must not echo the credential it flagged.
    """
    budget[0] -= 1
    if budget[0] < 0 or depth > 32:
        raise ValueError("too large")
    if type(value) is dict:
        if len(value) > 10000:
            raise ValueError("too wide")
        if _encoded_duplicate(dict.keys(value)):
            raise ValueError("duplicate key")
        out = {}
        for key in dict.keys(value):
            item = dict.__getitem__(value, key)
            if type(key) is str:
                if len(key) > 1024:
                    raise ValueError("bad key")
                if secret_refuse:
                    from src.common.audit_value import (
                        _sensitive_key, _split_secret)
                    if _sensitive_key(key) or _split_secret(key):
                        raise ValueError("secret")
                judged_key = unicodedata.normalize("NFKC", key)
                if judged_key in out:
                    raise ValueError("duplicate key")
            elif type(key) is int:
                judged_key = key
            else:
                raise ValueError("bad key")
            out[judged_key] = _judged_data_value(
                item, depth + 1, budget,
                secret_refuse=secret_refuse)
        return out
    if type(value) in (list, tuple):
        if len(value) > 100000:
            raise ValueError("too wide")
        items = [_judged_data_value(
            item, depth + 1, budget, secret_refuse=secret_refuse)
            for item in value]
        return tuple(items) if type(value) is tuple else items
    if type(value) is str:
        if len(value) > 1000000:
            raise ValueError("too large")
        budget[1] -= len(value)
        if budget[1] < 0:
            raise ValueError("too large")
        if secret_refuse:
            from src.common.audit_value import _split_secret
            if _split_secret(value):
                raise ValueError("secret")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("bad value")
        return value + 0.0 if value else 0.0
    if type(value) is int:
        if not -(10 ** 30) <= value <= 10 ** 30:
            raise ValueError("bad value")
        return value
    if type(value) is bool or value is None:
        return value
    raise ValueError("bad value")


def pipeline_validation_issue_or_none(
        severity: Any, field: Any, message: Any,
        record_index: Any, value: Any,
        validator: Any) -> Optional[dict]:
    """One judged validation issue dict; garbage reads None.

    Raw issues rode secret message/value/validator, giant
    record indexes and container values into context-stored
    reports (pipeline-check-e).
    """
    if type(severity) is not str or severity not in (
            "error", "warning"):
        return None
    judged_field = _label_or_none(field, 256) or "field"
    judged_message = pipeline_error_text(message)
    if type(record_index) is int and \
            -1 <= record_index <= _MAX_COUNT:
        judged_index = record_index
    else:
        judged_index = -1
    try:
        judged_value = _judged_data_value(
            value, 0, [10000, 1024 * 1024], secret_refuse=True)
        if type(judged_value) is str and len(judged_value) > 8192:
            judged_value = None
    except (ValueError, RecursionError):
        judged_value = None
    judged_validator = pipeline_node_id_or_none(validator) or ""
    return {
        "severity": severity, "field": judged_field,
        "message": judged_message,
        "record_index": judged_index, "value": judged_value,
        "validator": judged_validator}


def pipeline_validation_list(value: Any, severity: str) -> list:
    """Judged issue dicts capped at 10000; garbage fail-closed.

    A tampered ``errors=""`` read valid and ``errors=None``
    crashed ``len()`` (pipeline-check-e): a non-list or
    garbage item becomes one generic issue of this severity.
    """
    generic = pipeline_validation_issue_or_none(
        severity, "field", "validation issue", -1, None, "")
    if type(value) not in (list, tuple):
        return [generic]
    # A garbage prefix ate the cap and hid real errors behind
    # it (pipeline-check-f): scan bounded, judged issues take
    # the cap, garbage collapses to one generic issue.
    out = []
    garbage = len(value) > 100000
    for item in value[:100000]:
        judged = None
        if type(item) is dict:
            view = _exact_key_view(item)
            if view is not None:
                judged = pipeline_validation_issue_or_none(
                    severity, view.get("field"),
                    view.get("message"), view.get("record_index"),
                    view.get("value"), view.get("validator"))
        if judged is None:
            garbage = True
        elif len(out) < 10000:
            out.append(judged)
    if garbage:
        out.append(generic)
    return out


def pipeline_validation_counts(total: Any, valid: Any,
                               errors: Any = None) -> tuple:
    """Consistent (total, valid): valid never exceeds total.

    ``valid_count=999`` of 2 and giant/negative counts rode
    summaries as fake validity (pipeline-check-e).
    """
    judged_total = pipeline_count_or_none(total) or 0
    judged_valid = pipeline_count_or_none(valid) or 0
    judged_valid = min(judged_valid, judged_total)
    if type(errors) is list and judged_total:
        bad = {
            item.get("record_index") for item in errors
            if type(item) is dict
            and type(item.get("record_index")) is int
            and 0 <= item["record_index"] < judged_total}
        # A generic unknown-index error is at least one bad
        # record; valid never reads total beside it
        # (pipeline-check-f).
        unknown = any(
            type(item) is not dict
            or type(item.get("record_index")) is not int
            or not 0 <= item["record_index"] < judged_total
            for item in errors)
        judged_valid = max(0, min(
            judged_valid,
            judged_total - len(bad) - (1 if unknown else 0)))
    return judged_total, judged_valid


def pipeline_config_or_none(value: Any):
    """Judged pipeline config: (name, [(type, params), ...]) or None.

    Non-dict config, bare-string/huge stage lists, non-dict stage
    rows, garbage stage types and non-text param keys all read
    None (builder-check); nothing echoes. Shadow spellings of
    name/stages/type are those fields, never absent ones beside
    them, and shadow-duplicate param keys refuse
    (source-check-c).
    """
    from src.common.audit_value import _shadow_fields
    view = _shadow_fields(value, {"name", "stages"})
    raw_top = _exact_key_view(value)
    if view is None or raw_top is None:
        return None
    # Unknown/encoded top keys rode as a second payload beside
    # name/stages (pipeline-check-f); the format is exact.
    if any(_label_or_none(key, 64) not in ("name", "stages")
           for key in raw_top):
        return None
    if "name" in view:
        name = pipeline_node_id_or_none(view.get("name"))
        if name is None:
            return None
    else:
        name = "pipeline"
    stages = pipeline_items_or_none(view.get("stages", []))
    if stages is None:
        return None
    judged = []
    for row in stages:
        row_view = _shadow_fields(row, {"type"})
        raw = _exact_key_view(row)
        if row_view is None or raw is None \
                or len(raw) > _MAX_PARAMS + 1:
            return None
        stage_type = pipeline_node_id_or_none(row_view.get("type"))
        if stage_type is None:
            return None
        # Case spelling is the canonical stage type, never a
        # second unknown identity (pipeline-check-d).
        stage_type = stage_type.casefold()
        params_raw = {
            key: item for key, item in raw.items()
            if _label_or_none(key, 64) != "type"}
        if len(params_raw) != len(raw) - 1:
            return None
        # An encoded ``type`` param is a second stage identity
        # beside the judged one (pipeline-check-f).
        from src.common.protocol_value import _decoded_fold_key
        if any(_decoded_fold_key(key) == "type"
               for key in params_raw):
            return None
        params = _canonical_keys(params_raw, 64)
        if params is None:
            return None
        try:
            budget = [250000, 16 * 1024 * 1024]
            params = {
                key: _judged_data_value(
                    item, 0, budget, secret_refuse=False)
                for key, item in params.items()}
        except (ValueError, RecursionError):
            return None
        judged.append((stage_type, params))
    return name, judged


_MAX_BATCH = 100000
_MAX_RECORDS = 1000000


def pipeline_batch_size_or_none(value: Any) -> Optional[int]:
    """Exact positive bounded batch size; 0/garbage reads None.

    A zero/negative batch made ``process`` loop forever
    (has_more true, empty batch); a string crashed arithmetic.
    """
    if type(value) is not int:
        return None
    return value if 1 <= value <= _MAX_BATCH else None


def pipeline_path_or_none(value: Any) -> Optional[str]:
    """Real path text; Windows alias segments read None.

    ADS colon, reserved stems, trailing dots and fullwidth
    separators named a second spelling of one file
    (source-check-c); segment judgement delegates to
    ``path_value.alias_component_or_none``.
    """
    from src.common.path_value import alias_component_or_none
    if type(value) is not str or not value or len(value) > 4096:
        return None
    if any(ord(ch) < 32 or ord(ch) == 0x7F for ch in value):
        return None
    text = value
    rest = text
    if re.match(r"^[A-Za-z]:[\\/]", rest):
        rest = rest[3:]
    elif rest.startswith(("\\\\", "//")):
        rest = rest[2:]
    elif rest.startswith(("/", "\\")):
        rest = rest[1:]
    if not rest:
        return None
    # Percent-encoded separators/dot segments are a second
    # spelling of traversal (source-check-d); decode repeatedly
    # so double encoding cannot hide them.  A bare ``%`` in a
    # real filename (``100% sure.txt``) keeps.
    decoded = rest
    for _ in range(3):
        nxt = unquote(decoded)
        if nxt == decoded:
            break
        decoded = nxt
    if decoded.count("/") + decoded.count("\\") != \
            rest.count("/") + rest.count("\\"):
        return None
    if any(seg in (".", "..")
           for seg in re.split(r"[/\\]", decoded)) and not any(
            seg in (".", "..")
            for seg in re.split(r"[/\\]", rest)):
        return None
    if re.search(r"%(?:2e|2f|5c)", rest, re.IGNORECASE):
        return None
    from src.common.audit_value import _split_secret
    if _split_secret(rest):
        return None
    for segment in re.split(r"[/\\]", rest):
        if segment in (".", ".."):
            continue
        if not segment or alias_component_or_none(segment) is None:
            return None
    return text


def pipeline_enum_or_none(value: Any, allowed: Any) -> Optional[str]:
    """Canonical enum member only; garbage reads None.

    A fullwidth spelling is the member; a homoglyph-mixed
    spelling is garbage, never the member (source-check-c).
    """
    text = _label_or_none(value, 64)
    if text is None:
        return None
    lowered = text.lower()
    return lowered if lowered in allowed else None


def pipeline_flag_or_none(value: Any) -> Optional[bool]:
    """Real bool only; ``"false"`` never reads truthy."""
    return value if type(value) is bool else None


def pipeline_mapping_or_none(value: Any) -> Optional[dict]:
    """Exact bounded mapping, canonical keys; strings read None.

    Shadow-duplicate keys refuse instead of one spelling
    silently winning (source-check-c).
    """
    if value is None:
        return {}
    view = _exact_key_view(value)
    if view is None or len(view) > 256:
        return None
    return _canonical_keys(view, 128)


def pipeline_text_or_none(value: Any, limit: int = 8192) -> Optional[str]:
    """Exact bounded text (query/url); containers read None.

    Body text is never rewritten (SQL literals keep), but
    noncharacter/filler/control shapes refuse and evil str
    subclasses never cross (source-check-c). Newlines/tabs
    stay for queries.
    """
    from src.common.audit_value import _unsafe
    if type(value) is not str or not value or len(value) > limit:
        return None
    if any(_unsafe(ch, body=True) for ch in value):
        return None
    return value


def pipeline_timeout_or_none(value: Any) -> Optional[float]:
    """Finite positive bounded timeout; garbage reads None."""
    number = _exact_number(value)
    if number is None:
        return None
    return number if 0 < number <= 3600 else None


def pipeline_records_or_none(value: Any) -> Optional[list]:
    """Exact list/tuple of dict records (copies); else None.

    A bare string/dict is garbage, never char/key-split; copies
    stop caller mutation poisoning stored rows. Shadow-
    duplicate record keys refuse (source-check-c).
    """
    if value is None:
        return []
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_RECORDS:
        return None
    records = []
    for row in value:
        view = _exact_key_view(row)
        if view is None or _encoded_duplicate(view.keys()):
            return None
        judged = _canonical_keys(view, 1024) \
            if all(type(k) is str for k in view) else None
        if judged is None:
            # Non-text keys are data, kept only when exact scalars.
            if any(type(k) not in (str, int) for k in view):
                return None
            judged = dict(view)
        records.append(judged)
    return records


def pipeline_record_or_value(value: Any) -> dict:
    """Dict rows copied; scalars wrapped (existing contract)."""
    try:
        copied = _deep_copy(
            value if type(value) is dict else {"value": value},
            0, [_MAX_COPY_NODES, _MAX_COPY_CHARS])
    except ValueError:
        # Never fall back to the shared original: caller
        # mutation / secret / giant rows would ride
        # (source-check-d).
        return {"value": None}
    return copied if type(copied) is dict else {"value": None}


def pipeline_copy_records(records: Any) -> list:
    return [pipeline_record_or_value(row)
            if type(row) is dict else row
            for row in records]


def pipeline_status_ok(value: Any) -> Optional[bool]:
    """Exact HTTP status judgement; garbage reads None."""
    if type(value) is not int:
        return None
    if not 100 <= value <= 599:
        return None
    return value < 400


def source_url_or_none(value: Any) -> Optional[str]:
    """http/https URL only; credentials/shadow hosts read None.

    The host canonicalises (case/trailing-dot/default-port are
    one endpoint); underscore/inet_aton/hex/decimal hosts,
    homoglyph-mixed hosts, filler/noncharacter, spaces,
    backslashes, URL credentials (headers are their home),
    encoded traversal/separators and split-secret path/query/
    fragment refuse (source-check-c/d).  Signed query spelling
    otherwise keeps: it is user configuration.
    """
    from src.common.admin_value import egress_hostname_shape_ok
    from src.common.audit_value import _split_secret, _unsafe
    text = pipeline_text_or_none(value, 4096)
    if text is None or "\\" in text or any(
            ch.isspace() or _unsafe(ch) for ch in text):
        return None
    try:
        parts = urlsplit(text)
        host = parts.hostname
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not host:
        return None
    if parts.username or parts.password:
        return None
    tail = parts.path + "?" + parts.query + "#" + parts.fragment
    decoded = tail
    for _ in range(3):
        nxt = unquote(decoded)
        if nxt == decoded:
            break
        decoded = nxt
    if re.search(r"%(?:2e|2f|5c)", tail, re.IGNORECASE) or \
            decoded.count("/") != tail.count("/") or \
            "\\" in decoded or _split_secret(tail) or \
            _split_secret(decoded):
        return None
    canonical_host = unicodedata.normalize("NFKC", host).lower()
    if canonical_host.endswith("."):
        canonical_host = canonical_host[:-1]
    if _mixed_homoglyph(canonical_host) or any(
            _unsafe(ch) for ch in canonical_host):
        return None
    if unquote(canonical_host) != canonical_host:
        return None
    try:
        canonical_host = str(ipaddress.ip_address(canonical_host))
        netloc = f"[{canonical_host}]" if ":" in canonical_host \
            else canonical_host
    except ValueError:
        # inet_aton spellings (decimal/hex/octal/short IPv4) are
        # a second identity for one address, never a hostname.
        if re.fullmatch(r"[0-9a-fx.]+", canonical_host) and \
                any(ch.isdigit() for ch in canonical_host) and \
                ("." not in canonical_host or all(
                    seg.isdigit() or seg.startswith("0x")
                    for seg in canonical_host.split("."))):
            return None
        # ci38: IDNA authority only (stdlib IDNA2003 mapped
        # ß to ss, a different domain).
        from .idna_host import to_ascii_hostname
        try:
            ascii_host = to_ascii_hostname(canonical_host) \
                if not canonical_host.isascii() else canonical_host
        except (UnicodeError, ValueError):
            return None
        if not egress_hostname_shape_ok(ascii_host):
            return None
        netloc = ascii_host
    if port and port != (443 if scheme == "https" else 80):
        netloc = f"{netloc}:{port}"
    return urlunsplit((scheme, netloc, parts.path,
                       parts.query, parts.fragment))


def source_headers_or_none(value: Any) -> Optional[dict]:
    """Text-to-text bounded headers; container values read None.

    Header names canonicalise and case/shadow duplicates with
    conflicting values refuse instead of one silently winning;
    filler/noncharacter values refuse. Credential values are
    the header's purpose and keep (source-check-c).
    """
    from src.common.audit_value import _unsafe
    if value is None:
        return {}
    view = _exact_key_view(value)
    if view is None or len(view) > 256:
        return None
    headers = {}
    seen = {}
    for key, item in view.items():
        name = _label_or_none(key, 128)
        # Header names are RFC tokens; a space/colon name is an
        # injection shape, never a header (source-check-d).
        if name is None or not re.fullmatch(
                r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+", name):
            return None
        if type(item) is not str or len(item) > 4096 or any(
                _unsafe(ch) or ord(ch) < 0x20 or ord(ch) == 0x7F
                for ch in item):
            return None
        folded = name.casefold()
        if folded in seen:
            if seen[folded] != item:
                return None
            continue
        seen[folded] = item
        headers[name] = item
    return headers


def source_params_or_none(value: Any) -> Optional[dict]:
    """Bounded scalar params; containers/split-secret read None.

    Query/DB params are scalars by contract; a container value
    crashed the driver or rode verbatim, and a split-secret
    value rode into logs beside the canonical secret shape
    (source-check-d).  Canonical keys via the mapping judge.
    """
    from src.common.audit_value import _split_secret, _unsafe
    judged = pipeline_mapping_or_none(value)
    if judged is None:
        return None
    for item in judged.values():
        if item is None or type(item) is bool:
            continue
        if type(item) is int:
            if not -(10 ** 30) <= item <= 10 ** 30:
                return None
            continue
        if type(item) is float:
            if not math.isfinite(item):
                return None
            continue
        if type(item) is str:
            if len(item) > 8192 or _split_secret(item) or any(
                    _unsafe(ch, body=True) for ch in item):
                return None
            continue
        if type(item) is bytes:
            if len(item) > 65536:
                return None
            continue
        return None
    return {
        key: (item + 0.0 if type(item) is float and not item
              else item)
        for key, item in judged.items()}


def source_json_loads(text: Any) -> Any:
    """Strict JSON: duplicate keys / NaN / giant numbers refuse.

    ``json.loads`` last-won duplicate keys, accepted the
    non-JSON NaN/Infinity constants and bare-crashed ValueError
    on giant ints (source-check-d).  Raises ValueError only.
    """
    if type(text) is not str or len(text) > 16 * 1024 * 1024:
        raise ValueError("invalid json")

    def _pairs(pairs):
        out = {}
        plain_folds, encoded_folds = set(), set()
        for key, item in pairs:
            judged = unicodedata.normalize("NFKC", key)
            if judged in out or _encoded_conflict(
                    key, plain_folds, encoded_folds):
                raise ValueError("duplicate key")
            out[judged] = item
        return out

    def _int(raw):
        if len(raw.lstrip("-")) > 30:
            raise ValueError("number too large")
        return int(raw)

    def _float(raw):
        number = float(raw)
        if not math.isfinite(number):
            raise ValueError("number not finite")
        return number + 0.0 if number else 0.0

    def _constant(raw):
        raise ValueError("invalid constant")

    return json.loads(
        text, object_pairs_hook=_pairs, parse_int=_int,
        parse_float=_float, parse_constant=_constant)


_MAX_COPY_NODES = 250000
_MAX_COPY_CHARS = 16 * 1024 * 1024


def _deep_copy(value: Any, depth: int, budget: list) -> Any:
    """Budgeted deep copy; shared DAGs refuse, never expand.

    Node/char budgets bound total work (a 24-level shared DAG
    expanded for seconds before, source-check-c); exact
    containers and exact-str canonical keys only, -0.0
    normalises. Scalars keep their data value.
    """
    budget[0] -= 1
    if budget[0] < 0 or depth > 32:
        raise ValueError("too large")
    if type(value) is dict:
        if len(value) > 10000:
            raise ValueError("too wide")
        if _encoded_duplicate(dict.keys(value)):
            raise ValueError("duplicate key")
        out = {}
        for key in dict.keys(value):
            item = dict.__getitem__(value, key)
            if type(key) is str:
                judged_key = _label_or_none(key, 256)
                if judged_key is None:
                    # Data keys with spaces/punctuation keep their
                    # spelling when they are not shadow shapes.
                    from src.common.audit_value import _unsafe
                    if len(key) > 256 or any(
                            _unsafe(ch) for ch in key) \
                            or _mixed_homoglyph(key):
                        raise ValueError("bad key")
                    judged_key = unicodedata.normalize(
                        "NFKC", key)
                if judged_key in out:
                    raise ValueError("duplicate key")
            elif type(key) is int:
                judged_key = key
            else:
                raise ValueError("bad key")
            out[judged_key] = _deep_copy(item, depth + 1, budget)
        return out
    if type(value) in (list, tuple):
        if len(value) > 100000:
            raise ValueError("too wide")
        return [_deep_copy(item, depth + 1, budget)
                for item in value]
    if type(value) is str:
        budget[1] -= len(value)
        if budget[1] < 0:
            raise ValueError("too large")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("bad value")
        return value + 0.0 if value else 0.0
    if type(value) is int:
        if not -(10 ** 30) <= value <= 10 ** 30:
            raise ValueError("bad value")
        return value
    if type(value) is bool or value is None:
        return value
    if isinstance(value, (str, int, float, bool, dict, list,
                          tuple)):
        # Subclass hooks never cross (source-check-c).
        raise ValueError("bad value")
    # Other exact scalars (datetime/Decimal/bytes data) keep.
    return value


def source_record_copy(value: Any) -> dict:
    """Deep-copied dict record; scalars wrapped; garbage ValueError."""
    record = value if type(value) is dict else {"value": value}
    copied = _deep_copy(record, 0,
                        [_MAX_COPY_NODES, _MAX_COPY_CHARS])
    return copied if type(copied) is dict else {"value": copied}


def sink_records_or_none(value: Any) -> Optional[list]:
    """Deep-copied dict records only; garbage reads None (sink-check).

    Shallow copies let caller mutation poison stored/written rows;
    bare strings char-split in direct write_batch calls.
    """
    if value is None:
        return []
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_RECORDS:
        return None
    try:
        budget = [_MAX_COPY_NODES, _MAX_COPY_CHARS]
        records = []
        for row in value:
            if type(row) is not dict:
                return None
            records.append(_deep_copy(row, 0, budget))
        return records
    except (ValueError, RecursionError):
        return None


def pipeline_history_or_none(value: Any) -> Optional[List[str]]:
    """Stage history keeping repeats; bounded exact list only.

    Node refs dedupe, but a stage legitimately runs twice and
    history must say so (pipeline-check-c).
    """
    if type(value) not in (list, tuple) or len(value) > 10000:
        return None
    out = []
    for item in value:
        judged = pipeline_node_id_or_none(item)
        if judged is None:
            return None
        out.append(judged)
    return out


def pipeline_context_map(value: Any) -> dict:
    """Exact-dict copy with canonical keys; evil hooks never run.

    A dict subclass ``get`` fabricated variable values and a
    fullwidth key hid beside the canonical one
    (pipeline-check-c). Garbage/shadow-duplicate keys drop,
    first canonical spelling wins.
    """
    view = _exact_key_view(value)
    if view is None or len(view) > 10000:
        # Subclass view: read via dict primitives only.
        if not isinstance(value, dict) or len(value) > 10000:
            return {}
        view = {}
        for key in dict.keys(value):
            if type(key) is str:
                view[key] = dict.__getitem__(value, key)
    out = {}
    seen = set()
    plain_folds, encoded_folds = set(), set()
    for key, item in view.items():
        judged = _label_or_none(key, 256)
        if judged is not None and \
                pipeline_identity_fold(judged) not in seen \
                and not _encoded_conflict(
                    key, plain_folds, encoded_folds):
            seen.add(pipeline_identity_fold(judged))
            out[judged] = item
    return out


def pipeline_result_verdict(status_ok: Any, error_count: Any,
                            stages_completed: Any,
                            total_stages: Any) -> bool:
    """Consistent success only; tampered counts fail closed.

    Completed>total, completed<total on a completed run and
    bool/garbage counts read fake success (pipeline-check-c).
    """
    if status_ok is not True:
        return False
    errors = pipeline_count_or_none(error_count)
    done = pipeline_count_or_none(stages_completed)
    total = pipeline_count_or_none(total_stages)
    if errors is None or done is None or total is None:
        return False
    return errors == 0 and done == total


PIPELINE_STREAM_CAP = 10 ** 6


def pipeline_stream_or_none(value: Any) -> Any:
    """A real iterator (generator stage output) only; else None.

    Strings/bytes/dicts/lists are data, never streams. The
    caller consumes with PIPELINE_STREAM_CAP so a stream error
    surfaces inside the pipeline result, never after a fake
    COMPLETED (stage-check).
    """
    if type(value) in (str, bytes, bytearray, dict, list, tuple,
                       set, frozenset):
        return None
    next_method = getattr(type(value), "__next__", None)
    iter_method = getattr(type(value), "__iter__", None)
    if callable(next_method) and callable(iter_method):
        return value
    return None


def pipeline_member_or_default(value: Any, allowed: Any,
                               default: Any) -> Any:
    """Exact identity member of ``allowed`` only; else default.

    Tampered status fields read the default, never crash a
    repr or ride as a fake state (stage-check).
    """
    try:
        for member in allowed:
            if value is member:
                return member
    except TypeError:
        return default
    return default
