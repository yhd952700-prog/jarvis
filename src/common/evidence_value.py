"""Evidence shape sole authority (evidence-check 20261226).

Covers evidence-chain source/claim/run shapes and scholarly
provider payload shapes. Trust-tier/guard/conflict judgement stays
in the TS evidence-chain core; deliverable identity stays in
deliverable_value. Garbage is never str()-ified into evidence: a
repr excerpt, a non-date fetched_at, or a NaN claim value must
never read as valid/supported evidence, and one legacy bad run
row never crashes the whole ledger read.

Claim-check 20261227: exact types only (evil subclass hooks never
run), stored run/claim/source/conflict rows are whitelist-judged
(extra secret keys never ride), source validity is recomputed
from shape (caller/tampered ``valid`` flags never trusted), and
stored claim/run status + counts must tally with the judged
facts or downgrade fail-closed.

Claim-check-b 20261227: shadow/invisible/consistency residue --
fullwidth/ZWSP vocab and field keys read the true value, split
secrets and noncharacter/filler/punct-only text never ride,
-0.0/fullwidth-digit values judge consistently, fake/future
stamps and reserved identities refuse, garbage prefixes do not
mask real rows (bounded scan), duplicate judged ids dedupe.
Shadow folding delegates to principal_names, split-secret and
shadow-field judgement delegate to audit_value; no second table.

Evidence-check-d 20261227: value-in-excerpt is boundary-judged
(100 inside 1000 never supports), ancient fetched stamps and
private/loopback source URLs never read valid, garbage URL/
stance/kind fail closed, Windows-alias file paths refuse,
same-value conflict groups and ghost source_ids never fabricate
a conflict, stamp consistency compares parsed instants (not
strings), shadow labels/duplicates fold to one identity, and
verdict indices/counts are exact ints (bool never rides).
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES
from src.common.policy_value import UTC_Z_SUFFIXES

from src.common.principal_names import RESERVED_SPACE_IDS

from src.common.principal_names import RESERVED_IDENTITY_PREFIXES

import math
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from src.common.policy_value import is_exact_int
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import finite_number_or_none
from src.common.policy_value import ABSOLUTE_PATH_PREFIXES
from src.common.policy_value import has_substance
from src.common.policy_value import has_control
from src.common.policy_value import SPACE_FAILURE_REASONS as REFUSAL_REASONS
from src.common.policy_value import clamped_int as _clamped_int
from src.common.failure_value import (  # noqa: E402
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)

MAX_ID = 128
MAX_SPACE = 256
MAX_TEXT = 1000
MAX_TOPIC = 200
MAX_QUESTION = 500
MAX_TITLE = 300
MAX_URL = 2048
MAX_EXCERPT = 2000
MAX_FIELD = 512
MAX_CLAIMS = 200
MAX_SOURCES = 50
MAX_ERRORS = 20
MAX_RUNS_SCAN = 10000
CLAIM_STATUSES = ("supported", "conflict", "not_found", "unverified")
TRUST_TIERS = ("primary", "authoritative", "secondary", "community",
               "unknown")
STANCES = ("supports", "contradicts", "neutral")
SOURCE_KINDS = ("web", "file", "screenshot")
_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")


_has_control = has_control  # sole authority (ci-other-cluster-a18)


def _unsafe_text(text: str) -> bool:
    from src.common.principal_names import _INVISIBLE_FILLERS

    prev = ""
    for ch in text:
        code = ord(ch)
        category = unicodedata.category(ch)
        if 0xD800 <= code <= 0xDFFF or 0xFDD0 <= code <= 0xFDEF \
                or (code & 0xFFFE) == 0xFFFE \
                or ch in _INVISIBLE_FILLERS or ch == "\u034f":
            return True
        if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
            if not prev or not unicodedata.category(prev).startswith("S"):
                return True
        elif category == "Cf" and ch not in JOINER_CHARS:
            return True
        elif category == "Cc" and ch not in "\n\t\r":
            return True
        prev = ch
    return False


_has_substance = has_substance  # sole authority (ci-other-cluster-a18)


def _split_secret(text: str) -> bool:
    from src.common.audit_value import _split_secret as judge
    from src.common.session_value import secret_shaped_text

    if judge(text):
        return True
    # Dot/underscore-split prefix spellings (``s.k.-<token>``,
    # ``sk_-<token>``) judge the same; benign ``node.js`` /
    # ``docs/guide: intro`` stay clean under the same scan.
    tokens = text.split()
    for i, token in enumerate(tokens):
        if len(token) > 512 or not any(
                sep in token for sep in "._|/:"):
            continue
        for n in (1, 2, 3, 4):
            if i + n > len(tokens):
                break
            joined = "".join(tokens[i:i + n])
            variants = (
                "".join(ch for ch in joined if ch not in "._|/:"),
                joined.replace("_", "-"),
                re.sub(r"^(.)-(.)-", r"\1\2-", joined),
            )
            if any(secret_shaped_text(v) for v in variants):
                return True
    return False


def _shadow_fields(row: Any, known) -> Optional[Dict[str, Any]]:
    from src.common.audit_value import _shadow_fields as judge

    return judge(row, known)


def _vocab(value: Any, allowed, default: str) -> str:
    if type(value) is not str or len(value) > 4096:
        return default
    from src.common.principal_names import shadow_fold_text

    folded = "".join(shadow_fold_text(value).split())
    return folded if folded in allowed else default


def _reserved_identity(text: str) -> bool:
    from src.common.principal_names import shadow_fold_text

    squashed = "".join(shadow_fold_text(text).split())
    return squashed.startswith(RESERVED_IDENTITY_PREFIXES) \
        or squashed in RESERVED_SPACE_IDS


def text_or_empty(value: Any, max_len: int = MAX_FIELD, *,
                  single_line: bool = False) -> str:
    if type(max_len) is not int:
        return ""
    if type(value) is not str or len(value) > 8192:
        return ""
    text = unicodedata.normalize("NFC", value)
    text = "".join(" " if unicodedata.category(ch) in ("Zs", "Zl", "Zp")
                   else ch for ch in text)
    text = str.strip(text)
    if single_line:
        text = re.sub(r"\s+", " ", text)
    if not text:
        return ""
    if _unsafe_text(text) or not _has_substance(text) \
            or _split_secret(text):
        return ""
    return text[:max_len]


def id_or_empty(value: Any) -> str:
    if type(value) is not str or len(value) > 4096:
        return ""
    text = unicodedata.normalize("NFKC", str.strip(value))
    if not text or len(text) > MAX_ID or not _TOKEN_RE.match(text) \
            or _reserved_identity(text) or _split_secret(text):
        return ""
    return text


def space_or_empty(value: Any) -> str:
    if type(value) is not str or len(value) > 4096:
        return ""
    text = unicodedata.normalize("NFKC", value)
    text = re.sub(r"\s+", " ", "".join(
        " " if unicodedata.category(ch) in ("Zs", "Zl", "Zp") else ch
        for ch in text)).strip()
    from src.common.audit_value import _shadow_spelling

    if not text or len(text) > MAX_SPACE or _unsafe_text(text) \
            or not _has_substance(text) or _reserved_identity(text) \
            or _shadow_spelling(text) or _split_secret(text):
        return ""
    return text


def stamp_or_empty(value: Any, *, fetched: bool = False,
                   modern: bool = False) -> str:
    """ISO date/datetime only; garbage/far-future fetch stamps are
    not evidence of when a source was fetched."""
    if type(value) is not str or len(value) > 4096:
        return ""
    text = unicodedata.normalize("NFKC", str.strip(value))
    if not text or len(text) > 64 or _has_control(text) \
            or _unsafe_text(text):
        return ""
    candidate = text[:-1] + "+00:00" if text.endswith(UTC_Z_SUFFIXES) else text
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed > datetime.now(timezone.utc) + timedelta(days=1):
        return ""
    if (modern or fetched) and parsed.year < 1970:
        return ""
    return text


def _stamp_dt(value: Any) -> Optional[datetime]:
    """Parsed instant of a judged stamp, for consistency checks."""
    text = stamp_or_empty(value)
    if not text:
        return None
    candidate = text[:-1] + "+00:00" if text.endswith(UTC_Z_SUFFIXES) \
        else text
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def claim_value_or_none(value: Any) -> Optional[str]:
    if value is None or type(value) is bool:
        return None
    if type(value) is int:
        return str(value) if abs(value) <= 2**63 - 1 else None
    if type(value) is float:
        if not math.isfinite(value) or abs(value) > 1e15:
            return None
        return repr(value + 0.0)
    if type(value) is str:
        text = text_or_empty(
            unicodedata.normalize("NFKC", value), 200, single_line=True)
        return text or None
    return None


def norm_claim_text(value: Any) -> str:
    """Value/excerpt comparison normal form (sole authority)."""
    judged = claim_value_or_none(value)
    if judged is None:
        judged = value if type(value) is str else ""
    judged = unicodedata.normalize("NFKC", judged)
    return re.sub(r"\s+", "", judged).strip().casefold().replace(",", "")


def value_in_excerpt(value: Any, excerpt: Any) -> bool:
    """Boundary-judged verbatim value presence (sole authority).

    A plain substring read ``100`` inside ``1000`` (and ``cat``
    inside ``category``) as supported evidence. An occurrence
    whose ASCII alphanumeric edge touches another alphanumeric
    (or a sign/decimal point before a number) is a different
    value, never this one; CJK edges keep substring reading.
    """

    def _norm(item: Any) -> str:
        judged = claim_value_or_none(item)
        if judged is None:
            judged = item if type(item) is str else ""
        text = unicodedata.normalize("NFKC", judged).casefold()
        text = re.sub(r"(?<=\d)[,\s](?=\d)", "", text)
        return re.sub(r"\s+", " ", text).strip()

    needle = _norm(value)
    haystack = _norm(excerpt)
    if not needle or not haystack:
        return False
    start = 0
    while True:
        index = haystack.find(needle, start)
        if index < 0:
            return False
        before = haystack[index - 1] if index else ""
        after_index = index + len(needle)
        after = haystack[after_index] if after_index < len(haystack) \
            else ""

        def _edge_bad(edge: str, neighbour: str, sign: bool) -> bool:
            if not neighbour or not edge.isascii() \
                    or not edge.isalnum():
                return False
            if neighbour.isascii() and neighbour.isalnum():
                return True
            return sign and edge.isdigit() and neighbour in "+-."
        if not _edge_bad(needle[0], before, True) \
                and not _edge_bad(needle[-1], after, False):
            return True
        start = index + 1


def dict_rows(value: Any, cap: int) -> List[Dict[str, Any]]:
    """Exact dict rows, bounded scan past cheap garbage rows."""
    if type(value) not in (list, tuple):
        return []
    out = []
    for row in value[:10000]:
        if type(row) is dict:
            out.append(dict(row))
            if len(out) >= cap:
                break
    return out


def _scan_rows(value: Any) -> List[Dict[str, Any]]:
    if type(value) not in (list, tuple):
        return []
    return [row for row in value[:10000] if type(row) is dict]


def provider_errors_or_empty(value: Any) -> List[str]:
    if type(value) not in (list, tuple):
        return []
    out, seen = [], set()
    for item in value[:1000]:
        text = text_or_empty(item, 200, single_line=True)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
            if len(out) >= MAX_ERRORS:
                break
    return out


bounded_int = _clamped_int  # sole authority (ci-other-cluster-b13)


def timeout_or_default(value: Any, default: float = 12.0) -> float:
    number = finite_number_or_none(value)
    if number is None:
        return default
    return max(0.2, min(number, 120.0))


def valid_http_url(value: Any) -> bool:
    """URL judgement delegates to url_parse sole authority."""
    url = text_or_empty(value, MAX_URL, single_line=True)
    if not url:
        return False
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(url, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        return False
    if parsed.has_userinfo:
        return False
    # A loopback/private/metadata source is not public evidence
    # (host classification delegates to discovery sole authority;
    # DNS resolution stays net_guard's judgement at fetch time).
    from src.common.discovery_value import host_class_or_none

    return host_class_or_none(url) == "public"


def safe_file_path_or_empty(value: Any) -> str:
    """Relative evidence file path only: no absolute/drive/
    backslash/traversal/empty segment ever reads as evidence."""
    raw_text = text_or_empty(value, 1024, single_line=True)
    if any(ch in raw_text for ch in "／＼"):
        return ""
    text = unicodedata.normalize("NFKC", raw_text)
    if not text or "\\" in text or text.startswith(ABSOLUTE_PATH_PREFIXES) \
            or re.match(r"^[A-Za-z]:", text):
        return ""
    from src.common.audit_value import _shadow_spelling
    from src.common.path_value import alias_component_or_none

    parts = text.split("/")
    if any(part in EMPTY_DOT_SEGMENTS
           or alias_component_or_none(part) is None
           or not _has_substance(part) or _shadow_spelling(part)
           for part in parts):
        return ""
    return text


def source_valid(source: Dict[str, Any]) -> bool:
    """Recompute validity from judged shape; stored/caller
    ``valid`` flags are never trusted."""
    if type(source) is not dict:
        return False
    if not text_or_empty(dict.get(source, "excerpt"), MAX_EXCERPT):
        return False
    if not stamp_or_empty(dict.get(source, "fetched_at"), fetched=True):
        return False
    kind = _vocab(dict.get(source, "kind"), SOURCE_KINDS, "")
    if kind not in SOURCE_KINDS:
        return False
    if kind == "file":
        return bool(safe_file_path_or_empty(
            dict.get(source, "file_path")))
    if kind == "screenshot":
        return valid_http_url(dict.get(source, "screenshot_url"))
    return valid_http_url(dict.get(source, "url"))


def source_row_or_none(row: Any) -> Optional[Dict[str, Any]]:
    """Whitelist-judge one stored source row; extra keys dropped,
    validity recomputed."""
    row = _shadow_fields(row, (
        "source_id", "title", "url", "publisher", "excerpt",
        "fetched_at", "published_at", "trust_tier", "stance",
        "kind", "file_path", "file_version", "sha256",
        "screenshot_url", "provider", "extract_method"))
    if row is None:
        return None
    raw_kind = dict.get(row, "kind")
    kind = _vocab(raw_kind, SOURCE_KINDS,
                  "web" if raw_kind in (None, "") else "")
    tier = _vocab(dict.get(row, "trust_tier"), TRUST_TIERS, "unknown")
    raw_stance = dict.get(row, "stance")
    # Present-but-garbage stance fails closed as contradicting:
    # reading it neutral counted it as supporting evidence.
    stance = _vocab(raw_stance, STANCES,
                    "neutral" if raw_stance in (None, "")
                    else "contradicts")
    sha = unicodedata.normalize(
        "NFKC", text_or_empty(dict.get(row, "sha256"), 128,
                              single_line=True)).lower()
    screenshot = text_or_empty(dict.get(row, "screenshot_url"),
                               MAX_URL, single_line=True)
    from src.common.audit_value import _shadow_spelling

    def _label(value: Any, limit: int) -> str:
        text = unicodedata.normalize("NFKC", text_or_empty(
            value, limit, single_line=True))
        return "" if _shadow_spelling(text) else text

    url = text_or_empty(dict.get(row, "url"), MAX_URL,
                        single_line=True)
    judged = {
        "source_id": id_or_empty(dict.get(row, "source_id")),
        "title": _label(dict.get(row, "title"), MAX_TITLE),
        "url": url if valid_http_url(url) else "",
        "publisher": _label(dict.get(row, "publisher"), 200),
        "excerpt": text_or_empty(dict.get(row, "excerpt"), MAX_EXCERPT),
        "fetched_at": stamp_or_empty(dict.get(row, "fetched_at"),
                                     fetched=True),
        "published_at": stamp_or_empty(dict.get(row, "published_at")),
        "trust_tier": tier,
        "stance": stance,
        "kind": kind,
        "file_path": safe_file_path_or_empty(
            dict.get(row, "file_path")),
        "file_version": text_or_empty(dict.get(row, "file_version"),
                                      256, single_line=True),
        "sha256": sha if _SHA_RE.match(sha) else "",
        "screenshot_url": screenshot if valid_http_url(screenshot)
        else "",
        "provider": _label(dict.get(row, "provider"), 128),
        "extract_method": _label(dict.get(row, "extract_method"), 128),
    }
    fetched_dt = _stamp_dt(judged["fetched_at"])
    published_dt = _stamp_dt(judged["published_at"])
    if fetched_dt and published_dt \
            and published_dt > fetched_dt + timedelta(days=1):
        judged["published_at"] = ""
    judged["valid"] = source_valid(judged)
    return judged


def _judged_sources(value: Any) -> List[Dict[str, Any]]:
    out, seen = [], set()
    for raw in _scan_rows(value):
        judged = source_row_or_none(raw)
        if judged is None or not (judged["excerpt"] or judged["url"]
                                  or judged["file_path"]
                                  or judged["screenshot_url"]):
            continue
        key = (judged["source_id"] or judged["url"]
               or judged["file_path"] or judged["screenshot_url"],
               norm_claim_text(judged["excerpt"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(judged)
        if len(out) >= MAX_SOURCES:
            break
    return out


def _claim_status_consistent(claim: Dict[str, Any]) -> str:
    status = claim["status"]
    valid = [s for s in claim["sources"]
             if s["valid"] is True and s["stance"] != "contradicts"]
    if status in ("supported", "conflict") and not valid:
        return "not_found"
    if status == "supported" and claim["value"]:
        if not any(value_in_excerpt(claim["value"], s["excerpt"])
                   for s in valid):
            return "not_found"
    return status


def _conflict_rows(value: Any, claims: List[Dict[str, Any]]
                   ) -> List[Dict[str, Any]]:
    """Whitelist conflict groups referencing judged claims only."""
    by_id = {c["claim_id"]: c for c in claims if c["claim_id"]}
    out, seen_topics = [], set()
    for raw_group in _scan_rows(value):
        group = _shadow_fields(raw_group, ("topic", "values"))
        if group is None:
            continue
        topic = unicodedata.normalize("NFKC", text_or_empty(
            dict.get(group, "topic"), MAX_TOPIC, single_line=True))
        if not topic or topic in seen_topics:
            continue
        entries = []
        for raw_entry in _scan_rows(dict.get(group, "values")):
            entry = _shadow_fields(raw_entry, (
                "value", "claim_ids", "source_ids", "sources"))
            if entry is None:
                continue
            claim_ids = [i for i in (
                id_or_empty(x) for x in
                (dict.get(entry, "claim_ids")
                 if type(dict.get(entry, "claim_ids")) in (list, tuple)
                 else [])[:10000]) if i in by_id]
            claim_ids = list(dict.fromkeys(claim_ids))[:MAX_CLAIMS]
            if not claim_ids:
                continue
            sources = _judged_sources(dict.get(entry, "sources"))
            known_sources = {s["source_id"] for s in sources}
            for cid in claim_ids:
                known_sources.update(
                    s["source_id"] for s in by_id[cid]["sources"])
            source_ids = [i for i in (
                id_or_empty(x) for x in
                (dict.get(entry, "source_ids")
                 if type(dict.get(entry, "source_ids")) in (list, tuple)
                 else [])[:10000]) if i and i in known_sources]
            source_ids = list(dict.fromkeys(source_ids))[:MAX_SOURCES]
            value = claim_value_or_none(dict.get(entry, "value"))
            if value is None:
                continue
            for existing in entries:
                if norm_claim_text(existing["value"]) \
                        == norm_claim_text(value):
                    existing["claim_ids"] = list(dict.fromkeys(
                        existing["claim_ids"] + claim_ids))
                    existing["source_ids"] = list(dict.fromkeys(
                        existing["source_ids"] + source_ids)
                    )[:MAX_SOURCES]
                    break
            else:
                entries.append({
                    "value": value,
                    "claim_ids": claim_ids,
                    "source_ids": source_ids,
                    "sources": sources,
                })
        if len(entries) >= 2:
            seen_topics.add(topic)
            out.append({"topic": topic, "status": "conflict",
                        "values": entries})
            if len(out) >= MAX_CLAIMS:
                break
    return out


def run_row_or_none(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one stored run row for reading; bad rows are skipped,
    never rewritten, and never crash list/latest/status. Extra
    keys never ride; status/counts tally with judged facts."""
    row = _shadow_fields(row, (
        "run_id", "space_id", "task_id", "session_id", "question",
        "status", "not_found_reason", "claims", "conflicts",
        "provider_errors", "created_at", "checked_at"))
    if row is None:
        return None
    run_id = id_or_empty(dict.get(row, "run_id"))
    space = space_or_empty(dict.get(row, "space_id"))
    if not run_id or not space:
        return None
    claims, seen_claims, seen_claim_rows = [], set(), set()
    for raw_claim in _scan_rows(dict.get(row, "claims")):
        claim = _shadow_fields(raw_claim, (
            "claim_id", "text", "topic", "value", "status",
            "guard_note", "sources"))
        if claim is None:
            continue
        sources = _judged_sources(dict.get(claim, "sources"))
        judged = {
            "claim_id": id_or_empty(dict.get(claim, "claim_id")),
            "text": text_or_empty(dict.get(claim, "text"), MAX_TEXT),
            "topic": unicodedata.normalize("NFKC", text_or_empty(
                dict.get(claim, "topic"), MAX_TOPIC, single_line=True)),
            "value": claim_value_or_none(dict.get(claim, "value")),
            "status": _vocab(dict.get(claim, "status"),
                             CLAIM_STATUSES, "unverified"),
            "guard_note": text_or_empty(dict.get(claim, "guard_note"),
                                        500),
            "sources": sources,
        }
        if not (judged["claim_id"] or judged["text"]
                or judged["topic"] or judged["value"] or sources):
            continue
        if judged["claim_id"]:
            if judged["claim_id"] in seen_claims:
                continue
            seen_claims.add(judged["claim_id"])
        row_key = (norm_claim_text(judged["topic"]),
                   norm_claim_text(judged["text"]),
                   norm_claim_text(judged["value"] or ""))
        if row_key[1] and row_key in seen_claim_rows:
            continue
        seen_claim_rows.add(row_key)
        judged["status"] = _claim_status_consistent(judged)
        claims.append(judged)
        if len(claims) >= MAX_CLAIMS:
            break
    conflicts = _conflict_rows(dict.get(row, "conflicts"), claims)
    grouped = {cid for g in conflicts for e in g["values"]
               for cid in e["claim_ids"]}
    for claim in claims:
        if claim["status"] == "conflict" \
                and claim["claim_id"] not in grouped:
            claim["status"] = "unverified"
        elif claim["status"] == "supported" \
                and claim["claim_id"] in grouped:
            claim["status"] = "conflict"
    counts = {s: sum(1 for c in claims if c["status"] == s)
              for s in CLAIM_STATUSES}
    stored_status = _vocab(dict.get(row, "status"),
                           CLAIM_STATUSES, "")
    if not stored_status:
        # Garbage stored status reads unverified, never a
        # fabricated tally status.
        status = "unverified"
    elif conflicts:
        status = "conflict"
    elif claims and counts["supported"] == len(claims):
        status = "supported"
    elif not claims or counts["supported"] == 0:
        status = "not_found"
    else:
        status = "unverified"
    created = stamp_or_empty(dict.get(row, "created_at"), modern=True)
    checked = stamp_or_empty(dict.get(row, "checked_at"), modern=True)
    created_dt, checked_dt = _stamp_dt(created), _stamp_dt(checked)
    if created_dt and checked_dt and checked_dt < created_dt:
        checked = ""
    return {
        "run_id": run_id,
        "space_id": space,
        "task_id": id_or_empty(dict.get(row, "task_id")),
        "session_id": id_or_empty(dict.get(row, "session_id")),
        "question": text_or_empty(dict.get(row, "question"),
                                  MAX_QUESTION),
        "status": status,
        "not_found_reason": "" if status == "supported" else
        text_or_empty(dict.get(row, "not_found_reason"), 500),
        "claims": claims,
        "conflicts": conflicts,
        "counts": counts,
        "provider_errors": provider_errors_or_empty(
            dict.get(row, "provider_errors")),
        "created_at": created,
        "checked_at": checked,
    }


