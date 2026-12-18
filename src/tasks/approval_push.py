"""待批直达手机（S3-2 手机批文，定版第六节八-ter 第 4 项）。

任一审批进入待批状态时，经既有 Web Push 通道（``src.tasks.webpush``）
给机主已订阅的端点发一条通知：人话标题/正文（批什么、谁提交、动作
摘要）+ 深链（点开直达既有审批处置面）。口径写死：

* **同一审批账**：本模块只发通知，不建任何审批状态。批/驳仍走既有
  处置面写回同一存储——工作流审批（含 ``decision_approval`` 决策审批
  与危险动作确认卡）写回 ``workflow_approvals``（桌面
  ``GET /v1/approvals`` 与手机面读同一条记录）；试用期
  ``ApprovalWorkflow`` 的批/驳仍走其既有闸门。
* **best-effort**：推送失败/异常绝不影响审批创建本身——本模块任何
  函数都不抛异常给调用方，失败如实记进推送台账。
* **开关/订阅口径**：推送总开关关着或机主没有订阅时静默跳过，台账
  记 ``skipped_disabled`` / ``skipped_no_subscriptions``，不假装发过。
  只推归属账号的订阅；归属账号为空 fail-closed 不广播（P1 N3），
  台账记 ``skipped_no_account``。
* **去重口径（留痕）**：以 ``(kind, approval_id)`` 为键，一条待批一生
  只尝试推送一次——无论结果是 sent / failed / skipped，台账落账后
  同键再来一律 ``duplicate_skipped``，不重复轰炸机主。失败重试靠
  人工查台账后定夺，不自动重发。
* **内容最小化**：沿 Web Push 既有口径，正文只带审批标题与一句动作
  摘要（截断），不带命令原文/目标清单等敏感细节；全文打开应用才看
  得到（深链落点就是处置面本身）。

台账：``<数据目录>/push/approval_push_ledger.json``（与订阅库同目录）。
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from urllib.parse import quote

logger = logging.getLogger("jarvis.approval_push")

#: 审批种类（台账与深链的 kind 口径）。
KIND_WORKFLOW = "workflow"
KIND_AI = "ai"

_TITLE_LIMIT = 40
_SUMMARY_LIMIT = 60

_LOCK = threading.Lock()
#: 进程内已尝试集合（与台账文件双保险：台账读失败时也不重复轰炸）。
_ATTEMPTED: set = set()


def _ledger_path() -> Path:
    from .webpush import push_dir

    return push_dir() / "approval_push_ledger.json"


def _shorten(text: Any, limit: int) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


def approval_deep_link(approval_id: str) -> str:
    """深链：点开通知直达该条审批的处置面（既有待办审批页 + id 定位）。

    落点是既有应用根路径带 ``approval`` 参数：console overlay 读到
    参数后导航到「待办审批」并把 id 发布为
    ``window.JARVIS_APPROVAL_LINK``；处置仍在既有审批面完成、写回
    同一审批账，本链接不携带任何第二套状态。
    """
    return "/?approval=" + quote(str(approval_id), safe="")


# --------------------------------------------------------------------------- #
# 人话文案
# --------------------------------------------------------------------------- #


def workflow_approval_payload(approval: Dict[str, Any]) -> Dict[str, str]:
    """工作流审批记录 → 推送负载（标题/正文与审批记录同源同值）。"""
    approval_id = str(approval.get("approval_id") or "")
    title = _shorten(approval.get("title"), _TITLE_LIMIT) or "有一件事等你拍板"
    who = _shorten(approval.get("submitted_by"), 20)
    summary = _shorten(
        approval.get("reason") or approval.get("operation"), _SUMMARY_LIMIT
    )
    body_bits = []
    if who:
        body_bits.append(f"{who} 提交")
    body_bits.append(f"待批：{title}")
    if summary:
        body_bits.append(summary)
    body_bits.append("点开即可批准或驳回。")
    return {
        "title": f"待批：{title}",
        "body": "——".join(body_bits),
        "url": approval_deep_link(approval_id),
        "tag": f"jarvis-approval-{approval_id}",
        "approval_id": approval_id,
        "kind": KIND_WORKFLOW,
    }


def ai_approval_payload(request: Any) -> Dict[str, str]:
    """``ApprovalWorkflow`` 的 ApprovalRequest → 推送负载。"""
    approval_id = str(getattr(request, "id", "") or "")
    subject = _shorten(getattr(request, "subject", ""), _TITLE_LIMIT) or "试用期动作"
    requester = _shorten(getattr(request, "requester", ""), 20)
    action = _shorten(getattr(request, "action", ""), _SUMMARY_LIMIT)
    body_bits = []
    if requester:
        body_bits.append(f"{requester} 申请")
    body_bits.append(f"待批：{subject}")
    if action:
        body_bits.append(action)
    body_bits.append("点开即可批准或驳回。")
    return {
        "title": f"待批：{subject}",
        "body": "——".join(body_bits),
        "url": approval_deep_link(approval_id),
        "tag": f"jarvis-approval-{approval_id}",
        "approval_id": approval_id,
        "kind": KIND_AI,
    }


# --------------------------------------------------------------------------- #
# 台账（去重 + 失败记账）
# --------------------------------------------------------------------------- #


def _load_ledger() -> Dict[str, Any]:
    try:
        loaded = json.loads(_ledger_path().read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            loaded.setdefault("entries", {})
            return loaded
    except Exception:  # noqa: BLE001 - 台账不存在/损坏按空账处理，不炸推送
        pass
    return {"entries": {}}


def _save_ledger(ledger: Dict[str, Any]) -> None:
    path = _ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(ledger, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def push_ledger() -> Dict[str, Any]:
    """读推送台账（测试/诊断面）：每条待批一行尝试记录。"""
    with _LOCK:
        return _load_ledger()


def _key(kind: str, approval_id: str) -> str:
    return f"{kind}:{approval_id}"


# --------------------------------------------------------------------------- #
# 发送（best-effort，永不抛给调用方）
# --------------------------------------------------------------------------- #

#: 推送发送函数（可注入，测试用捕获函数）；默认走 webpush.send_push。
Sender = Callable[..., Dict[str, Any]]


def _notify(
    *,
    kind: str,
    approval_id: str,
    payload: Dict[str, str],
    account: Optional[str],
    sender: Optional[Sender],
) -> Dict[str, Any]:
    """一条待批的一次推送尝试：去重 → 发送 → 记账。永不抛异常。"""
    if not approval_id:
        return {"status": "skipped_no_id", "sent": 0, "failed": 0}
    key = _key(kind, approval_id)
    with _LOCK:
        if key in _ATTEMPTED:
            return {"status": "duplicate_skipped", "sent": 0, "failed": 0}
        ledger = _load_ledger()
        if key in ledger["entries"]:
            _ATTEMPTED.add(key)
            return {"status": "duplicate_skipped", "sent": 0, "failed": 0}
        _ATTEMPTED.add(key)
    result: Dict[str, Any]
    try:
        if not str(account or "").strip():
            # P1 N3 fail-closed：无归属账号不广播全部订阅，只记台账。
            logger.warning("待批推送无归属账号，不广播（%s）", approval_id)
            raw = {"sent": 0, "failed": 0, "reason": "no_account"}
        else:
            send = sender
            if send is None:
                from . import webpush

                send = webpush.send_push
            raw = send(
                {"title": payload["title"], "body": payload["body"],
                 "url": payload["url"], "tag": payload["tag"]},
                account=str(account).strip(),
            ) or {}
        sent = int(raw.get("sent") or 0)
        failed = int(raw.get("failed") or 0)
        reason = str(raw.get("reason") or "")
        if reason == "disabled":
            status = "skipped_disabled"
        elif reason == "no_account":
            status = "skipped_no_account"
        elif reason == "no_subscriptions":
            status = "skipped_no_subscriptions"
        elif sent > 0:
            status = "sent"
        else:
            status = "failed"
        result = {"status": status, "sent": sent, "failed": failed, "reason": reason}
    except Exception as exc:  # noqa: BLE001 - 推送失败绝不影响审批本身
        logger.warning(
            "待批推送失败（%s）：%s", approval_id, type(exc).__name__
        )
        result = {
            "status": "failed",
            "sent": 0,
            "failed": 0,
            "reason": f"error:{type(exc).__name__}",
        }
    entry = {
        "kind": kind,
        "approval_id": approval_id,
        "title": payload.get("title", ""),
        "url": payload.get("url", ""),
        "account": account or "",
        "at": int(time.time()),
        **result,
    }
    try:
        with _LOCK:
            ledger = _load_ledger()
            ledger["entries"][key] = entry
            _save_ledger(ledger)
    except Exception:  # noqa: BLE001 - 记账失败只记日志，进程内去重仍生效
        logger.warning("待批推送台账写入失败（%s）", approval_id)
    return result


def notify_workflow_approval_pending(
    approval: Dict[str, Any],
    *,
    sender: Optional[Sender] = None,
) -> Dict[str, Any]:
    """工作流审批（含决策审批/确认卡）进入待批 → 推一条到机主手机。

    只推给审批归属账号（``owner_account_id``）的订阅；归属为空时
    fail-closed 不广播，只记台账（P1 N3）。永不抛异常。
    """
    try:
        payload = workflow_approval_payload(approval)
        account = str(approval.get("owner_account_id") or "") or None
        return _notify(
            kind=KIND_WORKFLOW,
            approval_id=payload["approval_id"],
            payload=payload,
            account=account,
            sender=sender,
        )
    except Exception:  # noqa: BLE001 - 钩子层兜底：审批创建永远优先
        logger.exception("待批推送钩子异常（workflow）")
        return {"status": "failed", "sent": 0, "failed": 0, "reason": "hook_error"}


def notify_ai_approval_pending(
    request: Any,
    *,
    sender: Optional[Sender] = None,
) -> Dict[str, Any]:
    """``ApprovalWorkflow`` 请求进入待批 → 推一条到归属账号。

    ApprovalRequest 现不带归属账号字段：有 owner_account_id /
    account_id 属性时按该账号推；没有则 fail-closed 不广播、只记
    台账（P1 N3），绝不发给全部订阅账号。永不抛异常。
    """
    try:
        payload = ai_approval_payload(request)
        account = str(
            getattr(request, "owner_account_id", "")
            or getattr(request, "account_id", "")
            or ""
        ).strip() or None
        return _notify(
            kind=KIND_AI,
            approval_id=payload["approval_id"],
            payload=payload,
            account=account,
            sender=sender,
        )
    except Exception:  # noqa: BLE001 - 钩子层兜底：审批提交永远优先
        logger.exception("待批推送钩子异常（ai）")
        return {"status": "failed", "sent": 0, "failed": 0, "reason": "hook_error"}


__all__ = [
    "KIND_AI",
    "KIND_WORKFLOW",
    "ai_approval_payload",
    "approval_deep_link",
    "notify_ai_approval_pending",
    "notify_workflow_approval_pending",
    "push_ledger",
    "workflow_approval_payload",
]
