"""Permission centre judgement (permission-check 2026-12-26).

Single authority for the permission centre's *shape* fields --
strict flags, profile/policy names and descriptions, approval
request text, stored grants/rules cleaning, id collections and
list limits. Whether an operation is reserved/sensitive stays
with ``reserved_boundary``/the service vocabularies; who may
decide stays with the owner/decider authority. This module only
judges what a permission record may carry.

Defects this closes: ``confirm="false"`` / ``approve="false"`` /
``approver_authorized="false"`` were truthy, so a false-string
granted all permissions, approved a request and bypassed the
Hughes-only decider check; a bare-string ``agent_ids="alice"``
character-split into {a,l,i,c,e} and listed agent "a" instead
of alice; duplicate normalised rules (``delete: deny`` then
``DELETE: auto``) silently downgraded deny to auto; stored
rules ``{"Delete": "DENY"}`` never matched the evaluate lookup,
so deny was lost under auto_all; stored bad grants/rules
crashed evaluate/configuration views instead of reading
fail-closed; profile/policy/request text landed unbounded or
crashed sqlite binding on list values. Write faces refuse
(None), legacy read faces keep valid entries only -- never
str()-ified, never character-split, never bool()-read.
"""
from __future__ import annotations

import re
import unicodedata
from itertools import islice
from typing import Any, Dict, List, Mapping, Optional, Set

from src.common.principal_names import (
    identity_edge_refused, identity_shape_refused, shadow_fold_text)
from src.common.profile_value import judge_single_line
from .distill_value import bare_email_text as _bare_email
from src.common.policy_value import JOINER_CHARS, DOT_SEGMENTS
from src.common.policy_value import WINDOWS_ADS_SUFFIXES
from src.common.policy_value import clamped_int as _clamped_int
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on

MAX_NAME_CHARS = 128
MAX_DESCRIPTION_CHARS = 2000
MAX_TITLE_CHARS = 1000
MAX_DETAIL_CHARS = 5000
MAX_ID_CHARS = 256
MAX_OPERATION_CHARS = 64
MAX_ACTOR_CHARS = 128

# One token, no whitespace/control; non-ASCII operation names
# (e.g. Chinese) stay valid -- only shape is judged here.
_OPERATION_RE = re.compile(r"^[^\s\x00-\x1f\x7f]+$")
_DECISION_STRICTNESS = {"auto": 0, "ask": 1, "deny": 2}


def _reserved_or_invisible(text: str) -> bool:
    """Reserved/namespace second identity or invisible shadow.

    Delegates to the approval authority (grant-check-i2
    20261228: agent:/null/enclosing-mark spellings rode every
    permission face beside the bare identity).
    """
    from src.common.approval_value import (
        _invisible, _reserved_identity)

    return _reserved_identity(text) or _invisible(text)


def _secret_shaped(text: str) -> bool:
    # Bare email is an identity, not a credential
    # (permission-check-l: alice@example.com id/actor read
    # empty while principal/mascot keep it; labelled email
    # still judges below via the labelled authority).
    if _bare_email(text.strip()):
        return False
    # Labelled bank/pin/PII is the same credential on every
    # permission face (permission-check-l: bank_account-<d> /
    # my pin is <d> / magic.link.<v> rode title/detail/actor
    # while mascot already refused them); delegate there.
    from src.common.mascot_value import _labelled_bad_text

    if _labelled_bad_text(text):
        return True
    from src.common.grant_value import _split_secret
    from src.common.session_value import secret_shaped_text

    # Separator-split secret is the same secret on every
    # permission face (grant-check-j 20261228: ``sk-.``/
    # ``sk-/``/``sk-#`` spellings rode title/detail/name past
    # the exact scan); judgement delegates to the grant
    # authority, no second separator table.
    # Synonym/leet secret and labelled PII are the same
    # credential on every permission face (permission-check-k
    # 20261228: ``magic_link <v>`` / labelled ID number rode
    # title/detail/name/actor while compliance/redaction
    # already refused them); judgement delegates there.
    from src.common.compliance_value import _contains_secret_joined

    return secret_shaped_text(text) or _split_secret(text) \
        or _contains_secret_joined(text)


def _pii_text(text: str) -> bool:
    """Labelled PII on permission text faces only; a bare
    email id keeps (permission-check-k/g)."""
    from src.common.redaction import pii_violations

    if _bare_email(text.strip()):
        return False
    return bool(pii_violations(text))


_UNICODE_SLASHES = "\u2044\u2215\u29f8\u29f5\u2571"


