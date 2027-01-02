"""Ai-gate approval judgement sole authority (approval-check-b2
2026-12-26, docs/APPROVAL-CHECK-B2-20261226.md).

Shape judgement for the ``ApprovalWorkflow`` (probation/trial gate)
surface only: subject/action text bounds, risk-level and status
vocabularies, approval id / space id tokens, stored epoch sanity.
Who may decide stays with owner_value, the decision reason with
reason_value, permission-centre cards with permission_value, and
text safety itself with draft_value -- this module only fixes the
approval caps and vocabularies so the write face, the stored-row
read face and the legacy migration judge identically.

Before this, submit accepted a list subject/action (sqlite bind
crash on the ledger, repr in memory), an empty or ``role:``
requester (anyone could then decide the orphan request), a garbage
risk level verbatim, a list space_id str()-ified into a fake Space,
and unbounded newline subjects riding into audit/push titles; a
list request id crashed every read/decide face with TypeError; a
stored ``inf`` created_at crashed workflow startup with
OverflowError; ``approval_space_visible`` split a bare-string
principals argument into characters and matched roles by substring.
"""
from __future__ import annotations

import math
import re
import time
import unicodedata
from typing import Any, Optional

from .draft_value import (
    clean_draft_body, clean_draft_label, draft_body_or_none,
    draft_label_or_none)
from src.common.policy_value import JOINER_CHARS, has_substance
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import RISK_LEVEL_NAMES
from src.common.policy_value import SHADOW_IL_VARIANTS
from src.common.distill_value import bare_email_text as _bare_email

#: Subject becomes the approval title / push headline: one line.
MAX_SUBJECT_CHARS = 500
#: Action is the human-readable summary of what would run.
MAX_ACTION_CHARS = 5000
#: Same cap as the gateway space_id payload.
MAX_SPACE_ID_CHARS = 200
MAX_APPROVAL_ID_CHARS = 128

RISK_LEVELS = frozenset(RISK_LEVEL_NAMES)
STATUSES = frozenset({"pending", "approved", "rejected"})

#: Stored epochs outside this band are corruption, not dates
#: (2000-01-01 .. 2100-01-01 UTC); bool is never an epoch.
_MIN_EPOCH = 946684800.0
_MAX_EPOCH = 4102444800.0

_ID_RE = re.compile(r"[^\s\x00-\x1f\x7f]{1,128}")

# approval-check-f: the authority itself judged with isinstance, so
# evil str/dict/list/int subclasses fabricated approved status,
# identities, targets and counts, and secret-shaped text rode every
# approval face. Exact types only, raw length before any scan, and
# secret shape delegated to session_value (redaction authority).
_RAW_SLACK = 1024


def _labelled_value(text: str) -> bool:
    """Hyphen-labelled PII / synonym-secret / leet-sensitive
    value (approval-check-p).

    ``身份证号-<number>`` / ``magic_link-<value>`` /
    ``credit-score-750`` / ``passw0rd`` rode subject,
    identity and target faces past the colon-label PII scan
    while tag/department/member faces already refused them.
    Judgement delegates to the redaction/retention/privacy
    authorities on separator-folded copies (member-check-k
    shape; importing member_value itself breaks the
    file-loaded approval authority, its relative imports
    leave the package); the prefix-token tail check
    (department-check-d shape)
    covers ``credit-score-750``, whose folded copies the
    member authority does not read.  Bare topic words and
    prose (password manager, credit score explained,
    token_count) keep.
    """
    if _bare_email(text):
        return False
    # Count/identity assignment keep (approval-check-n:
    # token_count=5 is a count, not a labelled secret; the
    # mascot delegate below reads it labelled).
    if re.fullmatch(
            r"(?i)(?:token[_ ]?count|author|name"
            r"|country[_ ]?code)\s*[:=]\s*[^\s]{1,64}", text):
        return False
    # Prose gate (goal-check-h shape): a spaced title with
    # no digit/colon tail (password-manager review) is
    # prose, not a labelled value; identity tokens carry
    # no space and still judge below.
    if " " in text and not any(
            ch.isdigit() or ch in ":\uff1a" for ch in text):
        return False
    # approval-check-q: pin-is (my pin is 1234) and
    # dot/slash/leet labelled values (magic.link.<value>,
    # magic/link/<value>, credit.sc0re.750,
    # magic_1ink-<value>) rode subject/target/decision
    # beside the hyphen forms already refused; judgement
    # delegates to the mascot labelled-text authority
    # (profile dot/slash/leet folding inside it).  Spaced
    # leet labels (magic_1ink <value>, credit sc0re 750)
    # fold only the label tokens, the value keeps its
    # digits (member-check-l shape); pin count / bank
    # account explained / version prose keeps.
    from .mascot_value import _labelled_bad_text

    if _labelled_bad_text(text):
        return True
    tokens = text.split()
    if len(tokens) >= 2:
        from .retention_value import _LEET_WORD

        for one in SHADOW_IL_VARIANTS:
            folded = " ".join(
                [token.translate(_LEET_WORD).replace("l", one, 1)
                 if one == "i" else token.translate(_LEET_WORD)
                 for token in tokens[:-1]] + [tokens[-1]])
            if folded != text and _labelled_bad_text(folded):
                return True
    from .privacy_value import _is_plaintext_field
    from .redaction import pii_violations
    from .retention_value import _joined_secret

    if _is_plaintext_field(text) and any(
            ch.isdigit() or ch == "@" for ch in text):
        return True
    for copy in {text, text.replace("-", " "),
                 text.replace("-", "\uff1a")}:
        if pii_violations(copy) or _joined_secret(copy):
            return True
    from .redaction import _is_pii_key

    # PII prefix only, single-token tail: a plaintext prefix
    # (password manager review) is prose, and the member
    # authority above already judges synonym-secret values.
    for match in re.finditer(r"[-_:\s\uff1a]", text):
        prefix, suffix = text[:match.start()], text[match.end():]
        if not prefix or not suffix or " " in suffix:
            continue
        if _is_pii_key(prefix) \
                and (any(ch.isdigit() for ch in suffix)
                     or len(suffix) >= 12):
            return True
    return False


