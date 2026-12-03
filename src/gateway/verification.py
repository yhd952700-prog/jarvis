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


def _manual_checks(run_id: str) -> Dict[str, Dict[str, Any]]:
    """已人工打勾的条目：item_id -> 打勾审计事件（取每条最新的）。"""
    checks: Dict[str, Dict[str, Any]] = {}
    for event in _audit_events(run_id):
        details = event.get("details") if isinstance(event, dict) else None
        if not isinstance(details, dict):
            continue
        if details.get("action") != MANUAL_CHECK_ACTION:
            continue
        item_id = str(details.get("item_id") or "")
        if item_id in ITEM_IDS:
            checks[item_id] = event
    return checks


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


def build_checklist(run: Dict[str, Any]) -> List[Dict[str, Any]]:
    """按 run 的真实记录逐条派生清单。

    规则：pending 的条目 evidence 一律为 None、checked_at 一律为
    None；只有 passed / failed 才有证据文本与证据时间。
    """
    from src.workflow.store import TERMINAL_APPROVAL_STATUSES

    store = get_workflow_store()
    run_id = str(run["run_id"])
    steps = store.list_steps(run_id)
    approvals = store.list_approvals(run_id=run_id, limit=300)
    events = _audit_events(run_id)
    # 防循环自证：人工打勾事件不计入审计留痕证据。
    real_events = [
        event
        for event in events
        if not (
            isinstance(event.get("details"), dict)
            and event["details"].get("action") == MANUAL_CHECK_ACTION
        )
    ]
    manual = _manual_checks(run_id)
    items: List[Dict[str, Any]] = []

    for definition in ITEM_DEFINITIONS:
        item_id = definition["id"]
        label = definition["label"]
        source = definition["source"]
        checked = manual.get(item_id)

        if item_id == "run_completed":
            status = str(run.get("status") or "")
            finished_at = run.get("finished_at")
            if status == "completed":
                items.append(
                    _item(
                        item_id, label, source, "passed",
                        f"run {run_id} status=completed，finished_at={_iso(finished_at)}",
                        finished_at,
                    )
                )
            elif status in ("failed", "cancelled"):
                items.append(
                    _item(
                        item_id, label, source, "failed",
                        f"run {run_id} status={status}，error={run.get('error') or ''}",
                        run.get("finished_at") or run.get("updated_at"),
                    )
                )
            else:
                items.append(_item(item_id, label, source, "pending", None, None))
        elif item_id == "steps_all_completed":
            if not steps:
                items.append(_item(item_id, label, source, "pending", None, None))
            else:
                bad = [s for s in steps if str(s.get("status")) in ("failed", "rejected", "cancelled")]
                done = [s for s in steps if str(s.get("status")) == "completed"]
                if bad:
                    names = ", ".join(
                        f"{s.get('node_id')}:{s.get('status')}" for s in bad
                    )
                    items.append(
                        _item(
                            item_id, label, source, "failed",
                            f"{len(steps)} 个步骤中有 {len(bad)} 个失败：{names}",
                            max(
                                (s.get("finished_at") or s.get("updated_at") or 0)
                                for s in bad
                            ),
                        )
                    )
                elif len(done) == len(steps):
                    last = max(
                        (s.get("finished_at") or s.get("updated_at") or 0)
                        for s in steps
                    )
                    items.append(
                        _item(
                            item_id, label, source, "passed",
                            f"{len(steps)}/{len(steps)} 个步骤 completed",
                            last or None,
                        )
                    )
                else:
                    items.append(_item(item_id, label, source, "pending", None, None))
        elif item_id == "audit_trail_present":
            if real_events:
                first = real_events[0]
                total = _audit_count(run_id) - len(events) + len(real_events)
                items.append(
                    _item(
                        item_id, label, source, "passed",
                        f"审计链含 {total} 条与该 run 关联的事件"
                        f"（首条 event_id={first.get('event_id')}，"
                        f"时间 {_iso(first.get('timestamp'))}）",
                        first.get("timestamp"),
                    )
                )
            else:
                items.append(_item(item_id, label, source, "pending", None, None))
        elif item_id == "audit_chain_intact":
            if not real_events:
                items.append(_item(item_id, label, source, "pending", None, None))
            else:
                try:
                    from src.kernels.audit import verify_audit_integrity

                    ok, total_events = verify_audit_integrity()
                except Exception:  # noqa: BLE001 - 校验失败按无证据处理
                    logger.warning("verification chain check failed: %s", run_id)
                    items.append(_item(item_id, label, source, "pending", None, None))
                    continue
                if ok:
                    items.append(
                        _item(
                            item_id, label, source, "passed",
                            f"审计链完整性校验通过（链上共 {total_events} 条事件）",
                            time.time(),
                        )
                    )
                else:
                    items.append(
                        _item(
                            item_id, label, source, "failed",
                            f"审计链完整性校验未通过（链上共 {total_events} 条事件）",
                            time.time(),
                        )
                    )
        elif item_id == "approvals_resolved":
            if not approvals:
                items.append(_item(item_id, label, source, "pending", None, None))
            else:
                pending = [
                    a for a in approvals
                    if str(a.get("status")) not in TERMINAL_APPROVAL_STATUSES
                ]
                if pending:
                    items.append(_item(item_id, label, source, "pending", None, None))
                else:
                    decided = max(
                        (a.get("decided_at") or a.get("updated_at") or 0)
                        for a in approvals
                    )
                    items.append(
                        _item(
                            item_id, label, source, "passed",
                            f"{len(approvals)} 条审批全部已决",
                            decided or None,
                        )
                    )
        elif item_id in ("teach_record", "test_results"):
            # 全树查无按 run_id 关联的落盘证据源（见模块 docstring）：
            # 恒为 pending，不编造。人工打勾是唯一的通过途径。
            items.append(_item(item_id, label, source, "pending", None, None))
        else:  # pragma: no cover - 定义表与分支一一对应
            items.append(_item(item_id, label, source, "pending", None, None))

        # 人工打勾只补 pending 的条目：有证据的 passed / failed 不动，
        # 避免人工确认覆盖或冒充真实证据。
        if checked is not None and items[-1]["status"] == "pending":
            details = checked.get("details") or {}
            # actor 以事件的 principal_id 为准：审计写入时会对 details
            # 做脱敏（实测 details.actor 的 "root" 会被改写为 "<用户>"），
            # principal_id 不受脱敏影响，是打勾人身份的真实记录。
            actor = str(checked.get("principal_id") or details.get("actor") or "")
            comment = str(details.get("comment") or "")
            evidence = f"人工确认：{actor} 于 {_iso(checked.get('timestamp'))} 打勾"
            if comment:
                evidence += f"（{comment}）"
            items[-1] = _item(
                item_id, label, source, "passed", evidence,
                checked.get("timestamp"), actor or None,
            )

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

    def _summary(items: List[Dict[str, Any]]) -> Dict[str, int]:
        return {
            "total": len(items),
            "passed": sum(1 for item in items if item["status"] == "passed"),
            "failed": sum(1 for item in items if item["status"] == "failed"),
            "pending": sum(1 for item in items if item["status"] == "pending"),
        }

    @router.get("/checklist")
    def get_checklist(
        run_id: str = Query(min_length=1),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        run = _require_run(run_id)
        items = build_checklist(run)
        return {
            "run_id": run["run_id"],
            "run": {
                "run_id": run["run_id"],
                "name": run.get("name", ""),
                "status": run.get("status", ""),
                "def_id": run.get("def_id", ""),
            },
            "items": items,
            "summary": _summary(items),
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
        items = build_checklist(run)
        current = next(item for item in items if item["id"] == item_id)
        if current["status"] == "passed":
            # 已通过（证据通过或已打勾）：幂等返回，不重复写审计。
            return {"run_id": run["run_id"], "item": current, "already_checked": True}
        if current["status"] == "failed":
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
