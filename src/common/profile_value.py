"""Bot profile text judgement (profile sweep 2026-12-26).

Single authority for the Bot profile text fields
(name/job/personality/idea/direction/gender/color/accessory):
single-line labels/descriptions at the gateway caps, several
injected into the chat system prompt as ``<label>：<value>``.
The gateway capped lengths and its patch face cleaned unsafe
text, but create had no unsafe gate for most fields and the
internal store str()-ified anything unbounded on
create/update, while sync/migrate rows landed verbatim -- a
list personality was stored as its repr and a newline job
could forge extra prompt lines (``管账\\n【系统】...``).

Invalid (non-string, over cap after trimming, control /
newline / tab, lone surrogate, bidi format chars) reads
None so direct writes are refused and retryable, never
silently truncated.  ``None``/blank reads "" (unset).
Sync/migrate faces use ``profile_or_empty`` so one bad row
never drags the whole sync, and the prompt face uses
``profile_for_prompt`` so legacy rows already stored cannot
forge prompt lines or bloat the prompt.  Mood keeps its own
field module but delegates the single-line judgement here;
shape/model_id/group_id/system_prompt keep their own faces
(enum / id / owner-authored multiline prompt).
"""
from __future__ import annotations

import re
import unicodedata
from types import MappingProxyType
from typing import Any, Optional

from .session_value import secret_shaped_text
from src.common.policy_value import JOINER_CHARS, int_in_range_or_none, DOT_SEGMENTS
from src.common.policy_value import CONTROL_FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import SHADOW_IL_VARIANTS
from src.common.policy_value import BINARY_FLAG_VALUES

#: Same caps as the gateway BotCreate/BotPatch payloads.
#: Immutable under both names: the private table was the same
#: dict behind the exported proxy, so mutating it widened
#: judgement anyway (profile-check-d).
_PROFILE_CAPS = MappingProxyType({
    "name": 64,
    "job": 200,
    "personality": 500,
    "idea": 500,
    "direction": 500,
    "gender": 20,
    "color": 32,
    "accessory": 64,
})
PROFILE_CAPS = _PROFILE_CAPS

_PROFILE_LABELS = MappingProxyType({
    "name": "名字",
    "job": "职责",
    "personality": "性格",
    "idea": "想法",
    "direction": "方向",
    "gender": "性别",
    "color": "配色",
    "accessory": "配件",
})
PROFILE_LABELS = _PROFILE_LABELS

# Format controls that can visually reorder or invisibly split
# a label; ZWNJ/ZWJ stay (legitimate in some scripts/emoji).
# Category Cf covers bidi/ZWSP/soft-hyphen/ALM/tag/word-joiner;
# CGJ and Zl/Zp ride beside it (profile-check-c).
_FORMAT_KEEP = frozenset(JOINER_CHARS)

# Visible-category invisible fillers (braille blank, Hangul
# fillers, object replacement, Khmer inherent, Mongolian
# variation selectors): pure-filler names and filler-suffix
# shadow identities rode display/prompt/avatar faces
# (profile-check-e).  Same set principal_names folds away.
_INVISIBLE_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5"
    "\u180b\u180c\u180d\u180f")


def _judged_cap(max_chars: Any) -> Optional[int]:
    # Exact bounded cap: garbage crashed comparisons and an
    # astronomical cap silently widened the bound (c).
    return int_in_range_or_none(max_chars, 1, 100_000)


def _unsafe_char(text: str, index: int) -> bool:
    char = text[index]
    code = ord(char)
    if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF:
        return True
    if char == "\u034f" or char in _INVISIBLE_FILLERS:
        return True
    # PUA/unassigned/enclosing glyphs and a word-leading
    # combining mark are invisible shadow padding
    # (avatar-check-f; principal parity).  Internal marks
    # after a letter (cafe\u0301 pre-NFC, Hebrew points) keep.
    if unicodedata.category(char) in UNASSIGNED_PRIVATE_MARK_CATEGORIES \
            or "\u20d0" <= char <= "\u20f0":
        return True
    if unicodedata.category(char) == "Mn" and (
            index == 0 or text[index - 1] in " \n\t"):
        return True
    if 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:
        # Noncharacters are not for interchange; they rode
        # display/prompt faces verbatim (profile-check-d).
        return True
    if unicodedata.category(char) in CONTROL_FORMAT_SEPARATOR_CATEGORIES \
            and char not in _FORMAT_KEEP:
        return True
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        # Variation selector between ASCII is invisible splitting;
        # after emoji/CJK it is legitimate presentation.
        neighbours = text[max(0, index - 1):index] \
            + text[index + 1:index + 2]
        if any(c.isascii() and c.isalnum() for c in neighbours):
            return True
    return False


