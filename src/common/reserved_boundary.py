"""Hughes 保留边界前置闸（引擎外硬编码，P0-2 / F5）。

付款 / 购买 / 合同 / 支出 / API Key（credential）始终须 Hughes 本人
批准。任何审批引擎、常驻 allow-always 规则、auto_all、策略包都只能
收紧、不能放宽这一边界。因此判定函数放在所有引擎之外、零依赖：
判定路径（现 permission_center、approvals_center 常驻规则，以及未来
任何替换引擎）在进入引擎/规则命中之前必须先过这里。

口径：
- ``RESERVED_OPERATIONS`` 是唯一真相源；permission_center 从这里
  import 并 re-export，语义与既有硬边界逐字一致（F6 不变）。
- ``is_reserved_operation`` 做归一化精确判定（别名 pay/buy/api_key/
  中文等），供结构化 operation 字段使用。
- ``reserved_operation_in`` 做保守扫描（分词 + 中文子串），供
  kind/operation/action_text 等自由文本字段使用：宁可误判为保留
  （后果只是不能建/命中常驻规则，仍可由 Hughes 逐件批准），不可
  漏判放行。误判不改变逐件审批路径。
"""

from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import unquote

# 保留边界：始终须 Hughes 审批（SPEC §3.3 / 总纲 §6.2 §16）
RESERVED_OPERATIONS = frozenset(
    {"payment", "purchase", "contract", "spending", "credential"}
)

RESERVED_ALIASES = {
    "pay": "payment", "付款": "payment", "支付": "payment",
    "打款": "payment", "转账": "payment", "轉賬": "payment",
    "汇款": "payment", "匯款": "payment", "缴费": "payment",
    "remit": "payment", "remittance": "payment",
    "payout": "payment", "disburse": "payment",
    "disbursement": "payment", "wire_transfer": "payment",
    "transfer_funds": "payment", "fund_transfer": "payment",
    "buy": "purchase", "购买": "purchase", "購買": "purchase",
    "采购": "purchase", "採購": "purchase", "订购": "purchase",
    "訂購": "purchase", "下单": "purchase", "下單": "purchase",
    "procure": "purchase", "procurement": "purchase",
    "合同": "contract", "签约": "contract", "簽約": "contract",
    "contracting": "contract",
    "支出": "spending", "花费": "spending", "花費": "spending",
    "花钱": "spending", "花錢": "spending", "开支": "spending",
    "開支": "spending", "expenditure": "spending",
    "api_key": "credential", "apikey": "credential",
    "凭证": "credential", "憑證": "credential",
    "密钥": "credential", "密鑰": "credential",
    "密码": "credential", "密碼": "credential",
    "私钥": "credential", "私鑰": "credential",
    "password": "credential", "passwd": "credential",
    "access_token": "credential", "refresh_token": "credential",
    "auth_token": "credential", "bearer_token": "credential",
    "private_key": "credential", "secret_key": "credential",
    "access_key": "credential",
}

# 自由文本扫描用的英文词元（含常见变体）。分词后逐词比对，避免
# "payments" 之类漏判，也避免子串误伤（如 "buyer" 不含独立词元 buy
# 时不判——但 purchase/buy 出现在动作描述里本就应保守）。
_RESERVED_TOKENS = {
    "payment": "payment", "payments": "payment", "pay": "payment",
    "paying": "payment", "paid": "payment", "checkout": "payment",
    "remit": "payment", "remittance": "payment",
    "payout": "payment", "payouts": "payment",
    "disburse": "payment", "disbursement": "payment",
    "purchase": "purchase", "purchases": "purchase", "buy": "purchase",
    "buying": "purchase", "bought": "purchase",
    "procure": "purchase", "procurement": "purchase",
    "contract": "contract", "contracts": "contract",
    "contracting": "contract",
    "spending": "spending", "spend": "spending", "expense": "spending",
    "expenses": "spending", "expenditure": "spending",
    "credential": "credential", "credentials": "credential",
    "api_key": "credential", "apikey": "credential",
    "secret_key": "credential", "access_key": "credential",
    "private_key": "credential", "password": "credential",
    "passwords": "credential", "passwd": "credential",
    "access_token": "credential", "refresh_token": "credential",
    "auth_token": "credential", "bearer_token": "credential",
}

# Adjacent-part compounds: wire_transfer / transfer funds /
# charge card are the reserved act, while wire / transfer /
# charge alone stay benign (boundary-check 20261228).
_RESERVED_PAIRS = {
    ("wire", "transfer"): "payment",
    ("transfer", "funds"): "payment",
    ("fund", "transfer"): "payment",
    ("charge", "card"): "payment",
    ("debit", "card"): "payment",
    ("access", "key"): "credential",
    ("secret", "key"): "credential",
    ("private", "key"): "credential",
    ("api", "key"): "credential",
    ("access", "token"): "credential",
    ("refresh", "token"): "credential",
    ("auth", "token"): "credential",
    ("bearer", "token"): "credential",
}

