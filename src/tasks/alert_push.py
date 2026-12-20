"""异常与熔断事件通报信源（S3-4 巡检监督增量，定版第八节）。

Web Push / PushHub 通道在 S3-2 已齐（``src.tasks.webpush``），待批事件
已有信源（``src.tasks.approval_push``）；缺的是**异常类事件**的信源。
本模块按 approval_push 的同一挂钩模式补齐：

* **信源**：① Bot 异常（常驻泵全路失败上报 ``stuck``、巡检判定停摆/
  拉起/拉起上限升级）；② 熔断事件（模型通道熔断
  ``src.ai.providers.ProviderHealthRegistry`` 跳闸/恢复、通用熔断器
  ``src.resilience.circuit_breaker.CircuitBreaker`` 跳闸）。
* **人话文案**：标题/正文只说发生了什么、影响什么，不带内部类名、
  堆栈与命令原文。
* **去重口径**：以 ``(kind, event_id)`` 为键，一生只尝试推送一次——
  台账落盘 + 进程内双保险，与 approval_push 同口径。事件 id 由信源
  按内容派生（同一异常重复观测得到同一 id，不重复轰炸机主）。
* **best-effort**：推送失败/异常绝不抛给调用方——巡检、熔断记账、
  泵主循环都不受推送成败影响；失败如实记进本模块台账。

台账：``<数据目录>/push/alert_push_ledger.json``（与 approval_push
台账同目录、不同文件，互不覆盖）。
"""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("jarvis.alert_push")

#: 事件种类（台账 kind 口径）。
KIND_BOT_ANOMALY = "bot_anomaly"
KIND_CIRCUIT = "circuit"
KIND_PATROL = "patrol"

_TITLE_LIMIT = 40
_SUMMARY_LIMIT = 80

_LOCK = threading.Lock()
#: 进程内已尝试集合（与台账文件双保险）。
_ATTEMPTED: set = set()


def _ledger_path() -> Path:
    from .webpush import push_dir

    return push_dir() / "alert_push_ledger.json"


from .notify_text import shorten_text as _shorten


# --------------------------------------------------------------------------- #
# 人话文案
# --------------------------------------------------------------------------- #


def bot_anomaly_payload(bot_id: str, summary: str) -> Dict[str, str]:
    """Bot 异常 → 推送负载（哪个 Bot、出了什么事）。"""
    bot = _shorten(bot_id, 20) or "某个 Bot"
    detail = _shorten(summary, _SUMMARY_LIMIT)
    body_bits = [f"{bot} 出现异常"]
    if detail:
        body_bits.append(detail)
    body_bits.append("打开贾维斯可以查看它的状态。")
    return {
        "title": f"Bot 异常：{bot}",
        "body": "——".join(body_bits),
        "url": "/",
        "tag": f"jarvis-alert-bot-{bot_id}",
    }


def circuit_payload(subject: str, detail: str, *, recovered: bool = False) -> Dict[str, str]:
    """熔断跳闸/恢复 → 推送负载。subject 是人话对象名（如模型通道名）。"""
    name = _shorten(subject, 30) or "某个通道"
    extra = _shorten(detail, _SUMMARY_LIMIT)
    if recovered:
        title = f"通道已恢复：{name}"
        body_bits = [f"{name} 已恢复正常"]
    else:
        title = f"通道熔断：{name}"
        body_bits = [f"{name} 连续失败，已自动熔断、暂时跳过"]
    if extra:
        body_bits.append(extra)
    body_bits.append("系统会自动重试恢复，你不用处理。")
    return {
        "title": title,
        "body": "——".join(body_bits),
        "url": "/",
        "tag": f"jarvis-alert-circuit-{subject}",
    }


def patrol_payload(title: str, body: str) -> Dict[str, str]:
    """巡检动作（拉起/升级）→ 推送负载，文案由巡检侧组好人话传入。"""
    return {
        "title": _shorten(title, _TITLE_LIMIT) or "巡检通报",
        "body": _shorten(body, 120),
        "url": "/",
        "tag": "jarvis-alert-patrol",
    }


# --------------------------------------------------------------------------- #
# 台账（去重 + 失败记账，与 approval_push 同口径）
# --------------------------------------------------------------------------- #


def _load_ledger() -> Dict[str, Any]:
    from .push_ledger import load_push_ledger

    return load_push_ledger(_ledger_path())


