"""Owner / human-principal judgement sole authority (owner-check
2026-12-26, docs/OWNER-CHECK-20261226.md).

Who counts as the human owner, who may decide an approval, what a
valid owner principal / approvers list / channel sender id is --
previously each surface kept its own copy: two approval modules
duplicated the human-principal set, approvers stored as a bare
string matched by substring, create_company accepted an empty or
reserved ``role:`` creator, and channel sender ids were str()-ified
so stock ``None`` became whitelist member ``"None"``.
"""
from __future__ import annotations

import itertools
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any, FrozenSet, List, Optional, Tuple

from .principal_names import (
    MAX_PRINCIPAL_CHARS, MAX_PRINCIPALS, normalize_principal,
    principal_or_none, shadow_fold_text)
from .profile_value import judge_single_line
__all__ = ["MAX_PRINCIPAL_CHARS"]

#: Human principal names: the owner deciding a same-named bot's
#: request is not self-approval (approver comes from the viewer
#: principal, not a bot's self-claim).
HUMAN_PRINCIPALS = frozenset({"human", "hughes", "owner"})

_WHATSAPP_DIGITS_RE = re.compile(r"\+?([0-9]{7,15})")


def _decoded(text: str) -> str:
    """Entity/percent-decoded judgement spelling (owner-check-m).

    ``&#97;lice`` / ``%61lice`` / double-encoded namespace
    spellings decode to the bare identity beside it; judgement
    only, stored text is never rewritten.  Bounded rounds so a
    nested encoding cannot loop."""
    # Escape spellings are the same identity too (owner-check-n):
    # delegate to the protocol decoder, never a second copy.
    from .protocol_value import decoded_identity_text
    return decoded_identity_text(text)


def _qp_decoded(text: str) -> str:
    """Quoted-printable judgement spelling (owner-check-o):
    ``=61lice`` / ``migr=61tion`` are the bare identity/word
    beside them.  Judgement only; prose ``a=20b`` decodes to a
    harmless spelling and keeps."""
    return re.sub(r"=([0-9A-Fa-f]{2})",
                  lambda m: chr(int(m.group(1), 16)), text)


#: Variant punctuation that spells the same separator/wrapper as
#: ASCII ``:``/``/``/brackets (owner-check-o): bullet, Z-notation
#: and triangle colons, modifier colon, guillemets.
_VARIANT_PUNCT = "\u2022\u2982\u02f8\ua789\u00ab\u00bb\u2039\u203a"


#: Scan bound for read-face collections: invalid entries past this
#: are never walked (owner-check-f unbounded invalid iteration);
#: wide enough that a garbage prefix cannot hide judged rows
#: past the output cap (owner-check-n).
MAX_OWNER_SCAN = 100000


def _secret_text(text: str) -> bool:
    """Exact/split/encoded secret judgement (owner-check-m).

    Punctuation-split (``s,k-`` / ``s(k-``) and entity/percent
    encoded (``&#115;k-`` / ``%73k-``) secrets rode the owner
    actor/label/warnings face past the local separator table;
    split judgement delegates to the grant authority instead of
    a weaker local copy, decoded spellings judge the same.
    Prose (``docs/guide: intro``, ``rock & roll``,
    ``100% coverage``) keeps."""
    from .compliance_value import _contains_secret_joined
    from .grant_value import _split_secret
    from .session_value import secret_shaped_text
    # Quoted-printable secret (``=73k-`` / ``=73=6b-``) rode the
    # same face (owner-check-n); judge its decoding too.  Prose
    # ``a=20b`` decodes to no secret and keeps.
    qp = _qp_decoded(text)
    for variant in (text, _decoded(text), qp, _decoded(qp)):
        # Synonym-label space values (``magic_link <v>`` /
        # ``invite_code <v>``) rode actor/label/warnings
        # (owner-check-o); delegate the compliance joined-secret
        # authority, prose ``password manager`` keeps.
        if (secret_shaped_text(variant) or _split_secret(variant)
                or _contains_secret_joined(variant)):
            return True
        # Underscore-fold spelling (``s_k-``) is the same secret
        # (owner-check-l contract the grant scan keeps apart).
        separators = (" |./:\\·•・\u2010\u2011\u2012\u2013\u2014"
                      "\u2015\u2212_@#+=~%")
        if secret_shaped_text(
                "".join(ch for ch in variant if ch not in separators)):
            return True
        for mark in ("-", "_"):
            folded = []
            for ch in variant:
                if ch in separators:
                    if not folded or folded[-1] != mark:
                        folded.append(mark)
                else:
                    folded.append(ch)
            if secret_shaped_text("".join(folded)):
                return True
    # Labelled PII with a hyphen/space separator rode the same
    # face (owner-check-p): the redaction authority judges the
    # colon spelling, so judge a separator-folded copy and
    # label-prefix tokens, delegating to redaction.  Prose
    # (``credit score explained`` / ``password manager``)
    # keeps: no digit/long value tail.
    from .redaction import _is_pii_key, pii_violations
    folded = re.sub(r"[-_/.]+", " ", text)
    if any(ch.isdigit() for ch in text) and (
            pii_violations(text) or pii_violations(folded)):
        return True
    tokens = [t for t in re.split(r"[-_ ]+", text) if t]
    for cut in range(1, len(tokens)):
        prefix = "_".join(tokens[:cut])
        rest = "".join(tokens[cut:])
        if _is_pii_key(prefix) and (
                any(ch.isdigit() for ch in rest) or len(rest) >= 12):
            return True
    return False