def clean_runs(value: Any) -> List[Dict[str, Any]]:
    if type(value) is not list:
        return []
    out, seen = [], set()
    for row in value[:MAX_RUNS_SCAN]:
        cleaned = run_row_or_none(row)
        if cleaned is None or cleaned["run_id"] in seen:
            continue
        seen.add(cleaned["run_id"])
        out.append(cleaned)
    return out


# --- dual-engine adapter judgement (evidence-check 20261227) ---
# Envelope/method/params/error shapes delegate to failure_value
# (sole authority there); only evidence facts/verdict shapes
# live here. A tampered verdict must never read as supported
# evidence: exact TS shape, consistent with the staged facts.


TIERS = ("authoritative", "primary", "secondary", "community",
         "unknown")
GUARD_KINDS = ("", "no_valid_evidence", "value_not_in_excerpt")
_RUN_REASONS = {
    "conflict": "多源数值冲突，已并排标记，未擅自裁决",
    "supported": "",
    "not_found": "查不到可验证证据（insufficient），不编造结论",
    "unverified": "部分结论证据不足，见各条 guard_note",
}


def evidence_envelope_space(value: Any) -> str:
    return failure_space_or_none(value) or "global_legacy"


def evidence_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def evidence_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    return failure_params_or_none(
        value, max_depth=12, max_items=100000)


