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

# 保留边界：始终须 Hughes 审批（SPEC §3.3 / 总纲 §6.2 §16）
RESERVED_OPERATIONS = frozenset(
    {"payment", "purchase", "contract", "spending", "credential"}
)

RESERVED_ALIASES = {
    "pay": "payment", "付款": "payment", "支付": "payment",
    "buy": "purchase", "购买": "purchase",
    "合同": "contract", "支出": "spending", "花费": "spending",
    "api_key": "credential", "apikey": "credential", "凭证": "credential",
    "密钥": "credential",
}

# 自由文本扫描用的英文词元（含常见变体）。分词后逐词比对，避免
# "payments" 之类漏判，也避免子串误伤（如 "buyer" 不含独立词元 buy
# 时不判——但 purchase/buy 出现在动作描述里本就应保守）。
_RESERVED_TOKENS = {
    "payment": "payment", "payments": "payment", "pay": "payment",
    "paying": "payment", "paid": "payment", "checkout": "payment",
    "purchase": "purchase", "purchases": "purchase", "buy": "purchase",
    "buying": "purchase", "bought": "purchase",
    "contract": "contract", "contracts": "contract",
    "spending": "spending", "spend": "spending", "expense": "spending",
    "expenses": "spending",
    "credential": "credential", "credentials": "credential",
    "api_key": "credential", "apikey": "credential",
    "secret_key": "credential", "access_key": "credential",
}

_RESERVED_SUBSTRINGS = {
    "付款": "payment", "支付": "payment", "购买": "purchase",
    "合同": "contract", "支出": "spending", "花费": "spending",
    "凭证": "credential", "密钥": "credential",
}

_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def normalize_operation(operation_type: Optional[str]) -> str:
    """结构化 operation 归一化（与 permission_center 既有口径一致）。

    Shadow spellings are the operation itself: a fullwidth /
    homoglyph ``ｐayment`` / ``pаyment`` rode evaluate as a
    non-reserved operation under auto_all, so Hughes approval
    was skipped (permission-check-e 20261228). Judgement folds
    through the one shadow-fold authority; exact str only, a
    container never repr()s into an operation.
    """
    if type(operation_type) is not str \
            or not operation_type.strip():
        return "general"
    from .principal_names import shadow_fold_text

    op = shadow_fold_text(operation_type.strip())
    return RESERVED_ALIASES.get(op, op)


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
    # (permission-check-e 20261228).
    stack = list(texts[:64])
    scanned = 0
    while stack and scanned < 256:
        text = stack.pop(0)
        scanned += 1
        if text is None:
            continue
        if type(text) in (list, tuple, set, frozenset):
            stack.extend(list(text)[:64])
            continue
        if type(text) is not str:
            continue
        raw = text
        if is_reserved_operation(raw):
            return normalize_operation(raw)
        from .principal_names import shadow_fold_text

        lowered = shadow_fold_text(raw)
        for token in _TOKEN_RE.findall(lowered):
            if token in _RESERVED_TOKENS:
                return _RESERVED_TOKENS[token]
            # 复合词元：make_payment / payment_execute / read_credential
            for part in token.split("_"):
                if part in _RESERVED_TOKENS:
                    return _RESERVED_TOKENS[part]
        for needle, canonical in _RESERVED_SUBSTRINGS.items():
            if needle in raw:
                return canonical
    return None


def approval_reserved_operation(approval: Any) -> Optional[str]:
    """一条审批记录（dict）是否承载保留操作。

    扫描 kind / operation / action_text / title / targets——与
    allow-always 指纹同源字段，外加 title。任一命中即保留：
    常驻规则不得创建、不得命中，只能逐件由 Hughes 批准。
    """
    if type(approval) is not dict:
        return None
    return reserved_operation_in(
        dict.get(approval, "operation"),
        dict.get(approval, "kind"),
        dict.get(approval, "action_text"),
        dict.get(approval, "title"),
        dict.get(approval, "targets") or [],
    )


def rule_reserved_operation(rule: Any) -> Optional[str]:
    """一条常驻规则本身是否指向保留操作（存量规则命中前复核）。"""
    if type(rule) is not dict:
        return None
    return reserved_operation_in(
        dict.get(rule, "operation"),
        dict.get(rule, "kind"),
        dict.get(rule, "action_text"),
        dict.get(rule, "title"),
        dict.get(rule, "targets") or [],
    )


__all__ = [
    "RESERVED_OPERATIONS",
    "RESERVED_ALIASES",
    "normalize_operation",
    "is_reserved_operation",
    "reserved_operation_in",
    "approval_reserved_operation",
    "rule_reserved_operation",
]