def _unsafe_text(text: str) -> bool:
    """Bidi/format/noncharacter text never rides the owner face;
    ZWNJ/ZWJ name joiners and emoji variation selectors stay."""
    for ch in text:
        if 0xFDD0 <= ord(ch) <= 0xFDEF or (ord(ch) & 0xFFFE) == 0xFFFE:
            return True
        # Private-use / unassigned / enclosing-mark shadow glyphs
        # ride no owner text either (owner-check-l).
        if unicodedata.category(ch) in ("Cs", "Zl", "Zp", "Co", "Cn", "Me"):
            return True
        if 0x20D0 <= ord(ch) <= 0x20F0 or 0xFE20 <= ord(ch) <= 0xFE2F:
            return True
        if unicodedata.category(ch) == "Cf" and ch not in ("\u200c", "\u200d"):
            return True
        if unicodedata.category(ch) == "Cc" and ch not in ("\n", "\t", "\r"):
            return True
    return False


def _exact_items(value, cap):
    """Exact-copy items of a list/tuple/set/frozenset, hooks never run.

    Evil subclass __len__/__iter__ lied about size and yielded 5000
    approvers / secret warnings (owner-check-f).  Returns None for
    non-collections; at most ``cap`` items."""
    if isinstance(value, list):
        return list.__getitem__(value, slice(cap))
    if isinstance(value, tuple):
        return list(tuple.__getitem__(value, slice(cap)))
    if isinstance(value, (set, frozenset)):
        base = set if isinstance(value, set) else frozenset
        return list(itertools.islice(base.__iter__(value), cap))
    return None


def _exact_len(value):
    if isinstance(value, list):
        return list.__len__(value)
    if isinstance(value, tuple):
        return tuple.__len__(value)
    if isinstance(value, set):
        return set.__len__(value)
    if isinstance(value, frozenset):
        return frozenset.__len__(value)
    return None


def owner_principal_or_none(value: Any) -> Optional[str]:
    """Canonical owner principal, or None when invalid.

    Same judgement as every principal write surface
    (:func:`principal_or_none`); kept as the owner-named entry so
    owner surfaces do not each re-derive it.
    """
    return principal_or_none(value)