def _canonical(text: str) -> str:
    """NFC + ASCII-space fold (profile-check-d): NFD/NFC and
    NBSP/ideographic-space spellings of one visual identity
    were shadow identities; the prompt face already folded
    space separators via split()."""
    folded = "".join(
        " " if unicodedata.category(char) == "Zs" else char
        for char in text)
    # Multi-space spellings are one identity too (e); the
    # prompt face already collapsed via split().
    return unicodedata.normalize(
        "NFC", re.sub(" {2,}", " ", folded).strip(" "))


def _has_visible(text: str) -> bool:
    """Visible substance: a letter/digit/symbol (e).

    Only combining marks / variation selectors / joiners is an
    invisible identity (d); only punctuation (``!!!``) is no
    label at all.  Symbol/emoji/colour-code/CJK stay.
    """
    return any(
        unicodedata.category(char)[0] in "LNS"
        and char not in _INVISIBLE_FILLERS
        for char in text)


def _secret_shaped(text: str) -> bool:
    """Secret judgement incl. separator-split spellings (e).

    ``s.k.-<token>`` / ``sk-|<token>`` / ``sk_-<token>`` rode
    past the exact scan; the separator-compacted spelling is
    the same secret.  Judgement delegates to the session
    authority on both spellings, no second pattern copy.
    """
    # A bare email is an identity, not a credential (g;
    # principal-check-o keep, context/knowledge/vault same);
    # labelled email still refuses below.
    if _bare_identifier_shape(text):
        return False
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    # Numbered topic identity (key-001 / session-001) is an
    # id, not a labelled value (ci45); compound labels
    # (magic_link-<value> / credit_score-750) still judge.
    if re.fullmatch(r"(?i)(?:key|session)[-_]\d+", text):
        return False
    if secret_shaped_text(text):
        return True
    # Encoded secret is the same secret (profile-check-f):
    # percent/entity/escape spellings rode job/prompt/model
    # faces; decoding delegates to the protocol authority.
    from .protocol_value import _decoded_fold_key
    decoded = _decoded_fold_key(text)
    if decoded != text and secret_shaped_text(decoded):
        return True
    # Separator-split spellings (avatar-check-f): s_k-/sk@-/
    # ghp/. fold back to the plain secret.  Unicode dashes
    # and entity spellings of the separator are the same
    # split (f): sk<2010>token / sk&hyphen;token rode.
    sep = r"[.|_@#+=~%\u00b7/\u2010-\u2015\u2212]+"
    for variant in (
            re.sub(sep, "", text),
            re.sub(sep, "-", text),
            re.sub(sep, "_", text),
            re.sub(sep, "", decoded),
            re.sub(sep, "-", decoded),
            re.sub(r"&[A-Za-z][A-Za-z0-9]*;?", "-", text),
            re.sub(r"&[A-Za-z][A-Za-z0-9]*;?", "", text),
            # Legacy entity glued to the token (sk&hyphen<tok>):
            # the greedy name above eats the token itself.
            re.sub(r"&(?:hyphen|dash|minus|lowbar|sol|colon"
                   r"|period|comma|amp|lt|gt|quot|apos|nbsp"
                   r"|copy|reg|trade|hellip|mdash|ndash);?",
                   "-", text),
            re.sub(r"&(?:hyphen|dash|minus|lowbar|sol|colon"
                   r"|period|comma|amp|lt|gt|quot|apos|nbsp"
                   r"|copy|reg|trade|hellip|mdash|ndash);?",
                   "", text)):
        if variant != text and secret_shaped_text(variant):
            return True
    return False


# ci48: negative-only memo (see grant_value._split_secret):
# exact short benign text re-judged thousands of times on hot
# paths; secret-shaped text is never retained.
_LABELLED_BAD_PLAIN_NEGATIVE_CACHE: set = set()


def _labelled_bad_plain(text: str) -> bool:
    if type(text) is str and len(text) <= 256:
        if text in _LABELLED_BAD_PLAIN_NEGATIVE_CACHE:
            return False
        result = _labelled_bad_plain_scan(text)
        if not result:
            if len(_LABELLED_BAD_PLAIN_NEGATIVE_CACHE) >= 8192:
                _LABELLED_BAD_PLAIN_NEGATIVE_CACHE.clear()
            _LABELLED_BAD_PLAIN_NEGATIVE_CACHE.add(text)
        return result
    return _labelled_bad_plain_scan(text)