def _alias_identity(text: str, *, slash: bool = False) -> bool:
    """Windows-alias / path / joiner second identity.

    CON/con.txt/alice./../alice/a/b and joiner/unicode-slash
    spellings rode the actor face beside the bare identity
    while grant/approval/budget already refused them
    (grant-check-j 20261228).  Spaced display names
    (``Alice Smith``) and the bare ``system`` actor keep.
    """
    from src.common.path_value import _windows_alias_stem

    if _windows_alias_stem(text) or text.endswith(".") \
            or any(ch in JOINER_CHARS for ch in text) \
            or any(ch in _UNICODE_SLASHES for ch in text):
        return True
    if slash is not True and ("/" in text or "\\" in text):
        return True
    segments = text.replace("\\", "/").split("/")
    return any(seg in DOT_SEGMENTS for seg in segments)


def _homoglyph_shadow(text: str) -> bool:
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M")
        and ch not in JOINER_CHARS).casefold()
    return any(ch.isascii() and ch.isalpha() for ch in text) \
        and shadow_fold_text(text) != demarked


def _shadow_identity(text: str) -> bool:
    """Colon/encoded/leading-mark/namespace-separator shadow.

    ``alice:ads`` (ADS stream), ``alice%3aads`` (encoded
    separator), a leading combining mark and ``agent.alice``
    rode id/actor/name beside the bare identity while consent
    already refused them (permission-check-g 20261228).
    Colon/encoded/leading-mark judgement delegates to the
    grant authority; namespace stems to principal_names.
    Dashed/underscored ids (``agent-alice``) and emails keep.
    """
    from src.common.grant_value import (
        _colon_shadow, _encoded_shadow, _leading_mark,
        _named_entity_shadow)

    # Named-entity / injection-separator second identity
    # (permission-check-i 20261228: ``alice&sol;bob`` /
    # ``alice;bob`` / ``pay&lowbar;invoice`` rode id/actor/
    # name/tool beside the bare identity while consent
    # already refused the same shapes; judgement delegates
    # to the grant authority).  Bare-ampersand prose
    # (``AT&T``), emails and dotted tools keep.
    if _colon_shadow(text) or _encoded_shadow(text) \
            or _leading_mark(text) \
            or _named_entity_shadow(text) \
            or any(ch in ";|<>?#," for ch in text):
        return True
    # QP / ideographic-dot / unicode-hyphen second identity
    # (permission-check-j 20261228: ``alice=20bob`` /
    # ``alice\u3002bob`` / ``alice\u2010bob`` /
    # ``pay=5finvoice`` rode id/actor/name/tool/operation
    # beside the bare identity while principal/owner already
    # refused them).  Bare ``a=b`` (no hex pair) keeps.
    if any(ch in "\u3002\uff61\u2010\u2011\u2012\u2013"
                 "\u2014\u2015\u2212" for ch in text):
        return True
    for pair in re.findall(r"=([0-9A-Fa-f]{2})", text):
        decoded = chr(int(pair, 16))
        if decoded.isalnum() or decoded in "_-. ":
            return True
    # Entity/ADS-with-extension/wrapped-reserved shape is the
    # same second identity (grant-check-l 20261228:
    # ``&#97;lice`` / ``alice:ads.txt`` / ``(null)`` rode
    # id/actor/name/tool beside the bare identity while
    # principal/owner already refused them).  Judgement
    # delegates to the principal_names shape authority;
    # wrapped ordinary display words keep.
    if identity_shape_refused(text):
        return True
    # Variant-punctuation / overlay second identity
    # (permission-check-k: ``alice\u2022bob`` /
    # ``alice\u2982bob`` / combining-overlay ``a\u0336lice``
    # rode id/actor/name/tool/operation beside the bare
    # identity while catalog/principal already refused
    # them); judgement delegates there, no local table.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import overlay_mark_refused

    if _encoded_variant_refused(text) \
            or overlay_mark_refused(text):
        return True
    # ADS stream suffix on any head (owner-check-l: alice:ads
    # is alice on Windows, never a second identity).
    if shadow_fold_text(text).endswith(WINDOWS_ADS_SUFFIXES):
        return True
    # Percent-encoded word characters are a second spelling
    # of the same token (pay%5finvoice beside pay_invoice);
    # a bare percent in prose keeps (no hex pair).
    for pair in re.findall(r"%([0-9A-Fa-f]{2})", text):
        decoded = chr(int(pair, 16))
        if decoded.isalnum() or decoded in "_-.":
            return True
    # Separator-namespace judgement (agent.alice etc.) lives
    # in principal_names.reserved_principal_identity, the one
    # authority (grant-check-k); callers judge it beside this.
    return False


_LEET_FOLD = str.maketrans(
    {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s",
     "7": "t", "@": "a", "$": "s"})
_NAMESPACE_STEMS = ("subject", "login", "chief", "guest",
                    "viewer", "human", "role", "agent", "user",
                    "admin", "device", "team")


def _shadow_word(text: str) -> str:
    """Wrapped/variant-tail/leet spelling of a plain word.

    ``[deny]`` / ``deny\u3002`` / ``d3ny`` / ``[delete]``
    lost the protective rule and ``paym3nt`` hid the
    declaration (permission-check-k); judgement only --
    protective faces fold it, permissive faces never do.
    """
    core = shadow_fold_text(text.strip())
    core = core.strip("[]\u00ab\u00bb()<>\u3010\u3011")
    core = core.rstrip(
        "\u3002\uff61\u2022\u00b7\u30fb\u2982\u2236.")
    return core.translate(_LEET_FOLD)


