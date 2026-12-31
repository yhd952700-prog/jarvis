"""Sole authority for integrity-key text/path/tag shape judging.

Garbage shapes fail closed and never echo the rejected value: a weak
or unbounded signing key, a container path, or a container integrity
tag must never be read as usable.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, EMPTY_DOT_SEGMENTS
from src.common.policy_value import WINDOWS_ADS_SUFFIXES

import math as _math
import os
from pathlib import Path
from typing import Optional

_MIN_KEY = 16
_MAX_KEY = 512
_MAX_PATH = 4096
_MAX_TAG = 512


def _invisible_shadow(text: str, *, joiner: bool = True) -> bool:
    """Enclosing/CGJ/VS shadow padding (key-check-f).

    Approval faces refuse Me enclosing marks and CGJ/VS
    suffixes as shadow spellings; the key faces accepted
    them beside the true identity/status/key. Judgement
    delegates to the approval invisible authority; joiners
    split a token identity (path names keep legitimate
    ZWNJ, so the path face opts out).
    """
    from src.common.approval_value import _invisible

    if _invisible(text):
        return True
    return joiner is not False and any(ch in JOINER_CHARS for ch in text)


def judged_integrity_key(value) -> Optional[str]:
    """A usable registry signing key, or None.

    Generated keys are 64 hex chars; an operator-supplied key must be
    at least 16 chars, single-line, bounded. Weak keys never sign or
    verify (a 1-char HMAC key is brute-forceable offline).
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not (_MIN_KEY <= len(text) <= _MAX_KEY):
        return None
    from src.common.audit_value import _unsafe
    if any(ch.isspace() or _unsafe(ch) for ch in text) \
            or _invisible_shadow(text):
        return None
    # Length is not entropy (key-check-e): "a"*16 /
    # "passwordpassword" / a keyboard run met the 16-char
    # floor and signed the registry with a guessable HMAC
    # key. Weak-placeholder judgement delegates to the
    # shared-secret authority (token_value), no second table.
    from src.common.token_value import _placeholder_secret
    if _placeholder_secret(text):
        return None
    # Mirrored halves are guessable from half the key
    # (key-check-f); predictable-run judgement delegates
    # to the PKCE strength authority, no second table.
    from src.common.pkce_value import (
        MAX_PREDICTABLE_RUN, _predictable_run)
    if _predictable_run(text) >= MAX_PREDICTABLE_RUN:
        return None
    return text


def judged_key_path(value) -> Optional[Path]:
    """A usable filesystem path, or None for container/evil shapes."""
    try:
        if isinstance(value, str):
            text = value
        elif isinstance(value, os.PathLike):
            text = os.fspath(value)
        else:
            return None
        if type(text) is not str or not text.strip() \
                or len(text) > _MAX_PATH or "\x00" in text:
            return None
        from src.common.path_value import alias_component_or_none
        for part in text.replace("\\", "/").split("/"):
            if part in EMPTY_DOT_SEGMENTS or part.endswith(":"):
                continue
            if alias_component_or_none(part) is None \
                    or _invisible_shadow(part, joiner=False):
                return None
            # Wrapped/variant/labelled segments posed beside the
            # bare file (key-check-j; company/tag faces already
            # refused them). Edge judgement delegates to
            # principal_names, label shape to catalog, labelled
            # values to member/redaction; a bare topic filename
            # (password-manager.txt, no digit/@) keeps.
            from src.common.catalog_value import label_or_none
            from src.common.member_value import _labelled_or_secret
            from src.common.principal_names import (
                identity_edge_refused)
            if identity_edge_refused(part) \
                    or label_or_none(part, _MAX_PATH) is None \
                    or (_labelled_or_secret(part) and any(
                        ch.isdigit() or ch == "@" for ch in part)):
                return None
        return Path(text).expanduser()
    except Exception:  # noqa: BLE001 - evil __fspath__ is not a path
        return None


def integrity_tag_state(value) -> str:
    """``absent`` / ``tagged`` / ``invalid`` for a row integrity tag.

    Only a bounded single-line string counts as a tag. A container or
    number is tampering: it must neither be signed over (laundering)
    nor read as a valid tag.
    """
    if value is None:
        return "absent"
    if type(value) is str:
        text = value.strip()
        if not text:
            return "absent"
        # Only a real tag shape counts as tagged (key-check-e):
        # "!!!!" / "null" / a short or unknown-alg digest read
        # tagged, so a fake-signed row was counted signed and
        # skipped by backfill as if authentic. The one MAC
        # this build produces/verifies is hmac-sha256 over a
        # 64-char lowercase hex digest; anything else is
        # tampering (invalid: never signed over, never counted
        # as a valid tag).
        alg, sep, digest = text.partition(":")
        if sep and alg == "hmac-sha256" and len(digest) == 64 \
                and all(ch in "0123456789abcdef" for ch in digest):
            return "tagged"
        return "invalid"
    return "invalid"