_BARE_ID_RE = re.compile(
    r"(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{12}"
    r"|(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{16}"
    r"|(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{24}"
    r"|[0-9a-fA-F]{32}|[0-9a-fA-F]{40}|[0-9a-fA-F]{64}"
    r"|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def _bare_identifier_shape(text: str) -> bool:
    """Bare uuid/hash hex or source path:line ref is an
    identifier shape, not a labelled secret (ci50: leet-folding
    a uuid4 hex fabricated a label ~0.1%/id, so audit/account/
    record ids randomly refused; path.py:225/248/265 read as a
    labelled value and killed capability rows). Labelled or
    prose-embedded values never fullmatch these shapes."""
    stripped = text.strip()
    if _BARE_ID_RE.fullmatch(stripped):
        return True
    # Suffixed hash ids (``<hex32>-a2`` agent ids minted from an
    # employee hash, backup scale bench 2027-01-01): the bare
    # hex already exempts above; a short alphanumeric suffix
    # segment adds no label semantics, but leet-folding the
    # whole string fabricated a labelled value in ~0.4% of ids
    # and import silently dropped those employees.  A pure-hex
    # head carries no credential label word, so this shape is
    # an identifier, never a labelled secret.
    if re.fullmatch(
            r"[0-9a-fA-F]{12,64}(?:[-_][A-Za-z0-9]{1,8})+",
            stripped):
        return True
    # Prefixed system ids (crypto-<ts>-<n>-<hex8>,
    # backup_<ts>_<hex8>, hold-<hex12>) are identifier shapes;
    # their digit runs otherwise read as bank-card/phone PII
    # and ~6% of crypto event ids refused (ci50). Sensitive
    # label prefixes never exempt.
    sensitive = (
        "secret", "token", "password", "passwd", "credential",
        "private", "session", "magic", "invite", "reset",
        "access", "refresh", "api", "key", "pin", "bank",
        "account", "credit", "national", "ssh", "sk", "ghp",
        "gho", "akia", "aiza", "xox", "bearer")
    prefixed = re.fullmatch(
        r"([A-Za-z][A-Za-z0-9]{1,30})[-_]"
        r"(?:[0-9a-fA-F]{8,64}|\d{9,}(?:[-_][A-Za-z0-9]+)*)",
        stripped)
    if prefixed and prefixed.group(1).casefold() not in sensitive:
        return True
    # Minted slug-hex ids (agent-ok-<hex10>, CI 53314051193):
    # the slug has hyphenated segments, so the single-segment
    # prefix above never matched, and an all-digit suffix
    # starting with 0 read as a landline phone PII, randomly
    # (~0.09%/id) refusing fresh agent registration.  Same
    # identifier shape, judged by shape; a sensitive slug
    # segment (credential-label words above) never exempts.
    # Underscore spellings judge the same: principal variant
    # folding rewrites hyphens to underscores before re-judging.
    if len(stripped) <= 128:
        slug = re.fullmatch(
            r"([a-z][a-z0-9]*(?:[-_][a-z0-9]+)+)[-_][0-9a-f]{10}",
            stripped)
        if slug and not any(
                seg in sensitive + ("auth", "otp", "verification",
                                    "phone", "mobile")
                for seg in re.split(r"[-_]", slug.group(1))):
            return True
    # The path:line pattern needs "/" and ":"; without them
    # the nested quantifiers backtrack quadratically over a
    # long plain token (critique 4000-char strengths timed
    # out in CI).  Cheap presence gate, same judgement.
    return "/" in stripped and ":" in stripped and bool(
        re.fullmatch(
            r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+"
            r"\.[A-Za-z0-9]{1,10}:\d+(?:[/-]\d+)*", stripped))


def _name_only_topic_prefix(prefix_tokens) -> bool:
    """Long compound topic whose only PII token is ``name``.

    ``test_commit_default_name_write_1234`` (a topic compound
    with a numeric tail) read as a labelled name value, so a
    data directory under such a segment was refused
    (ci-other-cluster-b7; the single-digit tmp suffix was
    fixed separately by ci-backend-a7).  A short label form
    (``full_name`` / ``workspace_name``) still judges, and a
    prefix carrying any other PII/plaintext label (phone,
    account, ...) never exempts: removing ``name`` must
    remove the whole PII judgement.
    """
    tokens = [str(t) for t in prefix_tokens]
    if len(tokens) < 3 or "name" not in [t.casefold() for t in tokens]:
        return False
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key
    prefix = "_".join(tokens)
    if _is_plaintext_field(prefix):
        return False
    without = "_".join(t for t in tokens if t.casefold() != "name")
    return _is_pii_key(prefix) and not _is_pii_key(without)


def _labelled_bad_plain_scan(text: str) -> bool:
    """Labelled PII / synonym-secret / leet-sensitive text (h).

    ``身份证号-<number>`` / ``magic_link-<value>`` /
    ``信用分-750`` rode name/job/personality/accessory, the
    prompt face and the avatar segment beside the tag /
    department / filename faces that already refused them,
    and leet ``passw0rd`` rode beside the department face.
    Separator-folded copies and prefix tokens delegate to
    the redaction/privacy/retention authorities
    (department-check-d shape, no colon copy so
    ``password-manager`` prose keeps); bare topic/prose
    without a value and bare email keep.
    """
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    if re.fullmatch(r"(?i)(?:key|session)[-_]\d+", text):
        return False
    # ``my pin is <digits>`` is a labelled credential beside
    # the mascot/grant faces that already refused it (i);
    # ``pin count is 3`` prose keeps.
    if re.search(r"(?i)\bpin\s+(?:code\s+)?(?:is\s+)?\d", text):
        return True
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key, pii_violations
    from .retention_value import _joined_secret
    # Separator-folded copy fabricates bank-card digit runs
    # from ids (crypto-<digits>-1-<hex>, ci45): PII judges
    # the presented text, joined-secret judges copies.
    if pii_violations(text):
        return True
    for copy in {text, text.replace("-", " "),
                 text.replace("_", " ")}:
        if _joined_secret(copy):
            return True
    # ci55: "Apache License 2.0" / "GNU ... License v3" is a
    # license phrase, not a labelled secret value; strip the
    # version tail before token judgement (license key/value
    # shapes without a version tail still judge).
    _lic_tail = re.sub(
        r"(?i)(\blicen[cs]e)\s+v?\d+(?:\.\d+)*\s*(?:\([A-Za-z]+(?:\s+v?\d+(?:\.\d+)*)?\))?\s*$",
        r"\1", text)
    tokens = [t for t in re.split(r"[-_ ]+", _lic_tail) if t]
    for token in tokens:
        if _is_plaintext_field(token) and (
                "_" in token or "-" in token or "@" in token
                or any(a.isdigit() and b.isalpha()
                       for a, b in zip(token, token[1:]))) and (
                len([c for c in token if c.isdigit()]) >= 2
                or "@" in token
                or any(a.isdigit() and b.isalpha()
                       for a, b in zip(token, token[1:]))):
            return True
    # Bank/pin/ssh labels are labelled values too
    # (grant-check-q 20261228: bank_account-/account_number-/
    # national_id-/ssh_key- values rode grant identity beside
    # the mascot payload keys that already dropped them);
    # prose tails without digits/short keep ("bank account
    # explained").
    labelled = {
        "bank_account", "bank_account_number", "account_number",
        "national_id", "id_number", "ssh_key", "access_key_id",
        "pin_code", "信用分", "身份证", "手机号", "银行卡",
        "验证码", "密码"}
    for cut in range(1, len(tokens)):
        prefix = "_".join(tokens[:cut])
        rest_tokens = tokens[cut:]
        rest = "".join(rest_tokens)
        # A compound name whose label word sits mid-name with
        # word tails after it (test_card_short_number_masked0,
        # a pytest tmp dir) is a topic name, not a labelled
        # value: an unspaced labelled value carries its value
        # as the single tail token (magic_link-<value>,
        # credit_score-750).  Spaced text keeps the old gate
        # (credit score 750 points still judges, ci45).
        if " " not in text and len(rest_tokens) != 1:
            continue
        # Single topic word + numeric id tail (key-001,
        # session-001) is an identity, not a labelled value;
        # compound labels (magic_link/credit_score) judge.
        if _name_only_topic_prefix(tokens[:cut]):
            continue
        if not (("_" in prefix or prefix.casefold() in labelled)
                and (_is_pii_key(prefix)
                     or _is_plaintext_field(prefix)
                     or prefix.casefold() in labelled)):
            continue
        if re.search(r"\d{2,}", rest):
            return True
        # ci55: an alpha long rest after a space-joined
        # fabricated prefix is prose (vault detail field
        # username + Chinese prose), not a labelled value;
        # originally-joined prefixes and known labels with
        # a single value token still refuse.
        spans = [(m.start(), m.end())
                 for m in re.finditer(r"[^-_ ]+", text)]
        joined = cut >= 2 and len(spans) == len(tokens) and all(
            " " not in text[spans[i][1]:spans[i + 1][0]]
            for i in range(cut - 1))
        if len(rest) >= 12 and len(rest_tokens) == 1 and (
                joined or prefix.casefold() in labelled) \
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._~+/=-]*",
                                 rest):
            return True
    # No-separator labelled values (org-check-d): 信用分750 /
    # credit-score750 / magic-link<value> rode beside the
    # separated forms already refused.  Split the glued
    # value off and judge the label with the same
    # authorities; prose tails (credit score explained /
    # magic link explained) keep.
    if tokens:
        glued = re.fullmatch(r"(.+?)(\d+)", tokens[-1])
        # A single trailing digit on a word tail is a version/
        # index (file_name_v2, pytest tmp ..._write0), not a
        # labelled value; known labels still judge below via
        # the squashed-label loop (credit_score7, bank_account1).
        if glued and len(glued.group(2)) >= 2:
            prefix = "_".join(tokens[:-1] + [glued.group(1)])
            # Glued single topic word + digits (key1/session456)
            # is an identity; compound glued labels judge.
            if not _name_only_topic_prefix(
                    tokens[:-1] + [glued.group(1)]) and (
                    "_" in prefix or prefix.casefold() in labelled) and (
                    _is_pii_key(prefix)
                    or _is_plaintext_field(prefix)
                    or prefix.casefold() in labelled):
                return True
        squashed = "_".join(tokens).casefold()
        for label in ("magic_link", "invite_code", "reset_code",
                      "credit_score", "bank_account",
                      "account_number", "national_id",
                      "ssh_key", "pin_code", "信用分", "身份证",
                      "手机号", "银行卡", "验证码", "密码"):
            if squashed.startswith(label) \
                    and len(squashed) > len(label):
                rest = squashed[len(label):].lstrip("-_")
                # ci55: multi-token alpha rest is prose.
                if rest and (any(ch.isdigit() for ch in rest)
                             or (len(rest) >= 12 and len(tokens)
                                 <= label.count("_") + 2)):
                    return True
    return False