def _protective_word(text: str) -> str:
    """Dot/slash-split protective spelling (permission-check-l:
    ``d.eny`` / ``d.elete`` / ``pay.ment`` lost the protective
    rule/declaration); protective faces fold it, permissive
    faces never do."""
    return re.sub(r"(?<=[a-z0-9])[./](?=[a-z0-9])", "",
                  _shadow_word(text))


def _namespace_synonym(text: str) -> bool:
    """``subject:alice`` tool/operation second identity;
    ``file:read`` resource shapes keep (permission-check-k).
    Synonym stems (account:/person:/worker:alice, the
    non-ASCII separator and leet-stem spellings) delegate to
    the mascot stem authority (permission-check-l: they rode
    every permission face beside the bare identity)."""
    from src.common.mascot_value import (
        _synonym_namespace_refused)

    if _synonym_namespace_refused(text):
        return True
    folded = shadow_fold_text(text)
    for stem in _NAMESPACE_STEMS:
        # Dashed/underscored natural ids keep (agent-alice,
        # permission-check-g); colon/dot/non-ASCII separators
        # are the namespace second identity.
        if folded.startswith(stem) and len(folded) > len(stem) \
                and folded[len(stem)] not in "-_" \
                and not (folded[len(stem)].isascii()
                         and folded[len(stem)].isalnum()):
            return True
    return False


def _leet_reserved(text: str) -> bool:
    """Leet spelling of a reserved word (nu11 beside null;
    1 folds to i in one table and l in the other)."""
    folded = shadow_fold_text(text)
    shadow = _shadow_word(text)
    variants = {shadow, shadow.replace("i", "l")}
    return bool(variants & {"null", "none", "undefined",
                            "global_legacy"}) \
        and folded not in ("null", "none", "undefined",
                           "global_legacy")


def _namespace_tail(text: str) -> str:
    """Tail of a synonym-namespace spelling, for protective
    shadow-row judgement only (permission-check-l:
    ``account:file`` denied beside ``file`` granted and
    ``account:allowed`` beside ``allowed`` were skipped)."""
    if _namespace_synonym(text):
        for sep in (":",):
            if sep in text:
                return text.split(sep, 1)[1]
        match = re.match(r"^[A-Za-z0-9]+[^\x00-\x7f]+(.*)$",
                         text, re.DOTALL)
        if match:
            return match.group(1)
    return text


def flag_or_none(value: Any) -> Optional[bool]:
    """Only a real JSON bool is a flag; "false"/1/None are not."""
    if value is True or value is False:
        return value
    return None


def name_or_none(value: Any) -> Optional[str]:
    """Profile/policy name: non-empty single line, trimmed."""
    judged = judge_single_line(value, MAX_NAME_CHARS)
    # A mixed-script homoglyph profile/policy name is a second
    # identity beside the bare name (permission-check-e);
    # pure-script names (anna in Cyrillic, cafe) keep.
    # Wrapped/variant-tail name is a second identity beside
    # the bare name (permission-check-k: ``[alice]`` /
    # guillemet-wrapped / ``alice\u2022``); spaced display
    # names keep.
    if not judged or _homoglyph_shadow(judged) \
            or _reserved_or_invisible(judged) \
            or _shadow_identity(judged) \
            or _secret_shaped(judged) or _pii_text(judged) \
            or (" " not in judged
                and (_namespace_synonym(judged)
                     or _shadow_word(judged)
                     != shadow_fold_text(judged))):
        return None
    return judged


def _multiline_or_none(value: Any, max_chars: int) -> Optional[str]:
    if value is None:
        return ""
    if type(value) is not str:
        return None
    text = value.strip()
    if len(text) > max_chars:
        return None
    for char in text:
        code = ord(char)
        if char in "\n\t":
            continue
        if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF:
            return None
        if unicodedata.category(char) == "Cc":
            return None
    # Bidi/format controls and secret-shaped text never ride
    # the approval card/audit detail (grant-check-i2).
    from src.common.approval_value import _invisible
    from src.common.grant_value import _leading_mark

    if _invisible(text, body=True) or _leading_mark(text) \
            or _secret_shaped(text) or _pii_text(text):
        return None
    return text


def description_or_none(value: Any) -> Optional[str]:
    return _multiline_or_none(value, MAX_DESCRIPTION_CHARS)


def title_or_none(value: Any) -> Optional[str]:
    judged = judge_single_line(value, MAX_TITLE_CHARS)
    # Title is free text: a namespace-looking prefix is prose,
    # only invisible shadow / secret shape refuse (i2).
    from src.common.approval_value import _invisible
    from src.common.grant_value import _leading_mark

    if not judged or _invisible(judged) or _leading_mark(judged) \
            or _secret_shaped(judged) or _pii_text(judged):
        return None
    return judged