# --- key-limit store shapes (key-check-c) ------------------------------- #
# A container config_id/reason stringified (secret included) into the
# limit table, an evil-eq status was stored as garbage, allowed-model
# lists and reasons were unbounded, and evil float/str hooks ran on
# cap/period. Exact types only; hooks never run; nothing echoes.

_KEY_STATUSES = frozenset({"active", "limit_exceeded", "revoked"})
_MAX_CONFIG_ID = 256
_MAX_REASON = 1000
_MAX_MODEL = 256
_MAX_MODELS = 256


def _exact_text(value, limit, *, single_line=True):
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if "\x00" in text:
        return None
    if single_line is not False and any(ord(c) < 0x20 or ord(c) == 0x7F for c in text):
        return None
    return text


def _canonical_identity(value, limit):
    """One cap identity (cap-check-c).

    A fullwidth/NBSP config id was a second Key beside the
    canonical one: a revoked/capped shadow row read as no row
    at all for the real id, so evaluation allowed. Identity
    judgement delegates to the usage-label authority (NFKC +
    Zs folding + whitespace collapse; homoglyph/filler/
    noncharacter/pure-punctuation/split-secret refuse).
    """
    from src.common.member_value import _bare_email
    if type(value) is str and len(value.strip()) <= limit \
            and _bare_email(value.strip()):
        # A bare email config identity keeps (key-check-j;
        # principal/member定版): the usage-label secret shape
        # read it empty, so its cap/revocation row vanished.
        return value.strip()
    from src.common.usage_value import usage_label_or_none

    label = usage_label_or_none(value, limit)
    if not label:
        return None
    # Wrapped/tail-variant, overlay, variant-separator,
    # non-ASCII-namespace, leet-reserved and labelled-PII /
    # synonym-secret identities posed beside the bare config
    # (key-check-j; member/tag faces already refused them), so
    # a cap or revocation for the real id never reached them.
    # Edge/overlay delegates to principal_names, label shape
    # and leet-reserved to catalog, labelled values to
    # member/redaction; llama3:8b/café/alice密bob keep.
    from src.common.catalog_value import (
        _leet_reserved_refused, label_or_none)
    from src.common.member_value import _labelled_or_secret
    from src.common.principal_names import (
        identity_edge_refused, overlay_mark_refused)
    if identity_edge_refused(label) or overlay_mark_refused(label) \
            or _leet_reserved_refused(label) \
            or label_or_none(label, limit) is None \
            or _labelled_or_secret(label):
        return None
    # Reserved placeholders and Windows device aliases posed
    # as a config/model identity beside the real one
    # (key-check-e): a "null"/"CON" cap row read as no row
    # for the real config. Reserved judgement delegates to
    # the session identity authority; device-alias judgement
    # to the path authority (whole label, slash segments).
    from src.common.path_value import alias_component_or_none
    from src.common.session_value import _reserved_or_homoglyph

    if _reserved_or_homoglyph(label) or _invisible_shadow(label):
        return None
    # Namespace prefixes are tag identities, not bare
    # config/model identities (key-check-f; redteam-check-h/j
    # approval/budget ruling): an "agent:alice" cap row sat
    # beside the real config and read as no row for it.
    from src.common.approval_value import _reserved_identity
    if _reserved_identity(label):
        return None
    # Percent-encoded / ADS spellings are the same identity
    # (key-check-g; grant-check-i/k already refused them):
    # "agent%3Aalice" / "%61lice" / "alice:ads" /
    # "alice::$DATA" sat beside the bare config, so a cap
    # or revocation for the real id never reached them.
    # Judgement delegates to the grant identity authority;
    # a model colon tag ("llama3:8b") keeps.
    from src.common.grant_value import _colon_shadow, _encoded_shadow
    squashed = "".join(label.split()).casefold()
    if _encoded_shadow(label) or _colon_shadow(label) \
            or squashed.endswith(WINDOWS_ADS_SUFFIXES):
        return None
    for part in label.split("/"):
        # A colon tag (ollama-style "llama3:8b") is a real
        # model identity, not an ADS stream: judge the
        # device-alias shape on the pre-colon segment only.
        if alias_component_or_none(part.split(":", 1)[0]) is None:
            return None
    return label


def judged_config_id(value):
    """Canonical bounded config id, or None."""
    return _canonical_identity(value, _MAX_CONFIG_ID)


def judged_key_status(value):
    """Known key status; shadow spelling reads true, else None."""
    if type(value) is not str or len(value) > 64:
        return None
    if value in _KEY_STATUSES:
        return value
    from src.common.audit_value import _shadow_spelling, _unsafe
    from src.common.principal_names import shadow_fold_text

    if any(_unsafe(ch) for ch in value) or _shadow_spelling(value) \
            or _invisible_shadow(value):
        return None
    folded = shadow_fold_text(value).strip()
    if folded in _KEY_STATUSES:
        return folded
    # Wrapped/leet status spellings read unknown and the
    # revocation was lost (key-check-j): "[revoked]" /
    # "rev0ked" / "revoked。" now read their true status.
    # Shadow-word judgement delegates to retention (1
    # respells l and i); garbage stays None.
    from src.common.retention_value import shadow_word
    squashed = {shadow_word(s): s for s in _KEY_STATUSES}
    return squashed.get(shadow_word(value)) \
        or squashed.get(shadow_word(value.replace("1", "i")))


