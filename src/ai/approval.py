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

from src.common.sqlite_connection import connect_sqlite
from src.common.approval_value import (
    action_or_none, approval_id_or_none, clean_stored_action,
    clean_stored_subject, epoch_or_none, risk_level_or_none,
    space_id_or_none, status_or_none, stored_risk_level,
    subject_or_none)
from src.common.member_value import required_roles_or_none
from src.common.owner_value import decider_allowed
from src.common.principal_names import (
    principal_or_none, principals_or_empty)
from src.common.reason_value import decision_reason_or_none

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


# ─── B21 单账收敛：apr_* 落 workflow_approvals ─────────────────
#
# 此前 ApprovalWorkflow 未决单落同库第二张表 ai_gate_approvals
# （S3-4），与 workflow_approvals 并存成多账。现真收敛：闸门单
# 直接写唯一待决账 workflow_approvals（kind='ai_gate'，字段映射
# subject->title / action->operation+action_text /
# requester->submitted_by+agent_id / risk_level->risk_level /
# 决定理由->comment），旧表行在首次打开时同事务迁入并 DROP，
# 不双写、不留第二账。决定仍只走 ProbationGate.decide 计数入口：
# 引擎 apply_approval_decision 对 kind='ai_gate' 拒直批（409），
# 审批中心只读聚合（can_decide=False），计数不被绕过。
# 落盘口径不变：生产默认启用；显式 persist_path 按该路径；
# 注入 audit_store 的测试实例默认不落盘，除非同时传 persist_path。
# 决策仍先写 audit kernel（证据先于状态），再同步落盘更新。

#: workflow_approvals.kind for probation-gate rows (single ledger).
AI_GATE_KIND = "ai_gate"


def _epoch(value: Any) -> float:
    """ISO text / epoch -> epoch float; unparseable -> now (legacy rows
    always carried ISO created_at; never fabricate ordering).

    Judgement归 approval_value.epoch_or_none：bool/inf/巨值不是
    epoch（此前 float(10**400) OverflowError 崩迁移、inf 原样
    落账再崩启动读面）。"""
    epoch = epoch_or_none(value)
    if epoch is not None:
        return epoch
    if isinstance(value, str):
        from src.common.iso_time import iso_epoch_or_none

        # naive 存量行按 UTC（本仓口径），不能按本机时区读偏。
        parsed = epoch_or_none(iso_epoch_or_none(value))
        if parsed is not None:
            return parsed
    return datetime.now(timezone.utc).timestamp()


