"""删除证明唯一权威（后端建议 D 分片 B：数据留存与删除证明）。

删除动作本身（账号擦除 ``gateway/account_erasure.py``、四类留存清理
``data_retention.prune_all``）此前只有计数响应与普通审计事件，用户
拿不到「删了什么、删后还剩什么、凭什么信」的回执。本模块是删除
回执的唯一签发/验证面：

* 回执内容 = 来源、主体、Space 绑定、分项删除计数、保留说明、
  删后残留复核计数；规范化 JSON 摘要（与审计链同一
  ``kernels.audit.hashutil.canonical_json`` 口径）后写入审计单账本
  （``kernels.audit.log_event`` 哈希链），回执带审计事件 id 与
  事件哈希，事后可独立验证：重算摘要 + 回查审计事件 + Space
  绑定比对，任一不符即验证失败（fail-closed）。
* 「不可恢复」只在残留复核全为 0 时才宣称；残留未知（``None``，
  如留存清理单轮上限截断）或残留 > 0 时如实分档
  ``residual_unknown`` / ``residual_present``，绝不冒充删净。
* 回执只记计数与类别，绝不记被删内容本身；审计 details 同口径。
* Space 门控：回执绑定 ``space_id``（账号擦除无 Space 上下文时
  绑定主体 ``principal``）；验证时调用方给出期望 Space/主体，
  不符即拒，跨 Space 回执不可冒用。
"""
from __future__ import annotations

import hashlib
import logging
import time
import uuid
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("jarvis.reliability.deletion_proof")

SCHEMA = "jarvis.deletion-proof/v1"

#: 验证分档（诚实口径）：只有 residual_zero 才可宣称不可恢复。
TIER_RESIDUAL_ZERO = "residual_zero"
TIER_RESIDUAL_PRESENT = "residual_present"
TIER_RESIDUAL_UNKNOWN = "residual_unknown"


def _digest(payload: Dict[str, Any]) -> str:
    from src.kernels.audit.hashutil import canonical_json

    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _tier(residual: Optional[Dict[str, Any]]) -> str:
    if residual is None:
        return TIER_RESIDUAL_UNKNOWN
    values = [v for v in residual.values() if v is not None]
    if len(values) != len(residual):
        return TIER_RESIDUAL_UNKNOWN
    if any(int(v) > 0 for v in values):
        return TIER_RESIDUAL_PRESENT
    return TIER_RESIDUAL_ZERO


