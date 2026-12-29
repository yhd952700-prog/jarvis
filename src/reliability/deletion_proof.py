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
* 残留语义（2026-12-25 残留核查）：``irrecoverable_claim`` 只
  覆盖残留已复核类别（``irrecoverable_claim_scope`` 明示），
  ``retained`` 在位（工作区文件/导出备份/Space 数据等）与
  claim 并存时 ``retained_categories`` 显式列出，绝不让读
  claim 的消费者误读为全部数据不可恢复；残留复核必须覆盖
  全部删除类别，缺类签发即拒、验证即败；``retained`` 只记
  标量说明（类别/注记），嵌套内容拒绝进回执。验证重导
  tier/claim 与残留事实比对，摘要/审计自洽但语义造假的
  回执同样验证失败。
* Space 门控：回执绑定 ``space_id``（账号擦除无 Space 上下文时
  绑定主体 ``principal``）；验证时调用方给出期望 Space/主体，
  不符即拒，跨 Space 回执不可冒用。

双引擎唯一权威（84 批 A）：残留分档、验证原因汇总与状态计数
判定只在 TypeScript 核 ``sidecar/src/deletion-proof.ts``
（IPC ``deletion.proof``），本模块只做适配——回执构造、规范化
摘要、审计账本写/查与返回形状留 Python，仅 typed facts 进
IPC（schema 字符串、残留值事实、摘要/绑定/审计匹配布尔、
审计 action/tier 枚举字符串），proof id、摘要、审计事件
id/hash、Space id、主体、actor/source 文本、计数与保留说明
不进。核心不可用 fail-closed：不签发回执、验证报 not-ok、
状态上抛，绝不编造分档/通过/零计数。
"""
from __future__ import annotations

import hashlib
import logging
import math
import time
import uuid
from typing import Any, Callable, Dict, Optional

from src.common.log_value import judged_space_id_or_none
from src.common.principal_names import principal_or_none

logger = logging.getLogger("jarvis.reliability.deletion_proof")


def _judged_principal(value: Any) -> str:
    """Canonical principal or empty; container/role:/newline
    shapes never ride into the signed receipt or audit actor
    (principal-check-e)."""
    return principal_or_none(value) or ""


def _principal_match(stored: Any, expected: Any) -> bool:
    # Blank exact text is the unbound principal; garbage on
    # either side never matches (repr equality is not identity).
    def canon(v: Any) -> Optional[str]:
        judged = principal_or_none(v)
        if judged:
            return judged
        if isinstance(v, str) and not str.__str__(v).strip():
            return ""
        return None

    left, right = canon(stored), canon(expected)
    return left is not None and left == right


def _space_match(stored: Any, expected: Any) -> bool:
    def canon(v: Any) -> Optional[str]:
        judged = judged_space_id_or_none(v)
        if judged:
            return judged
        if isinstance(v, str) and not str.__str__(v).strip():
            return ""
        return None

    left, right = canon(stored), canon(expected)
    return left is not None and left == right


SCHEMA = "jarvis.deletion-proof/v1"

#: 验证分档（诚实口径）：只有 residual_zero 才可宣称不可恢复。
TIER_RESIDUAL_ZERO = "residual_zero"
TIER_RESIDUAL_PRESENT = "residual_present"
TIER_RESIDUAL_UNKNOWN = "residual_unknown"


def _digest(payload: Dict[str, Any]) -> str:
    from src.kernels.audit.hashutil import canonical_json

    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _judge(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """One dispatch to the TS sole authority; raises fail-closed."""
    from src.dual_engine import deletion_proof as contract

    return contract.default_client().call(
        method, contract.GLOBAL_SPACE, params)


def _residual_fact(value: Any) -> Any:
    """Typed fact for one residual value; int() semantics are TS-side."""
    if value is None:
        return None
    if isinstance(value, bool):
        return {"bool": value}
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isnan(number):
            return {"special": "nan"}
        if math.isinf(number):
            return {"special": "inf" if number > 0 else "-inf"}
        return {"value": number}
    if isinstance(value, str):
        return {"text": value}
    return {"value": int(value)}


def _tier_verdict(
    residual: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    return _judge("tier", {
        "residual_present": residual is not None,
        "residual_values": (
            [_residual_fact(v) for v in residual.values()]
            if residual is not None else []
        ),
    })


def _count_map(values: dict[str, Any], name: str,
               *, allow_none: bool = False) -> dict[str, Any]:
    """Validate a count map: non-negative ints only (None = unmeasured).

    Corrupt counts (negative/fractional/bool/text) refuse
    issuance instead of being truncated into a clean-looking
    receipt (2026-12-24 closeout probe).
    """
    out: dict[str, Any] = {}
    for key, value in dict(values).items():
        if value is None and allow_none:
            out[str(key)] = None
            continue
        if isinstance(value, bool) or not isinstance(value, int) \
                or value < 0:
            raise ValueError(
                f"{name}[{key!r}] must be a non-negative int count")
        out[str(key)] = value
    return out


def _retained_map(values: Optional[Dict[str, Any]]) -> dict[str, Any]:
    """Retained notes: scalar category notes only, never content.

    A nested retained value would smuggle the deleted content
    itself (or arbitrary structures) into the receipt, against
    the counts-and-categories-only contract.
    """
    out: dict[str, Any] = {}
    for key, value in dict(values or {}).items():
        name = str(key).strip()
        if not name:
            raise ValueError("retained category name must not be empty")
        if value is not None and not isinstance(
                value, (str, bool, int, float)):
            raise ValueError(
                f"retained[{name!r}] must be a scalar note, "
                "not nested content")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(
                f"retained[{name!r}] must be a finite scalar note")
        out[name] = value
    return out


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
    clean_counts = _count_map(counts, "counts")
    clean_retained = _retained_map(retained)
    clean_residual = (
        None if residual is None
        else _count_map(residual, "residual", allow_none=True))
    if clean_residual:
        # An empty residual map measured nothing and tiers
        # residual_unknown (honest receipt, no claim); a
        # non-empty map that skips deleted categories is the
        # misleading partial measurement refused here.
        uncovered = sorted(set(clean_counts) - set(clean_residual))
        if uncovered:
            # Deleting memories but only re-checking
            # conversations must not mint an irrecoverable
            # claim over categories never measured.
            raise ValueError(
                "residual must cover every deleted category; "
                f"uncovered: {uncovered}")
    verdict = _tier_verdict(clean_residual)
    tier = str(verdict["tier"])
    body: Dict[str, Any] = {
        "schema": SCHEMA,
        "proof_id": uuid.uuid4().hex,
        "source": str(source),
        "actor": _judged_principal(actor),
        "principal": _judged_principal(principal),
        # Space binds verbatim as issued (principal-check-e):
        # surrounding space is part of the recorded binding,
        # judged on the stripped identity; garbage reads "".
        "space_id": (
            space_id if type(space_id) is str
            and judged_space_id_or_none(space_id.strip())
            else judged_space_id_or_none(space_id) or ""),
        "counts": clean_counts,
        "retained": clean_retained,
        "retained_categories": sorted(clean_retained),
        "residual": clean_residual,
        "tier": tier,
        "irrecoverable_claim": bool(verdict["irrecoverable_claim"]),
        "irrecoverable_claim_scope": (
            "residual_checked_categories_only"),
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
    if not isinstance(proof, dict):
        proof = {}
    schema = proof.get("schema")
    schema_ok = schema == SCHEMA
    digest_match = False
    audit_event_present = False
    audit_found = False
    audit_digest_match = False
    audit_proof_match = False
    audit_hash_state = "unchecked"
    if schema_ok:
        body = {k: v for k, v in proof.items()
                if k not in ("digest", "audit_event_id",
                             "audit_event_hash")}
        digest_match = _digest(body) == str(proof.get("digest") or "")
        event_id = str(proof.get("audit_event_id") or "")
        audit_event_present = bool(event_id)
        if event_id:
            get = audit_get
            if get is None:
                from src.kernels.audit import audit_get_event as get  # type: ignore
            try:
                event = get(event_id)
            except Exception:  # noqa: BLE001 - 审计不可读即验证失败
                logger.warning(
                    "deletion proof audit lookup failed", exc_info=True)
                event = None
            audit_found = bool(event)
            if event:
                details = event.get("details") or {}
                audit_digest_match = (
                    str(details.get("digest") or "")
                    == str(proof.get("digest")))
                audit_proof_match = (
                    str(details.get("proof_id") or "")
                    == str(proof.get("proof_id")))
                event_hash = str(proof.get("audit_event_hash") or "")
                stored_hash = str(event.get("event_hash") or "")
                # Issued proofs always carry the audit hash; a
                # proof missing it (or carrying another) does not
                # match a stored hash. Only a legacy event with
                # no stored hash leaves the check unchecked.
                if stored_hash and event_hash != stored_hash:
                    audit_hash_state = "mismatch"
    residual = proof.get("residual")
    counts = proof.get("counts")
    uncovered = 0
    if isinstance(residual, dict) and residual and isinstance(counts, dict):
        uncovered = len(set(map(str, counts)) - set(map(str, residual)))
    retained = proof.get("retained")
    retained_present = bool(
        isinstance(retained, dict) and retained)
    try:
        verdict = _judge("verify", {
            "schema": schema if isinstance(schema, str) else "",
            "tier": str(proof.get("tier") or ""),
            "irrecoverable_claim": bool(
                proof.get("irrecoverable_claim")),
            "residual_present": residual is not None,
            "residual_values": (
                [_residual_fact(v) for v in residual.values()]
                if isinstance(residual, dict) else []),
            "uncovered_categories": uncovered,
            "digest_match": digest_match,
            "space_checked": expected_space_id is not None,
            "space_match": _space_match(
                proof.get("space_id"), expected_space_id),
            "principal_checked": expected_principal is not None,
            "principal_match": _principal_match(
                proof.get("principal"), expected_principal),
            "audit_event_present": audit_event_present,
            "audit_found": audit_found,
            "audit_digest_match": audit_digest_match,
            "audit_proof_match": audit_proof_match,
            "audit_hash_state": audit_hash_state,
        })
    except Exception:  # noqa: BLE001 - 核心不可用 fail-closed，不编造通过
        logger.warning("deletion proof core unavailable", exc_info=True)
        return {
            "ok": False,
            "reasons": ["core_unavailable"],
            "proof_id": str(proof.get("proof_id") or ""),
            "tier": str(proof.get("tier") or ""),
            "irrecoverable_claim": False,
            "irrecoverable_claim_scope": (
                "residual_checked_categories_only"),
            "retained_present": retained_present,
        }
    ok = bool(verdict["ok"])
    return {
        "ok": ok,
        "reasons": list(verdict["reasons"]),
        "proof_id": str(proof.get("proof_id") or ""),
        "tier": str(proof.get("tier") or ""),
        # A failed verification must never carry the claim:
        # consumers reading only this field were misled by
        # tampered proofs (2026-12-24 closeout probe).
        "irrecoverable_claim": bool(
            ok and proof.get("irrecoverable_claim")),
        "irrecoverable_claim_scope": str(
            proof.get("irrecoverable_claim_scope")
            or "residual_checked_categories_only"),
        "retained_present": retained_present,
    }


def deletion_proof_status(
    *, audit_query_fn: Optional[Callable[..., Any]] = None,
    audit_count_fn: Optional[Callable[..., Any]] = None,
    limit: int = 200,
) -> Dict[str, Any]:
    """探针面：审计单账本里删除回执的计数与最近分档（只读）。

    Production reads filter the ledger by proof action in SQL
    and count the true total: scanning only the newest 200
    events of any kind made proof_count decay to 0 on a busy
    ledger while the probe presented it as the total
    (2026-12-24 closeout probe). Injected query fakes keep
    the windowed semantics (total unknown).
    """
    total_count: int | None = None
    if audit_query_fn is None:
        from src.kernels.audit import audit_count, audit_query

        events = list(audit_query(
            reverse=True, limit=int(limit),
            details_action="data.deletion_proof"))
        count = audit_count_fn or audit_count
        total_count = int(count(details_action="data.deletion_proof"))
    else:
        events = list(audit_query_fn(reverse=True, limit=int(limit)))
        if audit_count_fn is not None:
            total_count = int(audit_count_fn(
                details_action="data.deletion_proof"))
    facts = []
    for event in events:
        details = event.get("details") or {}
        facts.append({
            "action": str(details.get("action") or ""),
            "tier": str(details.get("tier") or ""),
        })
    verdict = _judge("status", {
        "events": facts, "total_count": total_count})
    return {
        "proof_count": int(verdict["proof_count"]),
        "tiers": dict(verdict["tiers"]),
        "last_tier": str(verdict["last_tier"]),
        "scanned_events": int(verdict["scanned_events"]),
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