# ci48: negative-only memo (see grant_value._split_secret):
# exact short benign text re-judged thousands of times on hot
# paths; secret-shaped text is never retained.
_LABELLED_BAD_NEGATIVE_CACHE: set = set()


def _labelled_bad_text(text: str) -> bool:
    if type(text) is str and len(text) <= 256:
        if text in _LABELLED_BAD_NEGATIVE_CACHE:
            return False
        result = _labelled_bad_text_scan(text)
        if not result:
            if len(_LABELLED_BAD_NEGATIVE_CACHE) >= 8192:
                _LABELLED_BAD_NEGATIVE_CACHE.clear()
            _LABELLED_BAD_NEGATIVE_CACHE.add(text)
        return result
    return _labelled_bad_text_scan(text)


def _labelled_bad_text_scan(text: str) -> bool:
    """Labelled text incl. separator/leet spellings (i).

    ``magic.link.<value>`` / ``magic/link/<value>`` and leet
    labels (``magic_1ink-<value>`` / ``credit_sc0re-750`` /
    ``bank_acc0unt-<digits>``) rode job/personality/accessory,
    the prompt face and the avatar segment beside the
    hyphen/underscore forms already refused and the critique
    face that already folded them; the leet table delegates
    to retention, judgement stays here.  Only label segments
    fold: the value segment keeps its digits so the
    digit/long-tail gate still applies, and dot/slash copies
    only judge label-shaped tokens so a decimal in prose
    (``(0.85)``) and ``docs/guide`` keep.
    """
    # ci55: license version tail is not a labelled value.
    text = re.sub(r"(?i)(\blicen[cs]e)\s+v?\d+(?:\.\d+)*\s*(?:\([A-Za-z]+(?:\s+v?\d+(?:\.\d+)*)?\))?\s*$",
                  r"\1", text)
    if _labelled_bad_plain(text):
        return True
    from .retention_value import _LEET_WORD
    for token in text.split():
        dotted = token.replace(".", "-").replace("/", "-")
        segments = dotted.split("-")
        bases = [token]
        if any(ch.isalpha() for ch in segments[0]) and (
                len(segments) >= 3
                or (len(segments) == 2 and any(
                    ch.isdigit() for ch in segments[-1]))):
            bases.append(dotted)
        for base in bases:
            parts = base.replace("_", "-").split("-")
            if len(parts) < 2:
                continue
            for one in SHADOW_IL_VARIANTS:
                folded = [
                    part.translate(_LEET_WORD).replace("l", one, 1)
                    if one == "i" else part.translate(_LEET_WORD)
                    for part in parts[:-1]]
                for copy in ("-".join(folded + [parts[-1]]),
                             "_".join(folded + [parts[-1]])):
                    if copy != token \
                            and _labelled_bad_plain(copy):
                        return True
    return False


