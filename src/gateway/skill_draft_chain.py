"""F 线 Hermes Skill 草稿完整链：产出 → 校验 → 待审 → 审批 → 注册。

链路（每一步都留痕，草稿绝不自动生效）::

    任务/对话产出草稿（skill_learn.build_skill_draft 或外部 SKILL.md）
      → 校验：Hermes 格式（frontmatter slug/description/body）+
        安全扫描（scan_skill_text）+ A/B/D 分级 + 重名/slug 查重
      → 待审队列：SkillStore 记录 status=draft、enabled=False
        （聊天调不到、员工注入不到）
      → 审批链：workflow_approvals 建 kind=skill_draft 待办
        （ref_id=skill_id），Hughes 在审批中心批准/拒绝；
        决定走唯一漏斗 apply_approval_decision，hook 回本模块注册/留痕
      → 批准：enabled=True + metadata.default_available=True 注册为
        可用 Skill，员工高级设置默认可用（disabled_skills 可关）
      → 拒绝：status=rejected 留痕，永不启用，不删记录

安全与可用性口径：

* 格式错误 / 与已注册技能重名（name 或 slug）→ 校验拒收，不进队列，
  审计留痕（skill_draft_validation_rejected）。
* D 级 / 安全扫描命中 → 进待审队列标 validation_status=blocked，
  不建审批卡（批不了的卡不进审批中心），批准路径同样硬拒。
* flag ``JARVIS_SKILL_DRAFT_CHAIN_ENABLED`` 默认开，显式
  ``0/false/no/off`` 关：关时回旧行为（草稿进队列、admin 直批），
  不建卡、不跑 Hermes 校验。
* 校验 fail-closed（双引擎第九批 A）：校验核心（TS
  sidecar/src/skill-draft.ts）不可用时草稿拒收，绝不以扫描缺席
  伪造通过；建卡/审计故障仍只留痕不阻断，草稿留在待审队列
  未生效状态，生产者入口 :func:`maybe_produce_skill_draft`
  永不抛异常（拒收同样只留痕）。
* allow-always 指纹含 action_text+targets，两者都带 skill_id，
  一张草稿的常驻规则命中不了其他草稿，不存在批量自动批准。

许可：校验复用 Hermes 移植模块（MIT，见
src/integrations/hermes/THIRD_PARTY_NOTICES.md 与 SBOM），不运行
上游代码。
"""

from __future__ import annotations

import hashlib
import logging
import os
import time
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

CHAIN_ENABLED_ENV = "JARVIS_SKILL_DRAFT_CHAIN_ENABLED"
APPROVAL_KIND = "skill_draft"
APPROVAL_DEF_ID = "jarvis-skill-draft"
APPROVAL_OPERATION = "skill_draft.approve"
#: 草稿待审过期：7 天（与 team decision 同口径；过期卡失效，
#: 草稿仍在队列，Hughes 可经直批端点处理或重新产出）。
APPROVAL_TIMEOUT_SECONDS = 7 * 24 * 3600

_OFF_VALUES = {"0", "false", "no", "off"}


def chain_enabled() -> bool:
    return (os.environ.get(CHAIN_ENABLED_ENV) or "").strip().lower() not in _OFF_VALUES


class SkillDraftValidationError(ValueError):
    """校验硬错误（格式/重名）：草稿拒收，不进待审队列。"""

    def __init__(self, errors: List[str]) -> None:
        super().__init__("；".join(errors))
        self.errors = list(errors)


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _audit(event: Dict[str, Any]) -> None:
    """技能审计留痕，fail-open：审计故障不阻断草稿链主流程。"""
    try:
        from .skill_runtime import append_audit

        append_audit(event)
    except Exception:  # noqa: BLE001 - 留痕失败只记日志
        logger.warning("skill_draft_chain audit failed: %s", event.get("event"),
                       exc_info=True)