def detail_or_none(value: Any) -> Optional[str]:
    return _multiline_or_none(value, MAX_DETAIL_CHARS)


def id_or_none(value: Any) -> Optional[str]:
    """One id/token: single line, no inner whitespace."""
    judged = judge_single_line(value, MAX_ID_CHARS)
    if not judged or any(char.isspace() for char in judged):
        return None
    # Fullwidth spelling is the same id, never a second one
    # beside it; a mixed-script homoglyph spelling is a shadow
    # identity and never matches a real agent (grant-check-h
    # 20261228: a fullwidth agent filter missed alice, a
    # Cyrillic-а filter carried a lookalike identity).
    folded = unicodedata.normalize("NFKC", judged)
    # Ligature expansion must not bypass the cap
    # (permission-check-i: 200 raw ligatures expanded to a
    # 400-char id past the 256 cap; grant-m same disease).
    if len(folded) > MAX_ID_CHARS:
        return None
    # Wrapped/edge second identity (grant-check-l: ``(alice)``
    # / ``.alice`` / ``alice,`` / ``a..b`` beside ``alice``);
    # edge judgement delegates to principal_names.
    if identity_edge_refused(folded) \
            or _homoglyph_shadow(folded) \
            or _reserved_or_invisible(folded) \
            or _shadow_identity(folded) \
            or _namespace_synonym(folded) \
            or _secret_shaped(folded):
        return None
    # Windows device stems / trailing-dot / traversal spellings
    # are second identities beside the bare id on Windows
    # (permission-check-e; approval/budget already refused
    # them). Slash/colon resource shapes (vault/entry) keep:
    # only a traversal segment or device stem refuses.
    segments = folded.replace("\\", "/").split("/")
    if any(seg in DOT_SEGMENTS for seg in segments) \
            or folded.endswith(".") \
            or any(ch in JOINER_CHARS for ch in folded) \
            or any(ch in _UNICODE_SLASHES for ch in folded):
        return None
    from src.common.path_value import _RESERVED_STEMS

    # A device stem in ANY segment is the alias identity
    # (``CON/alice`` rode beside ``alice``, grant-check-j).
    if any(seg.split(".", 1)[0].upper() in _RESERVED_STEMS
           for seg in segments):
        return None
    return folded


def actor_or_none(value: Any) -> Optional[str]:
    judged = judge_single_line(value, MAX_ACTOR_CHARS)
    if not judged:
        return None
    folded = unicodedata.normalize("NFKC", judged)
    if len(folded) > MAX_ACTOR_CHARS:
        return None
    # ci35/p1: "bot:<agent_id>" is the runtime gate's actor
    # format -- a namespace-qualified actor, not a bare
    # identity posing beside the agent.  Only the bot:
    # namespace is legitimate here (agent:/role:/... refuse,
    # grant-check-i); the bare id after it is judged as an id.
    if folded[:4].casefold() == "bot:":
        bare = folded[4:]
        # The bare id is judged as an id (permission-check-g:
        # bot:CON / bot:../alice / bot:a/b / bot:alice smith
        # rode beside the real bot actor).
        if not bare or id_or_none(bare) != bare \
                or _alias_identity(bare):
            return None
        return "bot:" + bare
    if identity_edge_refused(folded) \
            or _homoglyph_shadow(folded) \
            or _reserved_or_invisible(folded) \
            or _shadow_identity(folded) \
            or _namespace_synonym(folded) \
            or _secret_shaped(folded) \
            or _alias_identity(folded) \
            or (_pii_text(folded) and not re.fullmatch(
                r"[^@\s:]+@[^@\s:]+", folded)):
        return None
    return folded


def operation_or_none(value: Any) -> Optional[str]:
    """Normalised operation token (strip + casefold), or None."""
    if type(value) is not str:
        return None
    # Shadow spellings judge as the operation itself: a stored
    # fullwidth/homoglyph "delete: deny" never matched the real
    # delete lookup, so the deny was lost (grant-check-h).
    # Overlay/variant raw spelling judges before the fold
    # erases it into the bare operation (permission-check-k).
    if _shadow_identity(value.strip()):
        return None
    op = shadow_fold_text(value.strip())
    if len(op) > MAX_OPERATION_CHARS or not _OPERATION_RE.match(op):
        return None
    # PUA/pure-punctuation/secret/traversal operations rode
    # beside the real token (grant-check-j: ``payment``+PUA,
    # ``!!!``, secret-shaped and ``../payment`` operations);
    # Chinese operation names keep.
    from src.common.approval_value import _invisible

    if identity_edge_refused(op) or identity_shape_refused(op) \
            or _namespace_synonym(op) \
            or _leet_reserved(op) \
            or _shadow_identity(op) \
            or _invisible(op) or _secret_shaped(op) \
            or not any(ch.isalnum() for ch in op) \
            or op.endswith(".") \
            or any(seg in DOT_SEGMENTS
                   for seg in op.replace("\\", "/").split("/")):
        return None
    return op


