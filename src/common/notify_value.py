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
