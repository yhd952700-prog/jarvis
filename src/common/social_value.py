"""社媒面判定唯一权威（social-check 20261226）。

社媒登记表（social_adapters）、Meta 发布适配器
（meta_social_adapter）与社媒排期队列（social_queue）
的写面形状与读面清洗同走本模块。垃圾写形状抛
ValueError 零调用拒绝；读面垃圾清洗读空/跳过坏行，
绝不崩整表、绝不 repr 身份骑行、空白 token 绝不读
已连接、容器 id 绝不读已发布、javascript: 链接绝不
骑行、登记表外改绝不翻官方旗标（登记行清洗后才用）。
平台白名单/排期判定仍归各自既有权威（登记表 / TS
core），本模块只判形状不重判业务。
"""
from __future__ import annotations

import copy
import unicodedata
from typing import Any, Dict, Optional
from urllib.parse import urlsplit

__all__ = [
    "soc_approval_id_value", "soc_draft_rows",
    "soc_error_code", "soc_error_message",
    "soc_id_or_raise", "soc_id_value",
    "soc_draft_row", "soc_platform_id", "soc_platform_row",
    "soc_secret_dict", "soc_space_value",
    "soc_text_or_raise", "soc_text_value",
    "soc_token_value", "soc_url_or_raise",
    "soc_contract_error_parts", "soc_contract_method",
    "soc_contract_params", "soc_contract_space",
]


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value if multiline else value.strip()
    if not text.strip() or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf", "Zl", "Zp")
           and ch not in allowed for ch in text):
        return None
    return text


def soc_text_or_raise(value: Any, what: str,
                      limit: int = 10000,
                      allow_empty: bool = False) -> str:
    if allow_empty and type(value) is str and value == "":
        return ""
    text = _clean(value, limit, multiline=True)
    if text is None:
        raise ValueError(f"invalid social {what}")
    return text


def soc_text_value(value: Any, limit: int = 10000) -> str:
    text = _clean(value, limit, multiline=True)
    return text if text is not None else ""


def soc_id_or_raise(value: Any, what: str = "id") -> str:
    """page/ig/creation/approval id：单行无空白无斜杠
    （此前 list page_id repr 照发、空白 page_id 照发）。"""
    text = _clean(value, 256)
    if text is None or any(
            ch.isspace() or ch in "/\\" for ch in text):
        raise ValueError(f"invalid social {what}")
    return text


def soc_id_value(value: Any) -> str:
    try:
        return soc_id_or_raise(value)
    except ValueError:
        return ""


def soc_approval_id_value(value: Any) -> str:
    return soc_id_value(value)


def soc_platform_id(value: Any) -> str:
    """平台名归一：只认文本，strip+lower，垃圾读空。"""
    text = _clean(value, 64)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    return text.lower()


def soc_space_value(value: Any) -> str:
    """space_id 只认文本（此前 dict space repr 成身份
    落盘）；垃圾读空，空门判定仍归 TS core。"""
    text = _clean(value, 256)
    return text if text is not None else ""


def soc_token_value(value: Any) -> str:
    """token 只认真文本：空白/容器/含空白读未接通
    （此前空白 env token 读已连接、list token repr
    照发）。"""
    text = _clean(value, 4096)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    return text


def soc_secret_dict(value: Any) -> Dict[str, Any]:
    """vault/resolver 凭据只认 dict（此前 list 凭据
    dict() 崩面）；深拷贝防活别名。"""
    if not isinstance(value, dict):
        return {}
    try:
        return copy.deepcopy(value)
    except Exception:
        # Exploding resolver values fail closed as no secret,
        # never crash the credential read surface.
        return {}


def soc_url_or_raise(value: Any, what: str = "url",
                     https_only: bool = False) -> str:
    """对外链接/图片 URL：http(s) 有 host 无 userinfo，
    javascript: 等绝不骑行；IG 图片须 https。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid social {what}")
    try:
        parts = urlsplit(text)
    except ValueError:
        raise ValueError(f"invalid social {what}") from None
    schemes = ("https",) if https_only else ("http", "https")
    try:
        port = parts.port
    except ValueError:
        port = -1
    if parts.scheme not in schemes or not parts.hostname \
            or parts.username or parts.password \
            or port == -1 or "\\" in text:
        raise ValueError(f"invalid social {what}")
    return text


def soc_error_code(value: Any) -> Optional[int]:
    """厂商错误码：真 int（bool 不算）或数字串
    （此前 "190" 不认、容器 message repr 泄入报错）。"""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if -1000000 <= value <= 1000000 else None
    if isinstance(value, str) and value.strip().isdigit() \
            and len(value.strip()) <= 7:
        return int(value.strip())
    return None


def soc_error_message(value: Any) -> str:
    return soc_text_value(value, limit=500)


def soc_platform_row(value: Any) -> Optional[Dict[str, Any]]:
    """登记行清洗：旗标只认真 True、token_env 只认
    环境变量名形；外改登记表翻不了官方/付费旗标，
    坏行跳过。"""
    if not isinstance(value, dict):
        return None
    pid = soc_platform_id(value.get("id"))
    if not pid:
        return None
    order = value.get("order")
    if isinstance(order, bool) or not isinstance(order, int) \
            or not 0 <= order <= 99:
        order = 99
    token_env = value.get("token_env")
    if not isinstance(token_env, str) or not token_env.strip() \
            or any(ch.isspace() for ch in token_env.strip()):
        token_env = ""
    row: Dict[str, Any] = {
        "id": pid,
        "order": order,
        "official": value.get("official") is True,
        "paid": value.get("paid") is True,
        "client": soc_text_value(value.get("client"), 200),
        "licence": soc_text_value(value.get("licence"), 200),
        "token_env": token_env.strip(),
    }
    note = soc_text_value(value.get("note"), 500)
    if note:
        row["note"] = note
    return row


_DRAFT_STATUSES = ("scheduled", "pending_approval", "cancelled")


def soc_draft_row(value: Any) -> Dict[str, Any]:
    """存量草稿行白名单清洗：额外字段（token 等）绝不
    骑行读面/审批载荷，容器字段读空、垃圾状态读空；
    原账本不回写删行。"""
    if not isinstance(value, dict):
        return {}
    status = value.get("status")
    return {
        "id": soc_id_value(value.get("id")),
        "space_id": soc_space_value(value.get("space_id")),
        "platform": soc_platform_id(value.get("platform")),
        "text": soc_text_value(value.get("text"), 5000),
        "scheduled_at": soc_text_value(
            value.get("scheduled_at"), 64),
        "status": status if isinstance(status, str)
        and status in _DRAFT_STATUSES else "",
    }


def soc_draft_rows(value: Any) -> list:
    """队列账本行：只留 dict 行并白名单清洗（此前坏行
    崩整表、额外 token 字段照出）；原账本不回写。"""
    if not isinstance(value, list):
        return []
    return [soc_draft_row(d) for d in value
            if isinstance(d, dict)]


# ── social-check-c 20261227: dual-engine contract residual ──
# Envelope/build/unwrap/transport echoed container reprs
# (secrets included), crashed on unhashable method / bare
# params / non-mapping response or sidecar outcome, and
# secret-named params rode into IPC. Judgement delegates to
# failure_value; no second copy.

def soc_contract_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def soc_contract_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def soc_contract_params(value: Any) -> Optional[Dict[str, Any]]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def soc_contract_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "social queue core refused"
    return parts