def grants_or_empty(grants: Any,
                    categories: Mapping[str, Any]
                    ) -> Dict[str, Dict[str, str]]:
    """Stored grants read face: known category/action only, and
    only the exact state "granted" grants; anything else (bad
    shape, unknown names, case drift) reads denied, never crash
    and never fail-open."""
    # Exact containers only: a dict subclass items() hook
    # fabricated a granted row (grant-check-h 20261228).
    out = {}
    if type(categories) is dict:
        for cat, acts in islice(categories.items(), 1000):
            if type(cat) is str and type(acts) in (list, tuple):
                out[cat] = {act: "denied"
                            for act in islice(iter(acts), 1000)
                            if type(act) is str}
    if type(grants) is not dict:
        return out
    # Duplicate normalised category/action keys keep the
    # stricter state (grant-check-j: ``file: granted`` beside
    # fullwidth ``file: denied`` silently granted, the rules
    # face already kept deny); a duplicate that is not a
    # canonical grant denies.
    seen = set()
    denied = set()
    # Cheap fold pre-filter before the expensive operation
    # judgement (grant-check-k: a tampered 50k-category
    # stored grants map was secret-scanned whole on every
    # read); unknown categories/actions skip cheap, known
    # spellings still get the full judgement, so a shadow
    # spelling of a known category still refuses there.
    from src.common.threat_value import _decode_encoded

    for cat, acts in grants.items():
        if type(cat) is not str or len(cat) > MAX_OPERATION_CHARS * 4 \
                or type(acts) is not dict:
            continue
        # Encoded duplicate category/action still denies
        # (permission-check-j: ``fil%65: denied`` beside
        # ``file: granted`` was skipped whole and the grant
        # stood); an encoded spelling never grants.
        decoded_cat = _namespace_tail(
            _decode_encoded(cat.strip()))
        # Wrapped/leet category still denies beside the exact
        # grant, never grants itself (permission-check-k:
        # ``[file]: denied`` beside ``file: granted`` was
        # skipped whole).
        if _shadow_word(decoded_cat) not in out:
            continue
        judged_cat = operation_or_none(_shadow_word(decoded_cat))
        if judged_cat not in out:
            continue
        for act, state in acts.items():
            if type(act) is not str \
                    or len(act) > MAX_OPERATION_CHARS * 4:
                continue
            decoded_act = _namespace_tail(
                _decode_encoded(act.strip()))
            if _shadow_word(decoded_act) \
                    not in out[judged_cat]:
                continue
            judged_act = operation_or_none(
                _shadow_word(decoded_act))
            if judged_act not in out[judged_cat]:
                continue
            key = (judged_cat, judged_act)
            granted = decoded_cat == cat.strip() \
                and decoded_act == act.strip() \
                and _shadow_word(cat) == shadow_fold_text(cat.strip()) \
                and _shadow_word(act) == shadow_fold_text(act.strip()) \
                and type(state) is str \
                and not _reserved_or_invisible(state.strip()) \
                and shadow_fold_text(state.strip()) == "granted" \
                and unicodedata.normalize(
                    "NFKC", state.strip()).islower()
            if key in seen and not granted:
                denied.add(key)
            elif key in denied:
                pass
            elif granted and key not in seen:
                out[judged_cat][judged_act] = "granted"
            elif granted and key in seen:
                pass
            seen.add(key)
    for judged_cat, judged_act in denied:
        out[judged_cat][judged_act] = "denied"
    return out