def _strip_emails(text: str) -> str:
    # Recipient email in approval reason prose is the identity
    # being approved, not a credential/PII ride (ci45 inbox
    # triage); labelled email: still judges via caller checks
    # on the original text where applicable.
    return re.sub(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        "对方", text)


def _secret(text: str) -> bool:
    if _bare_email(text):
        return False
    text = _strip_emails(text)
    from .session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    # approval-check-n: synonym labels (reset_code=...,
    # magic_link=...), split secrets (s k-...) and variant
    # colon labels (token<U+2236>...) rode subject/action
    # past the session scan; payload secret-text is the
    # authority for those shapes (grant-check-o), prose
    # (password manager, token_count=5) keeps.
    from .payload_value import secret_text

    if secret_text(text):
        return True
    # approval-check-m: encoded / unicode-hyphen secrets
    # (%73k-..., sk&#45;..., sk<U+2010>...) rode subject,
    # action, scope and decision payloads past the raw scan;
    # decoding delegates to the protocol authority, hyphens
    # fold to the plain separator (calendar-check-h shape).
    # Bare %/& prose (100% coverage, fish & chips) keeps.
    from .protocol_value import decoded_identity_text

    decoded = decoded_identity_text(text)
    folded = "".join(
        "-" if ch in "\u2010\u2011\u2012\u2013\u2014\u2015"
        "\u2212\ufe58\ufe63\uff0d" else ch
        for ch in decoded)
    return folded != text and secret_shaped_text(folded)