def _save_ledger(ledger: Dict[str, Any]) -> None:
    from .push_ledger import save_push_ledger

    save_push_ledger(_ledger_path(), ledger)


def alert_ledger() -> Dict[str, Any]:
    """读事件推送台账（测试/诊断面）。"""
    with _LOCK:
        return _load_ledger()


def _key(kind: str, event_id: str) -> str:
    return f"{kind}:{event_id}"


# --------------------------------------------------------------------------- #
# 发送（best-effort，永不抛给调用方）
# --------------------------------------------------------------------------- #

Sender = Callable[..., Dict[str, Any]]


def resolve_machine_owner_account() -> Optional[str]:
    """系统事件的机主账号唯一解析（G1 P0 根修）。

    巡检/雷达/熔断是机主面系统事件，调用方未传归属账号时从身份
    账号树解析：恰好一个 active 根账号才返回它；无根、多根或
    解析异常一律 None（调用方 fail-closed 不广播，P1 N3 不变）。
    绝不退化成全部订阅账号，绝不猜。
    """
    try:
        from src.kernels.identity import get_identity_manager

        roots = [
            str(node.principal).strip()
            for node in get_identity_manager().account_nodes().values()
            if node.is_root and node.is_active and str(node.principal).strip()
        ]
    except Exception:  # noqa: BLE001 - 解析失败 fail-closed
        logger.warning("机主账号解析失败，事件推送不广播", exc_info=True)
        return None
    return roots[0] if len(roots) == 1 else None