def is_human_principal(value: Any) -> bool:
    """True iff ``value`` names the human owner principal."""
    if not isinstance(value, str):
        return False
    # Shadow/wrapped spellings are the same human principal
    # (owner-check-m): ZWSP-suffixed / ``(owner)`` read no owner.
    # Encoded / ideographic-dot / legacy-entity spellings are the
    # same human (owner-check-n): ``&#104;ughes`` read no owner.
    # QP/wrapped/variant spellings are the same human too
    # (owner-check-o): ``=68ughes`` / ``«hughes»`` / ``hughes•``
    # read no owner.  Human-role namespace synonyms
    # (subject/login/chief) name the same person; a bot named
    # hughes (``agent:hughes``) is still not the human.
    # Leet / synonym-namespace / non-ASCII-separator spellings
    # are the same human too (owner-check-p): ``hugh3s`` /
    # ``person:hughes`` / ``human`` + CJK + ``hughes`` read no
    # owner.  A bot namespace (agent/ai/bot) is still not the
    # human.
    from .grant_value import _nonascii_separator_copies
    candidates = [value] + _nonascii_separator_copies(value)
    for candidate in candidates:
        folded = shadow_fold_text(normalize_principal(
            _decoded(_qp_decoded(candidate)))).strip()
        folded = folded.strip(
            "()[]{}<>'\"`,.!*?;:\u3002\u00a9\u00b7\u30fb\u2236"
            "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
            + _VARIANT_PUNCT + "\u2044")
        for prefix in ("subject:", "login:", "chief:", "person:",
                       "operator:", "account:", "identity:",
                       "contact:", "sender:", "author:",
                       "creator:", "approver:", "reviewer:",
                       "manager:", "human:"):
            if folded.startswith(prefix):
                folded = folded[len(prefix):].strip(
                    "()[]{}<>'\"`,.!*?;:" + _VARIANT_PUNCT)
                break
        if _leet_variants(folded) & HUMAN_PRINCIPALS:
            return True
        # Trailing non-ASCII separator shadow (``hughes`` + CJK).
        for name in HUMAN_PRINCIPALS:
            if folded.startswith(name) and folded[len(name):] and all(
                    not ch.isascii() and not ch.isalnum()
                    for ch in folded[len(name):]):
                return True
    return False


def _leet_variants(text: str):
    """Leet judgement spellings of one token (owner-check-p).

    ``4lice`` / ``hugh3s`` are the bare identity beside them;
    ``1`` spells both ``l`` and ``i`` (``a11ce`` is alice),
    bounded so a digit string cannot explode.  Judgement
    only; the leet table delegates to the retention
    ``shadow_word`` authority per spelling."""
    from .retention_value import shadow_word
    variants = {text, shadow_word(text)}
    ones = [i for i, ch in enumerate(text) if ch == "1"]
    if 0 < len(ones) <= 4:
        for mask in range(1 << len(ones)):
            chars = list(text)
            for bit, pos in enumerate(ones):
                chars[pos] = "i" if mask & (1 << bit) else "l"
            variants.add(shadow_word("".join(chars)))
    return {v for v in variants if v}


#: Bare identity judgement shared by decider/approvers/subtree
#: (owner-check-o extraction; one authority, no second copy).
def _bare_identity(text: str) -> str:
    # Separator and extended namespace spellings are the same
    # person too (owner-check-k; redteam-check-j/m approval
    # prefix set): ``agent/alice`` and ``space:alice``
    # self-approved as ``alice``.
    # Dot/dash/underscore/space/encoded namespace spellings
    # and trailing-dot / ADS alias spellings are the same
    # person too (owner-check-l): ``agent.alice``,
    # ``agent%3Aalice``, ``alice.`` and ``alice:ads``
    # self-approved as ``alice``.
    # Ideographic-dot/colon, katakana middle dot, legacy
    # entity (``alice&copy``), copyright/middle-dot suffix
    # and unicode-hyphen namespace spellings are the same
    # person too (owner-check-n); ``mary-ann`` still differs
    # from ``ann``.
    # Wrapped/entity/percent/ADS-extension spellings are the
    # same person too (owner-check-m): ``(alice)``,
    # ``&#97;lice``, ``alice:ads.txt`` and ``(agent:alice)``
    # self-approved as ``alice``.  Decoding and edge
    # punctuation never merge ``mary-ann`` with ``ann`` or
    # ``alice smith`` with ``alice``.
    # Variant-punctuation / QP / synonym-namespace spellings
    # are the same person too (owner-check-o):
    # ``agent•alice``, ``=61lice`` and stored ``subject:alice``
    # self-approved as ``alice``.
    folded = shadow_fold_text(_decoded(_qp_decoded(text)))
    folded = re.sub(r":(?:ads|\$data)(?:\..*)?$", "", folded.strip())
    squashed = re.sub(r"\s+", ":", folded.strip()).translate(
        {ord(ch): ":" for ch in
         "/\\|∕⁄╱⧸._-;@#+=~()[]{}<>'\"`,!*?^&"
         "\u3002\u2236\u30fb\u00b7\u00a9"
         "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
         + _VARIANT_PUNCT})
    squashed = squashed.strip(":")
    if squashed.endswith(":ads"):
        squashed = squashed[:-4]
    changed = True
    while changed:
        changed = False
        for prefix in ("human:", "agent:", "bot:", "user:",
                       "owner:", "role:", "principal:",
                       "space:", "company:", "system:",
                       "admin:", "root:", "service:", "team:",
                       "group:", "member:", "employee:",
                       "ceo:", "jarvis:", "session:",
                       "device:", "subject:", "login:",
                       "chief:", "guest:", "viewer:",
                       "assistant:", "account:", "identity:",
                       "person:", "operator:", "contact:",
                       "sender:", "author:", "creator:",
                       "approver:", "reviewer:", "manager:",
                       "leader:", "staff:", "worker:",
                       "ai:", "model:"):
            if squashed.startswith(prefix):
                squashed = squashed[len(prefix):].lstrip(":")
                changed = True
    return squashed


