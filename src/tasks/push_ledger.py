"""推送台账适配层：判定唯一权威在 TS 核心。

alert_push 与 approval_push 此前各写一份逐字相同的 _load_ledger /
_save_ledger 与近逐字相同的去重发送记账，backend-five10/18 收敛到
本模块。双引擎第五十四批 A 起，去重门（无 id 跳过、进程内+台账
双去重与标记、账号空白不广播）、sender 结果状态分类（reason
优先、sent/failed 的 Python int() 解析怪癖）与台账形状归一全部
真移植到 ``sidecar/src/push-ledger.ts``（Paperclip MIT validator
判定形式，目录级许可核见 sidecar/NOTICE.md），Python 判定已删除。

本模块保留 kind/item_id/标题/正文/url/tag/账号、实际发送、台账
文件读写与 entry 组装，经 ``src/dual_engine/push_ledger.py`` 调
TS 核心；只把 typed facts（存在性布尔、值类型、数值、sender 的
系统 reason 串）送进 IPC，item_id/文案/url/tag/账号/凭证不进。
核心不可用时 fail-closed：不发送、不编造结论、且不烧去重名额
（attempted/台账都不记），核心恢复后重试仍可发出；best-effort
永不抛给调用方的口径不变。各模块保留自己的锁/集合/台账路径与
日志名，调用时传入，monkeypatch 面不变。
"""
from __future__ import annotations

import json
import logging
import math
import time
from pathlib import Path
from typing import Any, Callable, Optional

logger = logging.getLogger("jarvis.push_ledger")

_MISSING = object()


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.push_ledger import default_client

    return default_client()


def _fact(value: Any) -> dict[str, Any]:
    """形状转换：Python 值 -> typed fact（类型 + 载荷），不做判定。"""
    if value is _MISSING:
        return {"kind": "missing", "value": None, "truthy": False}
    if value is None:
        return {"kind": "null", "value": None, "truthy": False}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value, "truthy": value}
    if isinstance(value, int):
        return {"kind": "int", "value": _decimal_of_int(value),
                "truthy": value != 0}
    if isinstance(value, float):
        if math.isfinite(value):
            payload: Any = value
        else:
            payload = "nan" if math.isnan(value) else (
                "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": payload, "truthy": value != 0.0}
    if isinstance(value, str):
        return {"kind": "string", "value": value, "truthy": bool(value)}
    if isinstance(value, (bytes, bytearray)):
        # int(b"3") == 3：字节原文以 latin-1 无损进 IPC。
        return {"kind": "bytes", "value": bytes(value).decode("latin-1"),
                "truthy": bool(value)}
    return {"kind": "other", "value": None, "truthy": bool(value)}


def _decimal_of_int(value: int) -> str:
    """int -> 十进制串（分块，避开 str(int) 的 4300 位限）。"""
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    rest = abs(value)
    chunks = []
    while rest:
        rest, chunk = divmod(rest, 10 ** 9)
        chunks.append(chunk)
    head = str(chunks.pop())
    return sign + head + "".join(f"{c:09d}" for c in reversed(chunks))


def _int_from_decimal(text: str) -> int:
    """十进制串 -> int（分块，避开 int(str) 的 4300 位限）。

    形状转换不做判定：旧判定里超大 sent 整数原样保留，
    TS 核心以十进制串回填，这里逐字还原。
    """
    sign = -1 if text.startswith("-") else 1
    digits = text.lstrip("+-").lstrip("0") or "0"
    value = 0
    for start in range(0, len(digits), 9):
        chunk = digits[start:start + 9]
        value = value * (10 ** len(chunk)) + int(chunk)
    return sign * value


def load_push_ledger(path: Path, *, client: Any = None) -> dict[str, Any]:
    """读台账；不存在/损坏/非 dict 按空账处理（不炸推送）。

    文件读取与 JSON 解析在此（台账内容不进 IPC），形状归一
    判定在 TS 核心。核心不可用时 fail-closed 直接抛错——
    编造空账会让已推送事件重发；notify_once 随之不发送，
    台账查看面如实失败。
    """
    from src.dual_engine.push_ledger import GLOBAL_SPACE

    loaded: Any = None
    parse_ok = True
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - 台账不存在/损坏按空账处理
        parse_ok = False
    # entries 非 dict（存量坏形状）按缺失报事实：TS 判定
    # keep_add_entries 后在此换成空 dict，绝不让 list/str
    # entries 进认领/记账面崩（push-check；判定仍在 TS）。
    verdict = _client(client).call("ledger_shape", GLOBAL_SPACE, {
        "parse_ok": parse_ok,
        "is_dict": isinstance(loaded, dict),
        "has_entries": isinstance(loaded, dict)
        and isinstance(loaded.get("entries"), dict),
    })
    shape = verdict.get("shape")
    if shape == "keep":
        return loaded
    if shape == "keep_add_entries":
        if not isinstance(loaded.get("entries"), dict):
            loaded["entries"] = {}
        return loaded
    return {"entries": {}}


