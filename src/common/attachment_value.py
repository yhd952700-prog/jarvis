"""Attachment judgement (attachment-check 2026-12-27).

Single authority for attachment shapes entering chat history
and the mailbox.  Before this, the chat gateway trusted the
client-supplied attachment name/size verbatim (despite the
documented disk-measured backfill): a newline/5000-char name
and a fake/negative/bool size rode into the stored turn, and
container shapes crashed raw.  The email-meta face str()-ified
container filename/mime reprs (secret included) into the
mailbox, staged unbounded attachment lists, re-raised raw
probe errors, and applied the TS verdict backfill unjudged
(index -1 wrapped to another attachment, garbage
mime_source/filename_take crashed, astronomical/negative
sizes rode verbatim).

Judgement here is exact-type and bounded; hooks never run.
The TS core still owns selection/truncation/mime priority --
its verdict is accepted only when it exactly matches the
staged facts.
"""
from __future__ import annotations

from src.common.policy_value import EMPTY_OR_DOT_SEGMENTS, WINDOWS_RESERVED_STEMS_LOWER, DOT_SEGMENTS
from src.common.policy_value import CONTROL_FORMAT_CATEGORIES

import unicodedata
from typing import Any, Dict, List, Optional

CHAT_ATTACHMENTS_MAX = 10
CHAT_ATTACHMENT_PATH_MAX_CHARS = 1024
CHAT_ATTACHMENT_NAME_MAX_CHARS = 255
EMAIL_ATTACHMENTS_MAX = 100
EMAIL_FILENAME_MAX_CHARS = 100_000
EMAIL_FILENAME_TAKE = 200
EMAIL_MIME_MAX_CHARS = 255
ATTACHMENT_SIZE_MAX = 2 ** 63 - 1


def _exact_text(value: Any, max_chars: int) -> Optional[str]:
    """Exact str, bounded, no controls/surrogates/format chars."""
    if type(value) is not str or len(value) > max_chars:
        return None
    for char in value:
        code = ord(char)
        if code < 32 or code == 127 or 0xD800 <= code <= 0xDFFF:
            return None
        # Chat check f: PUA is an invisible filename spelling.
        if unicodedata.category(char) in (
                "Cf", "Cc", "Zl", "Zp", "Co"):
            return None
        # Chat check e: noncharacters/CGJ are invisible in a
        # filename and split one visual path into two.
        if 0xFDD0 <= code <= 0xFDEF or (code & 0xFFFE) == 0xFFFE \
                or code == 0x034F:
            return None
    return value


_WINDOWS_RESERVED = WINDOWS_RESERVED_STEMS_LOWER


def _reserved_segment(segment: str) -> bool:
    # ADS (file.txt:stream) and Windows device stems (CON.txt,
    # dir/CON) never store: on Windows they alias a device or
    # a hidden stream, not the displayed file.
    if ":" in segment:
        return True
    stem = segment.split(".", 1)[0].strip().casefold()
    stem = "".join(
        {"¹": "1", "²": "2", "³": "3"}.get(c, c)
        for c in stem)
    return stem in _WINDOWS_RESERVED


def _secret_shaped(text: str) -> bool:
    from .redaction import contains_secret

    return contains_secret(text)


def attachment_path_or_none(value: Any) -> Optional[str]:
    # Residual b: the logical path itself is judged here, not
    # only downstream -- traversal/absolute/drive shapes and
    # secret-shaped segments never enter chat history.
    path = _exact_text(value, CHAT_ATTACHMENT_PATH_MAX_CHARS)
    if path is None or not path.strip() or path != path.strip():
        return None
    logical = path.replace("\\", "/")
    if logical.startswith("/") or (
            len(logical) >= 2 and logical[1] == ":"):
        return None
    parts = logical.split("/")
    # "."/empty segments are normalised downstream (gateway and
    # stored-row read face); ".." never is.
    if ".." in parts or not any(part not in EMPTY_OR_DOT_SEGMENTS for part in parts):
        return None
    if any(_reserved_segment(part) for part in parts
           if part not in EMPTY_OR_DOT_SEGMENTS):
        return None
    # Chat check f: percent-encoded traversal/separator
    # (``%2e%2e/`` / ``a%2fb``) and trailing-dot segments
    # (``dir./`` / ``a.txt.`` -- Windows strips the dot, a
    # second spelling of the same file) rode stored paths.
    from .grant_value import _encoded_shadow
    if _encoded_shadow(path):
        return None
    if any(part.endswith(".") for part in parts
           if part not in EMPTY_OR_DOT_SEGMENTS):
        return None
    if _secret_shaped(path):
        return None
    return path


def attachment_name_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    name = _exact_text(value, CHAT_ATTACHMENT_NAME_MAX_CHARS)
    if name is None or not name.strip() or name != name.strip():
        return None
    if name in DOT_SEGMENTS or "/" in name or "\\" in name:
        return None
    if _reserved_segment(name) or name.endswith("."):
        return None
    from .grant_value import _encoded_shadow
    if _encoded_shadow(name):
        return None
    if _secret_shaped(name):
        return None
    return name


