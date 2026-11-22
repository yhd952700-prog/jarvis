"""写类操作的审批门（S3-3 连接收口共用）。

口径（与既有审批衔接模式一致，见 ``src/gateway/decision_approval.py``）：
* 对外发送 / 写类操作必须先拿到审批中心的通过结论才执行；
* 审批状态由注入的 ``checker`` 回调读取：checker 收到 approval_id，
  返回 ``"approved"`` / ``"rejected"`` / ``"pending"`` / None（查无此单）；
* **fail-closed**：没配 checker（无审批通道）、没给 approval_id、待办
  不存在、未通过、被拒绝 —— 一律拒绝执行并留痕（``audit_trail``），
  绝不默认放行。
* 默认 checker 走审批中心现行通道：``decision_approval.decision_status``
  读工作流存储里的待办状态（懒导入，避免 integrations → gateway 的
  导入环）。
"""

from __future__ import annotations

import contextlib
import contextvars
import logging
import time
from typing import Any, Callable, Dict, Iterator, List, Optional

from .base_adapter import IntegrationError

logger = logging.getLogger("liuhao.integrations.approval_gate")

#: checker 签名：approval_id -> 状态字符串（approved/rejected/pending）或 None。
ApprovalChecker = Callable[[str], Optional[str]]


class ApprovalRequiredError(IntegrationError):
    """写类操作未获审批（或无审批通道）：已按 fail-closed 拒绝执行。"""


def decision_approval_checker(approval_id: str) -> Optional[str]:
    """默认 checker：从审批中心（decision_approval）读待办状态。"""
    try:
        from src.gateway.decision_approval import decision_status
    except Exception:
        return None
    record = decision_status(approval_id)
    if not record:
        return None
    status = str(record.get("status") or record.get("state") or "")
    return status or None


class WriteApprovalGate:
    """写类操作审批门：未批不发、無通道默认拒绝、全程留痕。"""

    def __init__(self, checker: Optional[ApprovalChecker] = None) -> None:
        # checker=None 表示没有审批通道 —— 不是放行，而是全部拒绝。
        self._checker = checker
        self.audit_trail: List[Dict[str, Any]] = []

    @property
    def has_channel(self) -> bool:
        return self._checker is not None

    def _record(self, operation: str, approval_id: str, verdict: str, detail: str) -> None:
        entry = {
            "operation": operation,
            "approval_id": approval_id,
            "verdict": verdict,
            "detail": detail,
            "at": time.time(),
        }
        self.audit_trail.append(entry)
        logger.info("write-approval %s: %s (%s)", verdict, operation, detail)

    def require(self, operation: str, approval_id: Optional[str] = None,
                adapter_name: Optional[str] = None) -> None:
        """断言本次写操作已获批准；任何不确定状态都抛 ApprovalRequiredError。"""
        if self._checker is None:
            self._record(operation, approval_id or "", "denied_no_channel",
                         "未配置审批通道，写类操作默认拒绝（fail-closed）")
            raise ApprovalRequiredError(
                f"操作 {operation} 未执行：没有可用的审批通道，写类操作默认拒绝。"
                "请先接通审批中心并取得批准后再重试。",
                adapter_name=adapter_name,
            )
        if not approval_id:
            self._record(operation, "", "denied_no_approval_id",
                         "调用方未提供 approval_id")
            raise ApprovalRequiredError(
                f"操作 {operation} 未执行：缺少审批单号（approval_id）。"
                "请先在审批中心提交并获得通过，再带着单号重试。",
                adapter_name=adapter_name,
            )
        try:
            status = self._checker(approval_id)
        except Exception as exc:  # 审批通道自身出错同样 fail-closed
            self._record(operation, approval_id, "denied_checker_error", str(exc))
            raise ApprovalRequiredError(
                f"操作 {operation} 未执行：审批状态查询失败（{exc}），按未批准处理。",
                adapter_name=adapter_name,
            ) from exc
        if status != "approved":
            verdict = {
                "rejected": "denied_rejected",
                "pending": "denied_pending",
                None: "denied_not_found",
            }.get(status, "denied_unknown_status")
            human = {
                "rejected": "该审批单已被拒绝",
                "pending": "该审批单还在等待拍板，尚未通过",
                None: "查无此审批单",
            }.get(status, f"审批状态为 {status!r}，不是已通过")
            self._record(operation, approval_id, verdict, human)
            raise ApprovalRequiredError(
                f"操作 {operation} 未执行：{human}。未获批准前不会对外发送/写入。",
                adapter_name=adapter_name,
            )
        self._record(operation, approval_id, "approved", "审批已通过，放行执行")


# ─── S3-4 GATE：中央强制的审批上下文 ─────────────────────────
#
# base_adapter 在子类定义时按 write_registry 登记表把全部写方法包上
# 本节的守卫。守卫认三种凭单（任一即可，全部要过 WriteApprovalGate）：
# 1. 调用时显式传 ``approval_id=``（写方法签名不收此参数时守卫消费它）；
# 2. ``approval_context(approval_id)`` 上下文内的调用；
# 3. 适配器实例自带 ``_approval_gate``（Sheets/Meta 式自有门，其
#    ``require`` 在方法体内执行，中央守卫让行不重复判定）。
# 三者皆无 → fail-closed 拒绝，绝不执行方法体。

_approval_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "liuhao_write_approval_id", default=None
)


@contextlib.contextmanager
def approval_context(approval_id: Optional[str]) -> Iterator[None]:
    """在上下文内为写类调用提供审批单号（中央守卫的凭单来源之二）。"""
    token = _approval_id_var.set(approval_id)
    try:
        yield
    finally:
        _approval_id_var.reset(token)


def current_approval_id() -> Optional[str]:
    return _approval_id_var.get()


def default_gate() -> "WriteApprovalGate":
    """中央守卫用的默认门：checker 走审批中心现行通道（decision_approval）。"""
    return WriteApprovalGate(checker=decision_approval_checker)


__all__ = [
    "ApprovalChecker",
    "ApprovalRequiredError",
    "WriteApprovalGate",
    "approval_context",
    "current_approval_id",
    "decision_approval_checker",
    "default_gate",
]