def _invalidate_chat_cache() -> None:
    try:
        from .skills import _invalidate_chat_tool_cache

        _invalidate_chat_tool_cache()
    except Exception:  # noqa: BLE001 - 缓存刷新失败不拖垮注册
        logger.warning("skill_draft_chain chat cache invalidate failed",
                       exc_info=True)


def validate_draft(store: Any, draft: Dict[str, Any]) -> Dict[str, Any]:
    """校验一份草稿，返回 verdict（不落盘）。

    verdict: {errors: 硬错误列表, risk_findings, blocked: bool,
              slug, content_sha256, validation_status}
    校验核心不可用（非格式 ValueError）时 fail-closed 拒收：
    validation_status=rejected，绝不伪造扫描通过（第九批 A）。
    """
    content = str(draft.get("content") or "")
    verdict: Dict[str, Any] = {
        "errors": [],
        "risk_findings": [],
        "blocked": False,
        "slug": str(draft.get("slug") or ""),
        "content_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        "validation_status": "passed",
    }
    try:
        from src.integrations.hermes.skill_draft import (
            parse_skill_markdown,
            scan_skill_text,
        )

        slug, _description, _body = parse_skill_markdown(content)
        verdict["slug"] = slug
        verdict["risk_findings"] = list(scan_skill_text(content))
    except ValueError as exc:
        verdict["errors"].append(f"格式校验未过：{exc}")
        verdict["validation_status"] = "rejected"
        return verdict
    except Exception as exc:  # noqa: BLE001 - 校验核心不可用 fail-closed
        logger.warning("skill_draft_chain skill validation unavailable: %s", exc)
        verdict["errors"].append(f"技能校验核心不可用，草稿拒收：{exc}")
        verdict["validation_status"] = "rejected"
        verdict["validation_error"] = f"{type(exc).__name__}: {exc}"
        return verdict

    # 重名查重：与已注册技能（非待审草稿）同名或同 slug 一律拒收；
    # 与待审草稿同名走 submit_draft 去重（返回已有），不在此报错。
    name = str(draft.get("name") or "").casefold()
    slug = str(verdict["slug"] or "")
    try:
        records = store.list_records()
    except Exception as exc:  # noqa: BLE001 - 读不到库时不假装查重通过
        verdict["errors"].append(f"技能库读取失败，无法查重：{exc}")
        verdict["validation_status"] = "rejected"
        return verdict
    for record in records:
        metadata = record.get("metadata") or {}
        is_pending_draft = (
            metadata.get("origin") == "skill_learn"
            and metadata.get("status") == "draft"
        )
        same_name = str(record.get("name") or "").casefold() == name and name
        same_slug = bool(slug) and str(metadata.get("slug") or "") == slug
        if (same_name or same_slug) and not is_pending_draft:
            verdict["errors"].append(
                f"已存在同名技能「{record.get('name')}」，草稿不能覆盖已注册技能"
            )
            verdict["validation_status"] = "rejected"
            return verdict

    if (draft.get("grade") or "") == "D" or verdict["risk_findings"]:
        verdict["blocked"] = True
        if verdict["validation_status"] == "passed":
            verdict["validation_status"] = "blocked"
    return verdict


