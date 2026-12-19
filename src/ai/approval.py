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

logger = logging.getLogger("jarvis.ai.approval")


class ApprovalPersistError(RuntimeError):
    """审批台账落盘失败（F1 fail-closed）。

    submit/decide 落盘失败时抛出，内存态不推进（submit 不入内存、
    decide 回滚为 pending），调用方不得把该决定当作已成立。
    ``status_code=503`` 供 HTTP 面直接翻译。
    """

    status_code = 503
    code = "approval_ledger_unavailable"

    def __init__(self, message: str = "审批台账落盘失败，决定未生效") -> None:
        super().__init__(message)
        self.message = message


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
    # B-06 Space 归属：写入时服务端解析（显式或 requester 的 bot
    # 绑定）；None=global_legacy/未绑定，Space 作用域读默认不可见。
    space_id: Optional[str] = None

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
            "space_id": self.space_id,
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
    reason      TEXT,
    space_id    TEXT
);
"""


def approval_space_visible(
    space_id: Optional[str], principals: Any,
    roles: Optional[Any] = None,
) -> bool:
    """Space 判定面唯一实现（B-06）：带 space_id 的单，principals
    任一须在该 Space 有 membership（memberships 唯一可见性权威，
    roles 给定时角色须命中，如决定面 owner/admin）；无公司库/
    非成员/异常一律 False（fail-closed）。space_id 为空
    （global_legacy/未绑定）返回 True——其可见性由调用方既有账号
    口径决定，本函数不放宽也不收窄 legacy。"""
    space_id = str(space_id or "").strip()
    if not space_id:
        return True
    principals = [str(x) for x in (principals or []) if str(x or "")]
    if not principals:
        return False
    try:
        from src.company_space import company_space_store_if_exists

        store = company_space_store_if_exists()
        if store is None:
            return False
        for principal in principals:
            membership = store.get_membership(space_id, principal)
            if membership is None:
                continue
            if not roles or membership.get("role") in roles:
                return True
        return False
    except Exception:  # noqa: BLE001 - 判定不可用 fail-closed
        logger.warning("approval space visibility check failed", exc_info=True)
        return False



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
        # submit/decide 内存态推进与落盘须串行：防并发双 decide 都读到
        # pending 后双双推进（落盘 CAS 是第二道，见 _persist_update）。
        self._state_lock = threading.RLock()
        if self._persist_path:
            self._load_persisted()

    # -- 落盘（既有台账同库） ------------------------------------

    def _persist_conn(self) -> sqlite3.Connection:
        path = Path(self._persist_path or "")
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path), timeout=10.0)
        conn.execute(_PERSIST_SCHEMA)
        # B-06 迁移只加列：老库补 space_id，旧行 NULL=global_legacy
        # （默认不可见于 Space 作用域、不删行、不回填猜测归属）。
        columns = [r[1] for r in conn.execute(
            "PRAGMA table_info(ai_gate_approvals)")]
        if "space_id" not in columns:
            conn.execute(
                "ALTER TABLE ai_gate_approvals ADD COLUMN space_id TEXT")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ai_gate_space"
            " ON ai_gate_approvals(space_id, status)")
        return conn

    def _load_persisted(self) -> None:
        try:
            with self._persist_lock, self._persist_conn() as conn:
                rows = conn.execute(
                    "SELECT approval_id, subject, action, requester, risk_level,"
                    " status, created_at, decided_at, decided_by, reason,"
                    " space_id FROM ai_gate_approvals"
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
                space_id=row[10] or None,
            )
            self._requests[req.id] = req

    def _persist_insert(self, req: ApprovalRequest) -> None:
        if not self._persist_path:
            return
        with self._persist_lock, self._persist_conn() as conn:
            conn.execute(
                "INSERT INTO ai_gate_approvals"
                " (approval_id, subject, action, requester, risk_level,"
                " status, created_at, decided_at, decided_by, reason,"
                " space_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (req.id, req.subject, req.action, req.requester, req.risk_level,
                 req.status.value, req.created_at.isoformat(),
                 req.decided_at.isoformat() if req.decided_at else None,
                 req.decided_by, req.reason, req.space_id),
            )
            conn.commit()

    def _persist_update(self, req: ApprovalRequest) -> None:
        if not self._persist_path:
            return
        with self._persist_lock, self._persist_conn() as conn:
            # CAS：只有账面仍 pending 才允许落决定。行数 0 = 账面已被
            # 他人决定/行缺失，本次决定不得生效（fail-closed）。
            cursor = conn.execute(
                "UPDATE ai_gate_approvals SET status=?, decided_at=?,"
                " decided_by=?, reason=? WHERE approval_id=? AND status='pending'",
                (req.status.value,
                 req.decided_at.isoformat() if req.decided_at else None,
                 req.decided_by, req.reason, req.id),
            )
            if cursor.rowcount != 1:
                conn.rollback()
                raise ApprovalPersistError(
                    f"审批 {req.id} 台账状态已变更或缺失，决定未生效"
                )
            conn.commit()

    @staticmethod
    def _in_scope(req: ApprovalRequest, space_id: Optional[str]) -> bool:
        # space_id=None 为内部无作用域读；给定作用域时须全等，
        # global_legacy（None）永不匹配任何 Space（默认不可见）。
        return space_id is None or req.space_id == space_id

    def get_request(
        self, request_id: str, space_id: Optional[str] = None
    ) -> Optional[ApprovalRequest]:
        """按 id 取一条审批（含已决）；不存在/跨 Space 返回 None。"""
        req = self._requests.get(request_id)
        return req if req is not None and self._in_scope(req, space_id) else None

    @observe("approval.submit")
    def submit(
        self,
        subject: str,
        action: str,
        requester: str,
        risk_level: str = "LOW",
        space_id: Optional[str] = None,
    ) -> ApprovalRequest:
        """提交一条审批请求，进入 PENDING。

        Space 归属写入时定版：显式 space_id 优先，否则服务端按
        requester 的 bot 绑定解析（resolve_bot_space，绑定为唯一
        权威）；解析不到为 None（global_legacy 口径），不猜测。
        """
        resolved_space = str(space_id or "").strip() or None
        if resolved_space is None:
            try:
                from src.company_space import resolve_bot_space

                resolved_space = resolve_bot_space(requester)
            except Exception:  # noqa: BLE001 - 解析失败按未绑定，不假装
                resolved_space = None
        req = ApprovalRequest(
            id=f"apr_{uuid.uuid4().hex[:12]}",
            subject=subject,
            action=action,
            requester=requester,
            risk_level=risk_level,
            space_id=resolved_space,
        )
        # F1 fail-closed：先落盘、后入内存。落盘失败抛 503 语义错误，
        # 单不成立（不入内存、不推送），重启与账面一致，不留无痕单。
        try:
            self._persist_insert(req)
        except ApprovalPersistError:
            raise
        except Exception as exc:  # noqa: BLE001 - 翻译为 503 语义上抛
            logger.error("approval ledger insert failed: %s", req.id, exc_info=True)
            raise ApprovalPersistError(
                f"审批 {req.id} 落盘失败，提交未生效"
            ) from exc
        with self._state_lock:
            self._requests[req.id] = req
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
    def approve(
        self, request_id: str, approver: str, reason: str = "",
        space_id: Optional[str] = None,
    ) -> Optional[ApprovalRequest]:
        return self._decide(request_id, approver, ApprovalStatus.APPROVED, reason, "allow", space_id)

    @observe("approval.reject")
    def reject(
        self, request_id: str, approver: str, reason: str = "",
        space_id: Optional[str] = None,
    ) -> Optional[ApprovalRequest]:
        return self._decide(request_id, approver, ApprovalStatus.REJECTED, reason, "deny", space_id)

    def _decide(
        self,
        request_id: str,
        approver: str,
        status: ApprovalStatus,
        reason: str,
        outcome: str,
        space_id: Optional[str] = None,
    ) -> Optional[ApprovalRequest]:
        # 全程串行：查 pending→审计→落盘→推进内存不可交错，
        # 并发双 decide 恰一成功、审计不双写。
        with self._state_lock:
            return self._decide_locked(
                request_id, approver, status, reason, outcome, space_id)

    def _decide_locked(
        self,
        request_id: str,
        approver: str,
        status: ApprovalStatus,
        reason: str,
        outcome: str,
        space_id: Optional[str] = None,
    ) -> Optional[ApprovalRequest]:
        req = self._requests.get(request_id)
        if req is None or not self._in_scope(req, space_id):
            return None  # 未知/跨 Space：诚实返回 None，决定零生效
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
                    "space_id": req.space_id,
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

        # F1 fail-closed：落盘失败回滚内存态为 pending 并抛 503 语义
        # 错误——调用方读不到「已批准」，重启后账面与内存一致（审计
        # 已先行留痕，决定未生效可重试，对账以台账为准）。
        with self._state_lock:
            if req.status != ApprovalStatus.PENDING:
                return None  # 并发下已被决定：拒绝重复审批
            req.status = status
            req.decided_at = datetime.now(timezone.utc)
            req.decided_by = approver
            req.reason = reason
            try:
                self._persist_update(req)
            except Exception as exc:  # noqa: BLE001 - 回滚后上抛，不吞
                req.status = ApprovalStatus.PENDING
                req.decided_at = None
                req.decided_by = None
                req.reason = None
                logger.error(
                    "approval ledger update failed: %s (decision rolled back)",
                    request_id, exc_info=True,
                )
                if isinstance(exc, ApprovalPersistError):
                    raise
                raise ApprovalPersistError(
                    f"审批 {request_id} 决定落盘失败，未生效"
                ) from exc
        return req

    def rollback_decision(self, request_id: str) -> bool:
        """补偿回滚一条已落决定 → pending（F3 probation 落盘失败用）。

        仅供「决定已落账、但承载记录（员工 probation 计数/放权）
        落盘失败」的补偿：账面 CAS 回 pending 后整件可重试，不双计。
        审计链保留原决定事件（证据不删），重试再写一条。落盘失败
        抛 ApprovalPersistError，内存不推进。
        """
        with self._state_lock:
            req = self._requests.get(request_id)
            if req is None or req.status == ApprovalStatus.PENDING:
                return False
            if self._persist_path:
                try:
                    with self._persist_lock, self._persist_conn() as conn:
                        cursor = conn.execute(
                            "UPDATE ai_gate_approvals SET status='pending',"
                            " decided_at=NULL, decided_by=NULL, reason=NULL"
                            " WHERE approval_id=? AND status IN ('approved','rejected')",
                            (request_id,),
                        )
                        if cursor.rowcount != 1:
                            conn.rollback()
                            return False
                        conn.commit()
                except Exception as exc:  # noqa: BLE001
                    raise ApprovalPersistError(
                        f"审批 {request_id} 决定回滚落盘失败"
                    ) from exc
            req.status = ApprovalStatus.PENDING
            req.decided_at = None
            req.decided_by = None
            req.reason = None
            return True

    def status(
        self, request_id: str, space_id: Optional[str] = None
    ) -> Optional[str]:
        req = self.get_request(request_id, space_id=space_id)
        return req.status.value if req else None

    def pending(
        self, space_id: Optional[str] = None
    ) -> List[ApprovalRequest]:
        return [
            r for r in self._requests.values()
            if r.status == ApprovalStatus.PENDING and self._in_scope(r, space_id)
        ]
