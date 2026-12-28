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
UNASSIGNED_PRINCIPAL = "__unassigned__"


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
    value = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", value))
    value = " ".join(value.split())
    while True:
        match = re.match(r"human *:", value)
        if not match:
            return value
        value = value[match.end():].strip()


def principal_or_none(value: Any) -> Optional[str]:
    """Strict principal judgement for write surfaces, or None.

    Strings only (never str()-ified), ``human:`` spellings and NFC
    fold to the canonical principal, reserved ``role:`` names are
    refused (Casbin role-subject namespace), bounded single line:
    control/format/surrogate characters (bidi override included,
    ZWNJ/ZWJ kept) never land in a stored principal.
    """
    if not isinstance(value, str):
        return None
    # Raw unsafe check before normalize collapses whitespace:
    # a newline/tab/Zl principal must not launder into a space
    # spelling (owner-check-h).  Noncharacters likewise.
    raw = str.__str__(value)
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
           and ch not in ("\u200c", "\u200d") for ch in raw):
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
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
           and ch not in ("\u200c", "\u200d") for ch in canonical):
        return None
    # Invisible Mn suffixes (CGJ, variation selectors) split one
    # visual name into shadow principals (principal-check-g).
    if any(ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f"
           or "\U000e0100" <= ch <= "\U000e01ef" for ch in canonical):
        return None
    if is_reserved_role_principal(canonical):
        return None
    # Owner-check-h: fullwidth/space-shadow reserved spellings
    # (fullwidth role:/principal:/__unassigned__, "role :admin")
    # and global_legacy posed as owner principals.
    squashed = unicodedata.normalize(
        "NFKC", canonical).replace(" ", "").casefold()
    if squashed in (UNASSIGNED_PRINCIPAL, "global_legacy") or squashed.startswith(
            (RESERVED_PRINCIPAL_PREFIX, RESERVED_ROLE_PREFIX)):
        return None
    # A secret-shaped principal is a leaked credential riding every
    # identity surface, never an account (principal-check-g; lazy
    # import: session_value delegates back to this module).
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(canonical):
        return None
    # Owner-check-h: space/NBSP/combining-mark split secrets
    # bypassed the exact scan; compact spellings are the secret.
    tokens = canonical.split()
    variants = ["".join(tokens[i:i + 4]) for i in range(len(tokens))]
    variants.append("".join(
        ch for ch in canonical
        if not unicodedata.category(ch).startswith("M")))
    if any(secret_shaped_text(variant) for variant in variants):
        return None
    return canonical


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
        items = list.__getitem__(value, slice(MAX_PRINCIPALS)) \
            if isinstance(value, list) \
            else tuple.__getitem__(value, slice(MAX_PRINCIPALS))
    elif isinstance(value, (set, frozenset)):
        # Unbound iteration: evil subclass __iter__ hooks never run
        # (principal-check-g; catalog set crashed with the secret).
        base = set if isinstance(value, set) else frozenset
        items = list(itertools.islice(
            base.__iter__(value), MAX_PRINCIPALS))
    else:
        try:
            # Bounded pull: a generator was materialised whole
            # before the cap applied (principal-check-g).
            items = list(itertools.islice(value, MAX_PRINCIPALS))
        except Exception:
            # Garbage iterable hooks fail closed, secret-bearing
            # errors never propagate (principal-check-e).
            return frozenset()
    out = set()
    for item in items:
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
    squashed = unicodedata.normalize(
        "NFKC", exact).replace(" ", "").casefold()
    return squashed.startswith(RESERVED_ROLE_PREFIX)
