"""推送台账读写唯一权威（backend-five10 分片D 收敛）。

alert_push 与 approval_push 此前各写一份逐字相同的 _load_ledger /
_save_ledger 与近逐字相同的去重发送记账。本模块是唯一实现；两处
保留原名委托，各自的 ``_ledger_path()`` 仍是路径权威（测试
monkeypatch 面不变）。
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("jarvis.push_ledger")


def load_push_ledger(path: Path) -> Dict[str, Any]:
    """读台账；不存在/损坏/非 dict 按空账处理（不炸推送）。"""
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            loaded.setdefault("entries", {})
            return loaded
    except Exception:  # noqa: BLE001 - 台账不存在/损坏按空账处理
        pass
    return {"entries": {}}


def save_push_ledger(path: Path, ledger: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(ledger, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def notify_once(
    *,
    lock: Any,
    attempted: set,
    load_ledger: Callable[[], Dict[str, Any]],
    save_ledger: Callable[[Dict[str, Any]], None],
    kind: str,
    item_id: str,
    id_field: str,
    payload: Dict[str, str],
    account: Optional[str],
    sender: Optional[Callable[..., Dict[str, Any]]],
    log_label: str,
    include_url: bool = False,
) -> Dict[str, Any]:
    """一次推送尝试唯一权威（backend-five18 分片 B）。

    alert_push.notify_event 与 approval_push._notify 此前各写一份
    近逐字相同的去重→发送→记账（仅 id 字段名、台账 url 键、日志
    文案不同）。口径不变：同 ``(kind, id)`` 一生只尝试一次（进程内
    集合 + 台账双保险）、无归属账号 fail-closed 不广播、best-effort
    永不抛给调用方、失败如实记账。各模块保留自己的锁/集合/台账
    路径与日志名，调用时传入，monkeypatch 面不变。
    """
    if not item_id:
        return {"status": "skipped_no_id", "sent": 0, "failed": 0}
    key = f"{kind}:{item_id}"
    with lock:
        if key in attempted:
            return {"status": "duplicate_skipped", "sent": 0, "failed": 0}
        ledger = load_ledger()
        if key in ledger["entries"]:
            attempted.add(key)
            return {"status": "duplicate_skipped", "sent": 0, "failed": 0}
        attempted.add(key)
    result: Dict[str, Any]
    try:
        if not str(account or "").strip():
            logger.warning("%s无归属账号，不广播（%s/%s）", log_label, kind, item_id)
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
        logger.warning(
            "%s失败（%s/%s）：%s", log_label, kind, item_id, type(exc).__name__)
        result = {
            "status": "failed",
            "sent": 0,
            "failed": 0,
            "reason": f"error:{type(exc).__name__}",
        }
    entry: Dict[str, Any] = {
        "kind": kind,
        id_field: item_id,
        "title": payload.get("title", ""),
    }
    if include_url:
        entry["url"] = payload.get("url", "")
    entry["account"] = account or ""
    entry["at"] = int(time.time())
    entry.update(result)
    try:
        with lock:
            ledger = load_ledger()
            ledger["entries"][key] = entry
            save_ledger(ledger)
    except Exception:  # noqa: BLE001 - 记账失败只记日志，进程内去重仍生效
        logger.warning("%s台账写入失败（%s/%s）", log_label, kind, item_id)
    return result