def _pii_text(text: str) -> bool:
    """Labelled PII on approval text faces only; a bare email
    identity keeps (approval-check-o, permission-check-k
    shape).  Subject/action/target/presentation/decision
    text rode labelled ID/phone/voter values into audit,
    push titles and executed payloads while sibling text
    authorities already refused them."""
    if _bare_email(text):
        return False
    # ci55: prefixed system ids (apr_000000000001) are
    # identifiers, not phone PII (ci50 bare-identifier shape).
    from .profile_value import _bare_identifier_shape

    if _bare_identifier_shape(text.strip()):
        return False
    from .redaction import pii_violations

    # ci-cluster-shard20: labelled email refuses; recipient
    # prose keeps.  ci-other-cluster-a: judging the original
    # text made any later colon (``要点：500 pcs``) turn the
    # recipient email into labelled PII, 500ing inbox triage
    # request-send -- judge the email-stripped copy, and
    # refuse an explicitly email-labelled value on the
    # original text.
    if re.search(
            r"(?i)(?:e-?mail|\u90ae\u7bb1|\u90ae\u4ef6\u5730\u5740)"
            r"\s*[:\uff1a=]\s*"
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return True
    stripped = _strip_emails(text)
    return bool(pii_violations(stripped)) \
        or _labelled_value(stripped)


def _entity_or_injection_identity(text: str) -> bool:
    """Entity/injection/edge spelling is a second identity.

    ``alice&ampbob`` / ``alice&copybob`` / ``alice;bob`` /
    ``alice,bob`` / ``alice#bob`` / ``.alice`` /
    ``alice..bob`` / ``[alice]`` / ``alice<U+3002>bob`` rode
    space/approval/binding/scope/rule/exact-token faces
    beside the bare identity while sibling authorities
    already refused them (approval-check-m).  Named-entity
    judgement delegates to the grant authority; ``AT&T``,
    café, ``alice.bob`` and ``alice@bob`` keep.
    """
    from .grant_value import _named_entity_shadow

    if _named_entity_shadow(text):
        return True
    # approval-check-n: QP (alice=20bob, role=3aadmin) and
    # variant punctuation (alice<U+2010>bob, agent<U+2236>
    # alice, alice<U+00B7>bob) second identities rode every
    # approval face; judgement delegates to the catalog
    # encoded-variant authority (grant-check-o).  Backslash
    # is exempted here only so a Windows path target keeps;
    # identity faces refuse it via the component authority.
    from .catalog_value import _encoded_variant_refused

    if _encoded_variant_refused(text.replace("\\", "/")):
        return True
    if any(ch in text for ch in ";,#<>\u3002"):
        return True
    # approval-check-o: combining overlay marks (a<U+0336>lice)
    # and trailing variant dots (alice<U+2022>) split one
    # visual identity beside the bare one; overlay judgement
    # delegates to the principal authority.
    from .principal_names import overlay_mark_refused

    if overlay_mark_refused(text):
        return True
    # approval-check-p: hyphen-labelled PII/synonym-secret
    # and leet-sensitive spellings posed as identities
    # beside the bare name (see _labelled_value).
    if _labelled_value(text):
        return True
    return text[:1] in (".", "[", "(", "\u00ab",
                        "\u2022", "\u00b7") \
        or text[-1:] in (".", "]", ")", "\u00bb",
                         "\u2022", "\u00b7") \
        or ".." in text


def _exact_text(value: Any, cap: int) -> Optional[str]:
    """Exact str within raw bound, or None (hooks never run)."""
    if type(value) is not str or len(value) > cap + _RAW_SLACK:
        return None
    return value


# approval-check-g: draft_value refuses Cc/Cf only, so Zl/Zp line
# separators, CGJ and variation-selector/tag suffixes split one
# visual identity into shadow spellings on every approval face.
_FORMAT_KEEP = frozenset(JOINER_CHARS)
# approval-check-k: private-use (Co) / unassigned (Cn) codepoints
# and invisible fillers (braille blank, Hangul/Khmer fillers,
# object replacement) rode every approval face as shadow
# spellings beside the visible one; sibling authorities
# (grant/cost/audio) already refused them, approval did not.
_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


def _invisible(text: str, *, body: bool = False) -> bool:
    for char in text:
        code = ord(char)
        if body is True and char in "\n\t":
            continue
        if char in _FILLERS:
            return True
        if code == 0x034F or 0xE0000 <= code <= 0xE01EF:
            return True
        if body is not True and 0xFE00 <= code <= 0xFE0F:
            return True
        category = unicodedata.category(char)
        # Me enclosing marks (U+20D0-U+20F0) are shadow
        # suffixes on every approval face (redteam-check-e).
        if category in ("Cc", "Cs", "Zl", "Zp", "Me", "Co", "Cn") \
                or 0x20D0 <= code <= 0x20F0:
            return True
        if category == "Cf" and char not in _FORMAT_KEEP:
            return True
    return False


def _noncharacter(text: str) -> bool:
    return any(0xFDD0 <= ord(ch) <= 0xFDEF
               or (ord(ch) & 0xFFFE) == 0xFFFE for ch in text)


_has_substance = has_substance  # sole authority (ci-other-cluster-a18)


def _reserved_identity(text: str) -> bool:
    # One authority (principal-check-l): reserved placeholders
    # and namespace prefixes judge in principal_names; the
    # duplicate table here is deleted, not kept in parallel.
    from .principal_names import reserved_principal_identity

    if reserved_principal_identity(text):
        return True
    # approval-check-p: leet reserved placeholders
    # (nu11/gl0bal_legacy) and non-ASCII namespace spellings
    # (human<CJK>alice, role<emoji>alice) posed beside the
    # bare identity while label/department faces already
    # refused them; folding delegates to the catalog/grant
    # authorities, judgement to the principal authority.
    # alice<CJK>bob and pure CJK identities keep.
    from .catalog_value import _leet_reserved_refused
    from .grant_value import _nonascii_separator_copies
    # approval-check-q: synonym namespace non-ASCII
    # spellings (account<CJK>alice, worker<emoji>alice)
    # posed beside the bare identity while the colon form
    # and member/mascot faces already refused them; the
    # stem table delegates to the mascot authority.
    # alice<CJK>bob keeps.
    from .mascot_value import _synonym_namespace_refused

    return _leet_reserved_refused(text) \
        or _synonym_namespace_refused(text) or any(
            reserved_principal_identity(copy)
            for copy in _nonascii_separator_copies(text))


def _component_identity(text: str) -> bool:
    """One path-component identity, never a Windows alias.

    CON/con.txt/nul/COM1, trailing dot, ADS colon and slash
    ids rode every approval face beside the bare identity
    while space/member/oauth already refused them
    (redteam-check-m); judgement delegates to the path
    authority, café/Chinese identities keep.
    """
    if _bare_email(text):
        return True
    from .path_value import component_or_none

    return component_or_none(text) is not None


def _joiner(text: str) -> bool:
    """Joiner inside an identity token splits the identity.

    Subject/body labels keep legitimate ZWNJ names; identity
    tokens (space/approval/binding/scope/status) refuse it
    (redteam-check-e, record-check-c token rule).
    """
    return any(ch in _FORMAT_KEEP for ch in text)


def _mixed_homoglyph(text: str) -> bool:
    # Mixed-script homoglyph spellings (Cyrillic-a "alice") are
    # a shadow identity beside the true one on every approval
    # face; budget/record/company already refused them, approval
    # accepted them (redteam-check-j).  Pure-script names stay.
    from .path_value import mixed_homoglyph

    return mixed_homoglyph(text)


def _shadow_conflict(value: dict, known) -> bool:
    """Two spellings of one known field (exact + fullwidth).

    The shadow spelling was silently ignored beside the exact
    one, so a stored binding/rule carried a second consumed /
    amount_cap claim no reader judged (redteam-check-j).
    """
    from .catalog_value import decoded_squashed_key

    def _folds(text: str) -> set:
        # Separator/camel spellings are the same field
        # (amount-cap/amountCap/amount cap beside amount_cap
        # was a second unjudged claim, redteam-check-o;
        # space-check-d canonical folding precedent).
        # approval-check-n: encoded spellings too
        # (amount&#95;cap / %61mount_cap / =61mount_cap
        # beside amount_cap, consum&#101;d beside consumed
        # reading an unconsumed binding); decoding delegates
        # to the catalog key authority (guard-check-d).
        # approval-check-o: leet spellings too (c0nsumed
        # beside consumed, am0unt_cap beside amount_cap,
        # spac3_id beside space_id read a second claim no
        # reader judged).  Both spellings judge: leet
        # folding alone would break the encoded digits.
        leet = text.translate(str.maketrans({
            "@": "a", "0": "o", "1": "i", "3": "e",
            "4": "a", "5": "s", "7": "t", "$": "s"}))
        folds = {decoded_squashed_key(text),
                 decoded_squashed_key(leet)}
        # approval-check-p: namespace-prefixed shadow keys
        # (human:space_id, human<CJK>space_id, role:agent_id)
        # carried a second scope/binding claim beside the
        # exact field; non-ASCII folding delegates to the
        # grant authority, the namespace tail judges as the
        # field itself.  Ordinary extra keys (note) keep.
        from .grant_value import _nonascii_separator_copies

        # approval-check-q: synonym stems too
        # (account:space_id, person:agent_id,
        # account<CJK>space_id beside the exact field).
        stems = ("role", "principal", "human", "agent", "bot",
                 "user", "owner", "space", "company", "system",
                 "admin", "root", "service", "team", "group",
                 "member", "employee", "ceo", "jarvis",
                 "session", "device", "subject", "login",
                 "chief", "guest", "viewer", "assistant",
                 "account", "person", "identity", "contact",
                 "operator", "sender", "author", "creator",
                 "approver", "reviewer", "manager", "leader",
                 "staff", "worker")
        for copy in [text, *_nonascii_separator_copies(text)]:
            stem, found, rest = copy.casefold().partition(":")
            if found and rest and stem in stems:
                folds.add(decoded_squashed_key(rest))
        return folds

    folds = {}
    for known_key in known:
        for fold in _folds(known_key):
            folds[fold] = known_key
    seen = set()
    for key in dict.keys(value):
        if type(key) is not str or len(key) > 4096:
            continue
        name = key if key in known else next(
            (folds[f] for f in _folds(key) if f in folds), None)
        if name is None:
            continue
        # A lone shadow spelling is still a second claim no
        # reader judges; refuse, never silently ignore it.
        if key != name or name in seen:
            return True
        seen.add(name)
    return False


def _canonical_token(text: str) -> str:
    """One identity: NFKC + Zs folding + whitespace collapse."""
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", text))
    return " ".join(folded.split())


def _canonical_label(text: str) -> str:
    """Display/target label: NFC + Zs folding, fullwidth kept."""
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", text))
    return " ".join(folded.split())


def _judged_cap(cap: Any) -> Optional[int]:
    return int_in_range_or_none(cap, 1, MAX_ACTION_CHARS)


def subject_or_none(value: Any) -> Optional[str]:
    """Non-empty single-line subject within cap, or None."""
    if _exact_text(value, MAX_SUBJECT_CHARS) is None \
            or _invisible(value) or _noncharacter(value):
        return None
    raw = draft_label_or_none(value)
    text = _canonical_label(raw) if raw else raw
    if not text or len(text) > MAX_SUBJECT_CHARS or _secret(text) \
            or _pii_text(text) \
            or _invisible(text) or not _has_substance(text):
        return None
    return text


def action_or_none(value: Any) -> Optional[str]:
    """Non-empty action summary within cap, or None."""
    if _exact_text(value, MAX_ACTION_CHARS) is None:
        return None
    text = draft_body_or_none(value)
    if not text or len(text) > MAX_ACTION_CHARS or _secret(text) \
            or _pii_text(text) \
            or _invisible(text, body=True) or _noncharacter(text) \
            or not _has_substance(text):
        return None
    return unicodedata.normalize("NFC", text)


def space_id_or_none(value: Any) -> Optional[str]:
    """Space id token, "" for unset/legacy, None when invalid.

    Callers distinguish unset (legacy visibility rules) from a
    garbage space claim (fail closed, never a repr Space).
    """
    if value is None:
        return ""
    if _exact_text(value, MAX_SPACE_ID_CHARS) is None \
            or _invisible(value) or _noncharacter(value) \
            or _joiner(value):
        return None
    raw = draft_label_or_none(value)
    text = _canonical_token(raw) if raw else raw
    if text is None or len(text) > MAX_SPACE_ID_CHARS or _secret(text) \
            or _invisible(text):
        return None
    if text and (any(ch.isspace() for ch in text)
                 or _entity_or_injection_identity(text)
                 or _reserved_identity(text)
                 or _mixed_homoglyph(text)
                 or not _component_identity(text)
                 or not _has_substance(text)):
        return None
    return text


_SYSTEM_SLIP_RE = re.compile(r"apr_[0-9a-f]{12}")


def approval_id_or_none(value: Any) -> Optional[str]:
    """Approval id token, or None (bad ids read as missing)."""
    if _exact_text(value, MAX_APPROVAL_ID_CHARS) is None \
            or _invisible(value) or _noncharacter(value) \
            or _joiner(value):
        return None
    text = _canonical_token(value)
    # System-minted slip (ApprovalWorkflow.submit: apr_<12 hex>):
    # the hex tail is opaque, so an all-digit tail that happens
    # to contain a phone-shaped run (CI 53344758491 shard 31:
    # apr_018932031122) is an identifier, not labelled phone
    # PII.  The entity/labelled scan must not refuse the very
    # ids the system mints -- probation then raised "invalid
    # approval slip shape" and assign surfaced a bogus 404.
    # Every other check (secret/reserved/component/...) still
    # judges the slip; non-slip labelled values still refuse.
    minted_slip = _SYSTEM_SLIP_RE.fullmatch(text) is not None
    if not _ID_RE.fullmatch(text) or _secret(text) \
            or _invisible(text) \
            or (not minted_slip
                and _entity_or_injection_identity(text)) \
            or _reserved_identity(text) \
            or _mixed_homoglyph(text) \
            or not _component_identity(text) \
            or not _has_substance(text):
        return None
    return text


def _decoded_vocab(value: str) -> str:
    """Vocabulary word after entity/percent/escape/QP decode.

    approval-check-n: an encoded spelling read unknown --
    a stored ``reject&#101;d`` fell through to pending in
    the workflow read (resurrected decision), encoded
    expired/executed read no terminal status.  Decoding
    delegates to the protocol authority; QP is the one
    encoding it does not cover.  Garbage stays garbage.
    """
    from .protocol_value import decoded_identity_text

    decoded = decoded_identity_text(value)
    if "=" in decoded:
        decoded = re.sub(
            r"=([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16)), decoded)
    # approval-check-o: wrapped / variant-tail / leet
    # spellings ([rejected], approved<U+3002>, appr0ved,
    # [executed]) read unknown, so a stored terminal
    # decision fell through to pending / no terminal
    # status; fold to the true word, garbage stays garbage
    # (permission-check-k protective fold shape).
    word = _canonical_token(decoded).strip(
        "[]()\u00ab\u00bb\u2022\u00b7\u3002.,;:"
        "\u3010\u3011\u300a\u300b")
    # approval-check-q: Chinese-bracket and dot/slash
    # spellings (【approved】, a.pproved, appr/oved,
    # 【HIGH】, h.igh) read unknown, so a stored terminal
    # decision fell through to pending; fold to the true
    # word (training/distill dot-slash precedent), garbage
    # stays garbage.
    word = re.sub(r"(?<=[A-Za-z])[./](?=[A-Za-z])", "", word)
    return word.translate(str.maketrans({
        "@": "a", "0": "o", "1": "i", "3": "e",
        "4": "a", "5": "s", "7": "t", "$": "s"}))


def risk_level_or_none(value: Any) -> Optional[str]:
    """Canonical risk level, or None for unknown/garbage."""
    if _exact_text(value, 64) is None:
        return None
    level = _decoded_vocab(value).upper()
    return level if level in RISK_LEVELS else None


def stored_risk_level(value: Any) -> str:
    """Stored risk read: unknown reads HIGH, never LOW.

    A corrupted risk cell must not present a gate request as
    low-risk to the human deciding it.
    """
    return risk_level_or_none(value) or "HIGH"


def status_or_none(value: Any) -> Optional[str]:
    """Canonical approval status, or None for unknown/garbage."""
    if _exact_text(value, 64) is None:
        return None
    status = _decoded_vocab(value).lower()
    return status if status in STATUSES else None


def epoch_or_none(value: Any) -> Optional[float]:
    """Finite in-band epoch float, or None (bool/inf/huge refuse)."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and not _MIN_EPOCH <= value <= _MAX_EPOCH:
        return None
    epoch = float(value)
    if not math.isfinite(epoch) or not _MIN_EPOCH <= epoch <= _MAX_EPOCH:
        return None
    return epoch


def clean_stored_subject(value: Any) -> str:
    """Stored subject read: one bounded clean line, "" if none."""
    if type(value) is not str:
        return ""
    text = clean_draft_label(value[:MAX_SUBJECT_CHARS * 4],
                             MAX_SUBJECT_CHARS)
    return "" if _secret(text) or _pii_text(text) \
        or _invisible(text) \
        or _noncharacter(text) else text


def clean_stored_action(value: Any) -> str:
    """Stored action read: bounded clean body, "" if none."""
    if type(value) is not str:
        return ""
    text = clean_draft_body(value[:MAX_ACTION_CHARS * 4],
                            MAX_ACTION_CHARS)
    return "" if _secret(text) or _pii_text(text) \
        or _invisible(text, body=True) \
        or _noncharacter(text) else text


#: Desktop approval-binding record caps (approval-check-c).
MAX_BINDING_KIND_CHARS = 64
MAX_FINGERPRINT_CHARS = 256
_BINDING_TEXT_FIELDS = (
    ("session_id", MAX_SPACE_ID_CHARS, True),
    ("space_id", MAX_SPACE_ID_CHARS, True),
    ("bot_key", MAX_SPACE_ID_CHARS, True),
    ("kind", MAX_BINDING_KIND_CHARS, False),
    ("fingerprint", MAX_FINGERPRINT_CHARS, False),
)


def binding_record_or_none(value: Any) -> Optional[dict]:
    """Canonical desktop approval-binding record, or None.

    Whitelist only: extra keys (token/approval_id/...) never ride
    into the binding file or back out of it. ``consumed`` must be
    a real bool -- ``"false"`` read truthy once marked a fresh
    binding already consumed. Identity fields are text tokens,
    never containers whose repr could match a repr-shaped claim.
    """
    if type(value) is not dict:
        return None
    if _shadow_conflict(value, {
            "session_id", "space_id", "bot_key", "kind",
            "fingerprint", "created_at", "expires_at",
            "consumed", "consumed_at"}):
        return None
    out: dict = {}
    for name, cap, allow_empty in _BINDING_TEXT_FIELDS:
        raw = dict.get(value, name, "")
        if _exact_text(raw, cap) is None:
            return None
        text = _canonical_token(raw)
        if len(text) > cap or _secret(text) or _invisible(text) \
                or _noncharacter(text) or _joiner(text) \
                or any(ch.isspace() for ch in text):
            return None
        if text and (_entity_or_injection_identity(text)
                     or _reserved_identity(text)
                     or _mixed_homoglyph(text)
                     or (name in ("session_id", "space_id",
                                  "bot_key", "kind",
                                  "fingerprint")
                         and not _component_identity(text))
                     or not _has_substance(text)):
            return None
        if not text and allow_empty is not True:
            return None
        out[name] = text
    created = dict.get(value, "created_at")
    if created is not None:
        created = epoch_or_none(created)
        if created is None:
            return None
        out["created_at"] = created
    expires = epoch_or_none(dict.get(value, "expires_at"))
    if expires is None:
        return None
    out["expires_at"] = expires
    consumed = dict.get(value, "consumed", False)
    if type(consumed) is not bool:
        return None
    out["consumed"] = consumed
    consumed_at = dict.get(value, "consumed_at")
    if consumed_at is not None:
        consumed_at = epoch_or_none(consumed_at)
        if consumed_at is None:
            return None
        out["consumed_at"] = consumed_at
    # Time consistency: a binding created in the future, expiring
    # before it was created, or consumed before creation / without
    # the consumed flag is tampered stock, never a live binding.
    now = time.time() + 300
    created_at = out.get("created_at")
    if created_at is not None and (created_at > now
                                   or out["expires_at"] < created_at):
        return None
    if "consumed_at" in out and (
            not out["consumed"] or out["consumed_at"] > now
            or out["consumed_at"] > out["expires_at"]
            or (created_at is not None
                and out["consumed_at"] < created_at)):
        return None
    return out


#: Center/gate presentation caps (approval-check 2026-12-27).
MAX_IDENTITY_CHARS = 200
MAX_KIND_CHARS = 64
MAX_TARGET_CHARS = 500
MAX_TARGETS = 100
#: Garbage scope identity: never equals a legitimate empty scope,
#: so a tampered approval cannot fingerprint-match a standing rule.
INVALID_IDENTITY = "\x00invalid"


def text_or_empty(value: Any, cap: int = MAX_SUBJECT_CHARS,
                  *, body_vs: bool = False) -> str:
    """Bounded clean single-line text, "" for containers/garbage."""
    judged = _judged_cap(cap)
    if judged is None or type(value) is not str:
        return ""
    text = clean_draft_label(value[:judged * 4], judged)
    return "" if _secret(text) or _pii_text(text) or _invisible(
        text, body=body_vs) or _noncharacter(text) else text


def body_or_empty(value: Any, cap: int = MAX_ACTION_CHARS) -> str:
    """Bounded clean body text, "" for containers/garbage."""
    judged = _judged_cap(cap)
    if judged is None or type(value) is not str:
        return ""
    text = clean_draft_body(value[:judged * 4], judged)
    return "" if _secret(text) or _pii_text(text) \
        or _invisible(text, body=True) \
        or _noncharacter(text) else text


def identity_or_invalid(value: Any) -> str:
    """Scope identity token; garbage reads INVALID_IDENTITY.

    Empty/None is the legitimate legacy unset scope and stays "".
    A container must never str()-ify into a repr identity that a
    repr-shaped rule could match, nor collapse to "" and inherit
    the legacy empty-scope visibility/matching.
    """
    if value is None or (type(value) is str and value == ""):
        return ""
    # ci-red6: canonical system space/company ids (sp-/co- + 16 hex)
    # occasionally read as secret/labelled text below, denying the
    # Space's own members; the exact minted shape is an identity.
    if type(value) is str and re.fullmatch(
            r"(?:sp|co)-[0-9a-f]{16}", value):
        return value
    if _exact_text(value, MAX_IDENTITY_CHARS) is None \
            or _invisible(value) or _noncharacter(value) \
            or _joiner(value):
        return INVALID_IDENTITY
    raw = draft_label_or_none(value)
    text = _canonical_token(raw) if raw else raw
    if not text or len(text) > MAX_IDENTITY_CHARS or _secret(text) \
            or _invisible(text) or _entity_or_injection_identity(text) \
            or _reserved_identity(text) \
            or _mixed_homoglyph(text) \
            or not _component_identity(text) \
            or not _has_substance(text):
        return INVALID_IDENTITY
    if any(ch.isspace() for ch in text):
        return INVALID_IDENTITY
    return text


def targets_or_none(value: Any) -> Optional[list]:
    """Judged target list, or None when any target is garbage.

    A bare string is one target, never split into characters.
    """
    if value is None:
        return []
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple):
        if len(value) > MAX_TARGETS:
            return None
        items = list(value)
    else:
        return None
    from .path_value import mixed_homoglyph

    out = []
    seen_keys = set()
    seen_plain: set = set()
    seen_shadow: set = set()
    for item in items:
        if _exact_text(item, MAX_TARGET_CHARS) is None \
                or _invisible(item) or _noncharacter(item):
            return None
        raw = draft_label_or_none(item)
        text = _canonical_label(raw) if raw else raw
        # A mixed-homoglyph target is a shadow of the true
        # target beside it, never a second target
        # (redteam-check-h; record-check-c identity rule).
        if not text or len(text) > MAX_TARGET_CHARS or _secret(text) \
                or _pii_text(text) \
                or _invisible(text) or not _has_substance(text) \
                or _entity_or_injection_identity(text) \
                or mixed_homoglyph(text):
            return None
        # Fullwidth spelling is the same target beside the
        # canonical one, never a second target (redteam-j).
        key = _canonical_token(text)
        # ci35: a bare identity and its fullwidth spelling are
        # one shadow target (redteam-j), but a path target is a
        # filesystem name -- /tmp/file and /tmp/<fullwidth>file
        # are two distinct files (approval-check-i).
        if key in seen_keys and text not in out \
                and "/" not in text and "\\" not in text:
            return None
        # approval-check-q: leet/case shadow targets
        # (alice beside 4lice, Alice beside alice) rode
        # one scope as two targets; shadow judgement
        # delegates to the grant collection authority.
        # Separator spellings (mary-ann/maryann) and path
        # targets (/tmp/file beside /tmp/f1le, distinct
        # files) keep, exact duplicates still dedupe.
        if "/" not in text and "\\" not in text \
                and text not in out:
            from .grant_value import _shadow_dup

            if _shadow_dup(text, seen_plain, seen_shadow):
                return None
        seen_keys.add(key)
        out.append(text)
    return sorted(set(out))


def count_or_zero(value: Any) -> int:
    """True-int count in a sane band, else 0 (bool/str/NaN refuse)."""
    return int_in_range_or_default(value, 0, 1_000_000, 0)


def scope_is_valid(approval: Any) -> bool:
    """Standing-rule scope shapes all judged (fail-closed matching)."""
    if type(approval) is not dict:
        return False
    if _shadow_conflict(approval, {
            "space_id", "agent_id", "proposer", "submitted_by",
            "targets", "kind", "operation", "action_text"}):
        return False
    if identity_or_invalid(dict.get(approval, "space_id")) \
            == INVALID_IDENTITY:
        return False
    # A present-but-garbage agent_id must not fall through to a
    # proposer claim (0/False/[] are claims, not unset).
    agent = None
    for field in ("agent_id", "proposer", "submitted_by"):
        raw_agent = dict.get(approval, field)
        if raw_agent is not None and raw_agent != "":
            agent = raw_agent
            break
    if identity_or_invalid(agent) == INVALID_IDENTITY:
        return False
    if targets_or_none(dict.get(approval, "targets")) is None:
        return False
    for field, cap in (("kind", MAX_KIND_CHARS),
                       ("operation", MAX_SUBJECT_CHARS),
                       ("action_text", MAX_ACTION_CHARS)):
        raw = dict.get(approval, field)
        if raw is not None and _exact_text(raw, cap) is None:
            return False
        if type(raw) is str and (
                len(raw.strip()) > cap
                or _secret(raw.strip())
                or _pii_text(raw.strip())
                or _invisible(raw.strip(), body=True)):
            return False
    return True


_RULE_TEXT_FIELDS = (
    ("rule_id", MAX_APPROVAL_ID_CHARS), ("fingerprint", 128),
    ("kind", MAX_KIND_CHARS), ("operation", MAX_SUBJECT_CHARS),
    ("action_text", MAX_ACTION_CHARS), ("title", MAX_SUBJECT_CHARS),
    ("created_by", MAX_IDENTITY_CHARS),
    ("source_approval_id", MAX_APPROVAL_ID_CHARS),
)


def rule_record_or_none(value: Any) -> Optional[dict]:
    """Canonical standing-rule record, or None.

    Whitelist only: extra keys (api_key/...) never ride out of the
    rules file into list responses. Container rule_id/fingerprint
    rows are dropped, never repr-matched. Targets keep only judged
    text items; scope identities keep the invalid sentinel so a
    tampered rule can never match a legitimate approval.
    """
    if type(value) is not dict:
        return None
    if _shadow_conflict(value, {
            *(name for name, _ in _RULE_TEXT_FIELDS),
            "targets", "space_id", "agent_id", "amount_cap",
            "created_at"}):
        return None
    out: dict = {}
    for name, cap in _RULE_TEXT_FIELDS:
        raw = dict.get(value, name, "")
        if raw is None:
            raw = ""
        if type(raw) is not str:
            if name in ("rule_id", "fingerprint"):
                return None
            raw = ""
        if name in ("rule_id", "fingerprint"):
            # Over-cap identity truncating into a shorter rule
            # could match another rule; refuse, never truncate.
            if len(raw.strip()) > cap or _noncharacter(raw) \
                    or _invisible(raw) or _joiner(raw):
                return None
            out[name] = _canonical_token(raw)
            if out[name] and (_entity_or_injection_identity(out[name])
                              or _reserved_identity(out[name])
                              or _mixed_homoglyph(out[name])
                              or _secret(out[name])
                              or not _component_identity(
                                  out[name])
                              or not _has_substance(out[name])):
                return None
        else:
            out[name] = text_or_empty(raw, cap)
            if name in ("created_by", "source_approval_id") \
                    and out[name] and (
                    _entity_or_injection_identity(out[name])
                    or _reserved_identity(out[name])
                    or _mixed_homoglyph(out[name])
                    or not _component_identity(out[name])):
                out[name] = ""
    if not out["rule_id"] or not out["fingerprint"]:
        return None
    targets = dict.get(value, "targets") or []
    if type(targets) is str:
        targets = [targets]
    if type(targets) not in (list, tuple):
        targets = []
    from .path_value import mixed_homoglyph

    # approval-check-m: garbage-prefix rows ate the raw cap
    # and hid the true targets behind them (rule read with
    # no targets); bounded wide scan collects judged targets
    # to the cap, garbage never eats it.
    _deduped = {}
    # approval-check-o: 10001 garbage rows ate the 10000
    # scan and hid the true target behind them; wide scan
    # collects judged targets to the cap (workflow-check-h
    # shape).
    for _raw in list(targets)[:100000]:
        if len(_deduped) >= MAX_TARGETS:
            break
        _t = text_or_empty(_raw, MAX_TARGET_CHARS)
        if not _t:
            continue
        _t = _canonical_label(_t)
        if _has_substance(_t) and not mixed_homoglyph(_t) \
                and not _entity_or_injection_identity(_t):
            _deduped.setdefault(_canonical_token(_t), _t)
    out["targets"] = sorted(_deduped.values())
    if "space_id" in value:
        out["space_id"] = identity_or_invalid(
            dict.get(value, "space_id"))
    if "agent_id" in value:
        out["agent_id"] = identity_or_invalid(
            dict.get(value, "agent_id"))
    if "amount_cap" in value:
        cap = dict.get(value, "amount_cap")
        if cap is None:
            out["amount_cap"] = None
        elif type(cap) not in (int, float) or (
                type(cap) is int and abs(cap) > 10**18):
            out["amount_cap"] = INVALID_IDENTITY
        else:
            amount = float(cap)
            out["amount_cap"] = (
                amount + 0.0 if math.isfinite(amount)
                and 0 <= amount <= 10**18 else INVALID_IDENTITY)
    created = epoch_or_none(dict.get(value, "created_at"))
    if created is not None and created <= time.time() + 300:
        out["created_at"] = created
    return out


#: Decision-approval建单面 (approval-check-d 2026-12-27).
#: extra_inputs may carry execution payload (command/path/...), never
#: override what the human was shown (title/operation/reason) and
#: never carry secret-named keys into run inputs.
DECISION_RESERVED_INPUT_KEYS = frozenset({"title", "operation", "reason"})
MAX_DECISION_EXTRA_KEYS = 32


def decision_extra_or_none(value: Any) -> Optional[dict]:
    """Judged extra_inputs copy, or None when garbage/reserved/secret.

    ``None``/empty reads ``{}``.  A non-dict, a reserved key, or a
    secret-named key refuses the whole建单 before any store call --
    silently dropping would execute a different payload than the
    caller built, silently overriding would show the human one
    title/operation and run another.
    """
    if value is None:
        return {}
    if type(value) is not dict or len(value) > MAX_DECISION_EXTRA_KEYS:
        return None
    from .log_value import _secret_key, judged_jsonable

    def _sensitive_decision_key(key: str) -> bool:
        # approval-check-p: nested synonym/leet sensitive and
        # PII keys ({"x": {"magic_link": ...}}, passw0rd,
        # voter_id) rode the executed payload while the top
        # level already refused them; judgement delegates to
        # the event/redaction authorities, leet folded both
        # ways (1 respells l and i).  author/name/token_count
        # keep (auth-check-k metadata precedent).
        from .event_value import _sensitive_key as _event_key
        from .redaction import _is_pii_key

        squashed = "".join(
            ch for ch in key.casefold() if ch.isalnum())
        if squashed in ("author", "name", "tokencount"):
            return False
        variants = {key}
        for one in SHADOW_IL_VARIANTS:
            variants.add(key.translate(str.maketrans({
                "@": "a", "0": "o", "1": one, "3": "e",
                "4": "a", "5": "s", "7": "t", "$": "s"})))
        # approval-check-q: bank/pin/ssh keys (bank_account,
        # pin_code, ssh_key, access_key_id, account_number,
        # national_id, id_number) rode the executed payload
        # top-level and nested while params/payload faces
        # already dropped them; judgement delegates to the
        # mascot sensitive-key authority.  author/name/
        # token_count keep above, country_code keeps.
        from .mascot_value import _secret_key as _mascot_key

        return _mascot_key(key, "v") or any(
            _event_key(variant) or _is_pii_key(variant)
            for variant in variants)

    budget = [10000]

    def _has_secret(node: Any, depth: int = 0) -> bool:
        # Full scan of the judged copy (no 64-item slice a secret
        # could hide behind), node-budgeted; a "<redacted>" key is
        # a secret-shaped key judged_jsonable renamed -- refuse,
        # never execute a silently renamed payload.
        budget[0] -= 1
        if depth > 8 or budget[0] < 0:
            return True
        if type(node) is str:
            # A nested private-use/unassigned/filler key was
            # silently dropped by judged_jsonable, executing a
            # smaller payload than built, and the same shapes
            # rode values as shadow text (approval-check-k).
            return _secret(node) or _pii_text(node) \
                or _invisible(node, body=True) \
                or _noncharacter(node)
        if type(node) is dict:
            # A nested secret-named key was silently dropped
            # by judged_jsonable, executing a smaller payload
            # than built; refuse the whole建单 (redteam-o).
            return any(k == "<redacted>"
                       or (type(k) is str and (
                           _secret_key(k, v)
                           or _sensitive_decision_key(k)))
                       or _has_secret(k, depth + 1)
                       or _has_secret(v, depth + 1)
                       for k, v in node.items())
        if type(node) is list:
            return any(_has_secret(v, depth + 1) for v in node)
        # approval-check-m: an int past the JS safe band rides
        # the executed payload and the sidecar reads back a
        # different number; refuse the whole建单.
        if type(node) is int:
            return abs(node) > 2**53 - 1
        return False

    out: dict = {}
    seen_keys: set = set()
    for key, item in dict.items(value):
        if type(key) is not str or not key or len(key) > 64:
            return None
        # approval-check-o: leet reserved/duplicate keys
        # (t1tle, operat10n, c0unt beside count) rode the
        # executed payload beside the judged spelling.
        canonical_key = "".join(
            ch for ch in _canonical_token(key).casefold()
            .translate(str.maketrans({
                "@": "a", "0": "o", "1": "i", "3": "e",
                "4": "a", "5": "s", "7": "t", "$": "s"}))
            if ch.isalnum())
        if canonical_key in DECISION_RESERVED_INPUT_KEYS \
                or canonical_key in seen_keys \
                or _secret(key) or _invisible(key) \
                or _noncharacter(key) \
                or not _has_substance(key):
            return None
        # approval-check-n/p: leet/synonym sensitive and PII
        # keys (s3cret/t0ken/reset_code/magic_link/voter_id)
        # rode the executed payload; one judgement for the
        # top level and nested keys alike (see
        # _sensitive_decision_key), token_count/author keep.
        if _sensitive_decision_key(key):
            return None
        seen_keys.add(canonical_key)
        # secret-named key: judged_jsonable drops it -- a dropped
        # key refuses the whole建单, never silently executes less.
        if judged_jsonable({key: item}) == {}:
            return None
        judged = judged_jsonable(item)
        if judged is None and item is not None:
            return None
        budget[0] = 10000
        if _has_secret(item):
            return None
        budget[0] = 10000
        if _has_secret(judged):
            return None
        out[key] = _one_zero(judged)
    return out


def _one_zero(node: Any) -> Any:
    """-0.0 in an executed payload is a second zero; one zero."""
    if type(node) is float:
        return node + 0.0
    if type(node) is dict:
        return {k: _one_zero(v) for k, v in node.items()}
    if type(node) is list:
        return [_one_zero(v) for v in node]
    return node


def host_summary_clean(value: Any) -> dict:
    """Whitelist-clean host-command fingerprint summary (read/audit).

    Stored/tampered summaries: only fingerprint fields survive, each
    judged; containers read empty/sentinel, extra secret keys drop.
    A cleaned garbage summary can never match a real request
    (command/actor read ""), and audit payloads built from it never
    ride container reprs.
    """
    from .shell_value import (
        actor_or_none, capabilities_or_none, command_or_none,
        cwd_or_none, max_seconds_or_none, optional_id_or_none,
        secret_names_judged, shell_flag, token_or_none)
    if type(value) is not dict:
        value = {}
    command = command_or_none(dict.get(value, "command")) or ""
    actor = actor_or_none(dict.get(value, "actor")) or ""
    adapter = token_or_none(dict.get(value, "adapter"), 64) or ""
    cwd_raw = dict.get(value, "cwd")
    cwd = cwd_or_none(cwd_raw) if cwd_raw is not None else None
    caps = capabilities_or_none(
        dict.get(value, "capabilities_required"))
    secrets = secret_names_judged(dict.get(value, "secret_names"))
    timeout_raw = dict.get(value, "timeout_seconds")
    timeout = (max_seconds_or_none(timeout_raw)
               if timeout_raw is not None else None)
    space = optional_id_or_none(dict.get(value, "space_id"))
    bot = optional_id_or_none(dict.get(value, "bot_key"))
    return {
        "command": command,
        "adapter": adapter,
        "use_shell": shell_flag(dict.get(value, "use_shell")),
        "actor": actor,
        "cwd": cwd,
        "capabilities_required": sorted(caps) if caps is not None
        else ["\x00invalid-stored"],
        # Legacy summaries missing source read the legacy default;
        # a present-but-garbage source reads "other", never matches
        # a real source claim.
        "source": (token_or_none(dict.get(value, "source"), 64)
                   or ("owner_direct" if "source" not in value
                       else "other")),
        "space_id": space if space is not None else "\x00invalid-stored",
        "bot_key": bot if bot is not None else "\x00invalid-stored",
        "secret_names": sorted(secrets) if secrets is not None
        else ["\x00invalid-stored"],
        "timeout_seconds": timeout if timeout_raw is None
        or timeout is not None else "\x00invalid-stored",
    }


#: Workflow approval statuses (gateway approvals face; ``executed``
#: is the consumed terminal the consumer writes).
WORKFLOW_STATUSES = frozenset({
    "pending", "approved", "rejected", "expired", "superseded",
    "invalidated", "executed"})

REVERSIBILITY_LEVELS = frozenset({
    "reversible", "partially_reversible", "irreversible"})


def row_field(row: Any, key: str) -> Any:
    """Stored-row field read that never runs an evil dict hook.

    A dict subclass ``get`` override could crash the presentation
    face or echo a secret; unbound ``dict.get`` reads the real cell.
    Non-dict rows read missing.
    """
    if type(row) is not dict or type(key) is not str:
        return None
    return dict.get(row, key)


def exact_token_or_empty(value: Any, cap: int = 128) -> str:
    """Exact-str token (kind/status/space), \"\" for anything else.

    A str subclass ``__str__`` override previously hid ``ai_gate``
    kind / ``approved`` status behind ``str(...)`` and bypassed the
    special-kind and terminal gates; containers str()-ified into
    repr identities. Only a true ``str`` within cap, stripped, with
    no whitespace/control/surrogate chars is a token.
    """
    if type(cap) is not int:
        return ""
    if type(value) is not str or len(value) > cap \
            or _invisible(value) or _noncharacter(value) \
            or _joiner(value):
        return ""
    text = _canonical_token(value)
    if not text or len(text) > cap:
        return ""
    if _invisible(text) or any(ch.isspace() for ch in text) \
            or _entity_or_injection_identity(text) \
            or _reserved_identity(text) \
            or _mixed_homoglyph(text) \
            or not _component_identity(text) \
            or not _has_substance(text):
        return ""
    return text


def workflow_status_or_empty(value: Any) -> str:
    """Canonical workflow approval status, \"\" for garbage."""
    if type(value) is not str or len(value) > 64:
        return ""
    text = exact_token_or_empty(_decoded_vocab(value), 64).lower()
    return text if text in WORKFLOW_STATUSES else ""


def presentation_text_or_empty(value: Any, cap: int = 500) -> str:
    """Bounded exact-str presentation text, \"\" for garbage/secret.

    Container label/remedy/category values str()-ified their repr
    (secret included) into the reversibility card the owner reads
    before deciding; secret-shaped text never presents either.
    """
    if type(value) is not str:
        return ""
    text = text_or_empty(value, cap, body_vs=True)
    if not text:
        return ""
    return "" if _secret(text) else text
