"""Pairing shape judgement (pairing-check 2026-12-26).

Single authority for device-pairing / sync-peer shapes:
device ids, device names, pairing-code liveness, stored
device-row cleaning and peer registration fields.  Generic
text/subject judgement delegates to ``token_value``; expiry
verdicts for well-formed epochs stay with ``expiry`` -- here
only the shape gate: a pairing code whose ``expires_at`` is
missing or garbage is dead, never permanent (``epoch_expired``
reads None as not-expired, which is right for optional
expiries elsewhere and wrong for a one-time pairing code).
Write faces raise ValueError; stored faces clean garbage
fail-closed and never str()-ify containers into repr ids.
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES
from src.common.policy_value import UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES

import re
from typing import Any, Dict, Optional

from .token_value import attempts_or_max, optional_label_or_none

MAX_DEVICE_ID_CHARS = 64
MAX_DEVICE_NAME_CHARS = 64
MAX_PEER_NAME_CHARS = 64
MAX_PEER_URL_CHARS = 2048
MAX_PEER_TOKEN_CHARS = 512
DEFAULT_DEVICE_NAME = "手机"

_ID_RE = re.compile(r"[A-Za-z0-9_-]{4,64}")


def device_id_or_none(value: Any) -> Optional[str]:
    """Device/relay id: the relay-header id shape, exact.

    Reserved placeholders (``null``/``global_legacy``),
    Windows device aliases (``COM1``/``LPT9``) and pure
    punctuation rode as device ids beside real devices while
    the relay face already refused them (device-check-d);
    judgement delegates to the principal/path authorities.
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not _ID_RE.fullmatch(text) \
            or not any(ch.isalnum() for ch in text):
        return None
    from .path_value import _windows_alias_stem
    from .principal_names import reserved_principal_identity

    from .catalog_value import _leet_reserved_refused
    if _windows_alias_stem(text) \
            or reserved_principal_identity(text) \
            or _leet_reserved_refused(text):
        return None
    return text


def principal_or_none(value: Any) -> Optional[str]:
    """Pairing principal: judged identity, never a second one.

    Synonym/non-ASCII namespace (``account:alice`` /
    ``human``+CJK+``alice``), leet reserved (``nu11``) and
    bank/pin labelled spellings rode the public row and the
    registry write/compare faces via the generic token
    subject judgement while actor/mascot faces already
    refused them (pairing-check-f); judgement delegates to
    the actor identity-text authority (fullwidth folds to
    the same person, spaced names and bare email keep).
    """
    from .actor_value import identity_text_or_empty

    return identity_text_or_empty(value, 256) or None


def device_name_or_default(value: Any) -> str:
    """Display name: bounded single line, garbage reads default."""
    return _display_text(
        value, MAX_DEVICE_NAME_CHARS) or DEFAULT_DEVICE_NAME


def epoch_or_none(value: Any) -> Optional[float]:
    """Stored epoch: true finite non-negative number only."""
    from .timestamp_value import judged_epoch

    return judged_epoch(value, minimum=0.0, maximum=None)


def presented_pairing_code_or_none(value: Any) -> Optional[str]:
    """Presented pairing code canonical or None.

    Shadow digits, copied grouping and encoded spellings
    fold to the issued code (code-check / code-check-b;
    supersedes the pairing-check-b shadow reject -- folding
    digit scripts adds no guessing surface).
    """
    from .totp_value import digit_code_or_none

    return digit_code_or_none(value, min_len=4, max_len=32)


MAX_PAIR_CODE_ATTEMPTS = 5
# Minted codes live 300s; a stored expiry far beyond any
# mint horizon is a permanent code wearing an expiry field
# (pairing-check-d), never a live one-time code.
MAX_PAIR_CODE_HORIZON_SECONDS = 7 * 86400


