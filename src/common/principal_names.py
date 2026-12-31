"""Principal 命名保留前缀（P1 Casbin 命名空间碰撞修复，2026-12-18）。

Casbin policy 里角色主体写作 ``role:<role>``。若账号名本身可以是
``role:admin`` / ``role:owner``，grouping 的 g 自匹配会让一个 viewer
成员借角色主体名过 admin/owner 门（审计后端 P1 第 1 项实测）。

双保险：
1. Casbin 侧 principal 主体一律加 ``principal:`` 前缀（见
   company_space/casbin_decision.py），与 ``role:`` 主体结构性不重叠；
2. 账号创建与加成员入口拒绝 ``role:`` 前缀名（本谓词），存量同名
   账号靠第 1 条与双判取交集兜底，不再能越权。
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES

import functools
import itertools
import re
import unicodedata
from typing import Any, FrozenSet, Optional

#: Casbin 角色主体保留前缀；账号名不得以此开头（大小写不敏感）。
RESERVED_ROLE_PREFIX = "role:"

#: 人类身份 id 保留前缀；``human:<principal>`` 与 ``<principal>`` 同一主体。
HUMAN_ID_PREFIX = "human:"

#: Principal bound, aligned with the gateway principal_id cap
#: (principal-check 2026-12-26; owner_value imports this one).
MAX_PRINCIPAL_CHARS = 128

#: A principals collection larger than this is a caller bug, not a
#: visibility set; entries past the cap are dropped fail-closed.
MAX_PRINCIPALS = 1000

#: Raw principal text past this is garbage, not padding
#: (principal-check-g: megabyte whitespace / repeated ``human:``
#: prefixes were strip/slice scanned whole before any bound).
MAX_PRINCIPAL_RAW_CHARS = 4096

#: Casbin principal-subject prefix and the unassigned sentinel are
#: reserved spellings, never account principals (principal-check-g).
RESERVED_PRINCIPAL_PREFIX = "principal:"

#: Identity-namespace prefixes no slice may mint as its own id.
#: Single authority: slices alias this tuple instead of copying
#: the three literals (guard-value cluster32; seven copies).
RESERVED_IDENTITY_PREFIXES = (
    RESERVED_ROLE_PREFIX, RESERVED_PRINCIPAL_PREFIX, HUMAN_ID_PREFIX)
UNASSIGNED_PRINCIPAL = "__unassigned__"

#: Reserved Space spellings (cluster35): the two identity-namespace
#: prefixes and the two sentinel Space ids were copied as named
#: literals in 4/3 modules and inline in 6/11 more; slices alias
#: these instead of re-spelling them.
RESERVED_SPACE_PREFIXES = (RESERVED_ROLE_PREFIX,
                           RESERVED_PRINCIPAL_PREFIX)
RESERVED_SPACE_IDS = frozenset({"global_legacy", UNASSIGNED_PRINCIPAL})

#: Total entries scanned for a visibility set: garbage/duplicate
#: prefix rows must not mask real principals past the output cap
#: (principal-check-h, grant-check-g prefix-masking shape), but
#: the scan itself stays bounded.
MAX_PRINCIPALS_SCAN = 100000

#: Invisible filler characters with a visible category (So/Lo/Mn):
#: braille blank, Hangul fillers, object replacement, Khmer
#: inherent vowels.  A pure-filler name, or a filler suffix on a
#: real name, is a shadow identity (principal-check-h).
_INVISIBLE_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")

# Cyrillic/Greek lookalikes folded for judgement only.  This is
# the one shadow-fold authority: grant/license/mcp judgement
# delegates here instead of carrying its own table copy
# (principal-check-h; grant-g/license-e/mcp-d tables deleted).
_HOMOGLYPHS = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i",
    "\u0458": "j", "\u0455": "s", "\u04bb": "h", "\u043a": "k",
    "\u043c": "m", "\u043d": "h", "\u0442": "t", "\u0432": "b",
    "\u0410": "a", "\u0412": "b", "\u0421": "c", "\u0415": "e",
    "\u041d": "h", "\u041a": "k", "\u041c": "m", "\u041e": "o",
    "\u0420": "p", "\u0422": "t", "\u0425": "x",
    "\u03b1": "a", "\u03bf": "o", "\u03b5": "e", "\u03b9": "i",
    "\u03ba": "k", "\u03bd": "v", "\u03c1": "p", "\u03c4": "t",
    "\u03c7": "x", "\u03c9": "w", "\u0391": "a", "\u0392": "b",
    "\u0395": "e", "\u0397": "h", "\u0399": "i", "\u039a": "k",
    "\u039c": "m", "\u039d": "n", "\u039f": "o", "\u03a1": "p",
    "\u03a4": "t", "\u03a7": "x", "\u0396": "z",
    "\u03c5": "u", "\u03b7": "n", "\u03b2": "b",
    "\u0585": "o", "\u0131": "i",
    # Small caps / regional / Cherokee / Lisu lookalikes
    # (principal-check-n; threat-check-e glyph set): a
    # lookalike letter inside an ASCII name is a second
    # principal beside the bare spelling.
    "\u1d00": "a", "\u0299": "b", "\u1d04": "c",
    "\ua730": "f", "\ua731": "s", "\u01eb": "q",
    "\u1d05": "d", "\u1d07": "e", "\u0493": "f",
    "\u0262": "g", "\u029c": "h", "\u026a": "i",
    "\u1d0a": "j", "\u1d0b": "k", "\u029f": "l",
    "\u1d0d": "m", "\u0274": "n", "\u1d0f": "o",
    "\u1d18": "p", "\u0280": "r", "\u0282": "s",
    "\u1d1b": "t", "\u1d1c": "u", "\u1d20": "v",
    "\u1d21": "w", "\u028f": "y", "\u1d22": "z",
    "\u13aa": "a", "\ua4ee": "a",
    # IPA / Coptic / Canadian / Cherokee-si lookalikes
    # (principal-check-o): \u0251lice / \u261race / \u2c81lice
    # mixed into an ASCII name is a second principal beside
    # the bare spelling; pure-script names keep.
    "\u0251": "a", "\u0250": "a", "\u0252": "a",
    "\u0261": "g", "\u0260": "g", "\u029b": "g",
    "\u0196": "i", "\u0269": "i", "\u0254": "o",
    "\u0259": "e", "\u0289": "u", "\u028a": "u",
    "\u028b": "v", "\u01b2": "u", "\u0265": "h",
    "\u026f": "m", "\u028d": "w", "\u028e": "y",
    "\u025f": "j", "\u0278": "o", "\u0283": "s",
    "\u0292": "z", "\u014b": "n", "\u13cf": "b",
    "\u2c81": "a", "\u140a": "a",
}
_HOMOGLYPHS.update({
    chr(0x1F1E6 + i): chr(ord("a") + i) for i in range(26)})


def _shadow_fold_text_uncached(text: str) -> str:
    """Judgement spelling: NFKD, homoglyphs, no marks/invisibles.

    A fullwidth/homoglyph/combining spelling of a reserved or
    ``human:`` identity is that identity, never a second one
    beside it.  Judgement only -- stored/display text is never
    rewritten by this fold.  Zs variants read as plain spaces;
    noncharacters drop out of the judgement spelling.
    """
    folded = unicodedata.normalize("NFKD", text).casefold()
    out = []
    for ch in folded:
        ch = _HOMOGLYPHS.get(ch, ch)
        category = unicodedata.category(ch)
        if category == "Zs":
            out.append(" ")
        elif ch in _INVISIBLE_FILLERS \
                or category.startswith("M") \
                or category in FORMAT_SEPARATOR_CATEGORIES \
                or ch == "\u034f" \
                or 0xFDD0 <= ord(ch) <= 0xFDEF \
                or (ord(ch) & 0xFFFE) == 0xFFFE:
            continue
        else:
            out.append(ch)
    return "".join(out)


_shadow_fold_cached = functools.lru_cache(maxsize=8192)(
    _shadow_fold_text_uncached)


def shadow_fold_text(text: str) -> str:
    # Pure fold, judged repeatedly on the same short identity
    # spellings in hot paths (CI 53033426177 casbin p95);
    # memoise bounded inputs only, semantics unchanged.
    if type(text) is str and len(text) <= 256:
        return _shadow_fold_cached(text)
    return _shadow_fold_text_uncached(text)


def strip_shadow_glyphs(text: str) -> str:
    """Drop private-use/unassigned glyphs (Co/Cn categories).

    Role-enum judgement delegates here (role-check-c): a
    PUA/unassigned spelling of chief/owner is that role,
    never a second identity beside it.  Judgement only --
    identity/text faces keep refusing these glyphs outright;
    this helper never rewrites stored text.
    """
    return "".join(
        ch for ch in text
        if unicodedata.category(ch) not in UNASSIGNED_PRIVATE_CATEGORIES)


def _squashed_shadow(text: str) -> str:
    return "".join(shadow_fold_text(text).split())


#: Variant separator punctuation is the colon/slash namespace
#: separator spelled otherwise (principal-check-o):
#: ``agent\u2022alice`` / ``agent\u2236alice`` beside ``alice``
#: is the same second identity ``agent:alice`` already
#: refused, and ``human\u2022alice`` is the human namespace.
_VARIANT_SEPARATORS = (
    "/\\|\u2044\u2215\u2571\u29f8\u29f5\u2572\u2216"
    "\u2022\u00b7\u30fb\u2236\ua789\u02f8\u2982\u29c2"
    "\u2237\u3002\uff61")


def _variant_folded_squashed(text: str) -> str:
    return _squashed_shadow(text).translate(
        {ord(ch): ":" for ch in _VARIANT_SEPARATORS})


#: Colon-variant separators only: ``human\u2022alice`` is the
#: human namespace spelling, ``human/alice`` stays refused
#: (principal-check-l), never stripped to the bare name.
_VARIANT_COLONS = (
    "\u2022\u00b7\u30fb\u2236\ua789\u02f8\u2982\u29c2"
    "\u2237")


#: Reserved placeholder identities, never principals
#: (principal-check-j; approval faces delegate here).
RESERVED_PRINCIPAL_IDENTITIES = frozenset({
    "null", "none", "undefined", "n/a", "global_legacy",
    UNASSIGNED_PRINCIPAL})

#: Namespace prefixes are tag/actor namespaces, not bare
#: identities: ``agent:alice`` beside ``alice`` is a second
#: principal (principal-check-l; approval/budget/member
#: already refused them, the base authority did not).
RESERVED_PRINCIPAL_NAMESPACES = (
    "role:", "principal:", "human:", "agent:", "bot:",
    "user:", "owner:", "space:", "company:", "system:",
    "admin:", "root:", "service:", "team:", "group:",
    "member:", "employee:", "ceo:", "jarvis:", "session:",
    "device:",
    # Role/actor synonyms (principal-check-n):
    # chief:/viewer:/assistant: beside the bare name is
    # the same second identity role:/agent: already
    # refused.  account/actor/identity/tenant/org/
    # workspace stay out: their dotted spellings are
    # canonical kernel action/event names.
    "subject:", "login:", "chief:", "guest:", "viewer:",
    "assistant:")

#: Actor namespaces: a dotted spelling names a person beside
#: the bare principal.  System/container stems (jarvis, system,
#: service, space, company, team, group, session, device) keep
#: dotted canonical ids.
_ACTOR_NAMESPACE_STEMS = frozenset({
    "role", "principal", "human", "agent", "bot", "user",
    "owner", "admin", "root", "member", "employee", "ceo",
    "subject", "login", "chief", "guest", "viewer",
    "assistant"})


def reserved_principal_identity(
        text: str, *, allow_dotted_system: bool = False) -> bool:
    """True iff ``text`` is a reserved/namespace identity.

    Judgement spelling only: fullwidth/homoglyph/combining
    and separator spellings (``human/alice``, unicode
    slashes, ``human|alice``) are the same second identity.
    The one authority -- approval_value delegates here
    instead of carrying its own copy (principal-check-l).
    """
    # ci35: check the reserved set before separator folding --
    # "n/a" folded to "n:a" and escaped the placeholder set,
    # so wall person/item accepted it as a real identity.
    raw = _squashed_shadow(text)
    if raw in RESERVED_PRINCIPAL_IDENTITIES:
        return True
    # Leet reserved spellings (ci-vault-security-cluster7):
    # nu11/n0ne/undef1ned/gl0bal_legacy posed as real
    # principals beside the exact placeholder this authority
    # already refused; every delegating face inherited the
    # hole.  Judgement delegates to the catalog leet
    # authority (lazy: catalog delegates back here).
    from src.common.catalog_value import _leet_reserved_refused
    if _leet_reserved_refused(raw):
        return True
    squashed = _variant_folded_squashed(text)
    if squashed in RESERVED_PRINCIPAL_IDENTITIES \
            or squashed.startswith(RESERVED_PRINCIPAL_NAMESPACES):
        return True
    # Separator namespace spellings are the same second
    # identity (grant-check-k 20261228: ``agent.alice`` /
    # ``agent;alice`` / ``agent@alice`` rode grant identity
    # beside ``alice`` while permission/owner already
    # refused them; judgement lives here, the one authority,
    # not in each face).  Dashed/underscored ids and
    # email-shaped ``agent@alice.example`` keep.
    # ci38/ci39: on a principal/identity face every dotted
    # reserved spelling is a shadow identity (jarvis.alice /
    # space.alice / device.alice / session.open beside the
    # bare name).  Only a registry/job/system face may pass
    # allow_dotted_system=True, where system/container stems
    # use dotted form as their canonical hierarchical id
    # (jarvis.local.heartbeat, system.status); actor stems
    # stay refused on every face.  Colon/slash and @
    # spellings stay refused for every namespace.
    for prefix in RESERVED_PRINCIPAL_NAMESPACES:
        stem = prefix[:-1]
        if stem in _ACTOR_NAMESPACE_STEMS \
                or allow_dotted_system is not True:
            for sep in (".", ";"):
                if squashed.startswith(stem + sep) \
                        and len(squashed) > len(stem) + 1:
                    return True
        if squashed.startswith(stem + "@"):
            rest = squashed[len(stem) + 1:]
            if rest and "." not in rest:
                return True
    return False


def identity_shape_refused(text: str) -> bool:
    """Traversal/entity/encoded/$-device/wrapped-reserved shapes.

    The one identity-shape authority (principal-check-m; moved
    from catalog_value._label_shape_refused, which now delegates
    here instead of carrying its own copy): ``alice/../bob`` /
    ``&#97;lice`` / ``%61lice`` / ``conin$`` / ``alice:ads.txt``
    / ``(null)`` decode or address beside the bare identity.
    Ordinary slash labels (a/b, docs/guide: intro), wrapped
    ordinary words ([draft] report, (usd) price) and a bare
    percent (100% coverage) keep.
    """
    from src.common.path_value import _windows_alias_stem
    segments = text.replace("\\", "/").split("/")
    # Traversal / empty segments, ;params dot segments, drive
    # and UNC spellings address a different place than spelled.
    if any(seg in EMPTY_DOT_SEGMENTS
           or seg.split(";", 1)[0] in DOT_SEGMENTS
           for seg in segments) and len(segments) > 1 \
            or text.split(";", 1)[0] in DOT_SEGMENTS \
            or len(text) > 2 and text[1] == ":" \
            and text[0].isalpha() and text[2] in "/\\":
        return True
    # Entity / escape / percent encoded shadow spelling decodes
    # to the bare identity beside it; a bare & or % keeps.
    if re.search(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|amp|lt|gt"
                 r"|quot|apos|nbsp|copy|reg|trade|hellip"
                 r"|mdash|ndash|laquo|raquo);", text) \
            or re.search(
                r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+"
                r"|amp|lt|gt|quot|nbsp|copy|reg)"
                r"(?=[A-Za-z0-9]|$)", text) \
            or re.search(r"\\(?:u[0-9a-fA-F]{4}"
                         r"|x[0-9a-fA-F]{2})", text) \
            or re.search(r"%[0-9a-fA-F]{2}", text):
        return True
    # Windows $ devices / ADS with extension; console and
    # read:docs keep.
    if any(seg.split(":", 1)[0].split(".", 1)[0]
           .rstrip(" .").casefold()
           in ("conin$", "conout$", "clock$")
           for seg in segments) \
            or ":" in text and text.rsplit(":", 1)[-1] \
            .casefold().startswith(("ads.", "$data.")):
        return True
    # Punctuation-wrapped reserved identity poses beside the
    # bare placeholder/device the unwrapped spelling refuses.
    # CJK/angle bracket wrapping (label-check-g) poses the
    # same reserved identity beside the bare placeholder.
    core = text.strip(
        " \t()[]{}<>\"'`*_-.,;:!?#~"
        "\u00ab\u00bb\u2039\u203a\u300c\u300d\u300e\u300f"
        "\u3008\u3009\u300a\u300b\u3010\u3011\u3014\u3015"
        "\u3016\u3017\u3018\u3019\u301a\u301b")
    return bool(core != text and core and (
        reserved_principal_identity(core)
        or _windows_alias_stem(core.split(":", 1)[0])))


def overlay_mark_refused(text: str) -> bool:
    """Combining overlay/strike/underline/overline marks split
    one visual name (principal-check-o; actor-check-d delegates
    here instead of carrying its own copy).  Composing accents
    keep (cafe\u0301 folds precomposed)."""
    return any(ch in "\u0305\u0332\u0333\u0335\u0336\u0337"
               "\u0338\u033f" for ch in text)


def identity_edge_refused(text: str) -> bool:
    """Edge punctuation / empty segments split one identity
    (principal-check-m; shared by aggregate-check-d task,
    group, space and pipeline field identities so the rule
    has one home): ``.alice`` / ``-alice`` / ``(alice)`` /
    ``_alice`` / ``alice-`` / ``a..b`` / ``alice::bob`` pose
    beside ``alice``.  Symbol names (star, cafe star) and
    internal punctuation (o'brien, alice-bob, llama3:8b)
    keep."""
    if not text or ".." in text or "::" in text:
        return True
    for edge in (text[0], text[-1]):
        category = unicodedata.category(edge)
        if category[0] in "PS" and category != "So":
            return True
    return False


def normalize_principal(principal: object) -> str:
    """Principal 唯一归一权威：空白与 ``human:`` 前缀的任意拼写同一主体。

    ``"alice"`` / ``" alice "`` / ``"human:alice"`` / ``" human: alice "``
    / ``"human:human:alice"`` 全部归一为 ``"alice"``，且幂等。此前归一
    只剥行首前缀、不剥空白，``" human:alice"`` 经入口 strip 后变成字面
    principal ``"human:alice"``（与 alice 并存的影子账号），
    ``" human:role:admin"`` 还绕过 role: 保留名拒绝（2026-12-26 扫查）。
    内部空白保留（``"alice smith"`` 不变），大小写保留（账号名大小写
    敏感，前缀亦然；role: 拒绝的大小写不敏感由谓词单独负责）。
    NFC 折叠（principal-check 2026-12-26）：NFD/NFC 同一视觉名是同一
    主体，不再是两个影子账号。非字符串归一为空串，绝不 ``str()`` 化
    （list 曾变 repr principal ``"['alice']"``、True 变 ``"True"``、
    123 与 ``"123"`` 碰撞）；写面严格判定走 :func:`principal_or_none`。
    """
    if not isinstance(principal, str):
        return ""
    if str.__len__(principal) > MAX_PRINCIPAL_RAW_CHARS:
        return ""
    # Exact copy: an evil str subclass's strip/startswith hooks
    # must never run (principal-check-e: crash + secret throw).
    value = str.__str__(principal)
    # Owner-check-h: NBSP/ideographic/multi-space spellings were
    # shadow principals ("alice\\u00a0smith" != "alice smith"),
    # so approvers/subtree listed one owner twice and a shadow
    # spelling self-approved.  NFC + Zs folding + whitespace
    # collapse is the one identity (human_value shape).
    # Compatibility spellings are one identity too
    # (principal-check-j): fullwidth / math-bold ``alice``
    # posed beside ``alice`` as a second principal.
    value = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", value))
    value = " ".join(value.split())
    while True:
        match = re.match(r"human *:", value)
        if match:
            value = value[match.end():].strip()
            continue
        # Shadow human prefix (principal-check-h): fullwidth /
        # homoglyph / combining / space-split spellings of
        # ``human:`` are the same namespace -- ``human：role:admin``
        # posed as a principal beside ``role:admin`` and a
        # fullwidth ``human：alice`` was a second alice.  The
        # squashed judgement spelling decides; the original text
        # is stripped through its first colon-variant.
        folded = _squashed_shadow(value).translate(
            {ord(ch): ":" for ch in _VARIANT_COLONS})
        if not folded.startswith(HUMAN_ID_PREFIX):
            return value
        colon = next(
            (i for i, ch in enumerate(value)
             if unicodedata.normalize("NFKC", ch) == ":"
             or ch in _VARIANT_COLONS),
            None)
        if colon is None:
            return value
        value = value[colon + 1:].strip()


def _principal_or_none_uncached(value: Any) -> Optional[str]:
    """Strict principal judgement for write surfaces, or None.

    Strings only (never str()-ified), ``human:`` spellings and NFC
    fold to the canonical principal, reserved ``role:`` names are
    refused (Casbin role-subject namespace), bounded single line:
    control/format/surrogate characters (bidi override included,
    ZWNJ/ZWJ kept) never land in a stored principal.
    """
    if not isinstance(value, str):
        return None
    # Raw length first: a megabyte spelling was whole-scanned
    # for unsafe characters before any bound applied
    # (principal-check-h).
    if str.__len__(value) > MAX_PRINCIPAL_RAW_CHARS:
        return None
    # Raw unsafe check before normalize collapses whitespace:
    # a newline/tab/Zl principal must not launder into a space
    # spelling (owner-check-h).  Noncharacters likewise.
    raw = str.__str__(value)
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           and ch not in JOINER_CHARS for ch in raw):
        return None
    if any(0xFDD0 <= ord(ch) <= 0xFDEF
           or (ord(ch) & 0xFFFE) == 0xFFFE for ch in raw):
        return None
    canonical = normalize_principal(value)
    if not canonical or len(canonical) > MAX_PRINCIPAL_CHARS:
        return None
    # Pure combining marks / punctuation / joiners are no visible
    # identity (owner-check-h); letters, digits, ideographs and
    # symbols (star/emoji names) are substance.
    if not any(unicodedata.category(ch)[0] in "LN"
               or unicodedata.category(ch) == "So"
               for ch in canonical):
        return None
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           and ch not in JOINER_CHARS for ch in canonical):
        return None
    # Invisible Mn suffixes (CGJ, variation selectors) split one
    # visual name into shadow principals (principal-check-g).
    if any(ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f"
           or "\U000e0100" <= ch <= "\U000e01ef" for ch in canonical):
        return None
    # Invisible fillers with visible categories (braille blank,
    # Hangul fillers, object replacement) are shadow identity
    # padding (principal-check-h).
    if any(ch in _INVISIBLE_FILLERS for ch in canonical):
        return None
    if is_reserved_role_principal(canonical):
        return None
    # Owner-check-h + principal-check-h: fullwidth/space-shadow
    # and homoglyph/combining reserved spellings (role:/
    # principal:/__unassigned__/global_legacy) posed as
    # principals beside the reserved identities.
    # Reserved placeholders and namespace prefixes are never
    # principals (principal-check-j/l): ``null`` beside the
    # missing-owner sentinel, ``agent:alice`` beside ``alice``
    # -- approval/budget already refused both, the base
    # authority accepted them as second identities.
    # ci40 principal-check-m: dotted system/container ids
    # (jarvis.local.heartbeat, system.status, space.acme)
    # are legitimate principals; actor stems (agent.alice)
    # stay refused on this face too.
    if reserved_principal_identity(
            canonical, allow_dotted_system=True):
        return None
    # Private-use / unassigned codepoints are invisible shadow
    # padding (principal-check-l; approval _invisible shape).
    if any(unicodedata.category(ch) in UNASSIGNED_PRIVATE_CATEGORIES
           for ch in canonical):
        return None
    # Edge joiners split one visual name into shadow
    # principals; internal ZWNJ/ZWJ (legitimate names) keep
    # (principal-check-l).
    if canonical[0] in JOINER_CHARS \
            or canonical[-1] in JOINER_CHARS:
        return None
    # Never a Windows alias / path identity
    # (principal-check-l; redteam-check-m approval shape):
    # CON/con.txt/nul/COM1, trailing dot and slash ids rode
    # as principals beside the bare identity while
    # space/member/oauth/consent already refused them.
    # Stem judgement delegates to the path authority; colon
    # names keep (principal-check-h: ``humanity:alice`` is
    # its own identity), as do spaces/emails/café/Chinese.
    from src.common.path_value import _windows_alias_stem
    if _windows_alias_stem(canonical) \
            or "/" in canonical or "\\" in canonical \
            or canonical.endswith("."):
        return None
    # Encoded/traversal/ADS/$-device/wrapped-reserved shapes
    # pose beside the bare identity (principal-check-m; label/
    # model/binding/report already refused them, the base
    # authority accepted ``&#97;lice`` / ``%61lice`` /
    # ``alice:ads.txt`` / ``(null)`` as second principals).
    if identity_shape_refused(canonical):
        return None
    # Edge punctuation / empty segments split one identity
    # (principal-check-m): ``.alice`` / ``-alice`` / ``(alice)``
    # / ``_alice`` / ``alice-`` / ``a..b`` / ``alice::bob``
    # beside ``alice``.  Symbol names (★, café ★) and internal
    # punctuation (o'brien, alice-bob, llama3:8b) keep.
    if identity_edge_refused(canonical):
        return None
    # Injection separators / unicode dot-hyphen / QP spelling
    # pose beside the bare identity (principal-check-n;
    # agent/space/invite/owner faces already refused
    # alice;bob / alice\u3002bob / alice=20bob, the base
    # authority accepted them as second principals).
    # Label faces keep their punctuation -- this refusal is
    # principal-only, not identity_shape_refused.
    if any(ch in canonical for ch in ";|,?#") \
            or any(ch in canonical for ch in
                   "\u3002\u2010\u2011\u2013\u2014") \
            or re.search(r"=[0-9a-fA-F]{2}", canonical):
        return None
    # Mixed-script homoglyph shadow (principal-check-j):
    # Cyrillic/Greek lookalikes inside an ASCII name are a
    # second ``alice``; a pure-script name is a real name.
    if any(ch in _HOMOGLYPHS for ch in canonical) and any(
            ch.isascii() and ch.isalpha() for ch in canonical):
        return None
    # Enclosing/combining-symbol marks are invisible shadow
    # padding on a visible name (principal-check-j).
    if any(unicodedata.category(ch) == "Me"
           or "\u20d0" <= ch <= "\u20f0" for ch in canonical):
        return None
    # Combining overlay/strike/underline/overline marks split
    # one visual name into shadow principals (principal-check-o:
    # a\u0336lice beside alice); composing accents keep (cafe\u0301
    # folds to the precomposed spelling in normalize).
    if overlay_mark_refused(canonical):
        return None
    # Variant punctuation/slash/colon single-token spelling
    # poses beside the bare identity (principal-check-o;
    # catalog/owner/invite faces already refused alice\u2022bob /
    # alice\u2044bob / agent\u2236alice, the base authority
    # accepted them).  Judgement delegates to the catalog
    # variant authority; spaced display typography keeps.
    from src.common.catalog_value import _encoded_variant_refused
    if _encoded_variant_refused(canonical):
        return None
    # A secret-shaped principal is a leaked credential riding every
    # identity surface, never an account (principal-check-g; lazy
    # import: session_value delegates back to this module).
    from src.common.session_value import secret_shaped_text
    # A bare email is a legitimate principal (principal-check-o
    # keep list); the redaction email shape is PII, not a
    # secret credential, so it never refuses the identity
    # (knowledge-check-l: alice@example.com read no principal).
    _email = re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        canonical)
    if not _email and secret_shaped_text(canonical):
        return None
    # Synonym secret label + value rides every identity
    # surface (principal-check-o: magic_link/reset_code/
    # invite_code <value> beside the bare principal while
    # compliance/payload faces already refused them).
    # Judgement delegates to the compliance joined-secret
    # authority; hyphen/spaced label spellings (magic-link /
    # magic link <value>) judge the same on this identity
    # face via the privacy plaintext-field authority.
    # password manager / token count is 3 keep.
    from src.common.compliance_value import _contains_secret_joined
    if not _email and _contains_secret_joined(canonical):
        return None
    from src.common.privacy_value import _is_plaintext_field
    words = [word.strip(":=,;[]()<>\"'`")
             for word in canonical.split()]
    for i in range(len(words) - 1):
        if len(words[i + 1]) < 4:
            continue
        joined = words[i].replace("-", "_")
        if ("_" in joined and _is_plaintext_field(joined)) \
                or (i + 2 < len(words)
                    and len(words[i + 2]) >= 4
                    and _is_plaintext_field(
                        words[i] + "_" + words[i + 1])):
            return None
    # Owner-check-h: space/NBSP/combining-mark split secrets
    # bypassed the exact scan; compact spellings are the secret.
    tokens = canonical.split()
    variants = ["".join(tokens[i:i + 4]) for i in range(len(tokens))]
    variants.append("".join(
        ch for ch in canonical
        if not unicodedata.category(ch).startswith("M")))
    # Separator-split spellings judge the same (principal-check-h,
    # grant-check-g shape): ``sk-/ <token>`` / ``sk-|<token>`` /
    # ``sk-: <token>`` rode past the space-join scan.
    stripped = ["".join(ch for ch in token if ch not in "/|:")
                for token in tokens]
    variants += ["".join(stripped[i:i + n])
                 for i in range(len(stripped))
                 for n in (1, 2, 3, 4) if i + n <= len(stripped)]
    # Dot/underscore/middot split spellings judge the same
    # (principal-check-l; consent-check-h shape): ``sk-.`` /
    # ``s.k-`` / ``sk_-`` / ``ghp/.`` rode past the slash
    # scan.  Delete separators, fold ``-``/``_`` both ways,
    # and collapse separator runs to one ``_``/``-``.
    compact = re.sub(r"[^A-Za-z0-9_-]", "", canonical)
    variants += [compact, compact.replace("_", "-"),
                 compact.replace("-", "_"),
                 re.sub(r"[^A-Za-z0-9]+", "_", canonical),
                 re.sub(r"[^A-Za-z0-9]+", "-", canonical)]
    if not _email and any(
            secret_shaped_text(variant) for variant in variants):
        return None
    return canonical


_principal_cached = functools.lru_cache(maxsize=8192)(
    _principal_or_none_uncached)


def principal_or_none(value: Any) -> Optional[str]:
    # Pure judgement; hot paths re-judge the same principal many
    # times per request (CI 53033426177 casbin p95).  Memoise
    # bounded exact-str inputs only.
    if type(value) is str and len(value) <= 256:
        return _principal_cached(value)
    return _principal_or_none_uncached(value)


def principals_or_empty(value: Any) -> FrozenSet[str]:
    """Principals-collection judgement for visibility/read sets.

    A bare string is ONE principal, never its characters (a space
    owned by ``"a"`` was visible to ``principals="alice"``).  An
    iterable contributes its valid entries only; anything else
    reads empty, fail-closed.
    """
    if isinstance(value, str):
        one = principal_or_none(value)
        return frozenset({one}) if one else frozenset()
    if value is None or isinstance(value, (dict, bytes, bytearray)):
        # principal-check-b: a mapping is not a visibility set
        # (its keys silently became principals); bytes likewise.
        return frozenset()
    if isinstance(value, (list, tuple)):
        # Unbound copy: evil subclass __iter__ hooks never run.
        items = list.__getitem__(value, slice(MAX_PRINCIPALS_SCAN)) \
            if isinstance(value, list) \
            else tuple.__getitem__(value, slice(MAX_PRINCIPALS_SCAN))
    elif isinstance(value, (set, frozenset)):
        # Unbound iteration: evil subclass __iter__ hooks never run
        # (principal-check-g; catalog set crashed with the secret).
        base = set if isinstance(value, set) else frozenset
        items = list(itertools.islice(
            base.__iter__(value), MAX_PRINCIPALS_SCAN))
    else:
        try:
            # Bounded pull: a generator was materialised whole
            # before the cap applied (principal-check-g).  The
            # pull cap stays MAX_PRINCIPALS -- prefix-masking
            # scan-past applies to materialised collections,
            # whose rows are already paid for.
            items = list(itertools.islice(value, MAX_PRINCIPALS))
        except Exception:
            # Garbage iterable hooks fail closed, secret-bearing
            # errors never propagate (principal-check-e).
            return frozenset()
    out = set()
    for item in items:
        # Prefix masking (principal-check-h): 1000 garbage or
        # duplicate rows hid every real principal behind them;
        # only distinct valid principals consume the output cap.
        if len(out) >= MAX_PRINCIPALS:
            break
        canonical = principal_or_none(item)
        if canonical:
            out.add(canonical)
    return frozenset(out)


def principals_list_or_none(value: Any) -> Optional[list]:
    """Strict principals-list judgement for write surfaces, or None.

    A bare string is ONE principal, never its characters
    (principal-check-d: ``approvers="alice"`` landed as
    ``['a', 'l', 'i', 'c', 'e']``).  Every entry must judge valid
    via :func:`principal_or_none` -- one garbage/reserved entry
    refuses the whole list, never silently dropped on a write
    face; duplicates fold canonical.  Empty reads None.
    """
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return None
    size = list.__len__(value) if isinstance(value, list) \
        else tuple.__len__(value)
    if size > MAX_PRINCIPALS:
        return None
    # Unbound copy: evil subclass __iter__ hooks never run.
    items = list.__getitem__(value, slice(None)) \
        if isinstance(value, list) \
        else tuple.__getitem__(value, slice(None))
    out: list = []
    for item in items:
        canonical = principal_or_none(item)
        if canonical is None:
            return None
        if canonical not in out:
            out.append(canonical)
    return out or None


def is_reserved_role_principal(principal: object) -> bool:
    """True iff ``principal`` 以保留的 ``role:`` 前缀开头。

    前后空白先 strip（与各入口的 principal 规范化同口径），
    大小写不敏感（``Role:Admin`` 同样拒绝，防大小写绕过）。
    """
    if not isinstance(principal, str):
        return False
    exact = str.__str__(principal)
    # Only the head can carry the prefix; a megabyte spelling
    # was folded whole before the check (principal-check-h).
    # Homoglyph/combining spellings are the reserved prefix too.
    squashed = _squashed_shadow(exact[:256])
    return squashed.startswith(RESERVED_ROLE_PREFIX)