def _create_approval_card(
    record: Dict[str, Any],
    *,
    submitted_by: str,
    owner_account_id: str,
    approval_store: Any = None,
    space_id: str = "",
) -> Dict[str, Any]:
    """在已有审批链建一张 skill_draft 待办（审计先行，失败不建卡）。

    ``space_id`` 绑定卡的 Space（草稿暂存确认传 Bot 的 Space），
    删除/失效的 Space 断言门据此核对；无 Space 上下文如实为空。
    """
    skill_id = str(record.get("id") or "")
    metadata = record.get("metadata") or {}
    # 审计先行（与 approvals.py 建卡同口径）：审计写不进去就不建卡，
    # 草稿留在待审队列，Hughes 仍可直批——不出现无审计的待办。
    from src.workflow.engine import _audit as _workflow_audit
    from src.workflow.store import new_approval_id

    approval_id = new_approval_id()
    audit = _workflow_audit(
        "workflow.approval.card_created",
        principal_id=submitted_by or owner_account_id,
        outcome="success",
        details={
            "approval_id": approval_id,
            "kind": APPROVAL_KIND,
            "ref_id": skill_id,
            "action_text": f"批准 Skill 草稿 {skill_id}",
            "targets": [skill_id],
            "source": "skill_draft",
        },
        correlation_id=approval_id,
    )
    if not audit.get("ok"):
        raise RuntimeError(f"审计事件写失败：{audit.get('error')}")
    if approval_store is None:
        from src.workflow.store import get_workflow_store

        approval_store = get_workflow_store()
    return approval_store.create_approval(
        run_id="",
        step_id="",
        node_id="",
        def_id=APPROVAL_DEF_ID,
        title=f"Skill 草稿待审：{record.get('name') or skill_id}",
        operation=APPROVAL_OPERATION,
        reason=(
            f"草稿「{record.get('name') or ''}」分级 {metadata.get('grade') or '?'}，"
            f"来源任务 {metadata.get('task_id') or '未知'}。"
            "批准后注册为可用 Skill（员工默认可用，高级设置可关）；"
            "拒绝则留痕永不启用。"
        ),
        approvers=[owner_account_id],
        submitted_by=submitted_by or owner_account_id,
        owner_account_id=owner_account_id,
        timeout_seconds=APPROVAL_TIMEOUT_SECONDS,
        kind=APPROVAL_KIND,
        proposer=submitted_by or "jarvis",
        impact="批准后该 Skill 对员工默认可用（高级设置 disabled_skills 可关）",
        consequence="拒绝后草稿留痕、永不启用；未批准前草稿不生效",
        targets=[skill_id],
        action_text=f"批准 Skill 草稿 {skill_id}（{record.get('name') or ''}）",
        source="skill_draft",
        ref_id=skill_id,
        approval_id=approval_id,
        space_id=str(space_id or ""),
    )


def delete_skill_approval_card(
    approval_id: str,
    *,
    actor: str,
    owners: Any = None,
    space_id: Any = None,
    reason: str = "skill draft rollback",
    approval_store: Any = None,
) -> Dict[str, Any]:
    """真删除一张 skill_draft 审批卡（审计先行 fail-closed）。

    回滚路径专用：先写 ``workflow.approval.card_deleted`` 审计，
    写不进去抛错且卡不动（调用方据此保留 skill 记录，卡绝不
    指向已删技能）；再经 store 门删除（pending-only、owner/Space
    门、已决定 409）。返回审计 receipt。
    """
    if approval_store is None:
        from src.workflow.store import get_workflow_store

        approval_store = get_workflow_store()
    card = approval_store.get_approval(approval_id)
    if card is None or (
        owners is not None
        and str(card.get("owner_account_id") or "") not in {
            str(owner) for owner in owners}
    ) or (
        space_id is not None
        and str(card.get("space_id") or "") != str(space_id or "")
    ):
        raise ValueError(f"审批不存在：{approval_id}")
    if card.get("status") != "pending" or card.get("run_id") or (
            card.get("kind") == "plan"):
        raise ValueError(
            f"审批 {approval_id} 状态 {card.get('status')} 不可删除")
    from src.workflow.engine import _audit as _workflow_audit

    audit = _workflow_audit(
        "workflow.approval.card_deleted",
        principal_id=actor,
        outcome="success",
        details={
            "approval_id": approval_id,
            "kind": card.get("kind", ""),
            "ref_id": card.get("ref_id", ""),
            "space_id": card.get("space_id", ""),
            "owner_account_id": card.get("owner_account_id", ""),
            "reason": reason,
        },
        correlation_id=approval_id,
    )
    if not audit.get("ok"):
        raise RuntimeError(f"审计事件写失败：{audit.get('error')}")
    approval_store.delete_approval(
        approval_id, actor=actor, owners=owners, space_id=space_id,
        reason=reason)
    return audit.get("receipt") or {}