def code_alive(entry: Any, *, now: float,
               max_attempts: int = MAX_PAIR_CODE_ATTEMPTS) -> bool:
    """One-time pairing code liveness, fail-closed on shape.

    Missing/garbage ``expires_at`` is dead (never permanent);
    any truthy ``used_at`` (incl. the string ``"false"``)
    means burned; attempts at/over the cap (or garbage,
    which reads exhausted) is dead even for the right code.
    Exact dict only: an evil mapping/``__bool__`` hook must
    not crash the claim path (pairing-check-d).
    """
    if type(entry) is not dict:
        return False
    used = dict.get(entry, "used_at")
    if used is not None and not (
            type(used) in (bool, int, float, str) and not used):
        return False
    attempts = dict.get(entry, "attempts", 0)
    if type(attempts) is bool or type(attempts) not in (int, float) \
            or (type(attempts) is float
                and not attempts.is_integer()):
        return False
    if attempts_or_max(attempts, max_attempts) >= max_attempts:
        return False
    moment = epoch_or_none(now)
    expires = epoch_or_none(dict.get(entry, "expires_at"))
    return moment is not None and expires is not None \
        and moment < expires \
        <= moment + MAX_PAIR_CODE_HORIZON_SECONDS


def revoked_flag(value: Any) -> bool:
    """Stored revoked_at: any truthy garbage stays revoked."""
    if value is None or value is False:
        return False
    if type(value) in (int, float, str, list, dict, tuple, set):
        return bool(value)
    return True


def _display_text(value: Any, cap: int) -> Optional[str]:
    """Display label: split-secret/shadow glyphs never ride.

    ``s.k-<token>`` and PUA/enclosing spellings rode the
    public device name/source/reason verbatim
    (device-check-d); split-secret judgement delegates to
    the auth authority.
    """
    import unicodedata

    # Bare email is an identity, not a credential: it read
    # secret-shaped and refused as peer/device name and
    # source while principal faces keep it (pairing-check-f);
    # labelled email still judges below.
    if type(value) is str:
        core = value.strip()
        from .approval_value import _bare_email
        from .mascot_value import _labelled_bad_text

        if len(core) <= cap and _bare_email(core) \
                and not _labelled_bad_text(core):
            return core
    text = optional_label_or_none(value, cap)
    if text is None:
        return None
    from .auth_value import _split_secret

    if _split_secret(text) or any(
            unicodedata.category(ch) in UNASSIGNED_PRIVATE_MARK_CATEGORIES
            or "\u20d0" <= ch <= "\u20f0"
            or "\ufe20" <= ch <= "\ufe2f" for ch in text):
        return None
    # A leading combining mark has no base glyph: the label
    # renders as a shadow spelling of the bare name
    # (pairing-check-d).
    if unicodedata.category(text[0]).startswith("M"):
        return None
    return text


def clean_public_device(d: Any) -> Dict[str, Any]:
    """Stored device row -> public shape, garbage cleaned.

    Never carries secret/hash; container name/principal/id
    never ride as repr, garbage timestamps read None.
    """
    row = d if type(d) is dict else {}
    bindings = []
    raw_bindings = row.get("employee_bindings")
    if type(raw_bindings) is list:
        seen_agents = set()
        for b in raw_bindings[:256]:
            if type(b) is not dict:
                continue
            from .principal_names import (
                principal_or_none as _binding_principal,
                shadow_fold_text)

            agent_id = _binding_principal(dict.get(b, "agent_id"))
            # Case/fullwidth spellings are one bound agent,
            # not three bindings (pairing-check-d; same
            # dedupe as device_value.judged_bindings).
            key = shadow_fold_text(agent_id).strip() \
                if agent_id else ""
            if not agent_id or key in seen_agents:
                continue
            seen_agents.add(key)
            bindings.append({
                "agent_id": agent_id,
                "space_id": _binding_principal(
                    b.get("space_id")) or "",
                "bound_at": epoch_or_none(b.get("bound_at")),
            })
    source = _display_text(row.get("source"), 64)
    # Connection state judgement is device_value's sole
    # authority (exact known label); a label-shaped second
    # judgement here let PUA/split-secret states ride the
    # public row (pairing-check-d).
    from .device_value import connection_state_or_unknown

    state = connection_state_or_unknown(row.get("connection_state"))
    reason = _display_text(row.get("disconnect_reason"), 128)
    return {
        "device_id": device_id_or_none(row.get("device_id")) or "",
        "name": _display_text(
            row.get("name"), MAX_DEVICE_NAME_CHARS) or "",
        "principal": principal_or_none(row.get("principal")) or "",
        "source": source or "pairing-code",
        "relay_device_id": device_id_or_none(row.get("relay_device_id")),
        "registered": True,
        "created_at": epoch_or_none(row.get("created_at")),
        "last_seen_at": epoch_or_none(row.get("last_seen_at")),
        "revoked": revoked_flag(row.get("revoked_at")),
        "revoked_at": epoch_or_none(row.get("revoked_at")),
        "employee_bindings": bindings,
        "connection_state": state,
        "disconnect_reason": reason,
    }