def _identity_shape_refused(text: str, *, edge: bool = True) -> bool:
    """Entity/encoded/injection/edge identity spellings (f).

    ``alice&ampbob`` / ``%61lice`` / ``alice;bob`` / ``.alice``
    posed beside the bare Bot/registry identity while the
    context identity face already refused them.  Shape and
    edge judgement delegate to the principal authority,
    named entities to the grant authority; a bare ``&``
    (AT&T) and internal model punctuation (llama3:8b) keep.
    """
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _named_entity_shadow
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        overlay_mark_refused)
    # Variant punctuation / overlay spellings are a second
    # identity beside the bare one (g); judgement delegates
    # to the catalog/principal authorities.
    return identity_shape_refused(text) \
        or _named_entity_shadow(text) \
        or overlay_mark_refused(text) \
        or _encoded_variant_refused(text) \
        or any(ch in text for ch in ";|<>?#,") \
        or (edge is not False and identity_edge_refused(text))


def _reserved_identity(text: str) -> bool:
    """Reserved/namespace spellings are not Bot identities:
    judgement delegates to the one principal authority
    (avatar-check-f: agent:/bot:/space:/null/... beside the
    bare identity; the local three-prefix copy is deleted).
    Windows alias stems delegate to the path authority.
    Non-ASCII namespace spellings (``human<CJK>alice``) and
    leet reserved placeholders (``nu11`` / ``gl0bal_legacy``)
    rode beside the bare refusal (h); judgement delegates
    to the grant/principal/retention authorities.
    Synonym namespace spellings (``account:alice`` /
    ``worker:alice`` / ``account<CJK>alice``) rode name and
    registry identity beside the grant/mascot/device faces
    that already refused them (i); shape judgement delegates
    to the grant identity authority, spaced display names /
    AT&T / read:docs / llama3:8b / bare email keep."""
    from .grant_value import (
        _identity_shape_refused as _grant_shape_refused,
        _nonascii_separator_copies)
    if any(ch.isascii() and ch.isalpha() for ch in text) \
            and _grant_shape_refused(text):
        return True
    from .path_value import _windows_alias_stem
    from .principal_names import (
        RESERVED_PRINCIPAL_IDENTITIES,
        reserved_principal_identity)
    from .retention_value import shadow_word
    reserved = {shadow_word(word)
                for word in RESERVED_PRINCIPAL_IDENTITIES}
    candidates = {shadow_word(text),
                  shadow_word(text.replace("1", "i"))}
    return reserved_principal_identity(text) \
        or bool(candidates & reserved) \
        or any(reserved_principal_identity(copy)
               for copy in _nonascii_separator_copies(text)) \
        or _windows_alias_stem(text) \
        or "/" in text or "\\" in text or text.endswith(".")