def issue_deletion_proof(
    *,
    source: str,
    actor: str,
    counts: Dict[str, Any],
    retained: Optional[Dict[str, Any]] = None,
    residual: Optional[Dict[str, Any]] = None,
    space_id: str = "",
    principal: str = "",
    audit_log: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    """签发删除回执并写入审计单账本；审计写失败上抛（不发假回执）。"""
    tier = _tier(residual)
    body: Dict[str, Any] = {
        "schema": SCHEMA,
        "proof_id": uuid.uuid4().hex,
        "source": str(source),
        "actor": str(actor or ""),
        "principal": str(principal or ""),
        "space_id": str(space_id or ""),
        "counts": {str(k): int(v) for k, v in dict(counts).items()},
        "retained": dict(retained or {}),
        "residual": (
            None if residual is None
            else {str(k): (None if v is None else int(v))
                  for k, v in dict(residual).items()}
        ),
        "tier": tier,
        "irrecoverable_claim": tier == TIER_RESIDUAL_ZERO,
        "issued_at": time.time(),
    }
    body["digest"] = _digest({k: v for k, v in body.items()})
    log = audit_log
    if log is None:
        from src.kernels.audit import log_event as log  # type: ignore
    from src.kernels.audit import AuditEventType, AuditScope

    event = log(
        AuditEventType.STATE_CHANGE,
        body["actor"] or "owner",
        AuditScope.L3,
        "allow",
        details={
            "action": "data.deletion_proof",
            "proof_id": body["proof_id"],
            "digest": body["digest"],
            "source": body["source"],
            "space_id": body["space_id"],
            "principal": body["principal"],
            "counts": body["counts"],
            "tier": tier,
        },
        correlation_id=body["proof_id"],
    )
    body["audit_event_id"] = str(getattr(event, "event_id", "") or "")
    body["audit_event_hash"] = str(getattr(event, "event_hash", "") or "")
    return body


def verify_deletion_proof(
    proof: Dict[str, Any],
    *,
    expected_space_id: Optional[str] = None,
    expected_principal: Optional[str] = None,
    audit_get: Optional[Callable[[str], Optional[Dict[str, Any]]]] = None,
) -> Dict[str, Any]:
    """独立验证回执：重算摘要 + 回查审计单账本 + Space/主体绑定。

    任一环节不符或审计事件缺失即 ``ok=False`` 并给出原因；
    绝不因回执自带字段齐全就宣称可信。
    """
    reasons = []
    if not isinstance(proof, dict) or proof.get("schema") != SCHEMA:
        return {"ok": False, "reasons": ["schema_mismatch"]}
    body = {k: v for k, v in proof.items()
            if k not in ("digest", "audit_event_id", "audit_event_hash")}
    if _digest(body) != str(proof.get("digest") or ""):
        reasons.append("digest_mismatch")
    if expected_space_id is not None and \
            str(proof.get("space_id") or "") != str(expected_space_id):
        reasons.append("space_mismatch")
    if expected_principal is not None and \
            str(proof.get("principal") or "") != str(expected_principal):
        reasons.append("principal_mismatch")
    event_id = str(proof.get("audit_event_id") or "")
    if not event_id:
        reasons.append("audit_event_missing")
    else:
        get = audit_get
        if get is None:
            from src.kernels.audit import audit_get_event as get  # type: ignore
        try:
            event = get(event_id)
        except Exception:  # noqa: BLE001 - 审计不可读即验证失败
            logger.warning("deletion proof audit lookup failed", exc_info=True)
            event = None
        if not event:
            reasons.append("audit_event_not_found")
        else:
            details = event.get("details") or {}
            if str(details.get("digest") or "") != str(proof.get("digest")):
                reasons.append("audit_digest_mismatch")
            if str(details.get("proof_id") or "") != str(proof.get("proof_id")):
                reasons.append("audit_proof_id_mismatch")
            event_hash = str(proof.get("audit_event_hash") or "")
            if event_hash and str(event.get("event_hash") or "") not in ("", event_hash):
                reasons.append("audit_event_hash_mismatch")
    return {
        "ok": not reasons,
        "reasons": reasons,
        "proof_id": str(proof.get("proof_id") or ""),
        "tier": str(proof.get("tier") or ""),
        "irrecoverable_claim": bool(proof.get("irrecoverable_claim")),
    }


def deletion_proof_status(
    *, audit_query_fn: Optional[Callable[..., Any]] = None,
    limit: int = 200,
) -> Dict[str, Any]:
    """探针面：审计单账本里删除回执的计数与最近分档（只读）。"""
    query = audit_query_fn
    if query is None:
        from src.kernels.audit import audit_query as query  # type: ignore
    events = list(query(reverse=True, limit=int(limit)))
    proofs = [
        e for e in events
        if str((e.get("details") or {}).get("action") or "")
        == "data.deletion_proof"
    ]
    tiers: Dict[str, int] = {}
    for event in proofs:
        tier = str((event.get("details") or {}).get("tier") or "unknown")
        tiers[tier] = tiers.get(tier, 0) + 1
    return {
        "proof_count": len(proofs),
        "tiers": tiers,
        "last_tier": (
            str((proofs[0].get("details") or {}).get("tier") or "")
            if proofs else ""
        ),
        "scanned_events": len(events),
    }


__all__ = [
    "SCHEMA",
    "TIER_RESIDUAL_PRESENT",
    "TIER_RESIDUAL_UNKNOWN",
    "TIER_RESIDUAL_ZERO",
    "deletion_proof_status",
    "issue_deletion_proof",
    "verify_deletion_proof",
]