def submit_chain_draft(
    store: Any,
    draft: Dict[str, Any],
    *,
    submitted_by: str = "",
    owner_account_id: str = "",
    approval_store: Any = None,
    extra_metadata: Optional[Dict[str, Any]] = None,
    space_id: str = "",
) -> Dict[str, Any]:
    """校验 → 待审队列 → 审批卡。返回落盘记录（metadata 带链状态）。

    ``extra_metadata`` 并入草稿 metadata（自动触发的来源键/限频
    时间戳走这里）；链自身键优先，调用方盖不掉校验/审批状态。

    格式/重名硬错误抛 SkillDraftValidationError；建卡失败 fail-open
    （记录 approval_error，草稿仍待审未生效）。
    """
    from src.ai.skill_learn import submit_draft

    if not chain_enabled():
        record = submit_draft(
            store, draft,
            extra_metadata={**(extra_metadata or {}), "chain": "off"},
        )
        _audit({
            "event": "skill_draft_submitted",
            "skill_id": record.get("id"),
            "actor": submitted_by,
            "chain": "off",
            "grade": (record.get("metadata") or {}).get("grade"),
        })
        return record

    verdict = validate_draft(store, draft)
    if verdict["errors"]:
        _audit({
            "event": "skill_draft_validation_rejected",
            "skill_id": "",
            "actor": submitted_by,
            "name": draft.get("name") or "",
            "slug": verdict["slug"],
            "errors": verdict["errors"],
            "content_sha256": verdict["content_sha256"],
        })
        raise SkillDraftValidationError(verdict["errors"])

    if verdict["slug"] and not draft.get("slug"):
        draft = {**draft, "slug": verdict["slug"]}
    record = submit_draft(
        store,
        draft,
        extra_metadata={
            **(extra_metadata or {}),
            "chain": "on",
            "validation_status": verdict["validation_status"],
            "risk_findings": verdict["risk_findings"],
            "content_sha256": verdict["content_sha256"],
            "default_available": False,
            "employee_id": draft.get("employee_id") or "",
            "source_session_id": draft.get("source_session_id") or "",
            "source_request_id": draft.get("source_request_id") or "",
            "submitted_by": submitted_by,
            "submitted_at": _now(),
        },
    )
    skill_id = str(record.get("id") or "")
    metadata = dict(record.get("metadata") or {})
    _audit({
        "event": "skill_draft_submitted",
        "skill_id": skill_id,
        "actor": submitted_by,
        "chain": "on",
        "grade": metadata.get("grade"),
        "validation_status": verdict["validation_status"],
        "risk_findings": verdict["risk_findings"],
        "content_sha256": verdict["content_sha256"],
    })

    # blocked（D 级/风险命中）不建卡；已有待批卡（去重返回）不重建。
    if verdict["blocked"] or metadata.get("approval_id"):
        return record
    owner = owner_account_id or submitted_by
    if not owner:
        try:
            from .ai_management import default_account_id

            owner = default_account_id()
        except Exception:  # noqa: BLE001
            owner = "owner"
    try:
        card = _create_approval_card(
            record,
            submitted_by=submitted_by,
            owner_account_id=owner,
            approval_store=approval_store,
            space_id=space_id,
        )
    except Exception as exc:  # noqa: BLE001 - 建卡失败 fail-open
        logger.warning("skill_draft_chain card creation failed for %s: %s",
                       skill_id, exc)
        store.set_metadata(skill_id, {
            "approval_status": "card_failed",
            "approval_error": f"{type(exc).__name__}: {exc}",
        })
        _audit({
            "event": "skill_draft_card_failed",
            "skill_id": skill_id,
            "actor": submitted_by,
            "error": f"{type(exc).__name__}: {exc}",
        })
        return store.get(skill_id)
    store.set_metadata(skill_id, {
        "approval_id": str(card.get("approval_id") or ""),
        "approval_status": "pending",
        "approval_error": "",
    })
    _audit({
        "event": "skill_draft_card_created",
        "skill_id": skill_id,
        "actor": submitted_by,
        "approval_id": str(card.get("approval_id") or ""),
        "approver": owner,
    })
    return store.get(skill_id)