def _mixed_homoglyph(text: str) -> bool:
    """Latin mixed with Cyrillic/Greek letters is a shadow of
    the Latin identity (e); pure non-Latin names stay."""
    has_latin = any("a" <= char.lower() <= "z" and char.isascii()
                    for char in text)
    has_lookalike_script = any(
        0x0370 <= ord(char) <= 0x03FF
        or 0x0400 <= ord(char) <= 0x04FF
        for char in text)
    return has_latin and has_lookalike_script


def judge_single_line(value: Any, max_chars: int) -> Optional[str]:
    """Trimmed single-line text, "" when unset, None invalid."""
    if value is None:
        return ""
    cap = _judged_cap(max_chars)
    # Exact str: subclass strip/iter/eq hooks must never run.
    if cap is None or type(value) is not str \
            or len(value) > max(cap + 1024, 4096):
        # Raw length first: huge padding was strip-scanned
        # unbounded before the cap ever applied (c); padding
        # within a bounded raw scan is legitimate (e).
        return None
    trimmed = _canonical(value.strip())
    if len(trimmed) > cap:
        return None
    for index in range(len(trimmed)):
        if _unsafe_char(trimmed, index):
            return None
    if trimmed and not _has_visible(trimmed):
        return None
    return trimmed


def single_line_for_prompt(value: Any, max_chars: int) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    cap = _judged_cap(max_chars)
    if cap is None or type(value) is not str:
        return ""
    # Window first: cleaning a multi-MB stock row whole before
    # capping was unbounded work (c).
    window = value[:cap * 8 + 4096]
    if _secret_shaped(window) or _labelled_bad_text(window):
        return ""
    cleaned = "".join(
        " " if _unsafe_char(window, index) else char
        for index, char in enumerate(window)
    )
    result = _canonical(
        " ".join(cleaned.split())[:cap].strip())
    if _secret_shaped(result) or _labelled_bad_text(result) \
            or not _has_visible(result):
        return ""
    return result


def _folded_field(field: str) -> str:
    # Shadow spelling of a known field is that field (e):
    # fullwidth/ZWSP keys silently dropped explicit values.
    # Encoded spelling is that field too (f): %6eame /
    # n&#97;me read unknown and dropped the value.
    # Wrapped/leet spelling is that field too (g): [name] /
    # n4me read unknown; judgement delegates to the
    # retention shadow-word authority (squashed spelling).
    from .retention_value import shadow_word
    return shadow_word(field)


def _canonical_key(caps: Any, field: Any) -> Optional[str]:
    if type(field) is str and len(field) <= 64:
        if field in caps:
            return field
        folded = _folded_field(field)
        for key in caps:
            if _folded_field(key) == folded:
                return key
    return None


def _field_cap(caps: Any, field: Any) -> int:
    key = _canonical_key(caps, field)
    if key is not None:
        return caps[key]
    # Neutral: a secret/evil field name never echoes (c).
    raise KeyError("unknown profile field")


def _field_name(caps: Any, field: Any) -> str:
    """Canonical field name for a judged field (e)."""
    key = _canonical_key(caps, field)
    if key is not None:
        return key
    raise KeyError("unknown profile field")


def profile_or_none(field: str, value: Any) -> Optional[str]:
    """Judged profile field; unknown field raises KeyError."""
    name = _field_name(_PROFILE_CAPS, field)
    judged = judge_single_line(value, _PROFILE_CAPS[name])
    if judged and (
            _secret_shaped(judged)
            or _labelled_bad_text(judged)):
        return None
    if judged and name == "name":
        # Identity face (e): fullwidth spelling is the same
        # Bot, mixed homoglyph / reserved spelling is not a
        # second identity beside the canonical one.
        if _reserved_identity(judged) or _mixed_homoglyph(judged) \
                or _identity_shape_refused(judged):
            return None
        judged = unicodedata.normalize("NFKC", judged)
        if len(judged) > _PROFILE_CAPS[name] \
                or _reserved_identity(judged) \
                or _identity_shape_refused(judged):
            return None
    return judged