def save_push_ledger(path: Path, ledger: dict[str, Any]) -> None:
    from src.common.atomic_write import atomic_write_text

    atomic_write_text(
        path, json.dumps(ledger, ensure_ascii=False, indent=1))


def _claim_entry(*, lock, ledger_path, key, load_ledger, save_ledger,
                 entry) -> Optional[bool]:
    """跨进程认领：True=已占位可发，False=他进程已认领，None=认领失败。"""
    from src.common.atomic_write import exclusive_file_lock

    try:
        with lock:
            with exclusive_file_lock(
                    f"{ledger_path}.lock", description="推送台账"):
                ledger = load_ledger()
                if key in ledger["entries"]:
                    return False
                ledger["entries"][key] = entry
                save_ledger(ledger)
                return True
    except Exception:  # noqa: BLE001 - 认领失败 fail-closed 不发送
        logger.warning("推送台账认领失败（%s）", key)
        return None


def notify_once(
    *,
    lock: Any,
    attempted: set,
    load_ledger: Callable[[], dict[str, Any]],
    save_ledger: Callable[[dict[str, Any]], None],
    kind: str,
    item_id: str,
    id_field: str,
    payload: dict[str, str],
    account: Optional[str],
    sender: Optional[Callable[..., dict[str, Any]]],
    log_label: str,
    include_url: bool = False,
    client: Any = None,
    ledger_path: Optional[Path] = None,
) -> dict[str, Any]:
    """一次推送尝试（判定在 TS 核心，本函数只做 IO 编排）。

    口径不变：同 ``(kind, id)`` 一生只尝试一次（进程内集合 +
    台账双保险）、无归属账号 fail-closed 不广播、best-effort
    永不抛给调用方、失败如实记账。核心不可用时不发送且不烧
    去重名额，返回 failed（reason=error:<类型>）。

    ``ledger_path`` 给定时跨进程认领：发送前在台账文件锁内复核
    并写入 ``attempting`` 占位，另一进程同键只能 duplicate_skipped，
    不会双发；终账也在同一文件锁内读改写，不覆盖他进程条目。
    进程在发送中途死掉占位保留——与「一生只尝试一次」同口径。
    """
    from src.dual_engine.push_ledger import GLOBAL_SPACE

    # 身份/负载判定（push-check）：kind/item_id/account 非
    # 字符串或超界、payload 标题/正文垃圾，一律在烧去重名额
    # 之前拒绝——此前 list id 落 repr 台账键、list account
    # 变 repr 身份、缺 title 在发送面 KeyError 后仍记账，
    # 一生只尝试一次的名额被垃圾输入烧掉。
    from src.common.notify_value import (
        push_account_or_none,
        push_identity_or_none,
        push_payload_or_none,
    )

    clean_kind = push_identity_or_none(kind)
    clean_item = push_identity_or_none(item_id)
    if clean_kind is None or clean_item is None:
        return {"status": "skipped_no_id", "sent": 0, "failed": 0}
    if push_payload_or_none(payload) is None:
        return {"status": "failed", "sent": 0, "failed": 0,
                "reason": "invalid_payload"}
    if isinstance(account, str) and not account.strip():
        account = None  # 空白账号 = 无归属，走既有 no_account 口径
    if account is not None and push_account_or_none(account) is None:
        return {"status": "failed", "sent": 0, "failed": 0,
                "reason": "invalid_account"}
    kind, item_id = clean_kind, clean_item
    key = f"{kind}:{item_id}"
    try:
        core = _client(client)
        with lock:
            verdict = core.call("gate", GLOBAL_SPACE, {
                "has_item_id": bool(item_id),
                "in_attempted": key in attempted,
                "ledger_checked": False,
                "in_ledger": False,
                "account_blank": not str(account or "").strip(),
            })
            if verdict.get("action") == "check_ledger":
                ledger = load_ledger()
                verdict = core.call("gate", GLOBAL_SPACE, {
                    "has_item_id": bool(item_id),
                    "in_attempted": key in attempted,
                    "ledger_checked": True,
                    "in_ledger": key in ledger["entries"],
                    "account_blank": not str(account or "").strip(),
                })
            if verdict.get("mark_attempted"):
                attempted.add(key)
        action = verdict.get("action")
        if action == "skip_no_id":
            return {"status": "skipped_no_id", "sent": 0, "failed": 0}
        if action == "skip_duplicate":
            return {"status": "duplicate_skipped", "sent": 0, "failed": 0}
        send_mode = verdict.get("send_mode")
        if ledger_path is not None:
            claimed = _claim_entry(
                lock=lock, ledger_path=ledger_path, key=key,
                load_ledger=load_ledger, save_ledger=save_ledger,
                entry={
                    "kind": kind, id_field: item_id,
                    "title": payload.get("title", ""),
                    "account": account or "", "at": int(time.time()),
                    "status": "attempting", "sent": 0, "failed": 0,
                })
            if claimed is False:
                return {"status": "duplicate_skipped",
                        "sent": 0, "failed": 0}
            if claimed is None:
                return {"status": "failed", "sent": 0, "failed": 0,
                        "reason": "error:claim_failed"}
    except Exception as exc:  # noqa: BLE001 - 核心不可用 fail-closed
        logger.warning(
            "%s判定核心不可用，不发送（%s/%s）：%s",
            log_label, kind, item_id, type(exc).__name__)
        return {
            "status": "failed",
            "sent": 0,
            "failed": 0,
            "reason": f"error:{type(exc).__name__}",
        }
    result: dict[str, Any]
    try:
        if send_mode == "no_account":
            logger.warning("%s无归属账号，不广播（%s/%s）", log_label, kind, item_id)
            raw: Any = {"sent": 0, "failed": 0, "reason": "no_account"}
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
        if isinstance(raw, dict):
            raw_facts = {
                "raw_kind": "dict",
                "sent": _fact(raw.get("sent", _MISSING)),
                "failed": _fact(raw.get("failed", _MISSING)),
                "reason": _fact(raw.get("reason", _MISSING)),
            }
            local_reason = str(raw.get("reason") or "")
        else:
            raw_facts = {
                "raw_kind": "other",
                "sent": _fact(_MISSING),
                "failed": _fact(_MISSING),
                "reason": _fact(_MISSING),
            }
            local_reason = ""
        verdict = core.call("classify", GLOBAL_SPACE, raw_facts)
        if verdict.get("error"):
            raise _ClassifyRefusal(str(verdict["error"]))
        reason = verdict.get("reason")
        result = {
            "status": verdict.get("status"),
            "sent": _int_from_decimal(str(verdict.get("sent") or "0")),
            "failed": _int_from_decimal(str(verdict.get("failed") or "0")),
            "reason": local_reason if reason is None else reason,
        }
    except _ClassifyRefusal as refusal:
        # 旧判定 int() 转换抛错被外层 except 记录为
        # error:<异常名>，逐字保留。
        logger.warning(
            "%s失败（%s/%s）：%s", log_label, kind, item_id, refusal.name)
        result = {
            "status": "failed",
            "sent": 0,
            "failed": 0,
            "reason": f"error:{refusal.name}",
        }
    except Exception as exc:  # noqa: BLE001 - 推送失败绝不拖垮信源
        logger.warning(
            "%s失败（%s/%s）：%s", log_label, kind, item_id, type(exc).__name__)
        result = {
            "status": "failed",
            "sent": 0,
            "failed": 0,
            "reason": f"error:{type(exc).__name__}",
        }
    entry: dict[str, Any] = {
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
            if ledger_path is not None:
                from src.common.atomic_write import exclusive_file_lock

                with exclusive_file_lock(
                        f"{ledger_path}.lock", description="推送台账"):
                    ledger = load_ledger()
                    ledger["entries"][key] = entry
                    save_ledger(ledger)
            else:
                ledger = load_ledger()
                ledger["entries"][key] = entry
                save_ledger(ledger)
    except Exception:  # noqa: BLE001 - 记账失败只记日志，进程内去重仍生效
        logger.warning("%s台账写入失败（%s/%s）", log_label, kind, item_id)
    return result


class _ClassifyRefusal(Exception):
    """TS 核心复刻的旧 int() 转换异常名（内部编排用）。"""

    def __init__(self, name: str):
        self.name = name
        super().__init__(name)
