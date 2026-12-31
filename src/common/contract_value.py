"""Contract shape judgement sole authority (contract-check 20261226).

Expiry-ledger and contract-review faces: container space/title/
counterparty/text never str()-repr into the ledger, notification
or review output; lead_days only a true bounded int (bool/float/
string/huge refused, never coerced); stored ledger rows read back
through a whitelist so extra token fields never ride list/due/get
or the patrol notification.  Judgement (validation order, due
window, review checklist) stays with the TS cores; this module
only judges shapes.  Single-line text delegates to profile_value,
timestamps to memory_value.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Optional

from src.common.memory_value import judged_timestamp
from src.common.profile_value import judge_single_line, single_line_for_prompt
from src.common.policy_value import is_exact_int

MAX_SPACE_CHARS = 128
MAX_LABEL_CHARS = 10000
MAX_LEAD_DAYS = 3650
MAX_REVIEW_TEXT_CHARS = 2_000_000


def _second_identity_text(text: str) -> bool:
    """Pipe/variant/wrapped second identity (contract-check-f).

    ``alice│bob`` posed beside the bare Space/id and
    ``alice•bob``/``《alice》`` beside the bare label while
    archive/registry/retention faces already refused them.
    Judgement delegates mascot/archive/retention authorities;
    prose (``modern • calm``) keeps.
    """
    from src.common.archive_value import _variant_wrapped_overlay
    from src.common.retention_value import (
        _variant_or_wrapped_identity)
    return _variant_or_wrapped_identity(text) \
        or _variant_wrapped_overlay(text) \
        or re.search(r"[^\s][|│¦‖┃❘][^\s]", text) is not None


def _bad_label_text(text: str) -> bool:
    """Labelled/space-token/variant text (mascot authority)."""
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    return _labelled_bad_text(text) \
        or _space_token_identity_refused(text) \
        or _second_identity_text(text)


def _identity_or_none(value: Any) -> Optional[str]:
    # contract-check-e: fullwidth spelling is the same Space/id,
    # homoglyph/edge/namespace/secret spellings are not a second
    # ledger beside the bare identity. Principal authority judges.
    from src.common.distill_value import secret_shaped
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        principal_or_none)
    judged = principal_or_none(value)
    if judged is None or len(judged) > MAX_SPACE_CHARS \
            or secret_shaped(judged) \
            or identity_shape_refused(judged) \
            or identity_edge_refused(judged) \
            or _second_identity_text(judged):
        return None
    return judged


def space_id_or_empty(value: Any) -> str:
    return _identity_or_none(value) or ""


def label_or_none(value: Any) -> Optional[str]:
    """Single-line label; None unset reads "", garbage reads None.

    Encoded/homoglyph secret spellings (contract-check-e) are the
    same secret and refuse, never ride the ledger/notification.
    """
    if value is None:
        return ""
    if type(value) is not str:
        return None
    from src.common.distill_value import secret_shaped
    if secret_shaped(value) or _bad_label_text(value):
        return None
    result = single_line_for_prompt(value, MAX_LABEL_CHARS)
    if result and (secret_shaped(result)
                   or _bad_label_text(result)):
        return None
    return result


def contract_id_or_none(value: Any) -> Optional[str]:
    return _identity_or_none(value)


def lead_days_fact(value: Any) -> tuple[str, int]:
    """(state, lead): only a true int within the gateway bound.

    Negative ints stay "ok" so the TS core keeps its lead_negative
    refusal order; bool/float/string/huge/evil-subclass are shape
    errors (contract-check-e: evil __gt__ rode 99999 as ok).
    """
    if type(value) is not int:
        return "type_error", 0
    if not -MAX_LEAD_DAYS <= value <= MAX_LEAD_DAYS:
        return "value_error", 0
    return "ok", value


def stored_lead_days(value: Any) -> int:
    state, lead = lead_days_fact(value)
    if state != "ok" or lead < 0:
        return 0
    return lead


_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")


def date_fact(value: Any) -> tuple[bool, int, Optional[date]]:
    # contract-check-e: producer writes isoformat only; basic/
    # week/padded spellings sorted and notified-matched as a
    # second date beside the canonical one, evil strip forged.
    if type(value) is date:
        return True, value.toordinal(), value
    if type(value) is not str or not _DATE_RE.match(value):
        return False, 0, None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return False, 0, None
    return True, parsed.toordinal(), parsed


def status_is_active(value: Any) -> bool:
    """Shadow active spelling is active (contract-check-e):
    fullwidth/padded status hid due contracts from poll/due."""
    if type(value) is not str or len(value) > 64:
        return False
    from src.common.principal_names import shadow_fold_text
    from src.common.retention_value import shadow_word
    # contract-check-f: 【active】/a.c.t.i.v.e hid due rows.
    return shadow_fold_text(value).strip() == "active" \
        or shadow_word(value.strip()) == "active"


def notified_matches(notified: Any, expires: Any) -> bool:
    """Same canonical date, whatever spelling was stored."""
    n_valid, n_ord, _ = date_fact(notified)
    e_valid, e_ord, _ = date_fact(expires)
    return n_valid and e_valid and n_ord == e_ord


def date_label(value: Any) -> str:
    """Bounded date text for error messages; garbage never rides."""
    if type(value) is str and len(value) <= 32:
        return repr(value)
    return f"<{type(value).__name__}>"


def store_path_or_none(value: Any) -> Optional[Path]:
    # contract-check-e: ADS/device/padded/secret path spellings
    # rode as the ledger path; path authority judges text, each
    # component must be a real name.
    from src.common.distill_value import secret_shaped
    from src.common.path_value import component_or_none, path_text_or_none
    text = path_text_or_none(value)
    if text is None or "\x00" in text or secret_shaped(text):
        return None
    parts = text.replace("\\", "/").split("/")
    if any(part not in ("", ".", "..")
           and component_or_none(part) is None for part in parts):
        return None
    return Path(text)


_ROW_MISSING = object()
_ROW_CONFLICT = object()


def contract_row_field(row: Any, field: str) -> Any:
    """One ledger field under any shadow spelling.

    contract-check-f: ``【space_id】``/``Space_Id`` rows were
    invisible to list/due/poll and an exact field beside a
    shadow duplicate was a second dataset silently ignored.
    Shadow spellings are the same field (retention
    ``shadow_word``); conflicting duplicates read conflict
    (fail closed), consistent duplicates keep.
    """
    if type(row) is not dict:
        return _ROW_MISSING
    from src.common.retention_value import shadow_word
    wanted = shadow_word(field)
    values = []
    for key in dict.keys(row):
        if type(key) is str and len(key) <= 512 \
                and shadow_word(key) == wanted:
            value = dict.get(row, key)
            if value is None or (type(value) is str
                                 and (type(value) is str and value == "")):
                continue
            try:
                duplicate = any(
                    type(value) is type(seen) and value == seen
                    for seen in values)
            except BaseException:  # noqa: BLE001 - evil __eq__
                return _ROW_CONFLICT
            if not duplicate:
                values.append(value)
    if not values:
        return _ROW_MISSING
    return values[0] if len(values) == 1 else _ROW_CONFLICT


def _row_value(row: Any, field: str) -> Any:
    value = contract_row_field(row, field)
    return None if value is _ROW_MISSING \
        or value is _ROW_CONFLICT else value


def clean_contract_row(row: Any) -> dict[str, Any]:
    """Whitelist read of a stored ledger row; garbage reads empty."""
    if type(row) is not dict:
        return {}
    expires = _row_value(row, "expires_on")
    valid, _, parsed = date_fact(expires)
    notified = _row_value(row, "notified_for")
    n_valid, _, n_parsed = date_fact(notified)
    raw_status = _row_value(row, "status")
    status = "active" if status_is_active(raw_status) \
        else judge_single_line(raw_status, 32)
    return {
        "id": contract_id_or_none(_row_value(row, "id")) or "",
        "space_id": space_id_or_empty(
            _row_value(row, "space_id")),
        "title": label_or_none(_row_value(row, "title")) or "",
        "counterparty": label_or_none(
            _row_value(row, "counterparty")) or "",
        "expires_on": parsed.isoformat() if valid else "",
        "lead_days": stored_lead_days(
            _row_value(row, "lead_days")),
        "status": status or "",
        "notified_for": n_parsed.isoformat() if n_valid else None,
        "created_at": judged_timestamp(
            _row_value(row, "created_at")),
        "updated_at": judged_timestamp(
            _row_value(row, "updated_at")),
    }


def review_text_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    if type(value) is not str:
        return None
    if len(value) > MAX_REVIEW_TEXT_CHARS:
        return None
    # contract-check-e: secret/bidi/PUA/C1 text rode review output.
    from src.common.distill_value import secret_shaped
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    # contract-check-f: labelled/space-token text rode review.
    if secret_shaped(value) or _labelled_bad_text(value) \
            or _space_token_identity_refused(value):
        return None
    for ch in value:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF or 0x80 <= code <= 0x9F \
                or unicodedata.category(ch) in ("Co", "Cf") \
                and ch not in ("\u200c", "\u200d"):
            return None
    return value


# --- shared dual-engine contract本体 (contract-check-b 20261227) ---
# The 20 core modules bind CoreContract specs in
# src/dual_engine/contract.py; per-core adapters were judged in
# earlier batches but the shared本体 still stringified container
# space ids into the IPC envelope, crashed on unhashable methods
# / bare-string params / non-mapping responses and outcomes,
# echoed unknown methods and transport/sidecar exception text,
# and let garbage envelopes reach the sidecar. Shape judgement
# delegates to failure_value; TS judgement order unchanged.

def judged_contract_space(value: Any) -> Optional[str]:
    """Bounded single-token Space id only; garbage reads None."""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_contract_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_contract_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def contract_error_parts(error: Any, default_message: str) -> dict:
    """Judged error envelope parts; garbage reads neutral defaults."""
    from src.common.failure_value import (
        failure_params_or_none,
        failure_text_or_empty,
    )

    from collections.abc import Mapping

    if not isinstance(error, Mapping):
        return {"name": "Error", "message": default_message,
                "reason": None, "params": {}}
    try:
        name = error.get("name")
        message = error.get("message")
        reason = error.get("reason")
        params = error.get("params")
    except Exception:  # noqa: BLE001 - shape judgement
        return {"name": "Error", "message": default_message,
                "reason": None, "params": {}}
    return {
        "name": failure_text_or_empty(name, 128) or "Error",
        "message": failure_text_or_empty(message) or default_message,
        "reason": (failure_text_or_empty(reason, 128)
                   if type(reason) is str
                   and not _bad_label_text(reason)
                   else None) or None,
        "params": failure_params_or_none(params) or {},
    }


# --- contract-review risk verdict refill (risk-check 20261227) ---
# The dual-engine envelope was judged in contract-check-b, but the
# review caller refilled the verdict verbatim: a garbage gate
# action proceeded, container category/risk rode into the output,
# negative offsets wrapped the evidence excerpt, and fake
# high_risk_count/title_len/not_found values rode unchecked.
# Only the TS core's true shape, consistent with the probed
# facts, refills; garbage reads None and the caller refuses
# neutrally. High-risk grading mirrors the TS core table.

_REVIEW_HIGH_CATEGORIES = frozenset({
    "Termination For Convenience", "Non-Compete", "Exclusivity",
    "Uncapped Liability", "IP Ownership Assignment",
})
_REVIEW_EVIDENCE_WINDOW = 60
_REVIEW_TITLE_LIMIT = 120
_REVIEW_MIN_STRIPPED_LEN = 20


_true_int = is_exact_int  # sole authority (ci-other-cluster-a18)


def review_gate_action_or_none(value: Any,
                               stripped_len: Any) -> Optional[str]:
    """Gate verdict: exact {action}, consistent with the fact."""
    if type(value) is not dict or set(value) != {"action"}:
        return None
    if not _true_int(stripped_len) or stripped_len < 0:
        return None
    expected = ("raise_short" if stripped_len < _REVIEW_MIN_STRIPPED_LEN
                else "ok")
    return expected if value["action"] == expected else None


def review_verdict_or_none(value: Any, *, category_names: Any,
                           categories: Any,
                           title_len: Any) -> Optional[dict]:
    """Review verdict: exact TS shape consistent with probed facts.

    ``categories`` is the probed fact list aligned with
    ``category_names``: each {"hits": [...], "needle_lens": [...]}.
    Findings must be the first-hit categories in checklist order
    with the core's risk grading and evidence window; not_found
    the exact complement; high_risk_count the high findings.
    """
    if type(value) is not dict or set(value) != {
            "action", "title_len", "findings",
            "not_found_categories", "high_risk_count"}:
        return None
    if value["action"] != "ok" or not _true_int(title_len) \
            or title_len < 0:
        return None
    if not _true_int(value["title_len"]) or value["title_len"] != min(
            title_len, _REVIEW_TITLE_LIMIT):
        return None
    names = list(category_names)
    if len(names) != len(categories) \
            or any(type(name) is not str for name in names) \
            or len(set(names)) != len(names):
        return None
    expected_findings = []
    expected_missing = []
    for name, fact in zip(names, categories):
        if type(fact) is not dict:
            return None
        hits, lens = fact.get("hits"), fact.get("needle_lens")
        if type(hits) is not list or type(lens) is not list \
                or len(hits) != len(lens) or not hits \
                or any(not _true_int(hit) or hit < -1 for hit in hits) \
                or any(not _true_int(n) or n <= 0 for n in lens):
            return None
        first = next((i for i, hit in enumerate(hits) if hit >= 0), None)
        if first is None:
            expected_missing.append(name)
            continue
        offset = hits[first]
        expected_findings.append({
            "category": name,
            "risk": "high" if name in _REVIEW_HIGH_CATEGORIES else "review",
            "offset": offset,
            "excerpt_start": max(0, offset - _REVIEW_EVIDENCE_WINDOW),
            "excerpt_end": offset + lens[first] + _REVIEW_EVIDENCE_WINDOW,
        })
    findings = value["findings"]
    if type(findings) is not list \
            or len(findings) != len(expected_findings):
        return None
    for finding, expected in zip(findings, expected_findings):
        if type(finding) is not dict or finding != expected:
            return None
    if value["not_found_categories"] != expected_missing:
        return None
    high = sum(1 for f in expected_findings if f["risk"] == "high")
    if not _true_int(value["high_risk_count"]) \
            or value["high_risk_count"] != high:
        return None
    return {
        "title_len": value["title_len"],
        "findings": expected_findings,
        "not_found_categories": expected_missing,
        "high_risk_count": high,
    }
