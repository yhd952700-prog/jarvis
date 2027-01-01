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

import hashlib
import json
import logging
import math
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional
from src.common.money_amount import decimal_of_int as _decimal_of_int

logger = logging.getLogger("jarvis.push_ledger")

_MISSING = object()

#: sha256(ledger bytes) -> strict parse verdict; bounded, see
#: load_push_ledger. Stores verdicts only, never ledger content.
_STRICT_VERDICTS: dict[bytes, bool] = {}
_STRICT_VERDICT_LOCK = threading.Lock()


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.push_ledger import default_client

    return default_client()


def _fact(value: Any) -> dict[str, Any]:
    """形状转换：Python 值 -> typed fact（类型 + 载荷），不做判定。

    Exact types only and bounded payloads (push-check c): an
    evil subclass hook manufactured facts, a giant int spent
    seconds building a 200k-digit IPC payload, and unbounded
    strings rode IPC verbatim. Oversized numeric spellings
    keep the old ValueError shape via an unparseable carrier.
    """
    if value is _MISSING:
        return {"kind": "missing", "value": None, "truthy": False}
    if value is None:
        return {"kind": "null", "value": None, "truthy": False}
    if type(value) is bool:
        return {"kind": "bool", "value": value, "truthy": value}
    if type(value) is int:
        if abs(value) > 10 ** 18:
            return {"kind": "other", "value": None, "truthy": True}
        return {"kind": "int", "value": _decimal_of_int(value),
                "truthy": value != 0}
    if type(value) is float:
        if math.isfinite(value):
            payload: Any = value
        else:
            payload = "nan" if math.isnan(value) else (
                "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": payload, "truthy": value != 0.0}
    if type(value) is str:
        if len(value) > 8192:
            return {"kind": "string", "value": "x", "truthy": True}
        return {"kind": "string", "value": value, "truthy": bool(value)}
    if type(value) is bytes:
        # int(b"3") == 3：字节原文以 latin-1 无损进 IPC。
        if len(value) > 8192:
            return {"kind": "bytes", "value": "x", "truthy": True}
        return {"kind": "bytes", "value": value.decode("latin-1"),
                "truthy": bool(value)}
    if type(value) in (list, dict, tuple, set, frozenset):
        return {"kind": "other", "value": None,
                "truthy": len(value) > 0}
    return {"kind": "other", "value": None, "truthy": True}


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
        # Strict, bounded, no symlink follow (push-check c):
        # duplicate keys, NaN, a planted link and a multi-MB
        # ledger all read as corrupt-empty, never verbatim.
        import os

        from src.common.atomic_value import strict_json_loads

        fd = os.open(str(path), os.O_RDONLY
                     | getattr(os, "O_NOFOLLOW", 0))
        try:
            raw = os.read(fd, 4 * 1024 * 1024 + 1)
        finally:
            os.close(fd)
        if len(raw) > 4 * 1024 * 1024:
            raise ValueError("oversized ledger")
        # Content-addressed strict verdict (I/J v13): one submit
        # loads the whole ledger three times (gate, claim, final
        # account) and strict judging re-walked every node each
        # time -- approval submit p50 ~595ms on the production
        # ledger (v12 measurement). The strict verdict is a pure
        # function of the exact bytes, so identical bytes reuse
        # it; any changed byte re-judges from scratch. The TS
        # ledger_shape call below still runs on every load, so
        # core-down fail-closed is unchanged.
        digest = hashlib.sha256(raw).digest()
        with _STRICT_VERDICT_LOCK:
            cached = _STRICT_VERDICTS.get(digest)
        if cached is None:
            parse_ok, loaded = strict_json_loads(raw.decode("utf-8"))
            with _STRICT_VERDICT_LOCK:
                if len(_STRICT_VERDICTS) >= 8:
                    _STRICT_VERDICTS.clear()
                _STRICT_VERDICTS[digest] = parse_ok
        elif cached:
            # Same bytes strict already accepted: plain parse of
            # identical bytes yields the identical structure
            # (duplicates/NaN were rejected by the first judge).
            parse_ok, loaded = True, json.loads(raw.decode("utf-8"))
        else:
            parse_ok, loaded = False, None
    except Exception:  # noqa: BLE001 - 台账不存在/损坏按空账处理
        parse_ok = False
        loaded = None
    # entries 非 dict（存量坏形状）按缺失报事实：TS 判定
    # keep_add_entries 后在此换成空 dict，绝不让 list/str
    # entries 进认领/记账面崩（push-check；判定仍在 TS）。
    verdict = _client(client).call("ledger_shape", GLOBAL_SPACE, {
        "parse_ok": parse_ok,
        "is_dict": type(loaded) is dict,
        "has_entries": type(loaded) is dict
        and type(loaded.get("entries")) is dict,
    })
    shape = verdict.get("shape")
    if shape == "keep":
        return loaded
    if shape == "keep_add_entries" and type(loaded) is dict:
        if type(loaded.get("entries")) is not dict:
            loaded["entries"] = {}
        return loaded
    return {"entries": {}}


def save_push_ledger(path: Path, ledger: dict[str, Any]) -> None:
    from src.common.atomic_write import atomic_write_text

    # Compact separators (I/J v13): indent forced the pure-Python
    # JSON encoder over every node and bloated the file that the
    # next submit strict-parses three times. Same JSON value,
    # C encoder, smaller ledger.
    atomic_write_text(
        path, json.dumps(ledger, ensure_ascii=False,
                         separators=(",", ":")))