def _bare_identities(text: str):
    """Shadow identity set of one principal (owner-check-p).

    Leet (``4lice`` / ``a11ce``), synonym-namespace
    (``account:alice``) and non-ASCII-separator
    (``human`` + CJK + ``alice``) spellings self-approved as
    ``alice`` and listed as a second approver/subtree member
    beside her.  One set, judged by intersection; distinct
    people (``mary-ann`` / ``ann``, ``alice`` + CJK + ``bob``
    / ``alice``) stay distinct."""
    from .grant_value import _nonascii_separator_copies
    identities = set()
    for candidate in [text] + _nonascii_separator_copies(text):
        base = _bare_identity(candidate)
        if not base:
            continue
        identities.add(base)
        # Leet per segment: squashing the whole base would
        # merge ``alice:bob`` with a distinct ``alicebob``.
        segment_sets = [_leet_variants(seg) | {seg}
                        for seg in base.split(":")]
        combos = {""}
        for segment_set in segment_sets:
            combos = {(head + ":" + seg).strip(":")
                      for head in combos for seg in segment_set}
            if len(combos) > 64:
                break
        identities |= combos
    return identities


def decider_allowed(requester: Any, approver: Any) -> bool:
    """No self-approval: empty/non-string approver never decides;
    approver equal to requester (normalized, case-insensitive)
    never decides unless that name is the human owner principal.
    """
    # principal-check-b: garbage approver (role: reserved name,
    # newline/bidi, overlong) never decides -- same strict judgement
    # as every principal write surface, not normalize-only.
    canonical = principal_or_none(approver)
    if canonical is None:
        return False
    # Shadow spellings are one person for self-approval
    # (owner-check-j): a Cyrillic-lookalike / joiner-suffixed /
    # filler-suffixed requester self-approved as ``alice``.
    # Namespace prefixes are the same person too
    # (redteam-check-h): alice self-approved as agent:alice,
    # and a stored bot:alice requester was decided by alice.

    decider = _bare_identities(canonical)
    if isinstance(requester, str):
        owner = _bare_identities(normalize_principal(requester))
        if decider & owner and not decider & HUMAN_PRINCIPALS:
            return False
    return True


