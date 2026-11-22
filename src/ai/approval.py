"""Human-in-the-loop 审批工作流（十源 packages 层 approval 包的真实实现）。

把「人类审批」从 evolution 的 human-approve 门、governance 的 EmergencyControl
中抽出来，成为一等概念：提交 → 待审 → 批准/拒绝 → 审计留痕。

复用而非重写：
- 审批决策经 audit kernel 记录（principal=approver），审批是**显式的人类决策**，
  不绕过 policy、不自动放行（NO-FAKE）。
- 状态机是确定性的：已决策的请求拒绝重复审批，未知请求诚实返回 None。
"""

from __future__ import annotations

import logging
import sqlite3
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from .observability import observe

logger = logging.getLogger("liuhao.ai.approval")


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class ApprovalRequest:
    """一条待审/已决的审批请求。"""

    id: str
    subject: str
    action: str
    requester: str
    risk_level: str = "LOW"  # LOW / MEDIUM / HIGH / CRITICAL
    status: ApprovalStatus = ApprovalStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    decided_at: Optional[datetime] = None
    decided_by: Optional[str] = None
    reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "subject": self.subject,
            "action": self.action,
            "requester": self.requester,
            "risk_level": self.risk_level,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "decided_at": self.decided_at.isoformat() if self.decided_at else None,
            "decided_by": self.decided_by,
            "reason": self.reason,
        }


# ─── S3-4 GATE：apr_* 统一台账落盘 ─────────────────────────────
#
# 此前 ApprovalWorkflow 是纯进程内内存态：重启后未决 apr_* 丢失，
# 而 probation 记录里的 pending 条目残影还在（计数可能高估、闸门面
# 只能 404）。现统一落到既有台账：与 WorkflowStore 同一个 SQLite
# 库文件（``default_workflow_path()``），同库新增 ``ai_gate_approvals``
# 表——不新造数据库引擎、不另起文件。落盘口径：
# * 生产默认（未注入 audit_store）自动启用落盘；
# * 显式传 ``persist_path`` 时按该路径落盘（测试/隔离用）；
# * 注入了 audit_store 的测试实例默认不落盘（保持既有测试语义），
#   除非同时传 persist_path。
# 决策仍先写 audit kernel（证据先于状态），再同步落盘更新。

_PERSIST_SCHEMA = """
CREATE TABLE IF NOT EXISTS ai_gate_approvals (
    approval_id TEXT PRIMARY KEY,
    subject     TEXT NOT NULL DEFAULT '',
    action      TEXT NOT NULL DEFAULT '',
    requester   TEXT NOT NULL DEFAULT '',
    risk_level  TEXT NOT NULL DEFAULT 'LOW',
    status      TEXT NOT NULL DEFAULT 'pending',
    created_at  TEXT NOT NULL DEFAULT '',
    decided_at  TEXT,
    decided_by  TEXT,
    reason      TEXT
);
"""


def _default_persist_path() -> str:
    from src.workflow.store import default_workflow_path

    return default_workflow_path()