def rules_or_empty(rules: Any, *, reserved: Any = (),
                   sensitive: Any = (),
                   aliases: Optional[Mapping[str, str]] = None
                   ) -> Dict[str, str]:
    """Stored approval rules read face: keys/decisions normalised
    (strip + casefold + alias), duplicate normalised keys keep
    the stricter decision, reserved/sensitive "auto" dropped,
    garbage entries ignored. A stored deny can no longer be
    lost to case drift or a later duplicate auto."""
    out: Dict[str, str] = {}
    if type(rules) is not dict:
        return out
    judged_reserved = {operation_or_none(item)
                       for item in islice(iter(reserved), 1000)} \
        if type(reserved) in (list, tuple, set, frozenset) else set()
    judged_sensitive = {operation_or_none(item)
                        for item in islice(iter(sensitive), 1000)} \
        if type(sensitive) in (list, tuple, set, frozenset) else set()
    judged_aliases = {}
    if type(aliases) is dict:
        for key, target in islice(aliases.items(), 1000):
            judged_key = operation_or_none(key)
            judged_target = operation_or_none(target)
            if judged_key and judged_target:
                judged_aliases[judged_key] = judged_target
    # Bounded expensive judgement, protective rules first
    # (grant-check-k: a tampered 50k-entry stored rules map
    # was secret-scanned whole, ~10s, on every read; the
    # write face caps rules at 256).  Decision folding is
    # cheap, so deny/ask entries are collected wherever
    # they sit -- filler auto rows cannot mask a deny --
    # and only bounded rows get the full operation scan.
    # Excess auto rows drop (fail-closed), excess
    # protective rows beyond the cap drop too.
    protective = []
    permissive = []
    seen_ops = set()
    for op, decision in islice(rules.items(), 100000):
        if type(decision) is not str or len(decision) > 64:
            continue
        # Entity-spelled protective decision folds to itself;
        # entity-spelled auto never permissively rides
        # (permission-check-i: ``den&#121;`` deny was lost,
        # ``aut&#111;`` already dropped and stays dropped).
        from src.common.threat_value import _decode_encoded

        text = decision.strip()
        decoded_text = _decode_encoded(text)
        entity_decision = decoded_text != text
        text = decoded_text
        folded = shadow_fold_text(text)
        # Wrapped/variant-tail/leet protective decision folds
        # to itself; the same spelling of auto never
        # permissively rides (permission-check-k, entity-auto
        # precedent).
        shadow_decision = _protective_word(text)
        if folded not in ("deny", "ask", "auto") \
                and shadow_decision in ("deny", "ask"):
            folded = shadow_decision
            entity_decision = True
        if folded in ("deny", "ask"):
            # Garbage/duplicate protective filler must not eat
            # the cap and mask a real deny (grant-m pattern):
            # cheap shape pre-screen + raw dedup, the full
            # operation judgement still decides below.
            cheap_op = re.sub(r"&#\d+;", "", op) \
                if type(op) is str else ""
            if type(op) is not str or len(op) > 256 \
                    or not any(ch.isalnum() for ch in cheap_op) \
                    or any(ch in ";|<>?#," for ch in cheap_op) \
                    or op in seen_ops:
                continue
            seen_ops.add(op)
            # A protective rule for a known reserved/sensitive
            # operation cannot be masked by garbage protective
            # filler eating the cap (permission-check-k).
            known_op = _protective_word(op) in judged_reserved \
                or _protective_word(op) in judged_sensitive \
                or _protective_word(op) in judged_aliases
            if known_op or len(protective) < 4096:
                protective.append((op, decision, folded))
        elif folded == "auto" and not entity_decision \
                and len(permissive) < 256:
            permissive.append((op, decision, folded))
    for op, decision, judged in protective + permissive:
        # Encoded protective key folds to the real
        # operation; encoded auto key drops
        # (permission-check-j: percent/QP/escape spellings
        # lost the deny the entity spelling kept).
        if type(op) is str:
            from src.common.threat_value import _decode_encoded

            decoded_op = _decode_encoded(op)
            if decoded_op != op:
                if judged == "auto":
                    continue
                op = decoded_op
            # Wrapped/variant-tail/leet protective key folds
            # to the real operation; shadow auto key drops
            # (permission-check-k).
            if _protective_word(op) != shadow_fold_text(op.strip()):
                if judged == "auto":
                    continue
                op = _protective_word(op)
        nop = operation_or_none(op)
        if nop is None:
            continue
        nop = judged_aliases.get(nop, nop)
        # A shadow spelling must not permissively auto; the
        # protective deny/ask spellings still fold (i2).
        if judged == "auto" \
                and _reserved_or_invisible(decision.strip()):
            continue
        if judged == "auto" and (nop in judged_reserved
                                 or nop in judged_sensitive):
            continue
        current = out.get(nop)
        if current is None or (_DECISION_STRICTNESS[judged]
                               > _DECISION_STRICTNESS[current]):
            out[nop] = judged
    return out


def stricter_decision(first: str, second: str) -> str:
    """The stricter of two approval decisions (deny > ask > auto).

    A garbage decision is never the permissive side
    (grant-check-k: stricter("garbage", "auto") read auto);
    unknown fails closed to deny.
    """
    if type(first) is not str or type(second) is not str \
            or first not in _DECISION_STRICTNESS \
            or second not in _DECISION_STRICTNESS:
        return "deny"
    if _DECISION_STRICTNESS[second] > _DECISION_STRICTNESS[first]:
        return second
    return first


def _cheap_id_candidate(value: Any) -> bool:
    """Cheap shape pre-filter for id-collection scans.

    Rows ``id_or_none`` refuses on sight (non-string, empty,
    inner whitespace, injection separators, no alphanumeric
    substance) must not eat the judged-row cap and mask real
    ids after a garbage prefix (permission-check-i
    20261228: 10001 ``;bad`` rows hid alice, 10001 duplicate
    alice rows hid bob; grant-m same pattern).  Slash
    resource ids keep; full judgement still decides.
    """
    if type(value) is not str or len(value) > MAX_ID_CHARS * 4:
        return False
    stripped = value.strip()
    return bool(stripped) \
        and not any(ch.isspace() for ch in stripped) \
        and not any(ch in ";|<>?#," for ch in stripped) \
        and any(ch.isalnum() for ch in stripped)