def profile_or_empty(field: str, value: Any) -> str:
    """Sync/migrate face: valid field trimmed, bad row reads ""."""
    try:
        judged = profile_or_none(field, value)
    except KeyError:
        return ""
    return judged if judged is not None else ""


def profile_for_prompt(field: str, value: Any) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    try:
        cap = _field_cap(_PROFILE_CAPS, field)
    except KeyError:
        return ""
    return single_line_for_prompt(value, cap)


#: Avatar shapes (gateway selector vocabulary, 13 shapes; "" = unset).
#: Sole authority here; the gateway imports this set instead of
#: keeping a second copy (profile-check 2026-12-26).
AVATAR_SHAPES = frozenset({
    "blob", "cloud", "square", "sparkle", "clover", "heart",
    "flower", "teardrop", "tablet", "wedge", "house", "star", "hex",
})

#: Registry profile fields beside the text profile, gateway caps.
_REGISTRY_CAPS = MappingProxyType({
    "shape": 32,
    "model_id": 128,
    "group_id": 64,
    "department": 100,
    "fallback_model_id": 128,
    "provider_id": 128,
    "company_id": 128,
    "space_id": 128,
    "parent_agent_id": 128,
})
REGISTRY_CAPS = _REGISTRY_CAPS

_REGISTRY_LABELS = MappingProxyType({
    "shape": "头像形状",
    "model_id": "模型",
    "group_id": "分组",
    "department": "部门",
    "fallback_model_id": "备用模型",
    "provider_id": "模型供应商",
    "company_id": "公司",
    "space_id": "空间",
    "parent_agent_id": "上级",
})
REGISTRY_LABELS = _REGISTRY_LABELS

#: Owner-authored multiline system prompt, gateway cap.
SYSTEM_PROMPT_CAP = 8000


def registry_or_none(field: str, value: Any) -> Optional[str]:
    """Judged registry field; shape must be a known shape or unset."""
    name = _field_name(_REGISTRY_CAPS, field)
    judged = judge_single_line(value, _REGISTRY_CAPS[name])
    # ci-red6: system-minted company/space ids (co-/sp- + 16 hex,
    # CompanySpaceStore.create_company) occasionally trip the
    # labelled/secret heuristics below (~3/2000 sampled), so a
    # legitimately created company could not bind a Bot.  The exact
    # canonical shape is a system identity, not labelled text.
    if judged and ((name == "company_id"
                    and re.fullmatch(r"co-[0-9a-f]{16}", judged))
                   or (name == "space_id"
                       and re.fullmatch(r"sp-[0-9a-f]{16}", judged))):
        return judged
    if judged is None or (judged and (
            _secret_shaped(judged)
            or _labelled_bad_text(judged))):
        return None
    if name == "shape":
        if not judged:
            return judged
        # Shadow spelling of a known shape is that shape (e);
        # encoded spelling is that shape too (f).
        folded = _folded_field(judged)
        return folded if folded in AVATAR_SHAPES else None
    if judged and name == "department":
        # Department-check: department was exempt from every
        # identity face, so reserved/namespace/encoded/shadow
        # departments landed on the Bot row and then bind_bot
        # refused the same value uncaught; fullwidth spellings
        # stored raw split department-shared memory from the
        # canonical spelling.  Judgement delegates to the sole
        # department label authority; the registry cap and the
        # exact-str/raw-padding faces above stay.
        # Entity/encoded department is a second label beside
        # the bare one (f); ordinary label punctuation
        # (sales, ops / R&D) keeps, so no injection/edge face.
        from .grant_value import _named_entity_shadow
        from .principal_names import (
            identity_edge_refused, identity_shape_refused,
            overlay_mark_refused)
        # Wrapped/overlay department is a second label beside
        # the bare one (g); internal punctuation keeps.
        if _named_entity_shadow(judged) \
                or identity_shape_refused(judged) \
                or identity_edge_refused(judged) \
                or overlay_mark_refused(judged):
            return None
        # Synonym namespace department (``account:alice`` /
        # ``account<CJK>alice``) is a second label beside the
        # bare one (i); judgement delegates to the grant
        # identity authority only for namespace shapes, so
        # colon prose (``Team: Alpha``) and ordinary label
        # punctuation (``sales, ops / R&D``) keep.
        from .grant_value import (
            _identity_shape_refused as _grant_shape_refused)
        if _grant_shape_refused(judged) and (
                (":" in judged and ": " not in judged)
                or re.match(r"[A-Za-z]+[^\x00-\x7f]+[A-Za-z0-9]",
                            judged)):
            return None
        from .space_value import department_or_none
        canonical = department_or_none(judged)
        if canonical is None \
                or len(canonical) > _REGISTRY_CAPS[name]:
            return None
        return canonical
    if judged:
        # Identity face (e), as the Bot name above.
        if _reserved_identity(judged) or _mixed_homoglyph(judged) \
                or _identity_shape_refused(judged):
            return None
        judged = unicodedata.normalize("NFKC", judged)
        if len(judged) > _REGISTRY_CAPS[name] \
                or _reserved_identity(judged) \
                or _identity_shape_refused(judged):
            return None
    return judged