def approvers_or_none(value: Any) -> Optional[FrozenSet[str]]:
    """Approvers list judgement.

    ``None``/empty list -> empty set (caller may fall back to the
    owner).  A list/tuple/set of valid principals -> canonical set.
    Anything else (bare string, dict, invalid entry) -> None:
    invalid shape fails closed and must never read as "no approvers
    named" (which would fall back to owner decide) nor match by
    substring.
    """
    if value is None:
        return frozenset()
    size = _exact_len(value)
    if size is None:
        return None
    if size > MAX_PRINCIPALS:
        # Uncapped approvers (5000 probed) vs every other principal
        # collection capped at MAX_PRINCIPALS (owner-check-d);
        # exact len/items, evil subclass hooks never run (f).
        return None
    out = set()
    seen = set()
    for item in _exact_items(value, MAX_PRINCIPALS):
        canonical = owner_principal_or_none(item)
        if canonical is None and type(item) is str and not re.search(
                r"(?i)(?:^|[:/._\s-])(?:role|principal)[:/._-]",
                item.strip()):
            # ci49: synonym-namespace spelling (account:alice)
            # Reserved role:/principal: names never canonicalize
            # to a bare approver (ci-check-cluster-a2: role:owner
            # resurrected as owner, substring test companion).
            # is the same approver, canonicalized to the bare
            # identity instead of refusing the whole list.
            bare = _bare_identities(item)
            if len(bare) == 1:
                canonical = owner_principal_or_none(
                    next(iter(bare)))
        if canonical is None:
            return None
        # Case shadow spellings are one approver (owner-check-l):
        # alice/ALICE listed as two deciding identities.
        # Variant-namespace spellings are one approver too
        # (owner-check-o): alice/agent•alice listed twice.
        key = _bare_identities(canonical)
        if not key & seen:
            seen |= key
            out.add(canonical)
    return frozenset(out)