def evidence_error_parts(error: Any) -> Dict[str, Any]:
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "evidence chain core refused"
    if parts["reason"] not in REFUSAL_REASONS:
        parts["reason"] = None
    return parts


def _exact_text(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str or len(value) > 8192:
        return None
    text = unicodedata.normalize("NFKC", value)
    text = re.sub(r"\s+", " ", "".join(
        " " if unicodedata.category(ch) in ("Zs", "Zl", "Zp") else ch
        for ch in text)).strip()
    if len(text) > limit or _unsafe_text(text) \
            or (text and not _has_substance(text)) \
            or _split_secret(text):
        return None
    return text


def _exact_keys(value: Any, known) -> bool:
    return type(value) is dict and all(
        type(key) is str for key in dict.keys(value)) \
        and set(dict.keys(value)) == set(known)


def evidence_facts_or_none(sources: Any, claims: Any):
    """Judged (sources, claims) facts or None; garbage rejects."""
    if type(sources) is not list or len(sources) > 10000 \
            or type(claims) is not list or len(claims) > 10000:
        return None
    judged_sources = []
    for source in sources:
        if not _exact_keys(source, ("host", "provider")):
            return None
        host = _exact_text(dict.get(source, "host"), 512)
        provider = _exact_text(dict.get(source, "provider"), 128)
        if host is None or provider is None:
            return None
        judged_sources.append({"host": host, "provider": provider})
    judged_claims = []
    for claim in claims:
        if not _exact_keys(claim, ("topic", "value", "sources")):
            return None
        topic = _exact_text(dict.get(claim, "topic"), MAX_TOPIC)
        value = _exact_text(dict.get(claim, "value"), 1000)
        rows = dict.get(claim, "sources")
        if topic is None or value is None or type(rows) is not list \
                or len(rows) > 1000:
            return None
        judged_rows = []
        for row in rows:
            if not _exact_keys(row, (
                    "valid", "stance", "excerpt_contains_value")):
                return None
            valid = dict.get(row, "valid")
            stance = _vocab(dict.get(row, "stance"), STANCES, "")
            contains = dict.get(row, "excerpt_contains_value")
            if type(valid) is not bool or not stance \
                    or type(contains) is not bool:
                return None
            judged_rows.append({
                "valid": valid, "stance": stance,
                "excerpt_contains_value": contains})
        judged_claims.append({"topic": topic, "value": value,
                              "sources": judged_rows})
    return judged_sources, judged_claims


_exact_int = is_exact_int  # sole authority (ci-other-cluster-a18)


def evidence_verdict_or_none(verdict: Any, sources: Any,
                             claims: Any, topics: Any,
                             values: Any) -> Optional[Dict[str, Any]]:
    """Exact TS verdict shape consistent with staged facts."""
    if not _exact_keys(verdict, (
            "tiers", "claims", "conflicts", "counts",
            "run_status", "run_reason")):
        return None
    tiers = dict.get(verdict, "tiers")
    if type(tiers) is not list or len(tiers) != len(sources) \
            or any(type(tier) is not str or tier not in TIERS
                   for tier in tiers):
        return None
    rows = dict.get(verdict, "claims")
    if type(rows) is not list or len(rows) != len(claims):
        return None
    statuses = []
    for claim, row in zip(claims, rows):
        if not _exact_keys(row, (
                "status", "guard_kind", "valid_source_indices")):
            return None
        status = dict.get(row, "status")
        guard = dict.get(row, "guard_kind")
        indices = dict.get(row, "valid_source_indices")
        valid = [i for i, s in enumerate(claim["sources"])
                 if s["valid"] is True and s["stance"] != "contradicts"]
        if type(status) is not str or status not in CLAIM_STATUSES \
                or type(guard) is not str or guard not in GUARD_KINDS \
                or type(indices) is not list \
                or any(not _exact_int(i) for i in indices) \
                or indices != valid:
            return None
        if not valid:
            expected = ("not_found", "no_valid_evidence")
        elif claim["value"] and not any(
                claim["sources"][i]["excerpt_contains_value"] is True
                for i in valid):
            expected = ("not_found", "value_not_in_excerpt")
        else:
            expected = None
        if expected is not None:
            if (status, guard) != expected:
                return None
        elif status not in ("supported", "conflict") or guard != "":
            return None
        statuses.append(status)
    groups = dict.get(verdict, "conflicts")
    if type(groups) is not list:
        return None
    conflicted = []
    seen_topics = set()
    for group in groups:
        if not _exact_keys(group, ("topic_code", "values")):
            return None
        topic_code = dict.get(group, "topic_code")
        entries = dict.get(group, "values")
        if not _exact_int(topic_code) \
                or not 0 <= topic_code < len(topics) \
                or topic_code in seen_topics \
                or type(entries) is not list or len(entries) < 2:
            return None
        seen_topics.add(topic_code)
        seen_values = set()
        for entry in entries:
            if not _exact_keys(entry, ("value_code", "claim_indices")):
                return None
            value_code = dict.get(entry, "value_code")
            indices = dict.get(entry, "claim_indices")
            if not _exact_int(value_code) \
                    or not 0 <= value_code < len(values) \
                    or value_code in seen_values \
                    or type(indices) is not list or not indices \
                    or any(not _exact_int(i)
                           or not 0 <= i < len(claims)
                           for i in indices) \
                    or indices != sorted(set(indices)):
                return None
            seen_values.add(value_code)
            for i in indices:
                if claims[i]["topic"] != topics[topic_code] \
                        or claims[i]["value"] != values[value_code] \
                        or statuses[i] != "conflict":
                    return None
                conflicted.append(i)
    if sorted(conflicted) != [
            i for i, s in enumerate(statuses)
            if s == "conflict"] \
            or len(conflicted) != len(set(conflicted)):
        return None
    counts = dict.get(verdict, "counts")
    if not _exact_keys(counts, CLAIM_STATUSES) \
            or any(not _exact_int(dict.get(counts, s))
                   or dict.get(counts, s) != statuses.count(s)
                   for s in CLAIM_STATUSES):
        return None
    if groups:
        run_status = "conflict"
    elif claims and counts["supported"] == len(claims):
        run_status = "supported"
    elif not claims or counts["supported"] == 0:
        run_status = "not_found"
    else:
        run_status = "unverified"
    if dict.get(verdict, "run_status") != run_status \
            or dict.get(verdict, "run_reason") != _RUN_REASONS[run_status]:
        return None
    return verdict