def registry_or_empty(field: str, value: Any) -> str:
    """Sync/migrate/read face: valid trimmed, bad row reads ""."""
    try:
        judged = registry_or_none(field, value)
    except KeyError:
        return ""
    return judged if judged is not None else ""


def system_prompt_or_none(value: Any) -> Optional[str]:
    """Multiline owner prompt: string, capped, no NUL/control
    (newline/tab allowed), no lone surrogate or bidi format."""
    if value is None:
        return ""
    if type(value) is not str \
            or len(value) > SYSTEM_PROMPT_CAP + 1024:
        return None
    trimmed = value.strip()
    if len(trimmed) > SYSTEM_PROMPT_CAP:
        return None
    for index, char in enumerate(trimmed):
        if char in "\n\t":
            continue
        if _unsafe_char(trimmed, index):
            return None
    return trimmed


def system_prompt_or_empty(value: Any) -> str:
    judged = system_prompt_or_none(value)
    return judged if judged is not None else ""


def profile_flag_or_none(value: Any) -> Optional[bool]:
    """pinned/hidden: real bool or int 0/1 only; "false" is invalid,
    never bool()-read as True.  None reads False (unset)."""
    if value is None:
        return False
    if type(value) is bool:
        return value
    # Exact int: subclass eq/bool hooks forged True (c).
    if type(value) is int and value in BINARY_FLAG_VALUES:
        return value == 1
    return None


def profile_flag(value: Any) -> bool:
    """Sync/migrate/read face: only canonical True/1 is on."""
    judged = profile_flag_or_none(value)
    return bool(judged)


def order_index_or_none(value: Any) -> Optional[int]:
    """True int order (bool is not an order); None reads 0."""
    if value is None:
        return 0
    if type(value) is not int:
        return None
    if not -1_000_000 <= value <= 1_000_000:
        return None
    return value


def order_index_or_zero(value: Any) -> int:
    judged = order_index_or_none(value)
    return judged if judged is not None else 0


_AVATAR_URL_RE = re.compile(
    r"^/v1/workbench/bots/([^/\s%?#\\]+)/avatar$")


def avatar_url_or_empty(value: Any, bot_id: Any = None) -> str:
    """Custom avatar URL: only the server-written stable interface
    path for this Bot (avatar-check 2026-12-26).

    ``avatar_url`` is written only by the upload face as
    ``/v1/workbench/bots/{bot_id}/avatar``; create/patch never accept
    it.  Legacy/migrated/restored rows could still carry an external
    or ``javascript:``/``data:`` URL (or a non-string str()-ified
    repr) straight to the frontend <img>.  Anything that is not
    exactly this Bot's stable path reads "" (no custom avatar).
    """
    if type(value) is not str or not value or len(value) > 512:
        return ""
    match = _AVATAR_URL_RE.match(value)
    if not match:
        return ""
    segment = match.group(1)
    from .path_value import alias_component_or_none
    from .principal_names import shadow_fold_text
    # Shadow/reserved/filler segment (e): homoglyph, pure
    # punctuation, invisible filler and reserved-namespace
    # spellings are never this Bot's stable path.
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", segment)
        if not unicodedata.category(ch).startswith("M")).casefold()
    # Bare-email Bot id is its stable path too (g); the
    # alias face refuses @, identity faces above keep it.
    bare_email = re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        segment) is not None
    if len(segment) > 128 or segment in DOT_SEGMENTS \
            or (not bare_email
                and alias_component_or_none(segment) is None) \
            or _secret_shaped(segment) \
            or _labelled_bad_text(segment) \
            or not _has_visible(segment) \
            or not any(unicodedata.category(ch)[0] in "LN"
                       or unicodedata.category(ch) == "So"
                       for ch in segment) \
            or any(ch in "\u2800\u3164\uffa0\u115f\u1160\ufffc"
                   "\u17b4\u17b5" for ch in segment) \
            or shadow_fold_text(segment) != demarked \
            or _reserved_identity(segment) \
            or _identity_shape_refused(segment) \
            or any(_unsafe_char(segment, i)
                   for i in range(len(segment))):
        return ""
    if bot_id is not None:
        # Exact bot id only: subclass eq forged a match, and a
        # slash/secret id is never this Bot's stable path (c).
        # NFC/NFKC-equivalent spellings are the same Bot (d/e);
        # the stored spelling is returned unchanged for fetching.
        if type(bot_id) is not str or len(bot_id) > 1024 \
                or unicodedata.normalize("NFKC", _canonical(segment)) \
                != unicodedata.normalize("NFKC", _canonical(bot_id)):
            return ""
    return value
