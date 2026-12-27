"""信任内核只读产品面 —— 把信任内核的真实状态摊开给人看（只读）。

LHX-C-010 信任内核此前长期处于 PRIMITIVE-ONLY：它的决策函数（``is_revoked`` /
``evaluate_trust`` / ``get_score``）只在两个**孤儿模块**里被调用，从未走上任何真实
产品路径，于是信任状态对真实用户决策毫无影响。

本模块给产品 app 补上第一个诚实的、人类可见的信任出口：

- ``GET /v1/trust/{entity_id}`` 返回 ``entity_id`` 的**真实**信任状态
  （来自进程单例 ``get_trust_manager()``）：
  - ``revoked``：``is_revoked(entity_id)`` 的真实布尔值；
  - ``scores``：``get_all_scores(entity_id)`` 的真实分数字典，按 scope 展开为
    ``{level, score, expires_at, is_expired}``；**若该 scope 没有任何分数则直接省略**，
    绝不造值；
  - ``chain_summary``：以 ``source == target == entity_id`` 探针调用
    ``get_trust_chain(entity_id, entity_id)`` 的真实结果序列化（自信任链恒有自环）；
    若内核确实没有该实体的任何链（不可能为 None，故这里始终返回真实链），照实返回；
  - ``stats``：``manager.stats()`` 的真实统计。

- 人类主权闸门（``require_human_principal``）：在 ``main.py`` 挂载时声明
  （见 ``dependencies=[Depends(_require_human)]``），未带令牌 → 401；
- 严格只读：本模块没有任何写入 / 撤销入口，不会伪造任何信任状态。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends

from src.kernels.trust import (
    TrustChain,
    TrustChainLink,
    TrustScore,
    TrustScope,
    get_trust_manager,
)

from ..common.device_value import (
    audit_details,
    dt_text_or_none,
    entity_text,
    enum_text,
    true_flag,
    trust_score_or_none,
)
from .account_context import AccountContext, require_account_principal, require_visible
from .policy import _is_admin_claim, require_bearer_payload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/trust", tags=["trust"])


def _json_safe_dt(value) -> Optional[str]:
    """datetime → ISO 字符串；垃圾读 None，绝不 str() 容器 repr。"""
    return dt_text_or_none(value)


def _score_summary(scope: TrustScope, score: TrustScore) -> Dict[str, Any]:
    """把一个真实 TrustScore 收缩成前端友好的只读摘要。

    判定（device-check-b）：is_expired 只认真 True，NaN/容器
    score 读 None，容器 level/时间绝不 repr 骑行。"""
    return {
        "level": enum_text(getattr(score, "level", None)),
        "score": trust_score_or_none(getattr(score, "score", None)),
        "expires_at": _json_safe_dt(getattr(score, "valid_until", None)),
        "is_expired": true_flag(getattr(score, "is_expired", None)),
    }


def _chain_link_summary(link: TrustChainLink) -> Dict[str, Any]:
    return {
        "from_entity": entity_text(getattr(link, "from_entity", None)),
        "to_entity": entity_text(getattr(link, "to_entity", None)),
        "trust_score": trust_score_or_none(
            getattr(link, "trust_score", None)),
        "scope": enum_text(getattr(link, "scope", None)),
        "active": true_flag(getattr(link, "active", None)),
        "expires_at": _json_safe_dt(getattr(link, "expires_at", None)),
        "is_expired": true_flag(getattr(link, "is_expired", None)),
    }


def _chain_summary(chain: TrustChain) -> Dict[str, Any]:
    """把真实 TrustChain 收缩成前端友好的只读摘要。

    valid 只认真 True（"false" 绝不读有效信任链），links
    裸串/坏行判定跳过。"""
    links = getattr(chain, "links", None)
    judged_links = [
        _chain_link_summary(link) for link in links[:256]
        if hasattr(link, "from_entity")
    ] if isinstance(links, (list, tuple)) else []
    return {
        "source": entity_text(getattr(chain, "source", None)),
        "target": entity_text(getattr(chain, "target", None)),
        "composite_score": trust_score_or_none(
            getattr(chain, "composite_score", None)),
        "scope": enum_text(getattr(chain, "scope", None)),
        "valid": true_flag(getattr(chain, "valid", None)),
        "computed_at": _json_safe_dt(getattr(chain, "computed_at", None)),
        "links": judged_links,
    }


@router.get("/{entity_id}")
def get_trust(
    entity_id: str,
    context: AccountContext = Depends(require_account_principal),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """读取某个实体的真实信任状态（只读）。

    数据全部来自信任内核进程单例，绝不另建一份可能分叉 / 造假的副本。

    归属：只能读自己或自己子树内的实体；其他主体（含不存在的用户名）一律
    与"资源不存在"同一个中性 404 —— 否则本接口就是一个可枚举任意用户是否
    存在的预言机。``stats`` 是全局统计，只对管理员返回。
    """
    require_visible(context, entity_id)
    mgr = get_trust_manager()

    revoked = true_flag(mgr.is_revoked(entity_id))

    # 真实分数：若该实体没有任何分数，``get_all_scores`` 返回空 dict，
    # 这里原样呈现（scores 为 {}），不补任何占位值。垃圾形状判定跳过。
    scores: Dict[str, Any] = {}
    all_scores = mgr.get_all_scores(entity_id)
    if isinstance(all_scores, dict):
        for scope, score in list(all_scores.items())[:64]:
            scope_key = enum_text(scope)
            if scope_key:
                scores[scope_key] = _score_summary(scope, score)

    # 真实自信任链探针：source == target == entity_id。
    chain = mgr.get_trust_chain(entity_id, entity_id)
    chain_summary = _chain_summary(chain) if chain is not None else None

    body: Dict[str, Any] = {
        "entity_id": entity_id,
        "revoked": revoked,
        "scores": scores,
        "chain_summary": chain_summary,
    }
    metadata = getattr(payload, "metadata", None)
    if _is_admin_claim(payload, metadata if isinstance(metadata, dict) else {}):
        body["stats"] = audit_details(mgr.stats())
    return body
