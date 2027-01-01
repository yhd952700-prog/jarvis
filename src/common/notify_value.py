"""Notification judgement (notify check 2026-12-26).

Single authority for the notification centre (a2a notices) and
Web Push faces that had no judgement of their own.  Text safety
itself stays with ``draft_value`` (single-line label / multiline
body, control/format/surrogate refusal); this module adds the
notification caps and canonical-shape reads:

- Notice title/body/owner/bot_id were ``str()``-ified unbounded:
  a list title landed as its repr, a newline title rode into
  every surface, a list owner became a repr identity nobody
  owns.  Now judged and refused, never truncated into shape.
- Stored ``acked`` was read by truthiness, so ``"false"`` hid a
  notice as read.  Only canonical ``True`` is acked; anything
  else reads unacked (visible, fail-open to the owner).
- Web Push ``enabled`` was ``bool()``-read, so a stored
  ``"false"`` turned push ON.  Only canonical ``True`` enables.
- Subscription keys were ``str()``-ified unbounded (a list key
  stored as repr, spaces accepted); keys are base64url of fixed
  sizes and are judged as such.
- Push payload title/body/url/tag rode verbatim: a list title
  was sent, an external ``url`` became the notification-click
  target.  Title/body are bounded text; ``url`` is same-origin
  path only; oversized/garbage extras are dropped, not sent.
- Push check 2026-12-26: the VAPID ``sub`` env value rode
  verbatim (``mailto:`` alone, embedded newlines), stored
  subscription rows missing an endpoint crashed the whole
  send, duplicate rows sent twice, and push identity
  (kind/item_id/account) was ``str()``-ified into repr
  identities that burned the once-ever dedupe slot.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_IDS

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS, CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import EMPTY_OR_ROOT_URL_PATHS

import re
import unicodedata
from typing import Any, Optional

from src.common.draft_value import draft_body_or_none, draft_label_or_none
from src.common.principal_names import RESERVED_IDENTITY_PREFIXES as _RESERVED_PREFIXES
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_notify_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_notify_method = _failure_method_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_notify_params = _failure_params_judged

NOTICE_TITLE_MAX = 500
NOTICE_BODY_MAX = 5000
NOTICE_OWNER_MAX = 200
NOTICE_ID_MAX = 128
#: Stored notices are capped; acked oldest drop first.
NOTICE_STORE_MAX = 1000

PUSH_TITLE_MAX = 200
PUSH_BODY_MAX = 1000
PUSH_TAG_MAX = 128
PUSH_URL_MAX = 512
#: Per-account browser subscriptions (a few devices, generous).
PUSH_SUBSCRIPTIONS_PER_ACCOUNT_MAX = 20

_B64URL = re.compile(r"^[A-Za-z0-9_-]+={0,2}$")


def _secret_shaped(text: str) -> bool:
    """Secret shape incl. separator-split spellings.

    ``sk- <token>`` / ``sk-|<token>`` / ``s.k.-<token>`` rode
    title/body/outward text past the exact scan
    (notify-check b). Judgement delegates to the session
    authority on the exact and separator-compacted spellings;
    no second secret table here.
    """
    from src.common.session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    separators = " |._:/\\"
    variants = {
        "".join(char for char in text if char not in separators),
        "".join("-" if char in separators else char
                for char in text),
    }
    return any(secret_shaped_text(variant)
               for variant in variants if variant != text)


def _text_unsafe(text: str, *, body: bool = False) -> bool:
    """Invisible/noncharacter/filler bytes in display text.

    ZWNJ/ZWJ and an emoji variation selector after a symbol
    are legitimate presentation; every other invisible byte
    (noncharacters, braille/hangul fillers, Zl/Zp, tag and
    stray variation selectors) refuses (notify-check b).
    """
    prev = ""
    for char in text:
        if body is True and char in "\n\t":
            prev = char
            continue
        if char in JOINER_CHARS:
            prev = char
            continue
        if char == "\ufe0f" and prev \
                and unicodedata.category(prev).startswith("S"):
            prev = char
            continue
        if _invisible_char(char):
            return True
        prev = char
    return False


_RESERVED_IDENTITIES = RESERVED_SPACE_IDS


def _identity_or_none(value: Any, cap: int, *,
                      allow_space: bool = False) -> Optional[str]:
    """One canonical identity spelling, else None.

    Fullwidth/NFD/NBSP spellings were second notice/owner/
    push identities beside the canonical one -- ack, delete
    and belongs compared raw, so a shadow-stored notice was
    invisible and un-ackable. Mixed-script homoglyphs,
    invisible fillers, pure punctuation and reserved
    spellings refuse; pure non-Latin names keep
    (notify-check b, endpoint/record shape).
    """
    text = _label(value, cap)
    if not text:
        return None
    canonical = " ".join(
        "".join(" " if unicodedata.category(char) == "Zs" else char
                for char in unicodedata.normalize("NFKC", text)
                ).split())
    if not canonical or len(canonical) > cap \
            or (allow_space is not True and " " in canonical) \
            or any(_invisible_char(char) for char in canonical) \
            or _mixed_homoglyph(canonical):
        return None
    if not any(unicodedata.category(char)[0] in "LNS"
               for char in canonical):
        return None
    from src.common.principal_names import shadow_fold_text

    squashed = "".join(shadow_fold_text(canonical).split())
    if squashed in _RESERVED_IDENTITIES \
            or squashed.startswith(_RESERVED_PREFIXES):
        return None
    return canonical


def _label(value: Any, max_len: int) -> Optional[str]:
    # Exact str only: an evil subclass strip() hook must never
    # manufacture the judged text (notification-check 2026-12-27).
    # Raw length is capped before draft judgement so a megabyte
    # of padding cannot be strip()-scanned into a short label.
    if type(value) is not str or len(value) > max_len + 1024:
        return None
    text = draft_label_or_none(value)
    if text is None or len(text) > max_len or _text_unsafe(text) \
            or _secret_shaped(text):
        return None
    return text


def notice_title_or_none(value: Any) -> Optional[str]:
    """Non-empty single-line title within cap, else None.

    NFC + Zs folding is one title spacing; pure punctuation
    has no substance and refuses (notify-check b).
    """
    return _title_or_none(value, NOTICE_TITLE_MAX)


def _title_or_none(value: Any, cap: int) -> Optional[str]:
    text = _label(value, cap)
    if not text:
        return None
    text = " ".join(
        "".join(" " if unicodedata.category(char) == "Zs" else char
                for char in unicodedata.normalize("NFC", text)
                ).split())
    if not text or not any(
            unicodedata.category(char)[0] in "LNS" for char in text):
        return None
    return text


def notice_body_or_none(value: Any) -> Optional[str]:
    """Multiline body within cap ("" allowed), else None."""
    if value is None:
        return ""
    if type(value) is not str or len(value) > NOTICE_BODY_MAX + 1024:
        return None
    text = draft_body_or_none(value)
    if text is None or len(text) > NOTICE_BODY_MAX \
            or _text_unsafe(text, body=True) \
            or _secret_shaped(text):
        return None
    return text


def notice_owner_or_none(value: Any) -> Optional[str]:
    """Owner/bot id: "" is ownerless legacy, garbage is None."""
    if value is None:
        return ""
    if type(value) is str and value.strip() == "":
        return ""
    return _identity_or_none(value, NOTICE_OWNER_MAX,
                             allow_space=True)


def notice_id_or_none(value: Any) -> Optional[str]:
    """Canonical notice id, else None (never str()-matched)."""
    return _identity_or_none(value, NOTICE_ID_MAX)


def notice_text_or_empty(value: Any) -> str:
    """Outward shape for stored rows: garbage reads "".

    Exact bounded text only; secret-shaped, bidi/control/
    surrogate-bearing or oversized stored values never ride
    outward (notification-check 2026-12-27).
    """
    if type(value) is not str or len(value) > NOTICE_BODY_MAX:
        return ""
    if _text_unsafe(value, body=True):
        return ""
    return "" if _secret_shaped(value) else value


def _invisible_char(char: str) -> bool:
    code = ord(char)
    return unicodedata.category(char) in UNSAFE_TEXT_CATEGORIES \
        or char in ("\u2800", "\u3164", "\uffa0", "\ufffc",
                    "\u034f", "\u17b4", "\u17b5") \
        or 0xFE00 <= code <= 0xFE0F \
        or 0xE0100 <= code <= 0xE01EF \
        or 0xE0000 <= code <= 0xE007F \
        or 0xFDD0 <= code <= 0xFDEF \
        or code & 0xFFFE == 0xFFFE


def _mixed_homoglyph(text: str) -> bool:
    # Latin mixed with Cyrillic/Greek lookalikes is a shadow of
    # the Latin identity; pure non-Latin names stay real
    # (endpoint-check b, discovery/context shape). Judgement
    # delegates to the one shadow-fold authority.
    if not any(char.isascii() and char.isalpha() for char in text):
        return False
    from src.common.principal_names import shadow_fold_text

    demarked = "".join(
        char for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(char).startswith("M")
        and char not in JOINER_CHARS).casefold()
    return shadow_fold_text(text) != demarked


def _exact_key_view(row: Any, fields: tuple) -> Optional[dict]:
    """Exact-str-key view of a stored row, or None.

    Evil dict/str-subclass hooks never run; a shadow spelling
    of a known field beside the exact field refuses the whole
    row instead of presenting two identities (endpoint-check b,
    member-check-f shape)."""
    if type(row) is not dict:
        return None
    from src.common.principal_names import shadow_fold_text

    out = {}
    for key, val in dict.items(row):
        if type(key) is not str:
            return None
        if key not in fields and shadow_fold_text(key).strip().lower() \
                in {field.lower() for field in fields}:
            return None
        out[key] = val
    return out


def push_account_or_none(value: Any) -> Optional[str]:
    """One principal identity for a push account, else None.

    Fullwidth, ``human:``-prefixed and NBSP/multi-space
    spellings were shadow accounts beside the principal:
    subscriptions registered under one spelling were invisible
    to sends/removals under the other. Canonical form is
    NFKC + Zs folding + space collapse through the principal
    authority; mixed-script homoglyphs refuse, pure non-Latin
    names keep (endpoint-check b)."""
    text = _label(value, NOTICE_OWNER_MAX)
    if not text:
        return None
    canonical = " ".join(
        "".join(" " if unicodedata.category(char) == "Zs" else char
                for char in unicodedata.normalize("NFKC", text)
                ).split())
    if not canonical or any(_invisible_char(char)
                            for char in canonical) \
            or _mixed_homoglyph(canonical):
        return None
    from src.common.principal_names import principal_or_none

    principal = principal_or_none(canonical)
    if principal is None or _mixed_homoglyph(principal):
        return None
    return principal


def subscription_key_or_none(value: Any, *, min_len: int,
                             max_len: int) -> Optional[str]:
    """Base64url subscription key within its size band, else None."""
    if type(min_len) is not int or type(max_len) is not int:
        return None
    if type(value) is not str or len(value) > max_len + 64:
        return None
    text = value.strip()
    if not min_len <= len(text) <= max_len or not _B64URL.match(text):
        return None
    return text


def push_payload_or_none(payload: Any) -> Optional[dict]:
    """Judged wire payload {title, body[, url, tag]}, else None.

    Title/body garbage refuses the send; url/tag garbage is
    dropped (the notification itself is still honest without a
    deep link).  ``url`` must be a same-origin path: an external
    or ``javascript:`` click target never rides a notification.
    """
    if type(payload) is not dict:
        return None
    title = _title_or_none(payload.get("title"), PUSH_TITLE_MAX)
    body = notice_body_or_none(payload.get("body"))
    if not title or body is None or len(body) > PUSH_BODY_MAX:
        return None
    wire = {"title": title, "body": body}
    url = _payload_url_or_none(payload.get("url"))
    if url:
        wire["url"] = url
    tag = _identity_or_none(payload.get("tag"), PUSH_TAG_MAX)
    if tag:
        wire["tag"] = tag
    return wire


def _payload_url_or_none(value: Any) -> Optional[str]:
    """Same-origin click path, else None (dropped, not sent).

    Percent-encoded secrets/backslashes, dot segments and
    fullwidth shadow paths rode the raw-spelling check
    (notify-check b); the decoded spelling is judged too.
    """
    if type(value) is not str:
        return None
    url = value.strip()
    if not url or len(url) > PUSH_URL_MAX \
            or unicodedata.normalize("NFKC", url) != url \
            or _text_unsafe(url) \
            or not url.startswith("/") or url.startswith("//") \
            or "\\" in url or _label(url, PUSH_URL_MAX) != url:
        return None
    from urllib.parse import unquote

    decoded = unquote(unquote(url))
    if "\\" in decoded or _text_unsafe(decoded) \
            or any(char.isspace() for char in decoded) \
            or _secret_shaped(url) or _secret_shaped(decoded):
        return None
    path = decoded.split("?", 1)[0].split("#", 1)[0]
    if any(segment in DOT_SEGMENTS
           for segment in path.split("/")):
        return None
    return url


_PUSH_ID_MAX = 256
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def vapid_subject_or_none(value: Any) -> Optional[str]:
    """Judged VAPID ``sub``: mailto:<email> or https URI, else None.

    A bare email gains the ``mailto:`` prefix; anything with
    whitespace/control characters, an empty address, userinfo
    or a fragment is garbage and reads None (caller falls back
    to the placeholder, never signs a malformed claim).
    """
    if type(value) is not str:
        return None
    text = value.strip()
    # Fullwidth/homoglyph mail was a shadow subject beside the
    # canonical one; a VAPID sub is ASCII or it is garbage
    # (notify-check b).
    if not text or len(text) > 512 or not text.isascii() \
            or unicodedata.normalize("NFKC", text) != text \
            or _text_unsafe(text):
        return None
    # mailto:<email> is this face's canonical identity, not a
    # labelled-PII ride; the generic label scan refuses it
    # (ci45 default subject).  Shape is judged strictly below.
    if not re.fullmatch(
            r"(?i)mailto:[A-Za-z0-9._%+-]+@"
            r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text) \
            and _label(text, 512) != text:
        return None
    # Canonical subject only (vapid-check b): MAILTO: was
    # re-prefixed into mailto:MAILTO:..., a mailto query and
    # an IP-literal/bad-label domain rode into the signed
    # claim, and an https subject could name localhost./an
    # IP/underscore/single-label host no push service can
    # contact. Scheme/host case and a trailing host dot fold
    # to one spelling; the domain labels must be real.
    lowered = text.lower()
    if lowered.startswith("mailto:"):
        address = text[len("mailto:"):]
    elif lowered.startswith("https://"):
        from src.common.url_parse import UrlParseError, parse_absolute_url

        try:
            parsed = parse_absolute_url(text, allowed_schemes=("https",))
        except UrlParseError:
            return None
        host = parsed.host_ascii.rstrip(".")
        if parsed.has_userinfo or parsed.has_fragment or parsed.is_ip \
                or not host or "_" in host or "." not in host \
                or host == "localhost" or host.endswith(".localhost"):
            return None
        canonical = parsed.normalized
        dotted = f"https://{parsed.host_ascii}."
        if canonical.startswith(dotted):
            canonical = f"https://{host}" + canonical[len(dotted):]
        return canonical
    else:
        address = text
    # A secret-shaped local part is a credential riding the
    # signed claim, not a contact address (ci45 vapid b).
    from src.common.distill_value import secret_shaped
    if secret_shaped(address):
        return None
    local, sep, domain = address.partition("@")
    if not sep or "@" in domain or not local or len(local) > 64 \
            or local.startswith(".") or local.endswith(".") \
            or ".." in local \
            or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+", local) \
            or "?" in address or "#" in address:
        return None
    domain = domain.rstrip(".").lower()
    labels = domain.split(".")
    if len(labels) < 2 or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
                             label)
            for label in labels):
        return None
    return f"mailto:{local}@{domain}"


def push_identity_or_none(value: Any) -> Optional[str]:
    """Push kind/item id: one canonical identity, else None.

    A shadow spelling burned a second once-ever dedupe slot
    beside the canonical item (notify-check b).
    """
    return _identity_or_none(value, _PUSH_ID_MAX)


# --- notify-check 2026-12-27: dual-engine notify-shorten adapter ---
# The adapter took tampered shapes straight through (container
# space secret repr into IPC, unhashable/echoed method, bare
# params crash, secret params riding, non-mapping unwrap crash,
# container error repr, transport/sidecar raw echo, garbage
# envelope touching the sidecar) and notify_text mapped verdict
# units unchecked (out-of-range/negative/bool units, "false"
# ellipsis truthy, unknown error silently ignored, container
# text repr into the notification). Judgement delegates to
# failure_value; no second copy.


notice_acked = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)
push_enabled_value = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


def notify_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'notify shorten core refused')


#: Notification text fed to shortening is bounded; classes IPC
#: payload stays proportional (real notices are far smaller).
SHORTEN_TEXT_MAX = 20000


def shorten_text_or_none(value: Any) -> Optional[str]:
    """Real bounded text (None reads empty); containers refuse."""
    if value is None:
        return ""
    if type(value) is not str or len(value) > SHORTEN_TEXT_MAX \
            or _text_unsafe(value, body=True) \
            or _secret_shaped(value):
        return None
    return value


def shorten_units_or_none(verdict: Any, text_len: int) -> Optional[list]:
    """Judged verdict units: -1 (space) or in-range index only.

    Unknown error kinds and oversized unit lists refuse; only
    canonical True ellipsis is honoured by the caller.
    """
    if type(verdict) is not dict or "units" not in verdict:
        return None
    error = verdict.get("error")
    if error is not None and not (
            type(error) is str
            and error in ("limit_compare", "slice_type")):
        return None
    units = verdict["units"]
    if type(units) is not list or len(units) > text_len + 1:
        return None
    for unit in units:
        if type(unit) is not int:
            return None
        if unit != -1 and not 0 <= unit < text_len:
            return None
    return list(units)


# --- push-check 2026-12-27: approval/reminder residual faces ---
# Approval payload builders str()-ified container ids into deep
# links/tags and crashed on non-dict/evil records; the reminder
# WebPush channel read sent by truthiness/comparison (True and
# "false" mishandled, non-dict result crashed, exception text
# rode out) and Multi/Console channels crashed or stored
# container reprs. Judgement stays here, no second copy.


def push_field_text(value: Any) -> str:
    """Bounded real text for push fields; garbage reads empty."""
    text = shorten_text_or_none(value)
    return text or ""


def approval_id_or_none(value: Any) -> Optional[str]:
    """Approval id fitting tag/url caps; garbage is None."""
    text = push_identity_or_none(value)
    if not text or len(text) > 100 or any(c.isspace() for c in text):
        return None
    return text


def push_sent_count(value: Any) -> int:
    """Delivered count: real non-negative int only, else 0."""
    if type(value) is not int or value < 0 or value > 10000:
        return 0
    return value


def push_reason_or_empty(value: Any) -> str:
    """Machine reason token; garbage/container reads empty.

    A shadow spelling reads the true reason, pure punctuation
    reads empty (notify-check b).
    """
    return _identity_or_none(value, 64) or ""


def shorten_limit_facts(limit: Any) -> tuple:
    """Typed limit facts for the shorten core; evil hooks refuse.

    Exact int/float/bool only -- a subclass __repr__/__int__
    must never manufacture the fact text sent to the core.
    """
    import math

    if type(limit) is bool:
        return "int", str(int(limit)), "bool"
    if type(limit) is int:
        if abs(limit) > 10 ** 18:
            return "other", "", "int"
        return "int", str(limit), "int"
    if type(limit) is float:
        if math.isnan(limit):
            return "float", "nan", "float"
        if math.isinf(limit):
            return "float", "inf" if limit > 0 else "-inf", "float"
        return "float", repr(limit), "float"
    return "other", "", type(limit).__name__


# --- push-check b 2026-12-27: store/registration/send residual ---
# The subscription store was read unbounded with plain json.loads
# (duplicate "enabled" key flipped push on, NaN rode, a symlinked
# store was followed, 20k rows loaded whole), evil dict/str hooks
# manufactured registrations, length-band-only keys accepted fake
# subscriptions that can never deliver, a 410 for one account
# deleted another account's row on the same endpoint, an evil-int
# poster code read as delivered, outward rows carried extra
# secret fields, and counts tallied garbage/duplicate rows.

#: Whole subscription store cap (20 rows/account; 1MiB is generous).
PUSH_STORE_MAX_BYTES = 1024 * 1024
#: Rows scanned from a stored store, whatever it claims.
PUSH_STORE_ROWS_MAX = 10000
PUSH_ENDPOINT_MAX = 2048


def push_endpoint_text_or_none(value: Any) -> Optional[str]:
    """Exact bounded endpoint text; evil strip hooks refuse.

    Endpoint-check 2026-12-27: bidi/surrogate/control-bearing
    and secret-shaped endpoints were stored verbatim and rode
    outward in judged rows; they refuse here, at the authority.
    """
    if type(value) is not str or len(value) > PUSH_ENDPOINT_MAX + 64:
        return None
    # Invisible bytes refuse on the raw value: strip() would
    # silently swallow a trailing Zl/Zp into the root identity.
    if any(_invisible_char(char) for char in value):
        return None
    text = value.strip(" \t")
    if not text or len(text) > PUSH_ENDPOINT_MAX \
            or any(char.isspace() for char in text) \
            or draft_label_or_none(text) != text \
            or any(_invisible_char(char) for char in text):
        return None
    # Percent-encoded controls / invalid UTF-8 rode outward
    # verbatim (%00, %0a, %ff): the poster and push service
    # read a different byte string than the judged identity
    # (endpoint-check c). Consecutive escapes must decode as
    # strict UTF-8 with no control bytes; café escapes keep.
    for run in re.findall(r"(?:%[0-9A-Fa-f]{2})+", text):
        raw = bytes(int(run[i + 1:i + 3], 16)
                    for i in range(0, len(run), 3))
        if any(byte < 0x20 or byte == 0x7F for byte in raw):
            return None
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError:
            return None
    # WNS endpoints carry the subscription capability as
    # ?token=...; that query value is the endpoint itself, not
    # a leaked secret. Drop the token parameter for the
    # secret-shape check only (masking it in place falsely
    # refused a token that was not the last parameter, and
    # other secret shapes in path/query still refuse).
    # Separator-split and percent-encoded secrets are judged
    # on their reassembled/decoded spelling too: canonical
    # normalisation turned %73%6b-... into a plain secret
    # endpoint that had passed judgement (endpoint-check b).
    from urllib.parse import unquote

    base, sep, query = text.partition("?")
    if sep:
        kept = [part for part in query.split("&")
                if unquote(part.split("=", 1)[0]).lower() != "token"]
        probe = base + ("?" + "&".join(kept) if kept else "")
    else:
        probe = text
    variants = {probe, unquote(probe), unquote(unquote(probe))}
    # Per-segment spellings too: compacting the whole URL
    # glues the host onto a split secret and loses the word
    # boundary the secret judgement needs.
    for segment in re.split(r"[/\?&=;]", probe):
        variants.add(segment)
        variants.add(unquote(segment))
    for variant in list(variants):
        variants.add("".join(
            char for char in variant if char not in " |._:/\\"))
        variants.add("".join(
            "-" if char in " |._:/\\" else char for char in variant))
    if any(_secret_shaped(variant) for variant in variants):
        return None
    return text


def canonical_push_endpoint_or_none(value: Any) -> Optional[str]:
    """Canonical https push endpoint identity, else None.

    Scheme/host case, a trailing-dot host and an explicit :443
    are the same subscription: registering each variant created
    duplicate rows, duplicate sends, and removal by the
    canonical form left the variants behind. Canonical form is
    the url_parse authority's normalized URL with the trailing
    host dot removed; path/query bytes are preserved.
    """
    text = push_endpoint_text_or_none(value)
    if text is None:
        return None
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(text, allowed_schemes=("https",))
    except UrlParseError:
        return None
    if parsed.has_userinfo or parsed.has_fragment \
            or parsed.explicit_port not in (None, 443) \
            or not parsed.host_ascii:
        return None
    # A push endpoint is a known public push-service domain:
    # IP literals (loopback/private/link-local/metadata),
    # localhost, underscore and single-label intranet hosts
    # registered and counted as subscriptions that can never
    # send, and a bracket future-literal canonicalised into a
    # different dotted host entirely (endpoint-check c). The
    # registration whitelist/DNS check stays in webpush; this
    # is the identity face every read/send path shares.
    authority = text.split("://", 1)[-1].split("/", 1)[0] \
        .split("?", 1)[0]
    host = parsed.host_ascii.rstrip(".")
    if "[" in authority or parsed.is_ip or "_" in host \
            or "." not in host or host == "localhost" \
            or host.endswith(".localhost"):
        return None
    canonical = parsed.normalized
    dotted = f"https://{parsed.host_ascii}."
    if canonical.startswith(dotted):
        canonical = f"https://{parsed.host_ascii}" \
            + canonical[len(dotted):]
    # Empty path and empty query segments are the same
    # subscription as "/" and the compact query: each spelling
    # registered a duplicate row (endpoint-check b).
    base, sep, query = canonical.partition("?")
    if base.count("/") == 2:
        base += "/"
    if sep:
        # Query order, a bare key vs key=, and exact duplicate
        # parameters are the same subscription: each spelling
        # registered a duplicate row and double-sent
        # (endpoint-check c). Distinct values stay distinct.
        kept = []
        for part in query.split("&"):
            if not part:
                continue
            if "=" not in part:
                part += "="
            if part not in kept:
                kept.append(part)
        kept.sort()
        canonical = base + ("?" + "&".join(kept) if kept else "")
    else:
        canonical = base
    # Re-judge the canonical spelling itself: normalisation
    # can reveal a secret the raw spelling hid (percent-encoded
    # sk-...), and the canonical form is what rides outward.
    if push_endpoint_text_or_none(canonical) is None:
        return None
    if len(canonical) > PUSH_ENDPOINT_MAX:
        return None
    return canonical


# P-256 domain parameters (FIPS 186-4): a subscription public
# key is an uncompressed point on this curve, nothing else.
_P256_P = int(
    "ffffffff00000001000000000000000000000000ffffffffffffffffffffffff", 16)
_P256_B = int(
    "5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b", 16)


def _p256_point_or_none(raw: bytes) -> Optional[bytes]:
    """Uncompressed P-256 point bytes, else None.

    Subscription-check 2026-12-27: length alone accepted 65
    zero bytes / 0x04+0xff.. / off-curve points as p256dh --
    fake subscriptions that register, count, and fail every
    encryption forever. The point must carry the 0x04 prefix,
    coordinates inside the field, and satisfy the curve
    equation y^2 = x^3 - 3x + b (mod p).
    """
    if len(raw) != 65 or raw[0] != 0x04:
        return None
    x = int.from_bytes(raw[1:33], "big")
    y = int.from_bytes(raw[33:], "big")
    if x >= _P256_P or y >= _P256_P:
        return None
    if (y * y - (x * x * x - 3 * x + _P256_B)) % _P256_P != 0:
        return None
    return raw


def _decoded_key_or_none(value: Any, *, min_len: int,
                         max_len: int) -> Optional[bytes]:
    text = subscription_key_or_none(value, min_len=min_len,
                                    max_len=max_len)
    if not text:
        return None
    try:
        from src.common.base64_codec import b64_decode_urlsafe
        return b64_decode_urlsafe(text)
    except Exception:  # noqa: BLE001 - undecodable key is garbage
        return None


def _canonical_b64url(raw: bytes) -> str:
    import base64

    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def push_subscription_keys_or_none(keys: Any) -> Optional[dict]:
    """Judged subscription keys in canonical form, else None.

    p256dh is a real uncompressed P-256 point and auth decodes
    to exactly 16 bytes; padding/whitespace variants of the
    same key read back as one canonical identity.
    """
    keys = _exact_key_view(keys, ("p256dh", "auth"))
    if keys is None:
        return None
    raw_point = _decoded_key_or_none(keys.get("p256dh"),
                                     min_len=80, max_len=128)
    raw_auth = _decoded_key_or_none(keys.get("auth"),
                                    min_len=16, max_len=64)
    if raw_point is None or raw_auth is None \
            or _p256_point_or_none(raw_point) is None \
            or len(raw_auth) != 16 or not any(raw_auth):
        return None
    return {"p256dh": _canonical_b64url(raw_point),
            "auth": _canonical_b64url(raw_auth)}


#: Browser expirationTime is epoch milliseconds; 2100 cap.
PUSH_EXPIRATION_MAX_MS = 4102444800000


def judged_push_expiration(value: Any) -> tuple:
    """(ok, expiration_ms_or_None) for a subscription expiry.

    Absent/None means no expiry (the common browser shape).
    Anything present must be an exact int epoch-ms inside the
    cap -- bool/float/str garbage never reads as no-expiry.
    Expiry itself is judged against now by the caller/row read.
    """
    if value is None:
        return True, None
    if type(value) is not int \
            or not 0 < value <= PUSH_EXPIRATION_MAX_MS:
        return False, None
    return True, value


def push_expiration_live(value: Any) -> bool:
    """Stored expiry still live: absent, or exact future ms."""
    import time

    ok, expires = judged_push_expiration(value)
    return ok and (expires is None or expires > int(time.time() * 1000))


def judged_push_row(row: Any) -> Optional[dict]:
    """Whitelisted outward subscription row copy, else None.

    Extra stored fields (secret-shaped or not) never ride out;
    the copy is detached from the stored row.
    """
    row = _exact_key_view(
        row, ("account", "endpoint", "keys", "expiration_time",
              "expirationTime", "created_at"))
    if row is None:
        return None
    account = push_account_or_none(row.get("account"))
    # Canonical identity + decoded-shape keys (endpoint-check):
    # variant rows dedupe to one, fake-shape keys never count.
    endpoint = canonical_push_endpoint_or_none(row.get("endpoint"))
    clean_keys = push_subscription_keys_or_none(row.get("keys"))
    if account is None or endpoint is None or clean_keys is None:
        return None
    # Expired or garbage-expiry stock rows never count or list
    # (subscription-check); the stored row itself is not deleted.
    expiry_ok, expires = judged_push_expiration_fields(row)
    if not expiry_ok or not push_expiration_live(expires):
        return None
    clean = {"account": account, "endpoint": endpoint,
             "keys": clean_keys}
    if expires is not None:
        clean["expiration_time"] = expires
    created = row.get("created_at")
    import time as _time

    if type(created) is int \
            and 0 <= created <= int(_time.time()) + 300:
        clean["created_at"] = created
    return clean


def judged_push_rows(rows: Any) -> list:
    """Judged distinct rows (account+endpoint), scan-capped."""
    if type(rows) is not list:
        return []
    out = []
    seen = set()
    candidates = 0
    # Cheap garbage prefix must not hide real rows behind the
    # scan cap: only candidate-shaped rows count toward the
    # judged cap, total scan stays bounded (notify-check b).
    # No row slice: the 1MiB store cap is the bound, and a
    # garbage-dict prefix evicted real rows behind the old
    # 100000 slice (push-check d). Candidate cap still breaks.
    for row in rows:
        if type(row) is not dict \
                or type(row.get("account")) is not str \
                or type(row.get("endpoint")) is not str \
                or type(row.get("keys")) is not dict:
            continue
        candidates += 1
        if candidates > PUSH_STORE_ROWS_MAX:
            break
        clean = judged_push_row(row)
        if clean is None:
            continue
        identity = (clean["account"], clean["endpoint"])
        if identity in seen:
            continue
        seen.add(identity)
        out.append(clean)
    return out


# --- vapid-check 2026-12-27: signing/encryption residual faces ---
# The VAPID audience was signed verbatim (http/IP/bad-port/
# secret-fragment/newline claims), encrypt/decrypt took evil
# subclasses, unbounded plaintext/ciphertext and short auth
# secrets, the default poster forwarded CRLF headers and
# unbounded bodies to any URL, and a symlinked push directory
# put the private key outside the data dir. Judgement stays
# here; py-vapid/pywebpush remain the crypto authorities.

#: Bounded plaintext (multi-record contract kept; the send
#: path payload itself is judged far smaller). Unbounded
#: plaintext encrypted 200KB+ bodies no push service accepts.
PUSH_PLAINTEXT_MAX = 65536
#: Ciphertext body cap (encrypt output is at most 4096).
PUSH_CIPHERTEXT_MAX = 16384


def vapid_audience_or_none(value: Any) -> Optional[str]:
    """Judged VAPID aud: bare https origin, else None.

    Exact str only; no userinfo/path/query/fragment, no IP or
    localhost/underscore host, port only absent/443, never
    secret-shaped or control-bearing. The send path already
    whitelist-validates the endpoint; this stops a garbage or
    secret-bearing audience ever being signed into a JWT.
    """
    if type(value) is not str or len(value) > 512 \
            or _label(value, 512) != value or _secret_shaped(value):
        return None
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(value, allowed_schemes=("https",))
    except UrlParseError:
        return None
    host = parsed.host_ascii
    if (parsed.has_userinfo or parsed.has_fragment
            or parsed.path not in EMPTY_OR_ROOT_URL_PATHS or parsed.query_string
            or parsed.is_ip or not host
            or "_" in host or "." not in host
            or host == "localhost" or host.endswith(".localhost")
            or parsed.explicit_port not in (None, 443)):
        return None
    return parsed.origin


def push_plaintext_or_none(value: Any) -> Optional[bytes]:
    """Exact bounded plaintext bytes (plain copy), else None."""
    if type(value) is not bytes or not 1 <= len(value) <= PUSH_PLAINTEXT_MAX:
        return None
    return bytes(value)


def push_ciphertext_or_none(value: Any) -> Optional[bytes]:
    """Exact bounded ciphertext bytes (plain copy), else None."""
    if type(value) is not bytes \
            or not 1 <= len(value) <= PUSH_CIPHERTEXT_MAX:
        return None
    return bytes(value)


def push_auth_key_or_none(value: Any) -> Optional[str]:
    """Auth secret decoding to exactly 16 bytes, else None."""
    raw = _decoded_key_or_none(value, min_len=16, max_len=64)
    if raw is None or len(raw) != 16 or not any(raw):
        return None
    return _canonical_b64url(raw)


_PUSH_HEADER_NAMES = {
    "authorization": "Authorization",
    "content-encoding": "Content-Encoding",
    "content-type": "Content-Type",
    "ttl": "TTL",
    "urgency": "Urgency",
    "topic": "Topic",
}
#: RFC 8030 TTL ceiling: four weeks.
PUSH_TTL_MAX = 2419200


def judged_push_headers_or_none(headers: Any) -> Optional[dict]:
    """Exact judged push headers, canonical names, else None.

    Shape alone let a secret-bearing extra header, a negative
    or garbage TTL, an identity Content-Encoding, a secret
    Topic and a garbage Urgency ride to the push service
    (vapid-check b). Only the headers the send path itself
    sets are judged, each to its wire semantics; the
    Authorization value is judged against the endpoint
    audience by ``vapid_authorization_or_none``.
    """
    if type(headers) is not dict or len(headers) > 16:
        return None
    out = {}
    for key, val in headers.items():
        if type(key) is not str or type(val) is not str \
                or len(val) > 4096:
            return None
        name = _PUSH_HEADER_NAMES.get(key.lower())
        # Header names are case-insensitive: Authorization and
        # authorization both rode to the wire as two headers.
        # Padded/non-ASCII values are re-read differently by
        # the HTTP stack than judged here (endpoint-check c).
        if name is None or name in out or val != val.strip(" \t") \
                or any(ord(c) > 0x7E for c in val):
            return None
        if any(unicodedata.category(c) in CONTROL_FORMAT_SURROGATE_CATEGORIES
               for c in val):
            return None
        if name == "Content-Encoding":
            if val.lower() != "aes128gcm":
                return None
            val = "aes128gcm"
        elif name == "Content-Type":
            if val.lower() != "application/octet-stream":
                return None
            val = "application/octet-stream"
        elif name == "TTL":
            if not re.fullmatch(r"0|[1-9][0-9]*", val) \
                    or int(val) > PUSH_TTL_MAX:
                return None
        elif name == "Urgency":
            if val.lower() not in ("very-low", "low", "normal", "high"):
                return None
            val = val.lower()
        elif name == "Topic":
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", val) \
                    or _secret_shaped(val):
                return None
        out[name] = val
    return out


def _canonical_b64url_part_or_none(part: str) -> Optional[bytes]:
    if not part or len(part) > 2048 \
            or not re.fullmatch(r"[A-Za-z0-9_-]+", part):
        return None
    from src.common.base64_codec import b64_decode_urlsafe

    try:
        raw = b64_decode_urlsafe(part)
    except Exception:  # noqa: BLE001 - undecodable is garbage
        return None
    if _canonical_b64url(raw) != part:
        return None
    return raw


def vapid_authorization_or_none(value: Any,
                                audience: Any) -> Optional[str]:
    """Judged VAPID Authorization for one audience, else None.

    The poster forwarded any Authorization verbatim: a JWT
    signed for FCM replayed to Mozilla, garbage and bearer
    secrets all rode to the push service (vapid-check b).
    Only ``vapid t=<ES256 JWT>, k=<P-256 point>`` whose aud
    is exactly this endpoint's judged origin, exp is inside
    the RFC 8292 24h window and sub is a judged subject may
    ride. Signature verification stays with the push service
    (py-vapid remains the signing authority); this stops a
    token ever being sent to the wrong audience.
    """
    judged_audience = vapid_audience_or_none(audience)
    if type(value) is not str or len(value) > 4096 \
            or judged_audience is None:
        return None
    # py-vapid (the signing authority) emits ",k=" with no
    # space; RFC 8292 examples show ", k=". Both spellings
    # are the same header -- accept either, emit canonical.
    match = re.fullmatch(
        r"vapid t=([A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+), ?"
        r"k=([A-Za-z0-9_-]+)", value)
    if match is None:
        return None
    token, public = match.groups()
    raw_public = _canonical_b64url_part_or_none(public)
    if raw_public is None or _p256_point_or_none(raw_public) is None:
        return None
    from src.common.atomic_value import strict_json_loads

    parts = token.split(".")
    decoded = [_canonical_b64url_part_or_none(part) for part in parts]
    if any(raw is None for raw in decoded) or len(decoded[2]) != 64:
        return None
    try:
        header_text = decoded[0].decode("utf-8")
        claims_text = decoded[1].decode("utf-8")
    except UnicodeDecodeError:
        return None
    ok_header, header = strict_json_loads(header_text)
    ok_claims, claims = strict_json_loads(claims_text)
    if not ok_header or not ok_claims or type(header) is not dict \
            or type(claims) is not dict \
            or header != {"typ": "JWT", "alg": "ES256"}:
        return None
    if set(claims) - {"aud", "exp", "sub", "iat"}:
        return None
    import time

    now = int(time.time())
    exp = claims.get("exp")
    iat = claims.get("iat")
    if claims.get("aud") != judged_audience \
            or type(exp) is not int or not now < exp <= now + 24 * 3600 \
            or (iat is not None
                and (type(iat) is not int or not now - 24 * 3600 <= iat <= now)) \
            or vapid_subject_or_none(claims.get("sub")) != claims.get("sub"):
        return None
    return f"vapid t={token},k={public}"


def push_post_url_or_none(value: Any) -> Optional[str]:
    """Judged poster URL: the canonical endpoint identity.

    The poster face accepted loopback/private hosts, any
    port and non-canonical spellings the registration face
    refuses -- a second, weaker judgement of the same
    endpoint (endpoint-check c). One authority now: the
    canonical endpoint, or nothing.
    """
    return canonical_push_endpoint_or_none(value)


# --- push-check c 2026-12-27: shadow/consistency residual ---
# The judged wire payload was discarded by the ledger adapter
# (raw external/secret url, pure-punctuation tag and shadow
# account rode to the sender and into the ledger; a payload
# without url/tag burned its once-ever slot on a KeyError),
# sender reasons rode unbounded/container-repr/evil-hook into
# IPC and the ledger, a shadow-spelled ledger key never
# deduped the canonical item, stock ledger entries rode
# outward verbatim, and the two expiry spellings were read in
# opposite orders by registration and the row read.


def judged_push_expiration_fields(row: Any) -> tuple:
    """(ok, expires) reconciling both expiry spellings.

    Registration read ``expirationTime`` first while the row
    read ``expiration_time`` first: a conflicting pair
    registered a subscription the read face treated as
    expired (or the reverse). Both present must agree.
    """
    if type(row) is not dict:
        return False, None
    present = [name for name in ("expiration_time", "expirationTime")
               if name in row]
    if not present:
        return True, None
    judged = [judged_push_expiration(row[name]) for name in present]
    if any(not ok for ok, _exp in judged):
        return False, None
    values = {expires for _ok, expires in judged}
    if len(values) != 1:
        return False, None
    return True, judged[0][1]


def push_ledger_key_or_none(value: Any) -> Optional[str]:
    """Canonical ``kind:item`` ledger key, else None.

    A shadow-spelled stock key (fullwidth kind/item) never
    matched the canonical dedupe check, so the same item
    pushed again beside its own ledger row.
    """
    if type(value) is not str or len(value) > 600 or ":" not in value:
        return None
    kind, item = value.split(":", 1)
    clean_kind = push_identity_or_none(kind)
    clean_item = push_identity_or_none(item)
    if clean_kind is None or clean_item is None:
        return None
    return f"{clean_kind}:{clean_item}"


def push_ledger_contains(entries: Any, key: str) -> bool:
    """Canonical dedupe lookup over stock ledger entries."""
    if type(entries) is not dict:
        return False
    if key in entries:
        return True
    # Cheap garbage keys must not hide the real row behind a
    # scan cap: prefilter on the normalized spelling, judge
    # only candidates. The ledger file itself is size-capped.
    for stored in list(entries)[:1000000]:
        if type(stored) is not str or len(stored) > 600:
            continue
        if stored.isascii():
            # Exact fast path (I/J v13): NFKC is the identity on
            # ASCII and the only ASCII Zs char is the space, which
            # split() already treats as a separator -- so the fold
            # below reduces to this C-speed spelling. A miss scan
            # over the whole stock ledger (every new approval)
            # no longer normalises every key char by char.
            folded = " ".join(stored.split())
        else:
            folded = " ".join(
                "".join(" " if unicodedata.category(char) == "Zs" else char
                        for char in unicodedata.normalize("NFKC", stored)
                        ).split())
        if folded == key and push_ledger_key_or_none(stored) == key:
            return True
    return False


_LEDGER_ENTRY_FIELDS = (
    "kind", "item_id", "approval_id", "event_id", "title", "url",
    "account", "at", "status", "sent", "failed", "reason")


def judged_push_ledger(ledger: Any) -> dict:
    """Whitelisted outward ledger copy, canonical keys.

    Stock entries rode the diagnostic view verbatim: secret
    titles, external urls, unbounded reasons, shadow accounts
    and extra secret fields. First canonical row wins; the
    stored ledger itself is not rewritten here.
    """
    import time

    if type(ledger) is not dict or type(ledger.get("entries")) is not dict:
        return {"entries": {}}
    out: dict = {}
    for stored_key, row in list(ledger["entries"].items())[:1000000]:
        key = push_ledger_key_or_none(stored_key)
        if key is None or key in out or type(row) is not dict:
            continue
        if len(out) >= 10000:
            break
        row = _exact_key_view(row, _LEDGER_ENTRY_FIELDS)
        if row is None:
            continue
        clean: dict = {}
        for field in _LEDGER_ENTRY_FIELDS:
            if field not in row:
                continue
            value = row[field]
            if field in ("kind", "item_id", "approval_id", "event_id",
                         "status"):
                clean[field] = push_identity_or_none(value) or ""
            elif field == "title":
                clean[field] = _title_or_none(value, PUSH_TITLE_MAX) or ""
            elif field == "url":
                clean[field] = _payload_url_or_none(value) or ""
            elif field == "account":
                clean[field] = push_account_or_none(value) or ""
            elif field == "at":
                if type(value) is int and 0 <= value \
                        <= int(time.time()) + 300:
                    clean[field] = value
            elif field in ("sent", "failed"):
                clean[field] = push_sent_count(value)
            elif field == "reason":
                clean[field] = push_reason_or_empty(value)
        out[key] = clean
    return {"entries": out}


# --- push-check d 2026-12-28: verdict/store/account residual ---
# A garbage-dict prefix evicted real subscriptions behind the
# row slice, shadow-spelled fields registered/sent beside the
# judged identity, a corrupt store was wiped empty by the
# enable toggle, a gate refusal/garbage verdict still sent,
# a tampered classify verdict fabricated giant/negative
# counts and secret statuses into the ledger, and an explicit
# garbage alert account silently redirected to the machine
# owner. Judgement stays here; TS core remains the verdict
# authority, this face only refuses shapes it never emits.

_PUSH_ROW_FIELDS = ("account", "endpoint", "keys",
                    "expiration_time", "expirationTime", "created_at")
_PUSH_SUBSCRIPTION_FIELDS = ("endpoint", "keys",
                             "expiration_time", "expirationTime")


def push_subscription_shape_or_none(subscription: Any) -> Optional[dict]:
    """Exact-key subscription view; shadow fields refuse."""
    return _exact_key_view(subscription, _PUSH_SUBSCRIPTION_FIELDS)


def push_row_shape_or_none(row: Any) -> Optional[dict]:
    """Exact-key stored-row view; shadow fields refuse.

    The judged list/count already excluded shadow rows while
    the send path attempted them -- one shape, every face.
    """
    return _exact_key_view(row, _PUSH_ROW_FIELDS)


def judged_push_gate_verdict(verdict: Any, *,
                             ledger_checked: bool) -> Optional[dict]:
    """Normalised gate verdict, else None (never send).

    A refusal (``error``), an empty/garbage verdict, a second
    ``check_ledger``, ``proceed`` before the ledger check, or
    a missing send mode all read None: the caller fail-closes
    without burning the once-ever slot.
    """
    if type(verdict) is not dict or verdict.get("error") is not None:
        return None
    action = verdict.get("action")
    if type(action) is not str:
        return None
    mark = verdict.get("mark_attempted", False)
    if type(mark) is not bool:
        return None
    if action == "check_ledger":
        if ledger_checked:
            return None
        return {"action": action, "mark_attempted": False,
                "send_mode": None}
    if action == "skip_no_id":
        return {"action": action, "mark_attempted": mark,
                "send_mode": None}
    if action == "skip_duplicate":
        # mark_attempted is True only for a ledger duplicate
        # (fresh process set must learn the key); an in-process
        # duplicate is already marked, so the core returns
        # False -- requiring True refused every repeat (ci39).
        return {"action": action, "mark_attempted": mark,
                "send_mode": None}
    if action == "proceed":
        send_mode = verdict.get("send_mode")
        if not ledger_checked or mark is not True \
                or send_mode not in ("send", "no_account"):
            return None
        return {"action": action, "mark_attempted": True,
                "send_mode": send_mode}
    return None


_PUSH_CLASSIFY_STATUSES = frozenset({
    "sent", "failed", "skipped_disabled", "skipped_no_account",
    "skipped_no_subscriptions"})
_PUSH_COUNT_TEXT = re.compile(r"^(0|[1-9][0-9]{0,4})$")


def _push_count_or_none(value: Any) -> Optional[int]:
    if type(value) is int:
        return value if 0 <= value <= 10000 else None
    if type(value) is str and _PUSH_COUNT_TEXT.match(value):
        count = int(value)
        return count if count <= 10000 else None
    return None


def judged_push_classify_verdict(verdict: Any) -> Optional[dict]:
    """Normalised classify verdict, else None.

    Status is a known token, counts are bounded canonical
    decimals (a 5000-digit sent, a negative failed and a
    secret/list status rode into the result and ledger), and
    the reason is judged text. ``reason`` None keeps the
    caller's local reason.
    """
    if type(verdict) is not dict:
        return None
    status = verdict.get("status")
    if type(status) is not str \
            or status not in _PUSH_CLASSIFY_STATUSES:
        return None
    sent = _push_count_or_none(verdict.get("sent"))
    failed = _push_count_or_none(verdict.get("failed"))
    if sent is None or failed is None:
        return None
    raw_reason = verdict.get("reason")
    reason = None if raw_reason is None \
        else push_reason_or_empty(raw_reason)
    return {"status": status, "sent": sent, "failed": failed,
            "reason": reason}


def judged_push_store_or_none(loaded: Any) -> Optional[dict]:
    """Judged subscription-store shape, else None (corrupt).

    Only the exact ``enabled``/``subscriptions`` fields may
    ride: a shadow-spelled or unknown top-level field read
    as a healthy store and the next save silently wiped it
    -- including every row under a shadow ``subscriptions``
    key (subscription-check b). Refusing the shape makes
    every write face fail closed over the stock file
    instead of deleting what it never judged. Non-dict
    stock rows are preserved verbatim through saves (the
    judged row faces skip them); filtering them at load
    deleted them on the next toggle/add/remove.
    """
    if type(loaded) is not dict:
        return None
    if any(type(key) is not str
           or key not in ("enabled", "subscriptions")
           for key in dict.keys(loaded)):
        return None
    rows = loaded.get("subscriptions")
    if rows is not None and type(rows) is not list:
        return None
    return {
        "enabled": loaded.get("enabled", False),
        "subscriptions": list(rows) if type(rows) is list else [],
    }