def channel_sender_or_none(channel: Any, value: Any) -> Optional[str]:
    """Channel sender id judgement (whitelist owner identity).

    Telegram: int chat id (never bool/float) or single-token string.
    WhatsApp: phone in any common spelling canonicalizes to
    ``whatsapp:+<digits>`` (the Twilio From shape), so the env owner
    binding, whitelist adds and inbound senders compare equal.
    Other channels have no wired owner identity -> None.
    """
    # Shadow channel spellings select the same judgement
    # (owner-check-j): fullwidth ``telegram`` read no identity.
    key = "".join(
        ch for ch in shadow_fold_text(str.__str__(channel))
        if ch not in " -_") if isinstance(channel, str) else ""
    if key == "telegram":
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            # Bounded chat id: 0 is no sender, and an unbounded int
            # crashed str() past the int-max-str-digits limit
            # (owner-check-d).  Real ids fit well inside 10**19.
            try:
                exact = int(int.__str__(value))
            except ValueError:
                return None
            if exact == 0 or abs(exact) >= 10 ** 19:
                return None
            return str(exact)
        if isinstance(value, str):
            text = str.__str__(value).strip()
            # Fullwidth digits / leading ``+`` are the same chat
            # id (owner-check-k), not a no-identity spelling.
            folded = "".join(
                str(unicodedata.decimal(ch))
                if unicodedata.category(ch) == "Nd" else ch
                for ch in unicodedata.normalize("NFKC", text))
            if re.fullmatch(r"[+-]?[0-9]+", folded):
                # Owner-check-h/j: "0012345"/"-00123"/"-0" and
                # the plain id were shadow whitelist identities.
                exact = int(folded)
                if exact == 0 or abs(exact) >= 10 ** 19:
                    return None
                return str(exact)
            # ``@alice`` and ``alice`` are one sender; reserved
            # placeholders / owner names are no sender identity
            # (owner-check-j).  Real usernames start with a
            # letter and carry no dot/hyphen.  Telegram
            # usernames are case-insensitive, so ``@Alice`` /
            # ``ALICE`` canonicalize to one identity and
            # ``global_legacy`` is no sender (owner-check-k).
            # Link and shadow spellings are the same sender
            # (owner-check-m): ``t.me/alice`` and fullwidth
            # ``alice`` read no identity beside ``@alice``.
            # Link/device spellings are the same sender too
            # (owner-check-n): telegram.me / www.t.me /
            # tg://resolve?domain= / query / trailing slash and
            # encoded names read no identity beside ``@alice``.
            # QP names and www/telegram.dog links are the same
            # sender too (owner-check-o).
            name = _decoded(_qp_decoded(text))
            if name.casefold().startswith(
                    ("tg://resolve?", "telegram://resolve?")):
                match = re.search(r"[?&]domain=([^&#]+)", name)
                name = match.group(1) if match else ""
            for prefix in ("https://www.telegram.me/",
                           "http://www.telegram.me/",
                           "www.telegram.me/",
                           "https://telegram.me/",
                           "http://telegram.me/", "telegram.me/",
                           "https://telegram.dog/",
                           "http://telegram.dog/", "telegram.dog/",
                           "https://www.t.me/", "http://www.t.me/",
                           "www.t.me/", "https://t.me/",
                           "http://t.me/", "t.me/"):
                if name.casefold().startswith(prefix):
                    name = name[len(prefix):]
                    break
            name = name.split("?")[0].split("#")[0]
            name = name[1:] if name.startswith("@") else name
            # Channel-preview link ``t.me/s/alice`` is alice,
            # not sender ``s`` (owner-check-p).
            if name.casefold().startswith("s/"):
                name = name[2:]
            name = name.split("/")[0]
            # Wrapped/variant spellings are the same sender
            # (owner-check-p): ``[alice]`` / ``alice`` + bullet
            # read no identity beside ``@alice``.
            name = shadow_fold_text(name).strip(
                "()[]{}<>'\"`,.!*?;:" + _VARIANT_PUNCT)
            # Leet reserved/owner names are no sender either
            # (owner-check-p): ``hum4n`` / ``nu11`` /
            # ``global_1egacy`` rode as whitelist identities.
            if _leet_variants(name.casefold()) & {
                    "null", "none", "undefined", "n/a",
                    "globallegacy", "unassigned",
                    "owner", "human", "hughes"}:
                return None
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
                return name.casefold()
        return None
    if key == "whatsapp":
        if not isinstance(value, str):
            return None
        # Fullwidth plus/colon/digits are the same sender
        # (owner-check-j), not a second no-identity spelling.
        text = unicodedata.normalize(
            "NFKC", str.__str__(value)).strip().lower()
        # tel:/wa.me/whatsapp:// spellings are the same sender
        # (owner-check-l), not a no-identity spelling.
        # JID and link spellings are the same sender too
        # (owner-check-m): ``1555@c.us`` /
        # ``1555@s.whatsapp.net`` (the inbound JID shape),
        # ``https://wa.me/...`` and
        # ``whatsapp://send?phone=...`` read no identity.
        # Group / LID JIDs are no sender identity
        # (owner-check-n), never a phone.
        if text.endswith(("@g.us", "@lid")):
            return None
        for suffix in ("@c.us", "@s.whatsapp.net"):
            if text.endswith(suffix):
                text = text[:-len(suffix)].strip()
                # Device JID ``1555:5@...`` is the same sender;
                # agent:device ``1555:5:6@...`` too
                # (owner-check-o).
                text = re.sub(r"(:\d+)+$", "", text)
                break
        if ("send?" in text or "send/?" in text) and (
                text.startswith(("whatsapp://send?",
                                 "whatsapp://send/?"))
                or "api.whatsapp.com/send?" in text
                or "api.whatsapp.com/send/?" in text):
            match = re.search(r"[?&]phone=([^&]+)", text)
            text = _decoded(match.group(1)) if match else ""
        for prefix in ("https://wa.me/", "http://wa.me/",
                       "whatsapp://", "whatsapp:", "tel:", "wa.me/"):
            if text.startswith(prefix):
                text = text[len(prefix):].strip()
                break
        # wa.me query/fragment and percent phone spellings are
        # the same sender (owner-check-o):
        # ``wa.me/1555?text=hi`` / ``wa.me/%2B1555`` read none.
        text = _decoded(text.split("?")[0].split("#")[0])
        # Owner-check-h: unicode/fullwidth digits canonicalized
        # to a shadow "+<arabic digits>" identity that never
        # matched the ASCII whitelist; fold decimal digits to
        # ASCII, and a leading zero is no country code.
        folded = "".join(
            str(unicodedata.decimal(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in text)
        # Dot-grouped and ``00`` international spellings are the
        # same sender (owner-check-k): ``+1.555.123.4567`` and
        # ``0015551234567`` read no identity beside ``+1...``.
        digits = re.sub(r"[\s\-()./]", "", folded)
        if digits.startswith("00"):
            digits = "+" + digits[2:]
        match = _WHATSAPP_DIGITS_RE.fullmatch(digits)
        if match is not None and match.group(1).startswith("0"):
            return None
        if match is None:
            return None
        return "whatsapp:+" + match.group(1)
    return None


def owner_flag(value: Any) -> bool:
    """Owner authority flag: only the true JSON/Python bool grants.

    ``owner="false"`` / ``1`` / ``"yes"`` previously read truthy and
    cleared the emergency stop / resumed pauses / granted tools
    (owner-check-b 2026-12-26)."""
    return value is True


def owner_actor_or_empty(value: Any, *, max_len: int = 200) -> str:
    """Bounded single-line actor/reason text; garbage reads empty,
    never a repr riding into audit/state.  A garbage ``max_len``
    (container crashed the slice, negative read a lookalike prefix)
    falls back to the default bound (owner-check-d)."""
    if not isinstance(value, str):
        return ""
    if type(max_len) is not int or not 0 < max_len <= 100000:
        max_len = 200
    # Window first: a megabyte actor was split-scanned whole
    # before the cap applied (owner-check-h).
    raw = str.__str__(value)[:max_len * 8 + 4096]
    if _unsafe_text(raw):
        return ""
    text = " ".join(raw.split())
    # Pure invisible fillers (braille blank / Hangul filler) are
    # no actor substance (owner-check-k).
    from .principal_names import _INVISIBLE_FILLERS
    # Filler glyphs mixed into real text are a shadow spelling
    # too (owner-check-n), not only pure-filler text.
    if any(ch in _INVISIBLE_FILLERS for ch in text):
        return ""
    if not any(not unicodedata.category(ch).startswith("M")
               and unicodedata.category(ch) != "Cf"
               and ch not in _INVISIBLE_FILLERS for ch in text):
        return ""
    if _secret_text(text):
        return ""
    return text[:max_len]


def stored_flag(value: Any, *, garbage: bool = False) -> bool:
    """Stored boolean judgement: canonical True/1 and False/0/None
    read as themselves; anything else (``"false"`` text included)
    reads ``garbage`` -- callers pick fail-closed per surface."""
    if value is True or (type(value) is int and value == 1):
        return True
    if value is False or value is None or (type(value) is int and value == 0):
        return False
    return garbage


#: Migration warnings shown on the owner face; a longer stock list
#: is truncated fail-closed, never rendered whole.
MAX_OWNER_WARNINGS = 50
MAX_OWNER_WARNING_CHARS = 500


def owner_label(value: Any, max_len: int = 128) -> str:
    """Bounded single-line label; garbage/container reads empty.

    Delegates to profile_value.judge_single_line (control/bidi/
    surrogate rejection); overlong reads empty, never truncated
    into a lookalike identity/status.
    """
    judged = judge_single_line(value, max_len)
    from .principal_names import _INVISIBLE_FILLERS
    if (not judged or _unsafe_text(judged) or _secret_text(judged)
            or any(ch in _INVISIBLE_FILLERS for ch in judged)):
        return ""
    return judged


def owner_subtree(value: Any) -> Tuple[str, ...]:
    """Owner subtree judgement: a collection of valid principals.

    A bare string is NOT a subtree -- ``"alice" in "alicebob"``
    substring membership let a tampered subtree pass the audit
    scope check and ``list(subtree)`` character-split it
    (owner-check-c).  Invalid entries drop, duplicates collapse,
    order is preserved, capped at MAX_PRINCIPALS.
    """
    items = _exact_items(value, MAX_OWNER_SCAN)
    if items is None:
        return ()
    out: List[str] = []
    seen = set()
    for item in items:
        canonical = principal_or_none(item)
        # Case shadow spellings are one subtree member
        # (owner-check-l); variant-namespace spellings too
        # (owner-check-o).
        key = _bare_identities(canonical) if canonical else set()
        if canonical is None or key & seen:
            continue
        seen |= key
        out.append(canonical)
        if len(out) >= MAX_PRINCIPALS:
            break
    return tuple(out)


def owner_warnings(value: Any) -> List[str]:
    """Migration warnings judgement: list of bounded single lines.

    A bare string character-split into one-letter warnings and
    container entries rode repr (secret included) onto the owner
    face, unbounded (owner-check-c).
    """
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    seen = set()
    for item in _exact_items(value, MAX_OWNER_SCAN):
        judged = judge_single_line(item, MAX_OWNER_WARNING_CHARS)
        if judged:
            # Owner-check-h: shadow spellings listed one warning
            # twice and split secrets rode the migration notes.
            judged = " ".join(judged.split())
            # Fullwidth/homoglyph spellings are one warning
            # (owner-check-k), listed once under the first form.
            # Wrapped/leet/variant spellings are one warning
            # too (owner-check-p): ``[warning] note`` /
            # ``warn1ng note`` / ``warning`` + bullet + ``note``
            # listed beside ``warning note``.
            base = " ".join(
                token.strip("()[]{}<>'\"`,.!*?;:" + _VARIANT_PUNCT)
                for token in re.split(
                    r"[\s" + _VARIANT_PUNCT + r"]+",
                    shadow_fold_text(judged)) if token)
            keys = {base}
            for token in base.split(" "):
                keys |= {" ".join(
                    variant if part == token else part
                    for part in base.split(" "))
                    for variant in _leet_variants(token)}
            from .principal_names import _INVISIBLE_FILLERS
            if (judged and not keys & seen
                    and not _unsafe_text(judged)
                    and not any(ch in _INVISIBLE_FILLERS
                                for ch in judged)
                    and not _secret_text(judged)):
                seen |= keys
                out.append(judged)
        if len(out) >= MAX_OWNER_WARNINGS:
            break
    return out


def owner_count(value: Any) -> Optional[int]:
    """Non-negative bounded count, or None when garbage.

    bool/text/container/negative/astronomical counts from a
    tampered store row never read as a real total.
    """
    if type(value) is not int or value < 0 or value > 10 ** 12:
        return None
    return value


def owner_source_is_migration(value: Any) -> bool:
    """Migration source judgement: shadow spellings read true.

    Owner-check-h: ``migration`` + ZWSP / fullwidth spelling read
    as first_registration, hiding the legacy-migration origin."""
    if not isinstance(value, str):
        return False
    raw = str.__str__(value)
    if len(raw) > 256:
        return False
    # Homoglyph / separator / filler spellings are the same
    # origin (owner-check-j): ``m\u0456gration`` hid migration.
    # Wrapped/entity/percent spellings hide the same origin
    # (owner-check-m): ``(migration)`` / ``migr&#97;tion``.
    # Escape/unicode-hyphen/ideographic-dot spellings too
    # (owner-check-n).
    # QP/variant spellings hide the same origin too
    # (owner-check-o): ``migr=61tion`` / ``«migration»``.
    # Leet / non-ASCII-separator spellings hide the same
    # origin too (owner-check-p): ``migr4tion`` /
    # ``migr`` + CJK + ``ation`` read first_registration.
    from .grant_value import _nonascii_separator_copies
    for candidate in [raw] + _nonascii_separator_copies(raw):
        folded = "".join(
            ch for ch in shadow_fold_text(
                _decoded(_qp_decoded(candidate)))
            if ch not in (" -_./|:;,()[]{}<>'\"`,!*?"
                          "\u3002\u00a9\u00b7\u30fb\u2236"
                          "\u2010\u2011\u2012\u2013\u2014"
                          "\u2015\u2212" + _VARIANT_PUNCT))
        if "migration" in _leet_variants(folded):
            return True
    return False


def owner_created_at(value: Any) -> Optional[str]:
    """Owner creation stamp: real past ISO datetime or None.

    Owner-check-h: ``banana`` / year-9999 stamps presented as the
    owner creation time on the owner face."""
    if type(value) is not str or len(value) > 64:
        return None
    # Shadow-digit and lowercase t/z spellings are the same
    # stamp (owner-check-m), not a blank owner face.
    # Entity/QP stamp spellings are the same stamp too
    # (owner-check-o), not a blank owner face.
    decoded = _decoded(_qp_decoded(value.strip()))
    if len(decoded) > 64:
        return None
    text = "".join(
        str(unicodedata.decimal(ch))
        if unicodedata.category(ch) == "Nd" else ch
        for ch in unicodedata.normalize("NFKC", decoded))
    if "T" not in text and "t" in text:
        text = text.replace("t", "T", 1)
    if text.endswith("z"):
        text = text[:-1] + "Z"
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if "T" not in text and " " not in text:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if parsed.year < 2000 or parsed > now + timedelta(seconds=300):
        return None
    return parsed.isoformat()
