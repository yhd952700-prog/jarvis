"""Office store shape authority (office-check 20261227).

Exact-shape judgement for the esign / doc-comment stores:
container/evil-subclass values never stringify into stored
rows, false-string flags never read true, tampered stock rows
read invisible (never rewritten/deleted here), and caller-side
verdict backfill only accepts exact verdict shapes reconciled
with staged facts. TS cores stay the transition/text-limit
authority; the transition mirror below exists only to
reconcile verdicts and is parity-checked against the TS core
by the guard test.
"""
from __future__ import annotations

import json
import re
from src.common.policy_value import BINARY_FLAG_VALUES

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

ESIGN_TRANSITIONS = {
    "request_approval": ("draft", "pending_approval"),
    "record_approval": ("pending_approval", "approved"),
    "record_external_send": ("approved", "send_recorded"),
    "record_signature": ("send_recorded", "signature_recorded"),
}
ESIGN_STATUSES = frozenset(
    {"draft"} | {target for _e, target in ESIGN_TRANSITIONS.values()})

MAX_PAGE = 100_000
MAX_OFFSET = 10_000_000
LIST_LIMIT = 10_000


def exact_text(value, max_len, *, multiline=False):
    """Exact bounded text or None; hooks never run."""
    if type(value) is not str or type(max_len) is not int or max_len <= 0:
        return None
    text = value.strip()
    if not text or len(text) > max_len:
        return None
    if _CONTROL.search(text):
        return None
    if multiline is not True and ("\n" in text or "\r" in text):
        return None
    return text


def space_id_or_none(value):
    text = exact_text(value, 128)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def row_id_or_none(value):
    return space_id_or_none(value)


def document_digest_or_none(document_bytes, document_sha256):
    """(has_bytes, sha_valid, digest) with exact shapes only.

    An int/list/str document_bytes never hashes into a digest.
    """
    import hashlib

    # Empty bytes are not a signable document; both given but
    # disagreeing never silently picks one document identity.
    has_bytes = type(document_bytes) in (bytes, bytearray) \
        and len(document_bytes) > 0
    sha = document_sha256.lower() if type(document_sha256) is str else ""
    sha_valid = bool(_SHA256.match(sha))
    digest = ""
    if has_bytes:
        computed = hashlib.sha256(bytes(document_bytes)).hexdigest()
        if not sha_valid or sha == computed:
            digest = computed
    elif sha_valid:
        digest = sha
    return has_bytes, sha_valid, digest


def esign_store_path_or_none(path):
    """Judged explicit store path or None (None = default).

    An empty/garbage explicit path never silently redirects
    to the default store; hooks never run.
    """
    from pathlib import Path

    if path is None:
        return None
    if type(path) is str:
        text = path
    elif type(path) in (Path, type(Path())):
        text = str(path)
    else:
        return ""
    if not text.strip() or len(text) > 4096 or "\x00" in text:
        return ""
    return Path(text)


def verdict_action(verdict, allowed):
    """Exact verdict shape or None.

    ``allowed`` maps action -> exact extra key set. Extra
    secret keys, container actions and non-dict verdicts
    never pass.
    """
    if type(verdict) is not dict:
        return None
    action = verdict.get("action")
    if type(action) is not str or action not in allowed:
        return None
    if set(verdict) != {"action"} | set(allowed[action]):
        return None
    return action


def esign_row_or_none(row):
    """Judged esign stock row or None (incoherent = invisible)."""
    if type(row) is not dict:
        return None
    out = {}
    bounds = {"id": 128, "space_id": 128, "title": 200,
              "signer_name": 100, "signer_contact": 200,
              "created_by": 100, "requested_by": 100,
              "approver": 100, "approval_ref": 200,
              "evidence_ref": 200, "created_at": 64,
              "updated_at": 64}
    for field, limit in bounds.items():
        value = row.get(field)
        if field in ("requested_by", "approver", "approval_ref",
                     "evidence_ref") and (type(value) is str and value == ""):
            out[field] = ""
            continue
        text = exact_text(value, limit)
        if text is None:
            return None
        out[field] = text
    if row_id_or_none(out["id"]) is None:
        return None
    if space_id_or_none(out["space_id"]) is None:
        return None
    sha = row.get("document_sha256")
    if type(sha) is not str or not _SHA256.match(sha):
        return None
    out["document_sha256"] = sha
    status = row.get("status")
    if type(status) is not str or status not in ESIGN_STATUSES:
        return None
    out["status"] = status
    # Coherence: later states need their recorded actors, and
    # approval can never be the creator/requester (no self-approve
    # even in a tampered stock row).
    if status != "draft" and not out["requested_by"]:
        return None
    if status in ("approved", "send_recorded", "signature_recorded"):
        if not out["approver"] or not out["approval_ref"]:
            return None
        if out["approver"] in (out["created_by"], out["requested_by"]):
            return None
    if status == "signature_recorded" and not out["evidence_ref"]:
        return None
    out["sent_externally"] = False
    out["legally_signed"] = False
    return out


def anchor_or_none(anchor):
    """Judged anchor dict or None; unknown keys dropped."""
    if type(anchor) is not dict:
        return None
    out = {}
    page = anchor.get("page")
    if page is not None:
        if type(page) is not int or not 1 <= page <= MAX_PAGE:
            return None
        out["page"] = page
    for key in ("start_offset", "end_offset"):
        value = anchor.get(key)
        if value is not None:
            if type(value) is not int or not 0 <= value <= MAX_OFFSET:
                return None
            out[key] = value
    if ("start_offset" in out and "end_offset" in out
            and out["end_offset"] < out["start_offset"]):
        return None
    quote = anchor.get("quote")
    if quote is not None:
        text = exact_text(quote, 500, multiline=True)
        if text is None:
            return None
        out["quote"] = text
    return out


def doc_comment_row_or_none(row):
    """Judged doc-comment stock row or None."""
    if type(row) is not dict:
        return None
    out = {}
    bounds = {"id": 128, "space_id": 128, "doc_id": 200,
              "author": 100, "resolved_by": 100, "created_at": 64}
    for field, limit in bounds.items():
        value = row.get(field)
        if field == "resolved_by" and (type(value) is str and value == ""):
            out[field] = ""
            continue
        text = exact_text(value, limit)
        if text is None:
            return None
        out[field] = text
    if row_id_or_none(out["id"]) is None:
        return None
    if space_id_or_none(out["space_id"]) is None:
        return None
    body = exact_text(row.get("body"), 4000, multiline=True)
    if body is None:
        return None
    out["body"] = body
    parent = row.get("parent_id")
    if parent is not None and row_id_or_none(parent) is None:
        return None
    out["parent_id"] = parent
    raw_anchor = row.get("anchor")
    if type(raw_anchor) is not str or len(raw_anchor) > 4096:
        return None
    try:
        parsed = json.loads(raw_anchor or "{}")
    except (ValueError, RecursionError):
        return None
    anchor = anchor_or_none(parsed)
    if anchor is None:
        return None
    # Stored anchor must already be the judged shape; extra
    # secret keys make the row invisible, not silently kept.
    if set(parsed) != set(anchor):
        return None
    out["anchor"] = anchor
    resolved = row.get("resolved")
    if type(resolved) is not int or resolved not in BINARY_FLAG_VALUES:
        return None
    out["resolved"] = resolved == 1
    return out