def _claim_entry(*, lock, ledger_path, key, load_ledger, save_ledger,
                 entry) -> Optional[bool]:
    """跨进程认领：True=已占位可发，False=他进程已认领，None=认领失败。"""
    from src.common.atomic_write import exclusive_file_lock

    try:
        with lock:
            with exclusive_file_lock(
                    f"{ledger_path}.lock", description="推送台账"):
                from src.common.notify_value import (
                    push_ledger_contains)

                ledger = load_ledger()
                if push_ledger_contains(ledger["entries"], key):
                    return False
                ledger["entries"][key] = entry
                save_ledger(ledger)
                return True
    except Exception:  # noqa: BLE001 - 认领失败 fail-closed 不发送
        logger.warning("推送台账认领失败（%s）", key)
        return None


def _ledger_contains(ledger: Any, key: str) -> bool:
    from src.common.notify_value import push_ledger_contains

    entries = ledger.get("entries") if type(ledger) is dict else None
    return push_ledger_contains(entries, key)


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
    # The judged wire is what sends and what the ledger stores
    # (push-check c): discarding it sent the raw external/
    # secret url and pure-punctuation tag, stored them, and a
    # payload without url/tag burned its slot on a KeyError.
    wire = push_payload_or_none(payload)
    if wire is None:
        return {"status": "failed", "sent": 0, "failed": 0,
                "reason": "invalid_payload"}
    if type(account) is str and not account.strip():
        account = None  # 空白账号 = 无归属，走既有 no_account 口径
    clean_account = push_account_or_none(account) \
        if account is not None else None
    if account is not None and clean_account is None:
        return {"status": "failed", "sent": 0, "failed": 0,
                "reason": "invalid_account"}
    account = clean_account
    kind, item_id = clean_kind, clean_item
    key = f"{kind}:{item_id}"
    try:
        core = _client(client)
        from src.common.notify_value import judged_push_gate_verdict

        with lock:
            # Gate verdict judged (push-check d): a refusal,
            # empty/garbage verdict or proceed without a send
            # mode sent anyway. Invalid reads as core
            # unavailable below: no send, slot not burned.
            verdict = judged_push_gate_verdict(
                core.call("gate", GLOBAL_SPACE, {
                    "has_item_id": bool(item_id),
                    "in_attempted": key in attempted,
                    "ledger_checked": False,
                    "in_ledger": False,
                    "account_blank": not str(account or "").strip(),
                }), ledger_checked=False)
            if verdict is None:
                raise _GateRefusal()
            if verdict["action"] == "check_ledger":
                ledger = load_ledger()
                verdict = judged_push_gate_verdict(
                    core.call("gate", GLOBAL_SPACE, {
                        "has_item_id": bool(item_id),
                        "in_attempted": key in attempted,
                        "ledger_checked": True,
                        "in_ledger": _ledger_contains(ledger, key),
                        "account_blank": not str(account or "").strip(),
                    }), ledger_checked=True)
                if verdict is None:
                    raise _GateRefusal()
            if verdict["mark_attempted"]:
                attempted.add(key)
        action = verdict["action"]
        if action == "skip_no_id":
            return {"status": "skipped_no_id", "sent": 0, "failed": 0}
        if action == "skip_duplicate":
            return {"status": "duplicate_skipped", "sent": 0, "failed": 0}
        send_mode = verdict["send_mode"]
        if ledger_path is not None:
            claimed = _claim_entry(
                lock=lock, ledger_path=ledger_path, key=key,
                load_ledger=load_ledger, save_ledger=save_ledger,
                entry={
                    "kind": kind, id_field: item_id,
                    "title": wire["title"],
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
                {"title": wire["title"], "body": wire["body"],
                 "url": wire.get("url", ""), "tag": wire.get("tag", "")},
                account=account,
            ) or {}
        if type(raw) is dict:
            # Reason judged before IPC/ledger (push-check c):
            # unbounded, container-repr and evil-hook reasons
            # rode verbatim; a shadow known reason reads true.
            from src.common.notify_value import push_reason_or_empty

            local_reason = push_reason_or_empty(raw.get("reason"))
            raw_facts = {
                "raw_kind": "dict",
                "sent": _fact(raw.get("sent", _MISSING)),
                "failed": _fact(raw.get("failed", _MISSING)),
                "reason": _fact(local_reason) if local_reason
                else _fact(_MISSING),
            }
        else:
            raw_facts = {
                "raw_kind": "other",
                "sent": _fact(_MISSING),
                "failed": _fact(_MISSING),
                "reason": _fact(_MISSING),
            }
            local_reason = ""
        verdict = core.call("classify", GLOBAL_SPACE, raw_facts)
        if type(verdict) is dict and verdict.get("error") is not None:
            from src.common.notify_value import push_reason_or_empty

            raise _ClassifyRefusal(
                push_reason_or_empty(verdict["error"]) or "refused")
        # Classify verdict judged (push-check d): a tampered
        # status/count fabricated delivery into the result
        # and ledger. Invalid counts as a classify refusal.
        from src.common.notify_value import (
            judged_push_classify_verdict)

        judged = judged_push_classify_verdict(verdict)
        if judged is None:
            raise _ClassifyRefusal("classify_refused")
        result = {
            "status": judged["status"],
            "sent": judged["sent"],
            "failed": judged["failed"],
            "reason": local_reason if judged["reason"] is None
            else judged["reason"],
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
        "title": wire["title"],
    }
    if include_url:
        entry["url"] = wire.get("url", "")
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


class _GateRefusal(Exception):
    """Gate verdict refused/garbage: fail closed, slot intact."""


class _ClassifyRefusal(Exception):
    """TS 核心复刻的旧 int() 转换异常名（内部编排用）。"""

    def __init__(self, name: str):
        self.name = name
        super().__init__(name)