# Separator-squashed spellings: p.a.y.m.e.n.t / access-key /
# secret.key read as the reserved word itself.
_SQUASHED = {
    "payment": "payment", "purchase": "purchase",
    "contract": "contract", "spending": "spending",
    "credential": "credential", "apikey": "credential",
    "accesskey": "credential", "secretkey": "credential",
    "privatekey": "credential", "accesstoken": "credential",
    "password": "credential", "wiretransfer": "payment",
    "transferfunds": "payment",
}

_RESERVED_SUBSTRINGS = {
    "付款": "payment", "支付": "payment", "打款": "payment",
    "转账": "payment", "轉賬": "payment", "汇款": "payment",
    "匯款": "payment", "缴费": "payment", "繳費": "payment",
    "购买": "purchase", "購買": "purchase", "采购": "purchase",
    "採購": "purchase", "订购": "purchase", "訂購": "purchase",
    "下单": "purchase", "下單": "purchase",
    "合同": "contract", "签约": "contract", "簽約": "contract",
    "支出": "spending", "花费": "spending", "花費": "spending",
    "花钱": "spending", "花錢": "spending", "开支": "spending",
    "開支": "spending",
    "凭证": "credential", "憑證": "credential",
    "密钥": "credential", "密鑰": "credential",
    "密码": "credential", "密碼": "credential",
    "私钥": "credential", "私鑰": "credential",
}

_TOKEN_RE = re.compile(r"[a-z0-9_]+")
_CAMEL_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")

#: Total declaration entries scanned. Past this the declaration
#: cannot prove itself non-reserved, so it fails closed as
#: reserved instead of letting padding hide a payment entry
#: behind the cap (boundary-check 20261228: 64 benign targets
#: hid the 65th ``payment``).
MAX_SCAN_ENTRIES = 4096


def _decoded(text: str) -> str:
    """Bounded percent-decoding: %70ayment is payment."""
    out = text
    for _ in range(3):
        if "%" not in out or len(out) > 65536:
            break
        nxt = unquote(out)
        if nxt == out:
            break
        out = nxt
    return out


# Leet respellings are the reserved act itself (guard-value
# cluster16): p4yment / passw0rd / credentia1 rode past this
# gate while every identity face already refused leet reserved
# spellings. ``1`` respells both ``l`` (credentia1) and ``i``
# (ap1_key), so both candidates judge; ``@``/``$`` only reach
# the squashed spelling. Benign digit words (llama3 /
# version2 / b2b) fold to no reserved token.
_LEET = str.maketrans({
    "0": "o", "3": "e", "4": "a", "5": "s", "7": "t",
    "8": "b", "@": "a", "$": "s"})


def _leet_variants(text: str) -> list[str]:
    """Leet-folded candidates for one token/part/chunk."""
    base = text.translate(_LEET)
    ones = base.count("1")
    if not ones:
        return [base]
    if ones > 5:
        return [base.replace("1", "l"), base.replace("1", "i")]
    variants = [""]
    for char in base:
        if char == "1":
            variants = [v + sub for v in variants
                        for sub in ("l", "i")]
        else:
            variants = [v + char for v in variants]
    return variants


def _scan_text(raw: str) -> Optional[str]:
    """Conservative scan of one exact string, or None."""
    from .principal_names import shadow_fold_text, strip_shadow_glyphs

    decoded = _decoded(raw)
    # CamelCase compounds (makePayment / accessKey) split before
    # the fold casefolds the boundary away; PUA/unassigned
    # glyphs inside a word (cred<PUA>ential) drop out.
    camel = _CAMEL_RE.sub(" ", decoded)
    lowered = shadow_fold_text(strip_shadow_glyphs(camel))
    parts: list[str] = []
    for token in _TOKEN_RE.findall(lowered):
        for variant in _leet_variants(token):
            if variant in _RESERVED_TOKENS:
                return _RESERVED_TOKENS[variant]
        # 复合词元：make_payment / payment_execute / read_credential
        parts.extend(p for p in token.split("_") if p)
    part_variants = [_leet_variants(part) for part in parts]
    for variants in part_variants:
        for variant in variants:
            if variant in _RESERVED_TOKENS:
                return _RESERVED_TOKENS[variant]
    for first, second in zip(part_variants, part_variants[1:]):
        for pair in ((a, b) for a in first for b in second):
            if pair in _RESERVED_PAIRS:
                return _RESERVED_PAIRS[pair]
    for chunk in lowered.split():
        squashed = _NON_ALNUM_RE.sub("", chunk.translate(_LEET))
        for variant in _leet_variants(squashed):
            if variant in _SQUASHED:
                return _SQUASHED[variant]
    # Separator-spaced Chinese spellings are the reserved word
    # itself, same as p.a.y.m.e.n.t above; scan compacted text
    # so spacing cannot hide the substring.
    compact = re.sub(
        r"[\s\u200b-\u200f\ufeff\u00ad\u00b7\u30fb\-_/|]+",
        "", decoded)
    for needle, canonical in _RESERVED_SUBSTRINGS.items():
        if needle in compact:
            return canonical
    return None


