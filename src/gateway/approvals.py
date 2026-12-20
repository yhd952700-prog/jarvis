"""审批中心 HTTP 接口（``/v1/approvals*``）。

这是**流程审批**的待办队列，和 ``/v1/policy/approvals``（权限线发放的一次性
授权令牌）是两件事：这里的一条待办对应某个工作流运行卡在 approval/review
节点上，通过或拒绝会直接继续/终止那条运行。

审计回看直接查现有哈希链（``audit_query(correlation_id=run_id)``），本模块
不另建一张"审批日志表"——审批动作已经通过 ``workflow.approval.*`` 写进审计。
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from src.workflow.engine import get_workflow_runtime
from .idempotency import idempotent_response
from src.workflow.store import (
    APPROVAL_STATUSES,
    TERMINAL_APPROVAL_STATUSES,
    get_workflow_store,
    new_approval_id,
)

logger = logging.getLogger(__name__)

# ── 可撤性明示（R2 安全轨修复一，#27-4）────────────────────────────
# 分类结论以误批补救表为准（证据 closing/security/r2/results/
# remedy-table-27-4.md）：桌面动作与消息发送不可撤；数据写入仅整包
# 备份级可撤（部分可撤）；主机命令按不可逆动作口径处理。映射在此
# 集中定义，未知类别一律按「不可撤销」明示（fail-closed）：宁可把
# 可撤性说重，也不许让机主误以为批了还能反悔。
REVERSIBILITY_BY_CATEGORY: Dict[str, Dict[str, str]] = {
    "desktop": {
        "level": "irreversible",
        "label": "不可撤销",
        "remedy": "执行后无法撤回，只能人工反向操作补救；动作序列可在审计日志里复盘。",
    },
    "message_send": {
        "level": "irreversible",
        "label": "不可撤销",
        "remedy": "消息发出后无法撤回，只能再发一条更正消息；发送记录可在审计与渠道日志里查到。",
    },
    "data_write": {
        "level": "partially_reversible",
        "label": "部分可撤",
        "remedy": "没有单步撤销；自有数据可用整包备份恢复，或按审计记录定位写入范围后人工修复。",
    },
    "host_command": {
        "level": "irreversible",
        "label": "不可撤销",
        "remedy": "命令执行后无法撤回，只能靠审计留痕复盘；不可逆命令尤其要先核对目标再批准。",
    },
    "read_only": {
        "level": "reversible",
        "label": "可撤销",
        "remedy": "只读查看不产生改动，无需撤回。",
    },
    "unknown": {
        "level": "irreversible",
        "label": "不可撤销",
        "remedy": "该动作未注明可撤性，按不可撤销处理：批准前请先核对内容与目标。",
    },
}

# 类别判定关键词（按顺序匹配，先具体后一般）：桌面 → 消息发送 →
# 主机命令 → 数据写入 → 只读。关键词只对审批自带的标题/操作/动作
# 文本/目标做包含匹配，不执行任何外部输入。
_REVERSIBILITY_KEYWORDS: tuple = (
    (
        "desktop",
        (
            "desktop", "桌面", "点击", "双击", "右键", "鼠标", "窗口操作",
            "拖动", "键入",
        ),
    ),
    (
        "message_send",
        (
            "send_message", "send message", "发送消息", "发消息", "消息发送",
            "发送", "邮件", "email", "e-mail", "短信", "通知", "notify",
            "notification", "推送", "渠道消息",
        ),
    ),
    (
        "host_command",
        (
            "host_command", "host command", "主机命令", "命令行", "shell",
            "terminal", "终端命令", "执行命令", "run command",
        ),
    ),
    (
        "data_write",
        (
            "write", "create", "update", "delete", "remove", "modify",
            "save", "upload", "import", "install", "写入", "写文件",
            "创建", "新建", "修改", "删除", "更新", "保存", "上传",
            "导入", "安装", "数据库", "技能", "mcp",
        ),
    ),
    (
        "read_only",
        (
            "read", "query", "search", "list", "view", "查看", "查询",
            "读取", "搜索", "浏览",
        ),
    ),
)


def classify_reversibility(approval: Dict[str, Any]) -> Dict[str, str]:
    """按动作/工具类别给出可撤性明示（等级 + 标签 + 补救一句话）。

    审批自带结构化 ``reversibility``（含合法 level）时尊重上游标注；
    否则按关键词分类；识别不出类别时 fail-closed 落 ``unknown``
    （不可撤销）。返回值恒为新 dict，调用方改动不污染集中映射。
    """
    explicit = approval.get("reversibility")
    if isinstance(explicit, dict):
        level = str(explicit.get("level") or "")
        for category, entry in REVERSIBILITY_BY_CATEGORY.items():
            if entry["level"] == level and level:
                merged = dict(entry)
                merged["category"] = str(explicit.get("category") or category)
                if explicit.get("label"):
                    merged["label"] = str(explicit["label"])
                if explicit.get("remedy"):
                    merged["remedy"] = str(explicit["remedy"])
                return merged
    text_parts = [
        str(approval.get("kind") or ""),
        str(approval.get("def_id") or ""),
        str(approval.get("node_id") or ""),
        str(approval.get("title") or ""),
        str(approval.get("operation") or ""),
        str(approval.get("action_text") or ""),
        str(approval.get("reason") or ""),
    ]
    targets = approval.get("targets")
    if isinstance(targets, (list, tuple)):
        text_parts.extend(str(item) for item in targets)
    haystack = " ".join(text_parts).lower()
    for category, keywords in _REVERSIBILITY_KEYWORDS:
        if any(keyword in haystack for keyword in keywords):
            entry = dict(REVERSIBILITY_BY_CATEGORY[category])
            entry["category"] = category
            return entry
    entry = dict(REVERSIBILITY_BY_CATEGORY["unknown"])
    entry["category"] = "unknown"
    return entry


class DecisionRequest(BaseModel):
    comment: str = Field(default="", max_length=1000)


class DisposeRequest(BaseModel):
    """删除/失效请求：reason 进审计；space_id 给定时作 Space 断言门。"""

    reason: str = Field(default="", max_length=1000)
    space_id: Optional[str] = Field(default=None, max_length=200)


class CardRequest(BaseModel):
    """危险动作确认卡的创建请求（模块级：FastAPI 要在模块全局解析到它）。"""

    title: str = Field(min_length=1, max_length=200)
    action_text: str = Field(min_length=1, max_length=2000)
    targets: List[str] = Field(min_length=1, max_length=100)
    risk_note: str = Field(default="", max_length=2000)
    impact: str = Field(default="", max_length=2000)
    consequence: str = Field(default="", max_length=2000)
    proposer: str = Field(default="jarvis", max_length=100)
    source: str = Field(default="user_said", max_length=20)


def _no_viewer() -> None:  # pragma: no cover
    return None


def _owners_for(viewer: Any) -> Optional[List[str]]:
    from .ai_management import _as_viewer, default_account_id

    real = _as_viewer(viewer)
    if real is None:
        return None
    owners = {real.principal, *[str(item) for item in (real.subtree or ())]}
    if real.standalone:
        owners.add(default_account_id())
    return sorted(item for item in owners if item)


def _principal(viewer: Any) -> str:
    from .ai_management import _as_viewer

    real = _as_viewer(viewer)
    return str(real.principal or "") if real is not None else ""


def _is_root(viewer: Any) -> bool:
    from .ai_management import _as_viewer

    real = _as_viewer(viewer)
    return bool(real is not None and real.is_root)


def require_root_principal(viewer: Any, message: str) -> str:
    """Owner-only 403 判定唯一权威（backend-five21）。

    channels/mcp/plans/routines/teach/vault 此前各复制一份
    ``_require_root``/``_require_owner``；文案由调用方绑定，
    code/status/判定只此一处。返回 root principal。
    """
    if not _is_root(viewer):
        raise HTTPException(
            status_code=403,
            detail={"code": "not_owner", "message": message},
        )
    return _principal(viewer)


def approval_audit_event(
    action: str,
    *,
    principal_id: str,
    outcome: str,
    details: Dict[str, Any],
    correlation_id: str,
) -> Dict[str, Any]:
    """Write an approval-lifecycle audit event; return whether it landed.

    Delegates to the engine's fail-closed ``_audit`` (Phase 1 item 2):
    transient failures are retried with backoff, an ultimate failure is
    escalated to the durable alert file + an ERROR log, and the result
    is returned — never a warning-only swallow. Card creation is
    fail-closed on this return value (audit first, card second); the
    decision path is fail-closed inside ``apply_approval_decision``.
    approvals_center 的同名委托此前逐字复制（其调用方不看返回值，
    语义不变），backend-five21 收此唯一权威。
    """
    from src.workflow.engine import _audit as _workflow_audit

    return _workflow_audit(
        action,
        principal_id=principal_id,
        outcome=outcome,
        details=details,
        correlation_id=correlation_id,
    )


def approval_space_gate_visible(
    approval: Dict[str, Any], viewer: Any = None,
    owners: Optional[List[str]] = None,
) -> bool:
    """workflow 审批 Space 门（唯一判定，中心与本面共用）。

    带 space_id 的单仅该 Space 成员可见/可决——owner/approver 命中
    不放行跨 Space（Space 后加最终负测）；非 root 祖先账号也不得
    借下属 membership 放行（第十三批：membership 判定只喂
    ``space_guard.viewer_space_principals`` 单权威集合，owners 子树
    只作账号归属过滤）。root 与内部调用（owners=None 且无 viewer）
    全见；无 space 的 legacy 单沿既有 owner 口径，本门不放宽也
    不收窄。membership 判定复用
    ``src.ai.approval.approval_space_visible`` 唯一实现。
    """
    if _is_root(viewer):
        return True
    if owners is None:
        owners = _owners_for(viewer)
    if owners is None:
        return True
    space_id = str(approval.get("space_id") or "").strip()
    if not space_id:
        return True
    from src.ai.approval import approval_space_visible
    from .space_guard import viewer_space_principals

    return approval_space_visible(
        space_id, viewer_space_principals(viewer, owners))


def filter_approvals_space_gate(
    rows: List[Dict[str, Any]], viewer: Any = None,
    owners: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    return [row for row in rows
            if approval_space_gate_visible(row, viewer, owners)]


def pending_approval_count(
    owners: Optional[List[str]], viewer: Any = None,
) -> int:
    """待批计数（F1 角标真值）：与 ``GET /v1/approvals/summary`` 同一查询口径。

    唯一实现处：``get_workflow_store().list_approvals(status="pending",
    owners=owners, limit=200)`` 经 Space 门过滤后的条数（计数不泄漏
    跨 Space 单存在）。summary 端点、审批中心与 a2a 通知聚合面都只准
    调用本函数，不许另写一份 SQL/查询口径。
    """
    rows = get_workflow_store().list_approvals(
        status="pending", owners=owners, limit=200
    )
    return len(filter_approvals_space_gate(rows, viewer, owners))


def _stamp(item: Dict[str, Any]) -> Dict[str, Any]:
    from .workflow import _stamp_times

    return _stamp_times(item)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/approvals", tags=["workflow-approvals"])

    def _store():
        return get_workflow_store()

    def _runtime():
        return get_workflow_runtime()

    def _require_approval(approval_id: str, viewer: Any) -> Dict[str, Any]:
        approval = _store().get_approval(approval_id)
        owners = _owners_for(viewer)
        if approval is None or (
            owners is not None and approval.get("owner_account_id") not in owners
        ) or not approval_space_gate_visible(approval, viewer, owners):
            raise HTTPException(
                status_code=404,
                detail={"code": "approval_not_found", "message": f"审批不存在：{approval_id}"},
            )
        return approval

    def _can_decide(approval: Dict[str, Any], viewer: Any) -> bool:
        if _is_root(viewer):
            return True
        if not approval_space_gate_visible(approval, viewer):
            return False
        principal = _principal(viewer)
        if not principal:
            return False
        approvers = approval.get("approvers") or []
        if approvers and principal in approvers:
            return True
        return principal == str(approval.get("owner_account_id") or "")

    def _enrich(approval: Dict[str, Any]) -> Dict[str, Any]:
        item = _stamp(dict(approval))
        expires_at = approval.get("expires_at")
        remaining = None
        if expires_at is not None:
            remaining = max(0, int(float(expires_at) - time.time()))
        item["remaining_seconds"] = remaining
        # 可撤性明示：列表/详情/决定回执都经 _enrich，机主在批准前
        # 恒能看到「批了能不能反悔」；未知类别按不可撤销（见上方映射）。
        item["reversibility"] = classify_reversibility(approval)
        run = _store().get_run(str(approval.get("run_id") or ""))
        if run is not None:
            item["run"] = {
                "run_id": run["run_id"],
                "name": run.get("name", ""),
                "status": run.get("status", ""),
                "def_id": run.get("def_id", ""),
                "current_node_id": run.get("current_node_id"),
                "submitted_by": run.get("submitted_by", ""),
            }
        else:
            item["run"] = None
        return item

    # ── 队列 ────────────────────────────────────────────────

    @router.get("/summary")
    def approval_summary(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owners = _owners_for(viewer)
        pending_count = pending_approval_count(owners, viewer)
        pending = filter_approvals_space_gate(
            _store().list_approvals(status="pending", owners=owners, limit=200),
            viewer, owners)
        now = time.time()
        overdue = 0
        soon = 0
        for item in pending:
            expires_at = item.get("expires_at")
            if expires_at is None:
                continue
            remaining = float(expires_at) - now
            if remaining <= 0:
                overdue += 1
            elif remaining <= 300:
                soon += 1
        # by_status 与 pending 同过 Space 门：跨 Space 卡计数也不泄漏。
        by_status = {
            status: len(filter_approvals_space_gate(
                _store().list_approvals(
                    status=status, owners=owners, limit=1000),
                viewer, owners))
            for status in APPROVAL_STATUSES
        }
        return {"pending": pending_count, "overdue": overdue,
                "due_within_5m": soon, "by_status": by_status}

    @router.get("")
    def list_approvals(
        status: Optional[str] = Query(default="pending"),
        run_id: Optional[str] = Query(default=None),
        limit: int = Query(default=100, ge=1, le=300),
        offset: int = Query(default=0, ge=0),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        if status == "pending":
            # 读队列前先把已超时的待办落成 expired，否则用户会看到"点不动的待办"。
            try:
                _runtime().expire_overdue()
            except Exception:  # noqa: BLE001 - 过期扫描失败不阻断查看
                logger.exception("expire approvals before list failed")
        owners = _owners_for(viewer)
        approvals = filter_approvals_space_gate(
            _store().list_approvals(
                status=status, owners=owners, run_id=run_id,
                limit=limit + offset, offset=0),
            viewer, owners)[offset:offset + limit]
        return {"approvals": [_enrich(item) for item in approvals]}

    @router.get("/{approval_id}")
    def get_approval(approval_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        approval = _require_approval(approval_id, viewer)
        item = _enrich(approval)
        item["can_decide"] = approval["status"] == "pending" and _can_decide(approval, viewer)
        run = _store().get_run(str(approval["run_id"]))
        if run is not None:
            item["steps"] = [_stamp(step) for step in _store().list_steps(str(run["run_id"]))]
        # 卡片/计划审批不挂运行，审计按 approval_id 关联。
        item["audit"] = _audit_trail(str(approval["run_id"]) or approval_id)
        return {"approval": item}

    # ── 危险动作确认卡（任务 4）─────────────────────────────────

    _audit_event = approval_audit_event

    @router.post("/cards", status_code=201)
    def create_action_card(
        payload: CardRequest, viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """建确认卡（Idempotency-Key 同键同体只建一张，回放原卡）。"""
        return idempotent_response(
            _principal(viewer), idempotency_key, "POST",
            "/v1/approvals/cards", payload.model_dump(), 201,
            lambda: _create_action_card_once(payload, viewer))

    def _create_action_card_once(
        payload: CardRequest, viewer: Any
    ):
        """建一张危险动作确认卡（30 分钟过期，超时默认拒绝）。

        与工作流审批共用 workflow_approvals 一张表（kind='action_card'），
        决定走同一条 approve/reject，审批中心与聊天卡片看到同一条记录。
        只有 Owner 能建卡；来源不是 Hughes 亲口说的（粘贴/文件/网页）
        一律不建卡——那是数据不是指令，防诱导第 0 关。
        """
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_owner", "message": "只有 Owner 能创建危险动作确认卡"},
            )
        owner = _principal(viewer)
        source = (payload.source or "").strip()
        if source != "user_said":
            _audit_event(
                "workflow.approval.card_refused",
                principal_id=owner,
                outcome="deny",
                details={
                    "source": source,
                    "action_text": payload.action_text,
                    "reason": "动作来源不是 Hughes 亲口说的，不建卡、不执行",
                },
                correlation_id="",
            )
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "induced_source_refused",
                    "message": f"动作来源不是你亲口说的（来源：{source}），我不建卡、也不执行",
                },
            )
        targets = [str(target).strip() for target in payload.targets if str(target).strip()]
        if not targets:
            raise HTTPException(
                status_code=422,
                detail={"code": "empty_targets", "message": "目标清单不能为空，要逐项列出真实目标"},
            )
        for target in targets:
            if any(char in target for char in "*?["):
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "unexpanded_glob",
                        "message": f"目标清单里不能只给通配符（{target}），要先展开成逐项清单",
                    },
                )
        # Fail-closed (Phase 1 item 2): the card_created audit row lands
        # BEFORE the card is created. If the audit write ultimately fails,
        # no card is created and the caller gets a clear 503 — a card must
        # never exist without its creation event on the chain (the #27-3
        # shape). The id is pre-allocated so the audit row and the card
        # agree; if card creation itself then fails, the orphan event is
        # reported by the nightly reconciliation job.
        approval_id = new_approval_id()
        audit = _audit_event(
            "workflow.approval.card_created",
            principal_id=owner,
            outcome="success",
            details={
                "approval_id": approval_id,
                "action_text": payload.action_text,
                "targets": targets,
                "source": source,
            },
            correlation_id=approval_id,
        )
        if not audit["ok"]:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "audit_unavailable",
                    "message": (
                        "确认卡未创建：审计事件写失败（"
                        f"{audit['error']}），请稍后重试。"
                    ),
                },
            )
        card = _store().create_action_card(
            title=payload.title.strip(),
            action_text=payload.action_text.strip(),
            targets=targets,
            risk_note=payload.risk_note.strip(),
            impact=payload.impact.strip(),
            consequence=payload.consequence.strip(),
            proposer=(payload.proposer or "jarvis").strip(),
            source=source,
            submitted_by=owner,
            owner_account_id=owner,
            approval_id=approval_id,
        )
        return {"approval": _enrich(card), "audit_receipt": audit.get("receipt")}

    def _audit_trail(run_id: str) -> List[Dict[str, Any]]:
        try:
            from src.kernels.audit import audit_query

            events = audit_query(correlation_id=run_id, limit=100)
        except Exception:  # noqa: BLE001 - 审计只读回看，失败不阻断详情
            logger.warning("approval audit trail unavailable: %s", run_id)
            return []
        trail = []
        for event in events or []:
            details = event.get("details") if isinstance(event, dict) else None
            action = ""
            if isinstance(details, dict):
                action = str(details.get("action") or "")
            if action and not action.startswith("workflow."):
                continue
            trail.append(
                {
                    "event_id": event.get("event_id") or event.get("id"),
                    "timestamp": event.get("timestamp"),
                    "timestamp_text": _text_time(event.get("timestamp")),
                    "event_type": event.get("event_type"),
                    "principal_id": event.get("principal_id"),
                    "outcome": event.get("outcome"),
                    "action": action,
                    "details": details if isinstance(details, dict) else {},
                }
            )
        return trail

    def _text_time(value: Any) -> Optional[str]:
        if value in (None, ""):
            return None
        try:
            from datetime import datetime

            return datetime.fromtimestamp(float(value)).strftime("%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError, OSError):
            return None

    # ── 通过 / 拒绝 ─────────────────────────────────────────

    @router.post("/{approval_id}/approve")
    def approve(
        approval_id: str,
        payload: Optional[DecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """批准（Idempotency-Key 同键同体回放原决定；无键重复仍 409
        approval_already_decided，终态不双执行）。"""
        return idempotent_response(
            _principal(viewer), idempotency_key, "POST",
            f"/v1/approvals/{approval_id}/approve",
            payload.model_dump() if payload else {}, 200,
            lambda: _decide(approval_id, "approved", payload, viewer))

    @router.post("/{approval_id}/reject")
    def reject(
        approval_id: str,
        payload: Optional[DecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """拒绝（Idempotency-Key 同键同体回放原决定；无键重复仍 409）。"""
        return idempotent_response(
            _principal(viewer), idempotency_key, "POST",
            f"/v1/approvals/{approval_id}/reject",
            payload.model_dump() if payload else {}, 200,
            lambda: _decide(approval_id, "rejected", payload, viewer))

    def _decide(
        approval_id: str,
        decision: str,
        payload: Optional[DecisionRequest],
        viewer: Any,
    ) -> Dict[str, Any]:
        approval = _require_approval(approval_id, viewer)
        if approval["status"] in TERMINAL_APPROVAL_STATUSES:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "approval_already_decided",
                    "message": f"该审批已是 {approval['status']}，不能重复处理",
                },
            )
        if not _can_decide(approval, viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_an_approver", "message": "你不在本审批的审批人范围内"},
            )
        comment = (payload.comment if payload else "") or ""
        try:
            result = _runtime().apply_approval_decision(
                approval_id,
                decision=decision,
                decided_by=_principal(viewer) or "anonymous",
                comment=comment,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=int(getattr(exc, "status_code", 500) or 500),
                detail={
                    "code": str(getattr(exc, "code", "approval_failed") or "approval_failed"),
                    "message": str(getattr(exc, "message", "") or exc),
                },
            )
        updated = _store().get_approval(approval_id) or approval
        item = _enrich(updated)
        item["can_decide"] = False
        item["run"] = item.get("run") or {}
        item["run"]["status"] = (
            (_store().get_run(str(updated["run_id"])) or {}).get("status", "")
        )
        # Fail-closed receipt (Phase 1 item 2): the decision is only
        # returned as approved/rejected because its audit row landed;
        # the receipt (event_id + hash) lets the caller verify it on the
        # chain. apply_approval_decision raises 503 before any state
        # change when the audit write ultimately fails, so reaching here
        # means the receipt is present.
        return {
            "approval": item,
            "audit_receipt": (result.get("audit") or {}).get("receipt"),
        }

    # ── 删除 / 失效（第三批分片 C）────────────────────────────
    # 唯一实现处：approvals_center 是决定聚合面，不复制处置逻辑。
    # 处置权 = 卡 owner 本人或 root；approver 只能决定、不能销毁
    # 待办（403）；他人/跨 Space 与不存在同形 404。审计先行
    # fail-closed（同 card_created）：审计写不进去就不动状态。
    # 已决定卡、run/plan 绑定卡由 store 门 409（见
    # WorkflowStore._disposable_approval_row）。

    def _dispose(
        approval_id: str,
        *,
        action: str,
        payload: Optional[DisposeRequest],
        space_id: Optional[str],
        viewer: Any,
    ) -> Dict[str, Any]:
        principal = _principal(viewer)
        if not principal:
            raise HTTPException(
                status_code=403,
                detail={"code": "approval_actor_required",
                        "message": "删除/失效审批必须有明确操作者"},
            )
        approval = _require_approval(approval_id, viewer)
        asserted_space = space_id
        if asserted_space is None and payload is not None:
            asserted_space = payload.space_id
        if asserted_space is not None and str(
                approval.get("space_id") or "") != str(asserted_space or ""):
            raise HTTPException(
                status_code=404,
                detail={"code": "approval_not_found",
                        "message": f"审批不存在：{approval_id}"},
            )
        if not _is_root(viewer) and principal != str(
                approval.get("owner_account_id") or ""):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_approval_owner",
                        "message": "只有审批归属人能删除或失效这张卡"},
            )
        # 预检门（与 store 事务内复核同口径）：已决定/run/plan 绑定
        # 在写审计前就 409，不留孤儿审计事件；竞态窗口由 store
        # pending 谓词原子裁决。
        if approval["status"] != "pending":
            raise HTTPException(
                status_code=409,
                detail={"code": "approval_already_decided",
                        "message": f"该审批已是 {approval['status']}，"
                                   "不能删除或失效"},
            )
        if str(approval.get("run_id") or ""):
            raise HTTPException(
                status_code=409,
                detail={"code": "approval_bound_to_run",
                        "message": "该审批绑定工作流运行，不能单独删除"
                                   "或失效；请取消运行"},
            )
        if str(approval.get("kind") or "") == "plan":
            raise HTTPException(
                status_code=409,
                detail={"code": "approval_bound_to_plan",
                        "message": "该审批绑定计划，不能单独删除或失效；"
                                   "请处理计划本身"},
            )
        reason = ((payload.reason if payload else "") or "").strip()
        audit = _audit_event(
            f"workflow.approval.card_{action}",
            principal_id=principal,
            outcome="success",
            details={
                "approval_id": approval_id,
                "kind": approval.get("kind", ""),
                "ref_id": approval.get("ref_id", ""),
                "space_id": approval.get("space_id", ""),
                "owner_account_id": approval.get("owner_account_id", ""),
                "reason": reason,
            },
            correlation_id=approval_id,
        )
        if not audit["ok"]:
            raise HTTPException(
                status_code=503,
                detail={"code": "audit_unavailable",
                        "message": "审批未处置：审计事件写失败"
                                   f"（{audit['error']}），请稍后重试。"},
            )
        owners = _owners_for(viewer)
        try:
            if action == "deleted":
                snapshot = _store().delete_approval(
                    approval_id, actor=principal, owners=owners,
                    space_id=asserted_space, reason=reason)
                return {"deleted": True, "approval_id": approval_id,
                        "kind": snapshot.get("kind", ""),
                        "ref_id": snapshot.get("ref_id", ""),
                        "audit_receipt": audit.get("receipt")}
            updated = _store().invalidate_approval(
                approval_id, actor=principal, owners=owners,
                space_id=asserted_space, reason=reason)
        except Exception as exc:  # noqa: BLE001 - store 门原样上抛
            raise HTTPException(
                status_code=int(getattr(exc, "status_code", 500) or 500),
                detail={
                    "code": str(getattr(exc, "code", "approval_failed")
                                or "approval_failed"),
                    "message": str(getattr(exc, "message", "") or exc),
                },
            )
        return {"approval": _enrich(updated),
                "audit_receipt": audit.get("receipt")}

    @router.delete("/{approval_id}")
    def delete_approval(
        approval_id: str,
        payload: Optional[DisposeRequest] = Body(default=None),
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """真删除 pending 卡（审计先行；已决定/run/plan 绑定 409）。"""
        return _dispose(approval_id, action="deleted", payload=payload,
                        space_id=space_id, viewer=viewer)

    @router.post("/{approval_id}/invalidate")
    def invalidate_approval(
        approval_id: str,
        payload: Optional[DisposeRequest] = Body(default=None),
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """失效 pending 卡 → 终态 invalidated（记录保留、决定 409）。"""
        return _dispose(approval_id, action="invalidated", payload=payload,
                        space_id=space_id, viewer=viewer)

    return router