class ApprovalWorkflow:
    """审批工作流：submit → pending → approve/reject → audit 留痕。

    ``audit_store`` 可注入（测试用 stub）；默认用真实 audit kernel。
    持久化见上方「统一台账落盘」一节：生产默认落盘到 workflow 台账
    同库，重启后未决单仍在且可批。
    """

    def __init__(self, audit_store: Any = None, persist_path: Any = None) -> None:
        from src.kernels.audit import get_audit_store

        self._audit = audit_store if audit_store is not None else get_audit_store()
        self._requests: Dict[str, ApprovalRequest] = {}
        if persist_path is not None:
            self._persist_path: Optional[str] = str(persist_path)
        elif audit_store is None:
            self._persist_path = _default_persist_path()
        else:
            self._persist_path = None
        self._persist_lock = threading.Lock()
        if self._persist_path:
            self._load_persisted()

    # -- 落盘（既有台账同库） ------------------------------------

    def _persist_conn(self) -> sqlite3.Connection:
        path = Path(self._persist_path or "")
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path), timeout=10.0)
        conn.execute(_PERSIST_SCHEMA)
        return conn

    def _load_persisted(self) -> None:
        try:
            with self._persist_lock, self._persist_conn() as conn:
                rows = conn.execute(
                    "SELECT approval_id, subject, action, requester, risk_level,"
                    " status, created_at, decided_at, decided_by, reason"
                    " FROM ai_gate_approvals"
                ).fetchall()
        except Exception:  # noqa: BLE001 - 台账读不出按空集启动，不假装有单
            logger.warning("approval ledger load failed", exc_info=True)
            return
        for row in rows:
            try:
                status = ApprovalStatus(row[5])
            except ValueError:
                continue
            req = ApprovalRequest(
                id=row[0], subject=row[1], action=row[2], requester=row[3],
                risk_level=row[4], status=status,
                created_at=datetime.fromisoformat(row[6]) if row[6] else datetime.now(timezone.utc),
                decided_at=datetime.fromisoformat(row[7]) if row[7] else None,
                decided_by=row[8], reason=row[9],
            )
            self._requests[req.id] = req

    def _persist_insert(self, req: ApprovalRequest) -> None:
        if not self._persist_path:
            return
        with self._persist_lock, self._persist_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO ai_gate_approvals VALUES (?,?,?,?,?,?,?,?,?,?)",
                (req.id, req.subject, req.action, req.requester, req.risk_level,
                 req.status.value, req.created_at.isoformat(),
                 req.decided_at.isoformat() if req.decided_at else None,
                 req.decided_by, req.reason),
            )
            conn.commit()

    def _persist_update(self, req: ApprovalRequest) -> None:
        if not self._persist_path:
            return
        with self._persist_lock, self._persist_conn() as conn:
            conn.execute(
                "UPDATE ai_gate_approvals SET status=?, decided_at=?,"
                " decided_by=?, reason=? WHERE approval_id=?",
                (req.status.value,
                 req.decided_at.isoformat() if req.decided_at else None,
                 req.decided_by, req.reason, req.id),
            )
            conn.commit()

    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """按 id 取一条审批（含已决）；不存在返回 None（诚实口径）。"""
        return self._requests.get(request_id)

    @observe("approval.submit")
    def submit(
        self,
        subject: str,
        action: str,
        requester: str,
        risk_level: str = "LOW",
    ) -> ApprovalRequest:
        """提交一条审批请求，进入 PENDING。"""
        req = ApprovalRequest(
            id=f"apr_{uuid.uuid4().hex[:12]}",
            subject=subject,
            action=action,
            requester=requester,
            risk_level=risk_level,
        )
        self._requests[req.id] = req
        try:
            self._persist_insert(req)
        except Exception:  # noqa: BLE001 - 落盘失败记日志；单已建，决策时再同步
            logger.warning("approval ledger insert failed: %s", req.id, exc_info=True)
        # S3-2 手机批文：试用期审批进入待批 → Web Push 直达机主手机
        # （与工作流审批共用同一推送通道与去重台账）。best-effort：
        # 推送模块永不抛异常，此处再兜一层，绝不影响审批提交。
        try:
            from src.tasks.approval_push import notify_ai_approval_pending

            notify_ai_approval_pending(req)
        except Exception:  # noqa: BLE001 - 推送是增强，不是审批的前置
            pass
        return req

    @observe("approval.approve")
    def approve(self, request_id: str, approver: str, reason: str = "") -> Optional[ApprovalRequest]:
        return self._decide(request_id, approver, ApprovalStatus.APPROVED, reason, "allow")

    @observe("approval.reject")
    def reject(self, request_id: str, approver: str, reason: str = "") -> Optional[ApprovalRequest]:
        return self._decide(request_id, approver, ApprovalStatus.REJECTED, reason, "deny")

    def _decide(
        self,
        request_id: str,
        approver: str,
        status: ApprovalStatus,
        reason: str,
        outcome: str,
    ) -> Optional[ApprovalRequest]:
        req = self._requests.get(request_id)
        if req is None:
            return None  # 未知请求：诚实返回 None
        if req.status != ApprovalStatus.PENDING:
            return None  # 已决策：拒绝重复审批

        # 证据先于状态：人类主权审批只有在**可被持久留痕**时才算成立。
        # 先写审计，成功后才落地决策。
        #
        # 旧顺序是先改状态、再「尽力而为」地写审计并吞掉异常，于是 approve()
        # 返回一条已决策的请求（调用方读作「已批准且已留痕」），而这条人类决策
        # 唯一的持久证据却可能静默缺失。一条记录可缺席的人类否决，正是本工作流
        # 必须杜绝的「虚假人类授权」类缺陷。现在：无法留痕的决策不算决策——
        # 请求保持 PENDING，调用方拿到诚实的 None（审计恢复后即可重试）。
        try:
            from src.kernels.audit import AuditEventType, AuditScope

            self._audit.log_event(
                event_type=AuditEventType.HUMAN_SOVEREIGNTY_OVERRIDE,
                principal_id=approver,
                scope=AuditScope.L0,
                outcome=outcome,
                details={
                    "approval_id": request_id,
                    "subject": req.subject,
                    "action": req.action,
                    "reason": reason,
                },
            )
        except Exception as exc:
            logger.error(
                "approval %s (%s) NOT applied: the human override could not be "
                "recorded in the audit chain (%r); request stays PENDING",
                request_id, outcome, exc,
            )
            return None

        req.status = status
        req.decided_at = datetime.now(timezone.utc)
        req.decided_by = approver
        req.reason = reason
        try:
            self._persist_update(req)
        except Exception:  # noqa: BLE001 - 落盘失败记日志，不假装已入账
            logger.warning("approval ledger update failed: %s", request_id, exc_info=True)
        return req

    def status(self, request_id: str) -> Optional[str]:
        req = self._requests.get(request_id)
        return req.status.value if req else None

    def pending(self) -> List[ApprovalRequest]:
        return [r for r in self._requests.values() if r.status == ApprovalStatus.PENDING]