def peer_name_or_raise(value: Any) -> str:
    # Peer name is an identity key (get/update/add replace):
    # shadow glyphs / split secrets / leading combining
    # marks are a second peer beside the judged name
    # (pairing-check-d).
    name = _display_text(value, MAX_PEER_NAME_CHARS)
    if name is None:
        raise ValueError("peer name must be a bounded label")
    return name


def peer_url_or_raise(value: Any) -> str:
    """Peer base_url: http/https authority only.

    ``javascript:``/``file:``/scheme-relative/shadow-glyph
    addresses rode registration and only failed (or worse,
    were displayed) at sync time; scheme/host judgement
    delegates to the url_parse authority, same rule as
    sync service validation (pairing-check-d).
    """
    # A URL is not a display label: the label judgement refused
    # every http(s) address (colon/slash/dotted host), so no
    # peer could register (ci43).  Exact bounded text, no
    # whitespace/control/shadow glyphs, no split secret; scheme
    # and authority judgement stays with url_parse below.
    import unicodedata

    if type(value) is not str:
        raise ValueError("peer base_url must be a bounded label")
    url = value.strip()
    from .auth_value import _split_secret

    # Ordinary prose segments (password-manager / token-count)
    # are not split secrets (archive ordinary-name rule,
    # pairing-check-f); judge the split-secret shape on a
    # copy with those exact segments neutralised.
    split_copy = re.sub(
        r"(?i)(?<=/)(?:password[-_]manager|token[-_]count)(?=/|$)",
        "ordinary", url)
    if not url or len(url) > MAX_PEER_URL_CHARS \
            or any(ch.isspace() or unicodedata.category(ch)
                   in CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES
                   or "\u20d0" <= ch <= "\u20f0"
                   or "\ufe20" <= ch <= "\ufe2f" for ch in url) \
            or _split_secret(split_copy):
        raise ValueError("peer base_url must be a bounded label")
    # Wrapped / namespace / leet-reserved path segments
    # (【alice】 / human+CJK+alice / nu11 / account:alice)
    # rode registration beside the bare segment while the
    # archive path face already refused them
    # (pairing-check-f); segment judgement delegates there.
    from .archive_value import (
        _namespace_leet_labelled, _variant_wrapped_overlay)

    if _namespace_leet_labelled(url) \
            or _variant_wrapped_overlay(url):
        raise ValueError("peer base_url must be a bounded label")
    from .url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(
            url, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        raise ValueError(
            "peer base_url must be a bounded label") from None
    if parsed.has_userinfo or parsed.has_fragment:
        raise ValueError("peer base_url must be a bounded label")
    return url.rstrip("/")


MIN_PEER_TOKEN_CHARS = 16


def peer_token_or_raise(value: Any) -> str:
    """Peer pairing token: strong credential shape only.

    Minted pairing tokens are long random text; a one-char
    or weak-word token registered beside them is a guessable
    sync credential (pairing-check-d).  Weak/placeholder
    judgement delegates to the token authority.
    """
    if type(value) is not str:
        raise ValueError("peer token must be a bounded label")
    token = value.strip()
    import unicodedata

    if (not MIN_PEER_TOKEN_CHARS <= len(token)
            <= MAX_PEER_TOKEN_CHARS
            or any(ch.isspace()
                   or unicodedata.category(ch)
                   in CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES
                   for ch in token)):
        raise ValueError("peer token must be a bounded label")
    from .token_value import _placeholder_secret

    if _placeholder_secret(token):
        raise ValueError("peer token must be a bounded label")
    return token
