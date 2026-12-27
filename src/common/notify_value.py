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

import re
from typing import Any, Optional

from src.common.draft_value import draft_body_or_none, draft_label_or_none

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


def _label(value: Any, max_len: int) -> Optional[str]:
    text = draft_label_or_none(value)
    if text is None or len(text) > max_len:
        return None
    return text


def notice_title_or_none(value: Any) -> Optional[str]:
    """Non-empty single-line title within cap, else None."""
    text = _label(value, NOTICE_TITLE_MAX)
    return text or None


def notice_body_or_none(value: Any) -> Optional[str]:
    """Multiline body within cap ("" allowed), else None."""
    text = draft_body_or_none(value)
    if text is None or len(text) > NOTICE_BODY_MAX:
        return None
    return text


def notice_owner_or_none(value: Any) -> Optional[str]:
    """Owner/bot id: "" is ownerless legacy, garbage is None."""
    if value is None:
        return ""
    return _label(value, NOTICE_OWNER_MAX)


def notice_id_or_none(value: Any) -> Optional[str]:
    """Canonical notice id, else None (never str()-matched)."""
    text = _label(value, NOTICE_ID_MAX)
    if not text or any(char.isspace() for char in text):
        return None
    return text


def notice_acked(value: Any) -> bool:
    """Only canonical True is acked; "false"/1/[] read unacked."""
    return value is True


def notice_text_or_empty(value: Any) -> str:
    """Outward shape for stored rows: non-strings read ""."""
    return value if isinstance(value, str) else ""


def push_enabled_value(value: Any) -> bool:
    """Only canonical True enables push; "false" never turns it on."""
    return value is True


def push_account_or_none(value: Any) -> Optional[str]:
    text = _label(value, NOTICE_OWNER_MAX)
    return text or None


def subscription_key_or_none(value: Any, *, min_len: int,
                             max_len: int) -> Optional[str]:
    """Base64url subscription key within its size band, else None."""
    if not isinstance(value, str):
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
    if not isinstance(payload, dict):
        return None
    title = _label(payload.get("title"), PUSH_TITLE_MAX)
    body = draft_body_or_none(payload.get("body"))
    if not title or body is None or len(body) > PUSH_BODY_MAX:
        return None
    wire = {"title": title, "body": body}
    url = payload.get("url")
    if isinstance(url, str):
        url = url.strip()
        if (url.startswith("/") and not url.startswith("//")
                and "\\" not in url and len(url) <= PUSH_URL_MAX
                and _label(url, PUSH_URL_MAX) == url):
            wire["url"] = url
    tag = _label(payload.get("tag"), PUSH_TAG_MAX)
    if tag:
        wire["tag"] = tag
    return wire


_PUSH_ID_MAX = 256
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def vapid_subject_or_none(value: Any) -> Optional[str]:
    """Judged VAPID ``sub``: mailto:<email> or https URI, else None.

    A bare email gains the ``mailto:`` prefix; anything with
    whitespace/control characters, an empty address, userinfo
    or a fragment is garbage and reads None (caller falls back
    to the placeholder, never signs a malformed claim).
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 512 or _label(text, 512) != text:
        return None
    if text.startswith("mailto:"):
        address = text[len("mailto:"):]
        return text if _EMAIL.match(address) else None
    if text.startswith("https://"):
        from src.common.url_parse import UrlParseError, parse_absolute_url

        try:
            parsed = parse_absolute_url(text, allowed_schemes=("https",))
        except UrlParseError:
            return None
        if parsed.has_userinfo or parsed.has_fragment or not parsed.host_ascii:
            return None
        return text
    if _EMAIL.match(text):
        return f"mailto:{text}"
    return None


def push_identity_or_none(value: Any) -> Optional[str]:
    """Push kind/item id: bounded single-line token, else None."""
    text = _label(value, _PUSH_ID_MAX)
    return text or None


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

def judged_notify_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_notify_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_notify_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def notify_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "notify shorten core refused"
    return parts


#: Notification text fed to shortening is bounded; classes IPC
#: payload stays proportional (real notices are far smaller).
SHORTEN_TEXT_MAX = 20000


def shorten_text_or_none(value: Any) -> Optional[str]:
    """Real bounded text (None reads empty); containers refuse."""
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > SHORTEN_TEXT_MAX:
        return None
    return value


def shorten_units_or_none(verdict: Any, text_len: int) -> Optional[list]:
    """Judged verdict units: -1 (space) or in-range index only.

    Unknown error kinds and oversized unit lists refuse; only
    canonical True ellipsis is honoured by the caller.
    """
    if not isinstance(verdict, dict) or "units" not in verdict:
        return None
    if verdict.get("error") not in (None, "limit_compare",
                                     "slice_type"):
        return None
    units = verdict["units"]
    if not isinstance(units, list) or len(units) > text_len + 1:
        return None
    for unit in units:
        if isinstance(unit, bool) or not isinstance(unit, int):
            return None
        if unit != -1 and not 0 <= unit < text_len:
            return None
    return units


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
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return value


def push_reason_or_empty(value: Any) -> str:
    """Machine reason token; garbage/container reads empty."""
    return _label(value, 64) or ""