def apply_approval_decision_to_draft(
    skill_id: str,
    *,
    decision: str,
    decided_by: str,
    approval_id: str = "",
    comment: str = "",
    store: Any = None,
) -> Dict[str, Any]:
    """审批决定落到草稿：批准注册可用 / 拒绝留痕。

    由决定漏斗 apply_approval_decision 在状态提交后调用；本函数
    失败时抛错由漏斗留痕，技能保持未生效（绝不半生效）。
    幂等：草稿已是目标状态时直接返回。
    """
    from src.ai.skill_learn import approve_draft, reject_draft

    if store is None:
        from .skill_store import SkillStore

        store = SkillStore()
    record = store.get(skill_id)
    metadata = record.get("metadata") or {}
    if metadata.get("origin") != "skill_learn":
        raise ValueError("这条技能不是自写草稿，不走草稿链")
    status = str(metadata.get("status") or "")
    if decision == "approved" and status == "approved":
        return record
    if decision == "rejected" and status == "rejected":
        return record
    if decision == "approved":
        approve_draft(store, skill_id, decided_by)
    elif decision == "rejected":
        reject_draft(store, skill_id, decided_by)
    else:
        raise ValueError(f"未知审批结论：{decision}")
    store.set_metadata(skill_id, {
        "approval_id": approval_id or str(metadata.get("approval_id") or ""),
        "approval_status": decision,
        "decision_comment": comment or "",
        "decision_error": "",
    })
    _audit({
        "event": "skill_draft_approved" if decision == "approved"
        else "skill_draft_rejected",
        "skill_id": skill_id,
        "actor": decided_by,
        "approval_id": approval_id,
        "grade": metadata.get("grade"),
    })
    _invalidate_chat_cache()
    return store.get(skill_id)


def maybe_produce_skill_draft(
    *,
    task_title: str,
    result_text: str,
    role: str = "",
    plan_id: str = "",
    task_id: str = "",
    submitted_by: str = "",
    owner_account_id: str = "",
    store: Any = None,
    approval_store: Any = None,
) -> Optional[Dict[str, Any]]:
    """任务/对话完成后的草稿生产者入口：永不抛异常（fail-open）。

    产出失败（校验拒收/库故障/建卡故障）只记日志与审计，主流程
    照常；成功返回待审草稿记录（未生效，等 Hughes 批准）。
    """
    try:
        from src.ai.skill_learn import build_skill_draft

        if store is None:
            from .skill_store import SkillStore

            store = SkillStore()
        draft = build_skill_draft(
            task_title=task_title,
            result_text=result_text,
            role=role,
            plan_id=plan_id,
            task_id=task_id,
        )
        return submit_chain_draft(
            store,
            draft,
            submitted_by=submitted_by,
            owner_account_id=owner_account_id,
            approval_store=approval_store,
        )
    except Exception as exc:  # noqa: BLE001 - 生产者 fail-open
        logger.warning("skill_draft_chain produce failed (task=%s): %s",
                       task_id, exc)
        _audit({
            "event": "skill_draft_produce_failed",
            "skill_id": "",
            "actor": submitted_by,
            "task_id": task_id,
            "error": f"{type(exc).__name__}: {exc}",
        })
        return None


__all__ = [
    "APPROVAL_DEF_ID",
    "APPROVAL_KIND",
    "APPROVAL_OPERATION",
    "APPROVAL_TIMEOUT_SECONDS",
    "CHAIN_ENABLED_ENV",
    "SkillDraftValidationError",
    "apply_approval_decision_to_draft",
    "chain_enabled",
    "delete_skill_approval_card",
    "maybe_produce_skill_draft",
    "submit_chain_draft",
    "validate_draft",
]