def notify_event(
    *,
    kind: str,
    event_id: str,
    payload: Dict[str, str],
    account: Optional[str] = None,
    sender: Optional[Sender] = None,
) -> Dict[str, Any]:
    """一个事件的一次推送尝试：去重 → 发送 → 记账。永不抛异常。

    只推 account 归属账号的订阅；account 未传时解析唯一机主根
    账号（系统事件通报机主，G1 P0）；解析不到仍 fail-closed
    不广播（P1 N3），台账记 skipped_no_account。
    """
    account = str(account or "").strip() or resolve_machine_owner_account()
    if not event_id:
        return {"status": "skipped_no_id", "sent": 0, "failed": 0}
    key = _key(kind, event_id)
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
            logger.warning("事件推送无归属账号，不广播（%s/%s）", kind, event_id)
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
    except Exception as exc:  # noqa: BLE001 - 推送失败绝不拖垮信源
        logger.warning("事件推送失败（%s/%s）：%s", kind, event_id, type(exc).__name__)
        result = {
            "status": "failed",
            "sent": 0,
            "failed": 0,
            "reason": f"error:{type(exc).__name__}",
        }
    entry = {
        "kind": kind,
        "event_id": event_id,
        "title": payload.get("title", ""),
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
        logger.warning("事件推送台账写入失败（%s/%s）", kind, event_id)
    return result


def emit_bot_anomaly(
    bot_id: str,
    event_id: str,
    summary: str,
    *,
    account: Optional[str] = None,
    sender: Optional[Sender] = None,
) -> Dict[str, Any]:
    """Bot 异常信源入口（泵 stuck 上报 / 巡检调用）。永不抛异常。"""
    try:
        return notify_event(
            kind=KIND_BOT_ANOMALY,
            event_id=event_id,
            payload=bot_anomaly_payload(bot_id, summary),
            account=account,
            sender=sender,
        )
    except Exception:  # noqa: BLE001 - 钩子层兜底
        logger.exception("Bot 异常推送钩子异常")
        return {"status": "failed", "sent": 0, "failed": 0, "reason": "hook_error"}


def emit_patrol_event(
    event_id: str,
    title: str,
    body: str,
    *,
    account: Optional[str] = None,
    sender: Optional[Sender] = None,
) -> Dict[str, Any]:
    """巡检动作信源入口（自动拉起 / 拉起上限升级）。永不抛异常。"""
    try:
        return notify_event(
            kind=KIND_PATROL,
            event_id=event_id,
            payload=patrol_payload(title, body),
            account=account,
            sender=sender,
        )
    except Exception:  # noqa: BLE001
        logger.exception("巡检推送钩子异常")
        return {"status": "failed", "sent": 0, "failed": 0, "reason": "hook_error"}


# --------------------------------------------------------------------------- #
# 熔断信源接线：把两个既有熔断器的跳闸/恢复事件接成本模块的推送
# --------------------------------------------------------------------------- #

_WIRED = False
_WIRE_LOCK = threading.Lock()


def _circuit_event_id(subject: str, opens: Any) -> str:
    return f"{subject}:open:{int(opens or 0)}"


def wire_circuit_events(*, account: Optional[str] = None, sender: Optional[Sender] = None) -> bool:
    """把熔断事件接成通报信源（幂等；进程内只接一次）。

    挂钩点（均为既有熔断器的状态迁移点，不改其语义）：
    * ``ProviderHealthRegistry``（模型通道熔断，线上路径）：每次新
      跳闸（opens 递增）推一条、冷却后恢复推一条；
    * ``src.resilience.circuit_breaker.CircuitBreaker``：迁移到 OPEN
      推一条（event_id 带状态迁移计数，重复跳闸不重复轰炸同一次）。

    监听器本身 best-effort：推送失败不影响熔断记账。返回是否完成
    接线（已接过返回 True 且不重复注册）。
    """
    global _WIRED
    with _WIRE_LOCK:
        if _WIRED:
            return True

        def _dispatch(fn: Callable[[], None]) -> None:
            # 熔断器可能在自身锁内回调监听器：推送（文件/网络）转到守护
            # 线程做，绝不让推送耗时占住熔断记账的锁。
            threading.Thread(target=fn, daemon=True).start()

        def _on_provider_health(event: Dict[str, Any]) -> None:
            _dispatch(lambda: _handle_provider_health(event))

        def _handle_provider_health(event: Dict[str, Any]) -> None:
            try:
                subject = str(event.get("key") or "")
                if event.get("recovered"):
                    notify_event(
                        kind=KIND_CIRCUIT,
                        event_id=f"{subject}:recovered:{int(event.get('at_opens') or 0)}",
                        payload=circuit_payload(subject, "", recovered=True),
                        account=account,
                        sender=sender,
                    )
                else:
                    detail = (
                        f"连续失败 {int(event.get('failures') or 0)} 次，"
                        f"冷却约 {int(event.get('cooldown') or 0)} 秒后自动试探恢复。"
                    )
                    notify_event(
                        kind=KIND_CIRCUIT,
                        event_id=_circuit_event_id(subject, event.get("opens")),
                        payload=circuit_payload(subject, detail),
                        account=account,
                        sender=sender,
                    )
            except Exception:  # noqa: BLE001 - 监听器绝不反噬熔断器
                logger.exception("熔断事件监听异常（provider health）")

        def _on_resilience_breaker(event: Dict[str, Any]) -> None:
            _dispatch(lambda: _handle_resilience_breaker(event))

        def _handle_resilience_breaker(event: Dict[str, Any]) -> None:
            try:
                subject = str(event.get("name") or "default")
                notify_event(
                    kind=KIND_CIRCUIT,
                    event_id=_circuit_event_id(
                        f"breaker:{subject}", event.get("state_changes")
                    ),
                    payload=circuit_payload(
                        subject, "该服务的熔断器已打开，调用会先被挡下。"
                    ),
                    account=account,
                    sender=sender,
                )
            except Exception:  # noqa: BLE001
                logger.exception("熔断事件监听异常（resilience）")

        wired_any = False
        try:
            from src.ai.providers import register_circuit_listener

            register_circuit_listener(_on_provider_health)
            wired_any = True
        except Exception:  # noqa: BLE001 - 单个挂钩失败不拖垮其余接线
            logger.warning("ProviderHealthRegistry 熔断监听接线失败", exc_info=True)
        try:
            from src.resilience.circuit_breaker import register_state_listener

            register_state_listener(_on_resilience_breaker)
            wired_any = True
        except Exception:  # noqa: BLE001
            logger.warning("resilience 熔断监听接线失败", exc_info=True)
        _WIRED = wired_any
        return wired_any


__all__ = [
    "KIND_BOT_ANOMALY",
    "KIND_CIRCUIT",
    "KIND_PATROL",
    "alert_ledger",
    "bot_anomaly_payload",
    "circuit_payload",
    "emit_bot_anomaly",
    "emit_patrol_event",
    "notify_event",
    "patrol_payload",
    "resolve_machine_owner_account",
    "wire_circuit_events",
]