def agent_ids_or_empty(value: Any) -> Set[str]:
    """Agent id filter: a bare string is ONE id, never its
    characters; collections keep valid string ids only."""
    if type(value) is str:
        judged = id_or_none(value)
        return {judged} if judged else set()
    if type(value) in (list, tuple, set, frozenset):
        out = set()
        cache: Dict[str, Optional[str]] = {}
        judged_rows = 0
        for item in islice(iter(value), 100000):
            if not _cheap_id_candidate(item):
                continue
            if item in cache:
                judged = cache[item]
            else:
                if judged_rows >= 100000:
                    break
                judged_rows += 1
                judged = id_or_none(item)
                cache[item] = judged
            if judged:
                # No output cap: 10001 valid filler ids masked a
                # real id after them (permission-check-k); the
                # 100000-row scan cap already bounds the work.
                out.add(judged)
        return out
    return set()


def claim_ids_or_empty(value: Any) -> List[str]:
    """Claim id list: a bare string is ONE claim id; collections
    keep valid string ids, de-duplicated in order."""
    if type(value) is str:
        judged = id_or_none(value)
        return [judged] if judged else []
    if type(value) in (list, tuple):
        out: List[str] = []
        seen = set()
        cache: Dict[str, Optional[str]] = {}
        judged_rows = 0
        for item in islice(iter(value), 100000):
            if not _cheap_id_candidate(item):
                continue
            if item in cache:
                judged = cache[item]
            else:
                if judged_rows >= 100000:
                    break
                judged_rows += 1
                judged = id_or_none(item)
                cache[item] = judged
            if judged and judged not in seen:
                seen.add(judged)
                out.append(judged)
        return out
    return []


flag_is_true = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)


def clamped_limit(value: Any, *, default: int = 100,
                  low: int = 1, high: int = 500) -> int:
    """List limit (sole authority policy clamped_int,
    ci-other-cluster-b13); defaults stay this face's."""
    return _clamped_int(value, default, low, high)


MAX_TOOL_NAME_CHARS = 256


def tool_name_or_none(value: Any) -> Optional[str]:
    """Runtime tool name: one bounded token, never str()-ified.

    A container tool name used to repr() into the operation
    (secret riding the decision/approval card) and an unbounded
    name became an unbounded operation/title. Garbage reads
    None; the gate treats it as an unknown tool, fail-closed.
    """
    judged = judge_single_line(value, MAX_TOOL_NAME_CHARS)
    if not judged or any(char.isspace() for char in judged):
        return None
    from src.common.approval_value import _invisible

    # Fullwidth spelling is the same tool (map lookup must hit
    # it); a mixed homoglyph spelling is a shadow tool whose
    # reserved scan missed pay_invoice (permission-check-e).
    folded = unicodedata.normalize("NFKC", judged)
    if len(folded) > MAX_TOOL_NAME_CHARS:
        return None
    if identity_edge_refused(folded) \
            or _namespace_synonym(folded) \
            or _leet_reserved(folded) \
            or _homoglyph_shadow(folded) or _invisible(folded) \
            or _shadow_identity(folded) \
            or _secret_shaped(folded) \
            or _alias_identity(folded, slash=True):
        return None
    # A device stem in ANY segment is the alias identity
    # (grant-check-k: ``CON/search`` / ``alice/CON`` rode
    # beside the bare tool; id face already refused them).
    from src.common.path_value import _RESERVED_STEMS

    segments = folded.replace("\\", "/").split("/")
    if any(seg.split(".", 1)[0].upper() in _RESERVED_STEMS
           for seg in segments):
        return None
    return folded