def judged_key_reason(value):
    """Bounded reason text; None/empty reads empty, garbage None.

    Secret/bidi/filler reasons never ride into audit/status
    (cap-check-c); ordinary text (incl. CJK) passes.
    """
    if value is None:
        return ""
    if type(value) is not str or len(value) > _MAX_REASON \
            or "\x00" in value:
        return None
    from src.common.audit_value import _split_secret, _unsafe
    # Separator-split secrets and shadow glyphs rode the
    # reason into audit/status (key-check-g): "s.k-<token>"
    # passed the audit split scan, PUA / a leading combining
    # mark rendered as a second text. Judgement delegates
    # to the grant reason authority, no second table.
    from src.common.grant_value import (
        _leading_mark, _shadow_glyph)
    from src.common.grant_value import _split_secret as _grant_split

    if any(_unsafe(ch, body=True) for ch in value) \
            or _split_secret(value) or _grant_split(value) \
            or _shadow_glyph(value) or _leading_mark(value.strip()):
        return None
    # Space-labelled PII rode the reason (key-check-j):
    # "信用分 750" passed while the colon spelling was
    # refused. Judgement delegates to redaction on the
    # colon copy; ordinary prose keeps.
    from src.common.redaction import pii_violations
    if pii_violations(value.replace(" ", "：")):
        return None
    return value


_CAP_STATES = frozenset({
    "ok", "warning", "hard_stop", "unconfigured", "unavailable"})


def judged_dynamic_cap(value):
    """(exact int cap, known state) or None (cap-check-c).

    Evil int subclasses ran hooks through isinstance checks and
    a secret/container state stringified into team formation;
    a shadow state spelling reads its true state.
    """
    if type(value) is not tuple or len(value) != 2:
        return None
    cap, state = value
    # A negative / giant cap is garbage, not a team size
    # (key-check-g): -5 read as a judged cap downstream.
    if type(cap) is not int or not 0 <= cap <= 1_000_000:
        return None
    if type(state) is not str or len(state) > 64:
        return None
    if state not in _CAP_STATES:
        from src.common.audit_value import _shadow_spelling, _unsafe
        from src.common.principal_names import shadow_fold_text

        if any(_unsafe(ch) for ch in state) \
                or _shadow_spelling(state) \
                or _invisible_shadow(state):
            return None
        state = shadow_fold_text(state).strip()
        if state not in _CAP_STATES:
            # Wrapped/leet cap states read unknown and the
            # hard stop was lost (key-check-j); shadow-word
            # judgement delegates to retention.
            from src.common.retention_value import shadow_word
            squashed = {shadow_word(s): s for s in _CAP_STATES}
            state = squashed.get(shadow_word(state)) \
                or squashed.get(
                    shadow_word(state.replace("1", "i")))
            if state not in _CAP_STATES:
                return None
    return cap, state


def judged_allowed_models(value):
    """Cleaned model list, or None when shape is bad/unbounded."""
    if type(value) not in (list, tuple) or len(value) > _MAX_MODELS:
        return None
    cleaned = []
    seen = set()
    for item in value:
        name = _canonical_identity(item, _MAX_MODEL)
        if name is None:
            return None
        # Case-shadow duplicates are one model (key-check-g):
        # "GPT-4"/"gpt-4" each carried an allowed slot.
        if name.casefold() not in seen:
            seen.add(name.casefold())
            cleaned.append(name)
    return cleaned


def judged_spend_cap(value):
    """Finite non-negative cap, or None; exact types, hooks never run."""
    if type(value) is str:
        text = value.strip()
        # Only canonical ASCII decimal (key-check-g):
        # fullwidth/Arabic digits, "+5", ".5", "5.", "1e3"
        # were second spellings float() silently accepted.
        import re
        if len(text) > 64 or not re.fullmatch(
                r"-?(0|[1-9][0-9]*)(\.[0-9]+)?", text):
            return None
        value = text
    elif type(value) not in (int, float):
        return None
    try:
        cap = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not _math.isfinite(cap) or cap < 0:
        return None
    return cap + 0.0  # -0.0 normalises to 0.0


def judged_period_days(value):
    """Period 1..366, or None; exact types only."""
    if type(value) is str:
        text = value.strip()
        # Only canonical ASCII digits (key-check-g): a
        # superscript digit crashed int() in pure judgement
        # ("²".isdigit() is True), fullwidth/Arabic digits,
        # "+30" and "030" were shadow spellings.
        if len(text) > 8 or not text.isascii() \
                or not text.isdigit() \
                or (len(text) > 1 and text.startswith("0")):
            return None
        value = int(text)
    elif type(value) is float:
        if not value.is_integer():
            return None
        value = int(value)
    elif type(value) is not int:
        return None
    return value if 1 <= value <= 366 else None