def _from_epoch(value: Any) -> datetime:
    epoch = epoch_or_none(value)
    if epoch is None:
        return datetime.now(timezone.utc)
    return datetime.fromtimestamp(epoch, tz=timezone.utc)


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
    # 判定归 approval_value/principal_names（approval-check-b2）：
    # 垃圾 space_id 不 str() 化成假 Space 查 membership；裸字符串
    # principals 是一个主体、绝不逐字拆（"alice" 曾拆出 "a" 的
    # membership）；roles 裸字符串是一个角色、精确匹配绝不子串
    # （role "own" 曾命中 roles="owner"）。
    judged_space = space_id_or_none(space_id)
    if judged_space is None:
        return False
    if not judged_space:
        return True
    judged_principals = principals_or_empty(principals)
    if not judged_principals:
        return False
    # Role judgement delegates to member_value (role-check-e:
    # raw strip/lower here meant a shadow/encoded owner never
    # matched the membership row, and evil/unbounded role
    # iterables were iterated as-is).  None/blank = any member;
    # specified-but-all-invalid/over-cap = () deny.
    judged_roles = required_roles_or_none(roles)
    if roles is not None and not judged_roles:
        # Specified-but-empty/blank/all-invalid denies here,
        # never widened to any-member.
        return False
    try:
        from src.company_space import company_space_store_if_exists

        store = company_space_store_if_exists()
        if store is None:
            return False
        for principal in judged_principals:
            membership = store.get_membership(judged_space, principal)
            if membership is None:
                continue
            if judged_roles is None:
                return True
            from src.company_space.roles import parse_space_role
            if parse_space_role(membership.get("role")) in judged_roles:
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
        # Ensure the single-ledger schema via WorkflowStore (its
        # migrations own workflow_approvals), then use a short-lived
        # connection for CAS writes, as before.
        from src.workflow.store import WorkflowStore

        path = Path(self._persist_path or "")
        path.parent.mkdir(parents=True, exist_ok=True)
        if getattr(self, "_ledger_store", None) is None:
            self._ledger_store = WorkflowStore(str(path))
        conn = connect_sqlite(str(path), timeout=10.0)
        self._migrate_legacy_gate_table(conn)
        return conn

    @staticmethod
    def _migrate_legacy_gate_table(conn: sqlite3.Connection) -> None:
        """Move legacy ai_gate_approvals rows into workflow_approvals
        and drop the old table, in one transaction. INSERT OR IGNORE:
        a row already migrated (same approval_id) wins; nothing is
        guessed -- missing space_id stays '' (global_legacy)."""
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table'"
            " AND name='ai_gate_approvals'").fetchone()
        if not exists:
            return
        cols = {r[1] for r in conn.execute(
            "PRAGMA table_info(ai_gate_approvals)")}
        space_expr = "space_id" if "space_id" in cols else "''"
        rows = conn.execute(
            "SELECT approval_id, subject, action, requester, risk_level,"
            " status, created_at, decided_at, decided_by, reason,"
            f" {space_expr} FROM ai_gate_approvals").fetchall()
        for row in rows:
            # 存量行同走 approval_value 判定（approval-check-b2）：
            # 坏 id/坏 requester 行不迁入（无主单谁都能决，宁可
            # 不成立）；未知 status 读 pending 重新问人、绝不读
            # approved；pending 行 decided_at 保持 NULL（此前
            # _epoch(None) 读成 now，未决单带假决定时刻）；blob/
            # 垃圾文本清洗，risk 未知读 HIGH 不读 LOW。
            approval_id = approval_id_or_none(row[0])
            requester = principal_or_none(row[3])
            if approval_id is None or requester is None:
                continue
            created = _epoch(row[6])
            status = status_or_none(row[5]) or "pending"
            decided = _epoch(row[7]) if status != "pending" and row[7] else None
            subject = clean_stored_subject(row[1])
            action = clean_stored_action(row[2])
            decided_by = principal_or_none(row[8]) or ""
            reason = clean_stored_action(row[9])
            space = space_id_or_none(row[10]) or ""
            conn.execute(
                "INSERT OR IGNORE INTO workflow_approvals"
                " (approval_id, run_id, step_id, node_id, def_id, title,"
                "  operation, reason, approvers_json, status, submitted_by,"
                "  owner_account_id, decided_by, comment, created_at,"
                "  expires_at, decided_at, updated_at, kind, proposer,"
                "  action_text, source, ref_id, space_id, agent_id,"
                "  risk_level)"
                " VALUES (?,'','','','ai-gate',?,?,'','[]',?,?, '',?,?,?,"
                "         NULL,?,?, 'ai_gate',?,?, 'ai_gate','',?,?,?)",
                (approval_id, subject, action, status,
                 requester, decided_by, reason, created,
                 decided, decided or created, requester, action,
                 space, requester, stored_risk_level(row[4])),
            )
        conn.execute("DROP TABLE ai_gate_approvals")
        conn.commit()

    def _load_persisted(self) -> None:
        try:
            with self._persist_lock, self._persist_conn() as conn:
                rows = conn.execute(
                    "SELECT approval_id, title, operation, submitted_by,"
                    " risk_level, status, created_at, decided_at,"
                    " decided_by, comment, space_id"
                    " FROM workflow_approvals WHERE kind=?",
                    (AI_GATE_KIND,),
                ).fetchall()
        except Exception:  # noqa: BLE001 - 台账读不出按空集启动，不假装有单
            logger.warning("approval ledger load failed", exc_info=True)
            return
        loaded: Dict[str, ApprovalRequest] = {}
        for row in rows:
            # 存量坏行清洗（approval-check-b2）：大小写 status 归一
            # 不再整单消失；坏 id/坏 requester 行跳过（无主单谁都
            # 能决，fail-closed 不成立）；blob/垃圾文本清洗不崩
            # JSON 面；risk 未知读 HIGH；inf/巨值时刻读 now 不崩
            # 启动；重复 id 首条为准不后写覆盖。
            approval_id = approval_id_or_none(row[0])
            status_text = status_or_none(row[5])
            requester = principal_or_none(row[3])
            if approval_id is None or status_text is None or requester is None:
                continue
            if approval_id in loaded:
                continue
            status = ApprovalStatus(status_text)
            req = ApprovalRequest(
                id=approval_id,
                subject=clean_stored_subject(row[1]),
                action=clean_stored_action(row[2]),
                requester=requester,
                risk_level=stored_risk_level(row[4]), status=status,
                created_at=_from_epoch(row[6]),
                decided_at=(_from_epoch(row[7])
                            if status != ApprovalStatus.PENDING and row[7]
                            else None),
                decided_by=principal_or_none(row[8]),
                reason=clean_stored_action(row[9]) or None,
                space_id=space_id_or_none(row[10]) or None,
            )
            loaded[req.id] = req
        # DB 为跨进程真相: 整集替换, 他进程新单/决定/删除即时可见;
        # 读账失败走上方 except 保留旧态, 不假装空集。
        self._requests = loaded

    def _refresh(self) -> None:
        """读前重读台账 (与 host 面 _refresh_locked 同口径)。"""
        if self._persist_path:
            with self._state_lock:
                self._load_persisted()

    def _persist_insert(self, req: ApprovalRequest) -> None:
        if not self._persist_path:
            return
        created = req.created_at.timestamp()
        with self._persist_lock, self._persist_conn() as conn:
            conn.execute(
                "INSERT INTO workflow_approvals"
                " (approval_id, run_id, step_id, node_id, def_id, title,"
                "  operation, reason, approvers_json, status, submitted_by,"
                "  owner_account_id, decided_by, comment, created_at,"
                "  expires_at, decided_at, updated_at, kind, proposer,"
                "  action_text, source, ref_id, space_id, agent_id,"
                "  risk_level)"
                " VALUES (?,'','','','ai-gate',?,?,'','[]',?,?, '',?,?,?,"
                "         NULL,?,?, 'ai_gate',?,?, 'ai_gate','',?,?,?)",
                (req.id, req.subject, req.action, req.status.value,
                 req.requester, req.decided_by or "", req.reason or "",
                 created,
                 req.decided_at.timestamp() if req.decided_at else None,
                 created, req.requester, req.action,
                 req.space_id or "", req.requester, req.risk_level),
            )
            conn.commit()

    def _persist_update(self, req: ApprovalRequest) -> None:
        if not self._persist_path:
            return
        decided = req.decided_at.timestamp() if req.decided_at else None
        with self._persist_lock, self._persist_conn() as conn:
            # CAS：只有账面仍 pending 才允许落决定。行数 0 = 账面已被
            # 他人决定/行缺失，本次决定不得生效（fail-closed）。
            cursor = conn.execute(
                "UPDATE workflow_approvals SET status=?, decided_at=?,"
                " decided_by=?, comment=?, updated_at=?"
                " WHERE approval_id=? AND kind=? AND status='pending'",
                (req.status.value, decided, req.decided_by or "",
                 req.reason or "", decided or req.created_at.timestamp(),
                 req.id, AI_GATE_KIND),
            )
            if cursor.rowcount != 1:
                conn.rollback()
                raise ApprovalPersistError(
                    f"审批 {req.id} 台账状态已变更或缺失，决定未生效"
                )
            conn.commit()

    @staticmethod
    def _decider_allowed(req: ApprovalRequest, approver: str) -> bool:
        """No self-approval（自批核查 2026-12-26）：空 approver 或
        approver 与 requester 同一主体（normalize_principal 归一后
        大小写不敏感比较，与 host_command 先例一致）不得决定；
        人类主体同名例外归 owner_value 唯一权威。"""
        return decider_allowed(req.requester, approver)

    @staticmethod
    def _in_scope(req: ApprovalRequest, space_id: Optional[str]) -> bool:
        # space_id=None 为内部无作用域读；给定作用域时须全等，
        # global_legacy（None）永不匹配任何 Space（默认不可见）。
        # 垃圾作用域（list 等）永不匹配，不 str() 化成假 Space。
        if space_id is None:
            return True
        judged = space_id_or_none(space_id)
        return bool(judged) and req.space_id == judged

    def get_request(
        self, request_id: str, space_id: Optional[str] = None
    ) -> Optional[ApprovalRequest]:
        """按 id 取一条审批（含已决）；不存在/跨 Space 返回 None。

        坏 id（list/dict 等）读缺失，绝不 unhashable 崩读面。"""
        judged_id = approval_id_or_none(request_id)
        if judged_id is None:
            return None
        self._refresh()
        req = self._requests.get(judged_id)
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

        形状判定归 approval_value（approval-check-b2）：subject
        单行有界、action 有界、requester 严格主体（空/role: 保留
        名拒绝——无主单谁都能决）、risk 词表、space_id token；
        非法 ValueError 拒绝、单不成立，绝不落半行/repr。
        """
        judged_subject = subject_or_none(subject)
        judged_action = action_or_none(action)
        judged_requester = principal_or_none(requester)
        judged_risk = risk_level_or_none(risk_level)
        judged_space = space_id_or_none(space_id)
        if (judged_subject is None or judged_action is None
                or judged_requester is None or judged_risk is None
                or judged_space is None):
            raise ValueError("invalid approval request shape")
        requester = judged_requester
        resolved_space = judged_space or None
        if resolved_space is None:
            try:
                from src.company_space import resolve_bot_space

                resolved_space = space_id_or_none(
                    resolve_bot_space(requester)) or None
            except Exception:  # noqa: BLE001 - 解析失败按未绑定，不假装
                resolved_space = None
        # Mint only ids the approval authority itself accepts:
        # a minted slip the judge refuses (CI 53344758491 shard
        # 31, phone-shaped hex tail) persisted as an orphan and
        # probation raised, surfacing as a bogus assign 404.
        # Bounded re-mint before any persistence; fail closed
        # rather than loop forever if the judge ever drifts.
        slip_id = ""
        for _ in range(100):
            candidate = f"apr_{uuid.uuid4().hex[:12]}"
            if approval_id_or_none(candidate) == candidate:
                slip_id = candidate
                break
        if not slip_id:
            raise ValueError("invalid approval slip shape")
        req = ApprovalRequest(
            id=slip_id,
            subject=judged_subject,
            action=judged_action,
            requester=requester,
            risk_level=judged_risk,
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
        judged_id = approval_id_or_none(request_id)
        if judged_id is None:
            return None  # 坏 id 读缺失，绝不 unhashable 崩决定面
        request_id = judged_id
        # principal-check-b: garbage approver never decides and
        # never lands in decided_by/audit; canonical principal only.
        judged_approver = principal_or_none(approver)
        if judged_approver is None:
            return None
        approver = judged_approver
        # 理由核查 2026-12-26：非字符串/超长理由拒绝决定、
        # 留 pending 可重试，不静默截断人类证据；合法理由
        # 去空白后审计与台账存同一份。网关面 cap 1000，
        # 内部面 (probation/trial) 此前无 cap 无类型校验。
        normalized_reason = decision_reason_or_none(reason)
        if normalized_reason is None:
            logger.warning(
                "approval %s decision refused: invalid reason type=%s",
                request_id, type(reason).__name__,
            )
            return None
        reason = normalized_reason
        self._refresh()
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
        if not self._decider_allowed(req, approver):
            # 自批核查 2026-12-26：与 host_command 面同口径——
            # requester 不得决定自己的单（approve/reject 皆然，
            # 自驳同样会推进试用期计数），空 approver 不得决定。
            # 人类主体（human/hughes/owner）同名例外：bot 恰叫
            # owner 时机主本人仍可决，approver 来源是 viewer
            # principal 而非 bot 自称。拒绝留 pending 可重试，
            # 审计 best-effort 留痕，审计失败不放行。
            logger.warning(
                "approval %s self-decision refused: approver=%r requester=%r",
                request_id, approver, req.requester,
            )
            try:
                from src.kernels.audit import AuditEventType, AuditScope

                self._audit.log_event(
                    event_type=AuditEventType.HUMAN_SOVEREIGNTY_OVERRIDE,
                    principal_id=approver,
                    scope=AuditScope.L0,
                    outcome="deny",
                    details={
                        "approval_id": request_id,
                        "space_id": req.space_id,
                        "subject": req.subject,
                        "action": req.action,
                        "reason": "self_approval_refused",
                    },
                )
            except Exception:  # noqa: BLE001 - 拒绝本身不依赖审计成功
                logger.warning(
                    "approval %s self-decision refusal audit failed",
                    request_id, exc_info=True,
                )
            return None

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
        judged_id = approval_id_or_none(request_id)
        if judged_id is None:
            return False
        request_id = judged_id
        self._refresh()
        with self._state_lock:
            req = self._requests.get(request_id)
            if req is None or req.status == ApprovalStatus.PENDING:
                return False
            if self._persist_path:
                try:
                    with self._persist_lock, self._persist_conn() as conn:
                        cursor = conn.execute(
                            "UPDATE workflow_approvals SET status='pending',"
                            " decided_at=NULL, decided_by='', comment=''"
                            " WHERE approval_id=? AND kind=?"
                            " AND status IN ('approved','rejected')",
                            (request_id, AI_GATE_KIND),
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
        self._refresh()
        return [
            r for r in self._requests.values()
            if r.status == ApprovalStatus.PENDING and self._in_scope(r, space_id)
        ]