def declared_operation_texts(value: Any) -> List[str]:
    """Bounded texts inside a self-declared operation value.

    Args are untrusted LLM input: ``operation_type=["payment"]``
    or ``{"op": "payment"}`` used to be ignored, so hiding the
    declaration in a container downgraded a reserved operation
    to read. Collect bounded strings (depth 1) for the gate's
    upgrade-only scan; garbage yields no texts and the caller
    upgrades past read instead of trusting the shape.
    """
    out: List[str] = []
    seen_texts = set()

    def _add(item: Any) -> None:
        # Duplicate filler must not eat the text cap and mask
        # a reserved declaration after it (permission-check-i:
        # 300 duplicate ``x`` hid ``payment``; grant-m dup
        # masking pattern).
        if type(item) is str and item.strip() \
                and len(item) <= MAX_OPERATION_CHARS * 4 \
                and item.strip() not in seen_texts:
            seen_texts.add(item.strip())
            out.append(item.strip())
            # Encoded declaration is the same declaration
            # (permission-check-j: ``paym%65nt`` /
            # ``paym=65nt`` scanned as no reserved op and
            # downgraded to read); decode delegates to the
            # threat authority, upgrade-only scan decides.
            from src.common.threat_value import _decode_encoded

            decoded = _decode_encoded(item.strip())
            if decoded != item.strip() \
                    and decoded not in seen_texts \
                    and len(out) < 8192:
                seen_texts.add(decoded)
                out.append(decoded)
            # Wrapped/variant-tail/leet declaration is the
            # same declaration (permission-check-k:
            # ``paym3nt`` / ``[payment]`` scanned as no
            # reserved op); upgrade-only scan decides.
            shadow = _protective_word(item.strip())
            if shadow != shadow_fold_text(item.strip()) \
                    and shadow not in seen_texts \
                    and len(out) < 8192:
                seen_texts.add(shadow)
                out.append(shadow)

    # Exact containers only: subclass hooks fabricated a
    # declared operation (grant-check-i2). Nested containers
    # still declare: [["payment"]] / {"a": {"b": "payment"}}
    # downgraded a reserved declaration to call_tool/read
    # (permission-check-e); scan bounded depth/width.
    # Set/frozenset/bytes declarations and padding/depth
    # masking downgraded a reserved declaration to call_tool
    # (grant-check-j: ``{"payment"}``, ``b"payment"``, 100
    # filler entries before ``payment`` and depth-5 nesting
    # all read no declaration).  Scan bounded but wide
    # enough that filler cannot mask the declaration, and
    # never copy a huge container whole to cap it.

    def _walk(item: Any, depth: int) -> None:
        if len(out) >= 8192 or depth > 8:
            return
        if type(item) is str:
            _add(item)
        elif type(item) in (bytes, bytearray, memoryview):
            # bytearray/memoryview declarations masked a
            # reserved operation the same way bytes did
            # (grant-check-k); bounded by byte count.
            size = item.nbytes if type(item) is memoryview \
                else len(item)
            raw = bytes(item) if size <= MAX_OPERATION_CHARS * 4 \
                else b""
            if raw:
                _add(raw.decode("utf-8", "ignore"))
        elif type(item) in (list, tuple, set, frozenset):
            for sub in islice(iter(item), 20000):
                _walk(sub, depth + 1)
        elif type(item) is dict:
            for key, sub in islice(dict.items(item), 20000):
                _walk(key, depth + 1)
                _walk(sub, depth + 1)

    _walk(value, 0)
    return out[:8192]


_EVALUATION_FLAGS = (
    "reserved_boundary", "agent_exists", "permission_configured",
    "approval_configured", "configured", "allowed",
    "requires_approval", "approval_denied")


def evaluation_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Gate evaluation read face: only canonical True flags count.

    ``allowed="false"`` / ``agent_exists="false"`` were truthy,
    so a tampered/garbage evaluation allowed a configured agent
    and skipped the unknown-agent branch; a non-dict evaluation
    crashed check_tool outright. Reasons are bounded judged
    text, never repr. Non-dict reads None (gate denies).
    """
    if type(value) is not dict or len(value) > 10000:
        # Unbounded stored evaluation was shadow-folded whole
        # on every gate check (grant-check-k); oversize reads
        # None and the gate denies, never fail-open.
        return None
    # A shadow duplicate flag beside the exact one is a
    # second unjudged claim (grant-check-j: ``allowed: true``
    # beside fullwidth ``allowed: false`` read allowed);
    # judgement delegates to the approval authority.
    from src.common.approval_value import _shadow_conflict

    if _shadow_conflict(
            value, _EVALUATION_FLAGS + ("reason",
                                        "approval_reason")):
        return None
    # Entity-spelled flag key beside the exact one is the
    # same second unjudged claim (permission-check-i:
    # ``allow&#101;d: false`` beside ``allowed: true``).
    from src.common.grant_value import _named_entity_shadow

    if any(type(key) is str
           and (_named_entity_shadow(key) or "&#" in key)
           for key in value.keys()):
        return None
    # Percent/QP/escape flag key beside the exact one is
    # the same second claim (permission-check-j).
    from src.common.threat_value import _decode_encoded

    known = {shadow_fold_text(flag) for flag in
             _EVALUATION_FLAGS + ("reason", "approval_reason")}
    if any(type(key) is str
           and _decode_encoded(key) != key
           and shadow_fold_text(_decode_encoded(key)) in known
           for key in value.keys()):
        return None
    # Wrapped/leet flag key beside the exact one is the same
    # second claim (permission-check-k: ``allow3d: false``
    # beside ``allowed: true`` read allowed).
    if any(type(key) is str and key not in known
           and _shadow_word(_namespace_tail(key)) in known
           for key in value.keys()):
        return None
    out: Dict[str, Any] = {
        flag: flag_is_true(value.get(flag))
        for flag in _EVALUATION_FLAGS}
    for key in ("reason", "approval_reason"):
        judged = detail_or_none(value.get(key)) \
            if value.get(key) is not None else ""
        out[key] = judged or None
    return out