def chat_attachment_paths(value: Any) -> Optional[List[str]]:
    """Judged chat attachment paths; None refuses the batch.

    Only the path is taken from the client -- name/size are
    disk-measured by the gateway, never client-supplied.
    """
    if value is None:
        return []
    if type(value) not in (list, tuple):
        return None
    if len(value) > CHAT_ATTACHMENTS_MAX:
        return None
    paths: List[str] = []
    for item in value:
        try:
            raw = {k: v for k, v in dict.items(item)
                   if type(k) is str}.get("path") \
                if type(item) is dict \
                else getattr(item, "path", None)
        except Exception:  # noqa: BLE001 - evil property hook
            return None
        path = attachment_path_or_none(raw)
        if path is None or path.casefold() in {
                seen.casefold() for seen in paths}:
            return None
        paths.append(path)
    return paths


def attachment_display_name(basename: Any) -> str:
    """Disk basename as a safe stored display name."""
    if type(basename) is not str:
        return "attachment"
    clean = "".join(
        char for char in basename
        if ord(char) >= 32 and ord(char) != 127
        and not 0xD800 <= ord(char) <= 0xDFFF
        and unicodedata.category(char) not in CONTROL_FORMAT_CATEGORIES)
    clean = clean.strip()[:CHAT_ATTACHMENT_NAME_MAX_CHARS].strip()
    if not clean or clean in DOT_SEGMENTS or _secret_shaped(clean):
        return "attachment"
    return clean


def email_attachment_facts(message: Any) -> Dict[str, Any]:
    """Stage email attachment facts for the TS core.

    Returns message_error/attachments_error/items for IPC plus
    the local refill rows (filename/mime never enter IPC).
    Garbage shapes read as unselected, never str()-ified.
    """
    facts: Dict[str, Any] = {
        "message_error": False, "attachments_error": False,
        "items": [], "refill": [],
    }
    if type(message) is not dict:
        facts["message_error"] = True
        return facts
    attachments = message.get("attachments")
    if attachments is None:
        attachments = []
    if type(attachments) not in (list, tuple):
        facts["attachments_error"] = True
        return facts
    for att in list(attachments)[:EMAIL_ATTACHMENTS_MAX]:
        row: Dict[str, Any] = {
            "is_dict": type(att) is dict,
            "filename_truthy": False, "error": None,
            "filename_len": 0, "mime_truthy": False,
            "mime_type_truthy": False, "size_truthy": False,
            "size": "0",
        }
        fill = {"filename": "", "mime": "", "mime_type": ""}
        if row["is_dict"]:
            filename = _exact_text(att.get("filename"),
                                   EMAIL_FILENAME_MAX_CHARS)
            if filename and _secret_shaped(filename):
                filename = None
            if filename:
                row["filename_truthy"] = True
                row["filename_len"] = len(filename)
                fill["filename"] = filename[:EMAIL_FILENAME_TAKE]
                mime = _exact_text(att.get("mime"),
                                   EMAIL_MIME_MAX_CHARS)
                if mime:
                    row["mime_truthy"] = True
                    fill["mime"] = mime
                else:
                    mime_type = _exact_text(
                        att.get("mimeType"), EMAIL_MIME_MAX_CHARS)
                    if mime_type:
                        row["mime_type_truthy"] = True
                        fill["mime_type"] = mime_type
                size = att.get("size")
                if type(size) is int and 0 <= size <= ATTACHMENT_SIZE_MAX:
                    row["size_truthy"] = size != 0
                    row["size"] = str(size)
        facts["items"].append(row)
        facts["refill"].append(fill)
    return facts


def _expected_email_verdict(facts: Dict[str, Any]) -> Dict[str, Any]:
    """The only verdict the TS core may return for these facts."""
    if facts["message_error"]:
        return {"error_source": "message_get", "selected": []}
    if facts["attachments_error"]:
        return {"error_source": "attachments_iter", "selected": []}
    selected: List[Dict[str, Any]] = []
    for index, item in enumerate(facts["items"]):
        if item["error"] is not None:
            return {"error_source": f"item:{index}:{item['error']}",
                    "selected": selected}
        if not item["is_dict"] or not item["filename_truthy"]:
            continue
        selected.append({
            "index": index,
            "filename_take": min(item["filename_len"],
                                 EMAIL_FILENAME_TAKE),
            "mime_source": ("mime" if item["mime_truthy"]
                            else "mime_type" if item["mime_type_truthy"]
                            else "empty"),
            "size": item["size"],
        })
    return {"error_source": None, "selected": selected}


def judged_email_verdict(verdict: Any,
                         facts: Dict[str, Any]) -> Dict[str, Any]:
    """Accept only the exact verdict for the staged facts."""
    expected = _expected_email_verdict(facts)
    # Exact shapes first: an evil __eq__ value must never be
    # able to claim equality with the expected verdict.
    exact = type(verdict) is dict \
        and set(dict.keys(verdict)) == {"error_source", "selected"} \
        and (dict.get(verdict, "error_source") is None
             or type(dict.get(verdict, "error_source")) is str) \
        and type(dict.get(verdict, "selected")) is list \
        and all(
            type(row) is dict
            and set(dict.keys(row)) == {
                "index", "filename_take", "mime_source", "size"}
            and type(dict.get(row, "index")) is int
            and type(dict.get(row, "filename_take")) is int
            and type(dict.get(row, "mime_source")) is str
            and type(dict.get(row, "size")) is str
            for row in dict.get(verdict, "selected"))
    if not exact or verdict != expected:
        raise TypeError("email attachment verdict contract mismatch")
    return verdict