def normalize_operation(operation_type: Optional[str]) -> str:
    """结构化 operation 归一化（与 permission_center 既有口径一致）。

    Shadow spellings are the operation itself: a fullwidth /
    homoglyph ``ｐayment`` / ``pаyment`` rode evaluate as a
    non-reserved operation under auto_all, so Hughes approval
    was skipped (permission-check-e 20261228). Judgement folds
    through the one shadow-fold authority; exact str only, a
    container never repr()s into an operation. CamelCase /
    encoded / separator-split compounds (makePayment,
    %70ayment, p.a.y.m.e.n.t, payment.) likewise normalize to
    the reserved canonical (boundary-check 20261228); benign
    lookalikes (buyer / paymentless) keep their own spelling.
    """
    if type(operation_type) is not str \
            or not operation_type.strip():
        return "general"
    from .principal_names import shadow_fold_text

    op = shadow_fold_text(_decoded(operation_type.strip()))
    if op in RESERVED_OPERATIONS:
        return op
    alias = RESERVED_ALIASES.get(op)
    if alias:
        return alias
    hit = _scan_text(operation_type)
    if hit:
        return hit
    return op


def is_reserved_operation(operation_type: Optional[str]) -> bool:
    """精确判定：归一化后的 operation 是否属于保留边界。"""
    return normalize_operation(operation_type) in RESERVED_OPERATIONS


def reserved_operation_in(*texts: Any) -> Optional[str]:
    """保守扫描任意字段，命中保留操作返回其规范名，否则 None。

    每个字段先做精确判定，再分词扫描（``make_payment`` /
    ``payment.execute`` / ``credential-read`` 均命中），最后中文
    子串扫描。targets 等列表字段由调用方展开传入。
    """
    # Exact containers / exact str only, bounded scan: a dict
    # subclass items() hook or a container repr must never
    # fabricate or hide a reserved declaration, and a nested
    # ``[["payment"]]`` is still a payment declaration
    # (permission-check-e 20261228). Exact dict declarations
    # ({"operation": "payment"}) and bytes declarations scan
    # too, and padding past the scan budget fails closed
    # (boundary-check 20261228).
    queue: list[Any] = list(texts)
    index = 0
    scanned = 0
    while index < len(queue):
        if scanned >= MAX_SCAN_ENTRIES:
            return "payment"
        text = queue[index]
        index += 1
        scanned += 1
        if text is None:
            continue
        if type(text) in (list, tuple, set, frozenset):
            queue.extend(text)
            continue
        if type(text) is dict:
            for key, value in dict.items(text):
                queue.append(key)
                queue.append(value)
            continue
        if type(text) in (bytes, bytearray):
            text = bytes(text).decode("utf-8", "ignore")
        if type(text) is not str:
            continue
        hit = _scan_text(text)
        if hit:
            return hit
        # Exact alias / canonical with no token hit (e.g. a
        # Chinese alias is substring-covered; keep the exact
        # face authoritative for any future alias).
        normalized = normalize_operation(text)
        if normalized in RESERVED_OPERATIONS:
            return normalized
    return None


# Canonical fingerprint fields plus the stock/extra fields a
# record can carry the act in: a general-operation approval
# whose tool / description / args say pay_invoice / password
# is still the reserved act (boundary-check 20261228).
_RECORD_FIELDS = (
    "operation", "operation_type", "kind", "category", "action",
    "action_text", "title", "description", "summary", "tool",
    "tool_name", "targets", "args", "params", "metadata",
)


def _record_reserved(record: Any) -> Optional[str]:
    if type(record) is not dict:
        return None
    return reserved_operation_in(
        *[dict.get(record, field) for field in _RECORD_FIELDS])


def approval_reserved_operation(approval: Any) -> Optional[str]:
    """一条审批记录（dict）是否承载保留操作。

    扫描 kind / operation / action_text / title / targets——与
    allow-always 指纹同源字段，外加 title 与存量额外字段
    （tool / description / args 等）。任一命中即保留：
    常驻规则不得创建、不得命中，只能逐件由 Hughes 批准。
    """
    return _record_reserved(approval)


def rule_reserved_operation(rule: Any) -> Optional[str]:
    """一条常驻规则本身是否指向保留操作（存量规则命中前复核）。"""
    return _record_reserved(rule)


__all__ = [
    "RESERVED_OPERATIONS",
    "RESERVED_ALIASES",
    "normalize_operation",
    "is_reserved_operation",
    "reserved_operation_in",
    "approval_reserved_operation",
    "rule_reserved_operation",
]
