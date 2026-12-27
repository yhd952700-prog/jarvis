"""试用期闸门审批 HTTP 面（``/v1/gate-approvals*``，S3-2 PUSH2 收口）。

缺口背景：S3-1 试用期 AI 面审批（``apr_*``，``src/ai/approval.py`` 的
``ApprovalWorkflow`` + ``src/ai/probation.py`` 的 ``ProbationGate``）会经
S3-2 手机批文通道推送到机主手机，深链是 ``/?approval=<apr_id>``，但
``apr_*`` 不在工作流审批账（``/v1/approvals``）里——点开深链落到待办
审批面却批不了。本模块给闸门审批补上同进程 HTTP 处置面，关掉缺口。

口径写死（不许另起第二套账）：

* **同一闸门账**：列表数据源是默认闸门单例（``get_default_gate()``）
  的 ``ApprovalWorkflow.pending()``——与派活路径 ``check_dispatch`` /
  试跑区提交审批用的是同一个进程内 workflow；批/驳写路只走既有
  ``ProbationGate.decide``（员工试用期记录里有该条 pending 时：达标
  计数、放权、审计、history 全在里面），或无 Bot 记录承载时走
  ``ApprovalWorkflow.approve/reject`` 既有决策函数。本模块不写任何
  第二套决策/计数逻辑。
* **持久化（S3-4 + P0 F1 已落盘，B21 单账收敛）**：``ApprovalWorkflow``
  未决单落唯一账 ``workflow_approvals``（kind='ai_gate'；旧
  ai_gate_approvals 表首次打开迁入后删除），
  submit 先落盘后入内存、decide CAS 落盘失败回滚为 pending 并 503，
  进程重启后未决 ``apr_*`` 仍在且可批（重建 gate 即恢复，见
  ``tests/test_s3_4_gate.py`` / ``tests/test_p0_approval_ledger.py``
  重启恢复测试）。员工记录的计数变更经
  ``AIStateManager._save_employee`` 落盘，与闸门落盘同成同败（F3）。
* **Space 口径（B-06）**：apr 单带 space_id（写入时按 bot 绑定
  解析）时，可见/可决再叠加 membership 判定
  （``approval_space_visible`` 唯一实现）——viewer owners 无该
  Space 成员一律 404，跨 Space 列表零泄漏；global_legacy
  （space_id 为空）沿既有账号口径处置，不进 Space 作用域视图。
* **账号口径**：与既有审批面一致——不可见（含他人账号）一律 404
  不暴露存在与否；可见但无处置权（非归属账号）403；重复处置 409。
  员工归属/可见/可写判定复用 ``AIStateManager`` 的既有助手
  （``_visible_employee`` / ``_employee_writable`` / ``_employee_owner``），
  不另写一份归属规则。无员工记录承载的 ``apr_*``（如试跑放行）按
  推送的机器级广播口径：归属本机默认账号，沿 ``approvals._owners_for``
  同一查询判定可见性。
* **呈现字段与推送同源**：列表项的 subject / requester（Bot）/ action
  （动作摘要）/ risk_level 直接取自 ``ApprovalRequest``——正是
  ``approval_push.ai_approval_payload`` 生成推送标题/正文的同一组
  字段；``deep_link`` 由 ``approval_push.approval_deep_link`` 生成，
  与推送下发的 url 逐字一致。
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional, Tuple

from fastapi import APIRouter, Body, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from .idempotency import idempotent_response
from src.common.approval_value import (
    INVALID_IDENTITY, body_or_empty, count_or_zero,
    identity_or_invalid, text_or_empty)

logger = logging.getLogger(__name__)


class GateDecisionRequest(BaseModel):
    reason: str = Field(default="", max_length=1000)


def _http(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _no_viewer() -> None:  # pragma: no cover
    return None


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
    manager_factory: Optional[Callable[[], Any]] = None,
) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/v1/gate-approvals", tags=["gate-approvals"])

    def _manager() -> Any:
        if manager_factory is not None:
            return manager_factory()
        from .ai_management import AIStateManager

        return AIStateManager()

    def _gate() -> Any:
        from ..ai.probation import get_default_gate

        return get_default_gate()

    # ── 定位：id → (审批请求, 承载员工, 试用期记录, pending 条目) ──

    def _find_carrier(
        manager: Any, approval_id: str
    ) -> Tuple[Optional[Any], Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """在全部员工试用期记录里找承载该 approval_id 的那一条。

        不做可见性过滤——调用方先拿全量定位，再按可见性决定 404/403，
        保证「他人账号的审批」与「不存在」对外同为 404。
        """
        from ..ai.probation import normalise_probation

        try:
            names = manager._store().list_employees()
        except Exception:  # noqa: BLE001 - 名册读失败按无承载处理，不假装
            logger.warning("gate approvals: employee list unavailable", exc_info=True)
            return None, None, None
        for name in names:
            emp = manager._store().load(name)
            if emp is None:
                continue
            record = normalise_probation(getattr(emp, "probation", None))
            entry = (record.get("pending") or {}).get(approval_id)
            if isinstance(entry, dict):
                return emp, record, entry
        return None, None, None

    def _request_of(gate: Any, approval_id: str) -> Optional[Any]:
        for req in gate.workflow.pending():
            if req.id == approval_id:
                return req
        return None

    def _space_visible(viewer: Any, req: Any) -> bool:
        """B-06：带 space_id 的单须 viewer 本人在该 Space 有
        membership（第十三批：非 root 祖先不借下属 membership，
        判定集合收敛 space_guard.viewer_space_principals 单权威；
        root/standalone 既有口径不回退）；legacy 单不收窄
        （账号口径在 _visible 判定）。"""
        space_id = identity_or_invalid(getattr(req, "space_id", ""))
        if space_id == INVALID_IDENTITY:
            return False
        if not space_id:
            return True
        from ..ai.approval import approval_space_visible
        from .approvals import _owners_for
        from .space_guard import viewer_space_principals

        return approval_space_visible(
            space_id,
            viewer_space_principals(viewer, _owners_for(viewer) or []))

    def _visible(
        manager: Any, viewer: Any, req: Any, carrier_emp: Optional[Any]
    ) -> bool:
        """可见性：账号口径（承载员工/默认账号）AND Space membership。"""
        from .ai_management import _as_viewer

        real = _as_viewer(viewer)
        if real is None:
            return True  # 内部/测试调用：与既有面一致，不做可见性过滤
        if not _space_visible(viewer, req):
            return False
        if carrier_emp is not None:
            return manager._visible_employee(carrier_emp.name, viewer) is not None
        if identity_or_invalid(getattr(req, "space_id", "")) not in ("", INVALID_IDENTITY):
            # 无承载的 Space 单：membership 即归属口径，替代默认
            # 账号口径（成员不必是默认账号子树才看得见自己 Space）。
            return True
        from .approvals import _owners_for
        from .ai_management import default_account_id

        owners = _owners_for(viewer)
        if owners is None:
            return True
        return default_account_id() in owners

    def _writable(
        manager: Any, viewer: Any, carrier_emp: Optional[Any],
        req: Any = None,
    ) -> bool:
        from .ai_management import _as_viewer

        real = _as_viewer(viewer)
        if real is None:
            return True
        if req is not None and str(getattr(req, "space_id", "") or ""):
            # 决定面更严：principal 本人须 Space owner/admin
            # （子树可见不等于可决）；standalone 单机机主沿既有口径。
            from ..ai.approval import approval_space_visible
            from ..company_space.roles import SPACE_ADMIN_ROLES

            if not real.standalone and not approval_space_visible(
                identity_or_invalid(req.space_id), [real.principal],
                roles=SPACE_ADMIN_ROLES,
            ):
                return False
        if carrier_emp is not None:
            return bool(manager._employee_writable(carrier_emp, viewer))
        if req is not None and str(getattr(req, "space_id", "") or ""):
            return True  # 上方已验 principal 为 Space owner/admin
        # 无承载的机器级审批：归属默认账号，与可见性同一归属判定。
        from .approvals import _owners_for
        from .ai_management import default_account_id

        owners = _owners_for(viewer)
        return owners is not None and default_account_id() in owners and (
            real.principal == default_account_id() or real.standalone
        )

    def _item(
        req: Any,
        carrier_emp: Optional[Any],
        record: Optional[Dict[str, Any]],
        entry: Optional[Dict[str, Any]],
        can_decide: bool,
    ) -> Dict[str, Any]:
        from ..ai.probation import required_streak
        from ..tasks.approval_push import approval_deep_link

        req_id = text_or_empty(getattr(req, "id", ""), 128)
        raw_status = getattr(getattr(req, "status", None), "value",
                             getattr(req, "status", None))
        created = getattr(req, "created_at", None)
        isoformat = getattr(created, "isoformat", None)
        try:
            created_at = isoformat() if callable(isoformat) else None
        except Exception:  # noqa: BLE001 - tampered timestamp reads None
            created_at = None
        if not isinstance(created_at, str):
            created_at = None
        space_id = identity_or_invalid(getattr(req, "space_id", ""))
        item: Dict[str, Any] = {
            "id": req_id,
            "kind": "ai",
            "bot": text_or_empty(getattr(req, "requester", ""), 200),
            "subject": text_or_empty(getattr(req, "subject", "")),
            "action": body_or_empty(getattr(req, "action", "")),
            "risk_level": text_or_empty(getattr(req, "risk_level", ""), 64),
            "status": text_or_empty(raw_status, 64) or "pending",
            "space_id": space_id if space_id and space_id != INVALID_IDENTITY else None,
            "created_at": created_at,
            "deep_link": approval_deep_link(req_id),
            "can_decide": can_decide is True,
        }
        if entry is not None and isinstance(entry.get("action"), dict):
            action = entry["action"]
            item["action_detail"] = {
                "kind": text_or_empty(action.get("kind"), 64),
                "summary": text_or_empty(action.get("summary")),
            }
        if record is not None:
            item["probation"] = {
                "state": text_or_empty(record.get("state"), 64),
                "approved_streak": count_or_zero(record.get("approved_streak")),
                "required_streak": count_or_zero(required_streak()),
                "total_approved": count_or_zero(record.get("total_approved")),
                "total_rejected": count_or_zero(record.get("total_rejected")),
            }
        if carrier_emp is not None:
            item["bot"] = text_or_empty(getattr(carrier_emp, "name", ""), 200)
        return item

    def _locate(
        approval_id: str, viewer: Any
    ) -> Tuple[Any, Optional[Any], Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """定位一条 apr_*：未知/不可见 → 404（不暴露存在与否）。"""
        gate = _gate()
        manager = _manager()
        carrier_emp, record, entry = _find_carrier(manager, approval_id)
        req = _request_of(gate, approval_id)
        if req is None:
            # 不在 pending() 里：按 workflow 状态区分诚实结果——
            # 从未存在 → 404；已决 → 409。未决单已落盘，重启后仍在
            # pending() 里，不存在「重启丢单」分支。
            status = gate.workflow.status(approval_id)
            if status is None:
                raise _http(404, "approval_not_found", f"审批不存在：{approval_id}")
            raise _http(
                409,
                "approval_already_decided",
                f"该审批已是 {status}，不能重复处理",
            )
        if not _visible(manager, viewer, req, carrier_emp):
            raise _http(404, "approval_not_found", f"审批不存在：{approval_id}")
        return req, carrier_emp, record, entry

    # ── 列表 / 详情 ──────────────────────────────────────────

    @router.get("")
    def list_gate_approvals(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        gate = _gate()
        manager = _manager()
        items: List[Dict[str, Any]] = []
        for req in gate.workflow.pending():
            carrier_emp, record, entry = _find_carrier(manager, req.id)
            if not _visible(manager, viewer, req, carrier_emp):
                continue
            items.append(
                _item(
                    req,
                    carrier_emp,
                    record,
                    entry,
                    _writable(manager, viewer, carrier_emp, req),
                )
            )
        return {"approvals": items, "pending": len(items)}

    @router.get("/{approval_id}")
    def get_gate_approval(
        approval_id: str, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        req, carrier_emp, record, entry = _locate(approval_id, viewer)
        manager = _manager()
        return {
            "approval": _item(
                req, carrier_emp, record, entry,
                _writable(manager, viewer, carrier_emp, req),
            )
        }

    # ── 批 / 驳（唯一写路：ProbationGate.decide / ApprovalWorkflow） ──

    def _idem_principal(viewer: Any) -> str:
        from .ai_management import _as_viewer
        real = _as_viewer(viewer)
        return str(real.principal or "") if real is not None else "owner"

    @router.post("/{approval_id}/approve")
    def approve_gate_approval(
        approval_id: str,
        payload: Optional[GateDecisionRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """闸门批准（Idempotency-Key 同键同体回放原决定，不重复计数；
        无键重复仍 409）。"""
        return idempotent_response(
            _idem_principal(viewer), idempotency_key, "POST",
            f"/v1/gate-approvals/{approval_id}/approve",
            payload.model_dump() if payload else {}, 200,
            lambda: _decide(approval_id, True, payload, viewer))

    @router.post("/{approval_id}/reject")
    def reject_gate_approval(
        approval_id: str,
        payload: Optional[GateDecisionRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """闸门拒绝（Idempotency-Key 同键同体回放原决定；无键重复仍 409）。"""
        return idempotent_response(
            _idem_principal(viewer), idempotency_key, "POST",
            f"/v1/gate-approvals/{approval_id}/reject",
            payload.model_dump() if payload else {}, 200,
            lambda: _decide(approval_id, False, payload, viewer))

    def _decide(
        approval_id: str,
        approved: bool,
        payload: Optional[GateDecisionRequest],
        viewer: Any,
    ) -> Dict[str, Any]:
        from .ai_management import _as_viewer

        gate = _gate()
        manager = _manager()
        req, carrier_emp, record, entry = _locate(approval_id, viewer)
        if not _writable(manager, viewer, carrier_emp, req):
            raise _http(403, "not_an_approver", "你不在本审批的审批人范围内")
        real = _as_viewer(viewer)
        approver = str(real.principal or "") if real is not None else "owner"
        reason = (payload.reason if payload else "") or ""

        if carrier_emp is not None and record is not None and entry is not None:
            # 唯一计数入口：ProbationGate.decide（达标计数/放权/审计都在内）。
            # F3：员工记录落盘作为 persist 回调与计数/放权同成同败——
            # 落盘失败时计数与 workflow 决定全回滚，503 可重试，
            # 不再出现「已批但落盘失败」的内存/账面分裂。
            original_probation = carrier_emp.probation

            def _persist(rec: Dict[str, Any]) -> None:
                carrier_emp.probation = rec
                manager._save_employee(carrier_emp)

            try:
                result = gate.decide(
                    record, approval_id, approver, approved, reason,
                    persist=_persist,
                )
            except Exception:  # noqa: BLE001 - 已回滚，如实 503
                carrier_emp.probation = original_probation
                logger.exception("gate approval persist failed: %s", approval_id)
                raise _http(
                    503, "gate_decide_persist_failed",
                    "决策落盘失败且已回滚，请稍后重试",
                )
            if not result.get("ok"):
                status = gate.workflow.status(approval_id)
                if status not in (None, "pending"):
                    raise _http(
                        409,
                        "approval_already_decided",
                        f"该审批已是 {status}，不能重复处理",
                    )
                raise _http(
                    500, "gate_decide_failed", "闸门决策未能落地，请稍后重试"
                )
            # req 与 workflow 内的请求是同一对象，decide 已落定其状态。
            item = _item(req, carrier_emp, record, entry, False)
            item["promoted_to"] = text_or_empty(result.get("promoted_to"), 64) or None
            return {"approval": item, "probation": result}

        # 无 Bot 记录承载（如试跑放行）：走 ApprovalWorkflow 既有决策函数。
        # F1：台账落盘失败抛 ApprovalPersistError（决定未生效）→ 503。
        try:
            decided = (
                gate.workflow.approve(approval_id, approver, reason)
                if approved
                else gate.workflow.reject(approval_id, approver, reason)
            )
        except Exception:  # noqa: BLE001 - 落盘失败已回滚内存态
            logger.exception("gate approval ledger failed: %s", approval_id)
            raise _http(
                503, "gate_decide_persist_failed",
                "决策落盘失败且已回滚，请稍后重试",
            )
        if decided is None:
            status = gate.workflow.status(approval_id)
            if status not in (None, "pending"):
                raise _http(
                    409,
                    "approval_already_decided",
                    f"该审批已是 {status}，不能重复处理",
                )
            raise _http(500, "gate_decide_failed", "审批决策未能落地，请稍后重试")
        item = _item(decided, None, None, None, False)
        return {"approval": item, "probation": None}

    return router


__all__ = ["build_router", "GateDecisionRequest"]
