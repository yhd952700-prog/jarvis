"""交付验证清单 HTTP 接口（``/v1/verification*``）。

一条工作流运行交付前，逐条核对"交付证据是否真实落盘"。清单的每一
条都只从已落盘的真实记录派生，绝不凭空判通过：

* 运行本身：``workflow_runs``（``src/workflow/store.py``）的行。
* 步骤：``workflow_steps`` 的逐条状态（``completed`` / ``failed`` 等）。
* 审批：``workflow_approvals`` 的逐条终态。
* 审计留痕：``audit_query(correlation_id=run_id)``（``src/kernels/audit``）
  查到的与该 run 关联的事件；链完整性用 ``verify_audit_integrity()``
  实测整条哈希链，不采信任何"链是好的"的口头结论。
* 教学记录：``TeachStore``（``src/tasks/teach.py``）的会话/草案**没有
  run_id 关联键**（已确认草案只变成例程，不直接产生运行），所以本
  清单无法按 run 派生教学证据——该条恒为 pending，不编造。
* 测试结果：全树没有落盘的测试结果表。``src/ai/verification.py`` 的
  ``VerificationEngine`` 只把结果放在内存里的执行上下文
  （``verification_results``），不落盘；所以该条恒为 pending，不编造。

人工打勾（``POST /checklist/{item_id}/check``）是"人眼已核"的显式
确认，不是对证据的替代：

* 只能给 pending 的条目打勾；已有证据判 failed 的条目不许人工覆盖
  成 passed（409），否则打勾就成了造假的后门。
* 已通过的条目重复打勾返回当前状态，不重复写审计（幂等）。
* 打勾本身只写一条审计事件（``verification.checklist.manual_check``，
  correlation_id=run_id），不另建"打勾表"——审批中心就是这么做的
  （见 ``approvals.py`` 模块 docstring）。
* 防循环自证：打勾事件本身不计入"审计留痕存在"一条的证据——否则
  打一个勾就会让"审计有留痕"自动变绿。

找不到 run_id 一律 404。挂载由收口员做（本模块只提供
``build_router``，不改 ``main.py``）。

双引擎分工（第八十批 A）：清单判定（7 项状态派生、人工打勾只补
pending、汇总计数、打勾裁决）唯一权威是 TS 核心
``sidecar/src/verification-checklist.ts``（IPC
``verification.checklist``，global_legacy 信封守卫）；本模块旧判定
已删，只做适配——工作流/审计存储、链校验执行、条目标签/来源、
证据文案、打勾人/评论渲染与时间戳留 Python，typed facts（状态
枚举串、时间戳事实、事件 action 串、计数与下标）进 IPC，
run_id/步骤名/证据文案/打勾人/评论/凭证不进。核心不可用
fail-closed 抛错，绝不本地编造清单判定。
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.workflow.store import get_workflow_store

from .approvals import _no_viewer, _principal

logger = logging.getLogger(__name__)

MANUAL_CHECK_ACTION = "verification.checklist.manual_check"

# 清单条目定义：id 固定，label 是给人看的中文名，source 说明证据
# 从哪张真实记录来；source 为 None 的条目是"全树查无此证据源"，
# 恒为 pending（见模块 docstring）。
ITEM_DEFINITIONS: List[Dict[str, str]] = [
    {
        "id": "run_completed",
        "label": "运行已完成",
        "source": "workflow_runs.status",
    },
    {
        "id": "steps_all_completed",
        "label": "全部步骤已完成",
        "source": "workflow_steps.status",
    },
    {
        "id": "audit_trail_present",
        "label": "审计留痕存在",
        "source": "audit_query(correlation_id=run_id)",
    },
    {
        "id": "audit_chain_intact",
        "label": "审计链完整可验",
        "source": "verify_audit_integrity()",
    },
    {
        "id": "approvals_resolved",
        "label": "审批全部已决",
        "source": "workflow_approvals.status",
    },
    {
        "id": "teach_record",
        "label": "教学/示教记录存在",
        "source": "",
    },
    {
        "id": "test_results",
        "label": "测试/验证结果已落盘",
        "source": "",
    },
]

ITEM_IDS = frozenset(item["id"] for item in ITEM_DEFINITIONS)


class CheckRequest(BaseModel):
    run_id: str = Field(min_length=1, max_length=200)
    comment: str = Field(default="", max_length=1000)


def _iso(ts: Optional[float]) -> Optional[str]:
    if ts is None:
        return None
    try:
        return datetime.fromtimestamp(float(ts)).isoformat()
    except (TypeError, ValueError, OSError):
        return None


def _audit_events(run_id: str) -> List[Dict[str, Any]]:
    """与该 run 关联的审计事件；审计读失败时返回空（fail-closed 到 pending）。"""
    try:
        from src.kernels.audit import audit_query

        return list(audit_query(correlation_id=run_id, limit=100) or [])
    except Exception:  # noqa: BLE001 - 审计只读回看，失败不阻断清单
        logger.warning("verification audit read failed: %s", run_id)
        return []


def _audit_count(run_id: str) -> int:
    try:
        from src.kernels.audit import audit_count

        return int(audit_count(correlation_id=run_id))
    except Exception:  # noqa: BLE001 - 同上
        return 0



def _item(
    item_id: str,
    label: str,
    source: str,
    status: str,
    evidence: Optional[str],
    checked_at: Optional[float],
    checked_by: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "id": item_id,
        "label": label,
        "status": status,
        "evidence": evidence,
        "checked_at": _iso(checked_at),
        "checked_by": checked_by,
        "source": source or None,
    }


def _timestamp_fact(value: Any) -> Dict[str, Any]:
    """Typed fact for a timestamp-ish value (no identity crosses IPC)."""
    import math

    if value is None:
        return {"truthy": False, "kind": "none", "num": None,
                "special": None, "codepoints": []}
    if isinstance(value, bool):
        return {"truthy": value, "kind": "num",
                "num": 1.0 if value else 0.0, "special": None,
                "codepoints": []}
    if isinstance(value, (int, float)):
        number = float(value)
        special = None
        if math.isnan(number):
            special = "nan"
        elif math.isinf(number):
            special = "inf" if number > 0 else "-inf"
        return {"truthy": bool(value), "kind": "num",
                "num": None if special else number, "special": special,
                "codepoints": []}
    if isinstance(value, str):
        return {"truthy": bool(value), "kind": "str", "num": None,
                "special": None,
                "codepoints": [ord(ch) for ch in value]}
    return {"truthy": bool(value), "kind": "other", "num": None,
            "special": None, "codepoints": []}


def _event_action(event: Any) -> Optional[str]:
    details = event.get("details") if isinstance(event, dict) else None
    if not isinstance(details, dict):
        return None
    action = details.get("action")
    return action if isinstance(action, str) else None


def _build_checklist_full(run: Dict[str, Any]):
    """Adapter: extract typed facts, TS core judges, render evidence."""
    from src.dual_engine import verification_checklist as contract
    from src.workflow.store import TERMINAL_APPROVAL_STATUSES

    store = get_workflow_store()
    run_id = str(run["run_id"])
    steps = store.list_steps(run_id)
    approvals = store.list_approvals(run_id=run_id, limit=300)
    events = _audit_events(run_id)
    # The deleted judgement re-read audit events for manual checks;
    # keep the same read pattern (manual indices address this list).
    manual_source = _audit_events(run_id)
    event_actions = [_event_action(event) for event in events]
    # Execution gating only (audit count + chain verify are Python
    # side effects); the verdict itself is the TS core's.
    has_real = any(action != MANUAL_CHECK_ACTION for action in event_actions)
    audit_total_count = _audit_count(run_id) if has_real else 0
    chain_state = "not_run"
    chain_total_events = 0
    if has_real:
        try:
            from src.kernels.audit import verify_audit_integrity

            ok, chain_total_events = verify_audit_integrity()
            chain_state = "ok" if ok else "failed"
        except Exception:  # noqa: BLE001 - 校验失败按无证据处理
            logger.warning("verification chain check failed: %s", run_id)
            chain_state = "error"
            chain_total_events = 0
    manual_events = []
    for index, event in enumerate(manual_source):
        details = event.get("details") if isinstance(event, dict) else None
        if not isinstance(details, dict):
            continue
        if details.get("action") != MANUAL_CHECK_ACTION:
            continue
        manual_events.append({
            "item_id": str(details.get("item_id") or ""),
            "event_index": index,
        })
    params = {
        "run_status": str(run.get("status") or ""),
        "run_finished": _timestamp_fact(run.get("finished_at")),
        "run_updated": _timestamp_fact(run.get("updated_at")),
        "steps": [
            {
                "status": str(step.get("status")),
                "finished": _timestamp_fact(step.get("finished_at")),
                "updated": _timestamp_fact(step.get("updated_at")),
            }
            for step in steps
        ],
        "approvals": [
            {
                "status": str(approval.get("status")),
                "decided": _timestamp_fact(approval.get("decided_at")),
                "updated": _timestamp_fact(approval.get("updated_at")),
            }
            for approval in approvals
        ],
        "terminal_statuses": sorted(TERMINAL_APPROVAL_STATUSES),
        "event_actions": event_actions,
        "audit_total_count": audit_total_count,
        "chain_state": chain_state,
        "chain_total_events": chain_total_events,
        "manual_events": manual_events,
    }
    try:
        outcome = contract.default_client().call(
            "checklist", contract.GLOBAL_SPACE, params)
    except contract.VerificationChecklistRefusalError as exc:
        if exc.reason == "type_error":
            raise TypeError(str(exc)) from exc
        raise
    verdicts = outcome["items"]
    items: List[Dict[str, Any]] = []
    for definition, verdict in zip(ITEM_DEFINITIONS, verdicts):
        item_id = definition["id"]
        label = definition["label"]
        source = definition["source"]
        kind = verdict["evidence_kind"]
        checked_by = None
        if not verdict["checked_present"]:
            checked_at = None
        elif verdict["checked_source"] == "run_finished":
            checked_at = run.get("finished_at")
        elif verdict["checked_source"] == "run_updated":
            checked_at = run.get("updated_at")
        elif verdict["checked_source"] == "step":
            step = steps[verdict["checked_index"]]
            checked_at = step.get("finished_at") or step.get("updated_at") or 0
        elif verdict["checked_source"] == "approval":
            approval = approvals[verdict["checked_index"]]
            checked_at = (approval.get("decided_at")
                          or approval.get("updated_at") or 0)
        elif verdict["checked_source"] == "event":
            checked_at = events[verdict["checked_index"]].get("timestamp")
        elif verdict["checked_source"] == "manual_event":
            checked_at = manual_source[
                verdict["checked_index"]].get("timestamp")
        elif verdict["checked_source"] == "now":
            checked_at = time.time()
        else:
            checked_at = None
        if kind == "run_completed":
            evidence = (f"run {run_id} status=completed，"
                        f"finished_at={_iso(run.get('finished_at'))}")
        elif kind == "run_failed":
            evidence = (f"run {run_id} status={params['run_status']}，"
                        f"error={run.get('error') or ''}")
        elif kind == "steps_failed":
            bad = [steps[i] for i in verdict["bad_indices"]]
            names = ", ".join(
                f"{s.get('node_id')}:{s.get('status')}" for s in bad)
            evidence = f"{len(steps)} 个步骤中有 {len(bad)} 个失败：{names}"
        elif kind == "steps_completed":
            evidence = f"{len(steps)}/{len(steps)} 个步骤 completed"
        elif kind == "audit_trail":
            first = events[verdict["first_real_index"]]
            evidence = (
                f"审计链含 {verdict['audit_total']} 条与该 run 关联的事件"
                f"（首条 event_id={first.get('event_id')}，"
                f"时间 {_iso(first.get('timestamp'))}）")
        elif kind == "chain_ok":
            evidence = ("审计链完整性校验通过"
                        f"（链上共 {verdict['chain_total_events']} 条事件）")
        elif kind == "chain_failed":
            evidence = ("审计链完整性校验未通过"
                        f"（链上共 {verdict['chain_total_events']} 条事件）")
        elif kind == "approvals_resolved":
            evidence = f"{len(approvals)} 条审批全部已决"
        elif kind == "manual":
            checked = manual_source[verdict["manual_event_index"]]
            details = checked.get("details") or {}
            # actor 以事件的 principal_id 为准（details 会被脱敏）。
            actor = str(checked.get("principal_id")
                        or details.get("actor") or "")
            comment = str(details.get("comment") or "")
            evidence = (f"人工确认：{actor} 于 "
                        f"{_iso(checked.get('timestamp'))} 打勾")
            if comment:
                evidence += f"（{comment}）"
            checked_by = actor or None
        else:
            evidence = None
        items.append(_item(item_id, label, source, verdict["status"],
                           evidence, checked_at, checked_by))
    return items, outcome["summary"], verdicts


def build_checklist(run: Dict[str, Any]) -> List[Dict[str, Any]]:
    """按 run 的真实记录逐条派生清单（判定在 TS 核心，见模块 docstring）。

    规则：pending 的条目 evidence 一律为 None、checked_at 一律为
    None；只有 passed / failed 才有证据文本与证据时间。
    """
    items, _summary, _verdicts = _build_checklist_full(run)
    return items


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/verification", tags=["verification"])

    def _store():
        return get_workflow_store()

    def _require_run(run_id: str) -> Dict[str, Any]:
        run = _store().get_run(run_id)
        if run is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "run_not_found", "message": f"运行不存在：{run_id}"},
            )
        return run

    @router.get("/checklist")
    def get_checklist(
        run_id: str = Query(min_length=1),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        run = _require_run(run_id)
        items, summary, _verdicts = _build_checklist_full(run)
        return {
            "run_id": run["run_id"],
            "run": {
                "run_id": run["run_id"],
                "name": run.get("name", ""),
                "status": run.get("status", ""),
                "def_id": run.get("def_id", ""),
            },
            "items": items,
            "summary": summary,
        }

    @router.post("/checklist/{item_id}/check")
    def check_item(
        item_id: str,
        payload: CheckRequest = Body(...),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        run = _require_run(payload.run_id)
        if item_id not in ITEM_IDS:
            raise HTTPException(
                status_code=404,
                detail={"code": "checklist_item_not_found", "message": f"清单条目不存在：{item_id}"},
            )
        items, _summary, verdicts = _build_checklist_full(run)
        current = next(item for item in items if item["id"] == item_id)
        action = next(
            verdict["check_action"]
            for definition, verdict in zip(ITEM_DEFINITIONS, verdicts)
            if definition["id"] == item_id)
        if action == "already_checked":
            # 已通过（证据通过或已打勾）：幂等返回，不重复写审计。
            return {"run_id": run["run_id"], "item": current, "already_checked": True}
        if action == "failed_conflict":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "checklist_item_failed",
                    "message": f"该条目已有失败证据（{current['evidence']}），不能人工打勾覆盖",
                },
            )
        actor = _principal(viewer) or "anonymous"
        try:
            from src.kernels.audit import AuditEventType, AuditScope, log_event

            log_event(
                AuditEventType.STATE_CHANGE,
                actor,
                AuditScope.L1,
                "success",
                {
                    "action": MANUAL_CHECK_ACTION,
                    "run_id": run["run_id"],
                    "item_id": item_id,
                    "actor": actor,
                    "comment": payload.comment or "",
                },
                correlation_id=run["run_id"],
            )
        except Exception as exc:  # noqa: BLE001 - 打勾没落审计就是没打上
            logger.warning("verification manual check audit failed: %s", exc)
            raise HTTPException(
                status_code=503,
                detail={"code": "audit_unavailable", "message": "审计写入失败，本次打勾没有完成"},
            )
        updated = build_checklist(run)
        item = next(entry for entry in updated if entry["id"] == item_id)
        return {"run_id": run["run_id"], "item": item, "already_checked": False}

    return router
