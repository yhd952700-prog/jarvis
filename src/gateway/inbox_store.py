"""统一收件箱外部来源持久化存储（B14）。

落盘位置与 ``a2a_state.json`` 同一套存储惯例：经
``src/common/data_paths.py::resolve_store_path`` 解析，默认
``<data>/inbox_external.json``，单个存储可用环境变量
``JARVIS_INBOX_EXTERNAL_FILE`` 显式覆盖；写盘走
``atomic_write_text`` + ``exclusive_file_lock``（与 ``a2a.save_state``
同一写法）。

存的是一条归一化后的外部入站消息：
``id`` / ``channel``（``telegram`` / ``whatsapp`` / ``email``）/
``source``（``inbound`` / ``gmail``）/ ``kind`` / ``title`` /
``sender`` / ``text`` / ``created_at`` / ``read``。

去重：以 ``id`` 为唯一键，重复投递返回 ``False``、不写第二份。
``id`` 由调用方给（Telegram 用 ``telegram:<message_id>``、
WhatsApp 用 ``whatsapp:<MessageSid>``、Gmail 用 ``gmail:<id>``）；
调用方没给时按 ``channel|sender|text|created_at`` 的 SHA-256 前
16 位合成，保证同一条消息两次投递落到同一个 id。

本模块只做存储，不联网、不调任何渠道客户端。
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.common.duration_value import duration_or_default
from src.common.iso_time import iso_epoch_or_none

logger = logging.getLogger(__name__)

STORE_ENV = "JARVIS_INBOX_EXTERNAL_FILE"
_DEFAULT_FILENAME = "inbox_external.json"
_MAX_MESSAGES = 2000
# Persistent channel dedupe (2026-12-19 OpenClaw fusion2, upstream
# persistent-dedupe semantics): key + seen_at + state + ttl in the
# same file as messages, so claim+message land in one atomic write.
# TTL 7d mirrors upstream telegram dispatch dedupe; claimed entries
# carry a lease so a crash mid-delivery cannot swallow a message
# forever, committed entries block replay for the whole TTL.
_MAX_DEDUPE = 10000
DEDUPE_CLAIM_LEASE_SECONDS = 300.0
DEDUPE_DEFAULT_TTL_SECONDS = 7 * 24 * 3600.0

_lock = threading.Lock()


def store_path() -> str:
    from src.common.data_paths import data_store_path

    return data_store_path(_DEFAULT_FILENAME, env_var=STORE_ENV)


def _default_store() -> Dict[str, Any]:
    return {"messages": [], "dedupe": []}


def _load_payload() -> Dict[str, Any]:
    """Whole store payload; legacy files without dedupe read as empty.

    inbox-check: strict JSON (duplicate keys/NaN reject whole file),
    bounded read, rows cleaned by inbox_value (garbage/secret extra
    keys never ride), counts capped. Stock bad rows are not
    rewritten or deleted here; the next legitimate write persists
    the cleaned shape.
    """
    import os

    from src.common.atomic_write import read_text_with_retry
    from src.common.inbox_value import clean_dedupe_row, clean_external_row

    try:
        if os.path.getsize(store_path()) > 64 * 1024 * 1024:
            return _default_store()

        def _no_dupes(pairs):
            out = {}
            for k, v in pairs:
                if k in out:
                    raise ValueError("duplicate key")
                out[k] = v
            return out
        raw = json.loads(read_text_with_retry(store_path()),
                         object_pairs_hook=_no_dupes,
                         parse_constant=lambda c: (_ for _ in ()).throw(
                             ValueError(c)))
    except (OSError, ValueError):
        return _default_store()
    if type(raw) is not dict:
        return _default_store()
    messages = raw.get("messages")
    dedupe = raw.get("dedupe")
    cleaned = [r for r in (clean_external_row(m) for m in messages)
               if r is not None] if type(messages) is list else []
    rows = [r for r in (clean_dedupe_row(d) for d in dedupe)
            if r is not None] if type(dedupe) is list else []
    return {"messages": cleaned[-_MAX_MESSAGES:],
            "dedupe": rows[-_MAX_DEDUPE:]}


def load_external_messages() -> List[Dict[str, Any]]:
    """读全部已持久化的外部入站消息；文件不存在/损坏时返回空列表，不编数据。"""
    return _load_payload()["messages"]


def _write_payload(payload: Dict[str, Any]) -> None:
    """Atomic write; caller must hold _lock + file lock (RMW unit)."""
    from src.common.atomic_write import atomic_write_text

    atomic_write_text(
        store_path(),
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
    )


def _locked():
    from src.common.atomic_write import exclusive_file_lock

    return exclusive_file_lock(
        f"{store_path()}.lock", description="收件箱外部消息")


def _save(messages: List[Dict[str, Any]]) -> None:
    with _lock:
        with _locked():
            payload = _load_payload()
            payload["messages"] = messages
            _write_payload(payload)


def synthesize_id(channel: str, sender: str, text: str, created_at: Any) -> str:
    """无外部消息 id 时的合成 id：同一条消息两次投递必得同一 id。"""
    from src.common.inbox_value import (
        inbox_created_or_none, inbox_label_or_empty, inbox_text_or_empty)

    channel = inbox_label_or_empty(channel, 64)
    digest = hashlib.sha256(
        "|".join([
            channel,
            inbox_label_or_empty(sender),
            inbox_text_or_empty(text),
            str(inbox_created_or_none(created_at) or ""),
        ]).encode("utf-8")
    ).hexdigest()
    return f"{channel}:synth-{digest[:16]}"


def persist_external_message(record: Dict[str, Any]) -> bool:
    """存一条外部入站消息。已存在同 id 时返回 False（不重复写）。

    ``record`` 至少含 ``channel``；缺 ``id`` 时按内容合成。
    调用方负责把正文、发件人、时间写进 record，本函数不猜、不补假值。
    """
    from src.common.inbox_value import judged_external_record

    entry = judged_external_record(record, synthesize=synthesize_id)
    message_id = entry["id"]
    with _lock:
        with _locked():
            payload = _load_payload()
            messages = payload["messages"]
            if any(item.get("id") == message_id for item in messages):
                return False
            messages.append(entry)
            payload["messages"] = messages[-_MAX_MESSAGES:]
            _write_payload(payload)
    return True


def remove_external_message(message_id: str) -> bool:
    """删一条已持久化的外部消息；不存在返回 False。

    渠道投递失败时撤销落盘去重 claim 用（2026-12-19 OpenClaw
    融合）：失败的消息不能占着去重键，否则渠道重试会被落盘
    去重误吞、消息丢失。只按 id 精确删一条，不动其他条目。
    """
    from src.common.inbox_value import inbox_id_or_none

    target = inbox_id_or_none(message_id)
    if target is None:
        return False
    with _lock:
        with _locked():
            payload = _load_payload()
            kept = [item for item in payload["messages"]
                    if item.get("id") != target]
            if len(kept) == len(payload["messages"]):
                return False
            payload["messages"] = kept
            _write_payload(payload)
    return True


def update_external_message(message_id: str,
                            fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """原子更新一条外部消息的字段（CAP-02 分诊状态挂消息本体）。

    分诊记录存消息的 ``triage`` 子字段，与消息同一份存储、同一
    次原子写，不另起第二账本。找不到返回 None；``id`` 不可改。
    """
    from src.common.inbox_value import (
        inbox_id_or_none, judged_update_fields)

    target = inbox_id_or_none(message_id)
    if target is None:
        return None
    judged = judged_update_fields(fields)
    with _lock:
        with _locked():
            payload = _load_payload()
            for item in payload["messages"]:
                if item.get("id") == target:
                    item.update(judged)
                    _write_payload(payload)
                    return dict(item)
    return None


def mark_external_read(message_id: str) -> bool:
    """把一条外部消息标已读；找不到返回 False。"""
    from src.common.inbox_value import inbox_id_or_none

    target = inbox_id_or_none(message_id)
    if target is None:
        return False
    with _lock:
        with _locked():
            payload = _load_payload()
            for item in payload["messages"]:
                if item.get("id") == target:
                    if not item.get("read"):
                        item["read"] = True
                        _write_payload(payload)
                    return True
    return False


# ── Persistent dedupe (claim / commit / release / warmup) ─────────────

def _entry_live(entry: Dict[str, Any], now: float) -> bool:
    # Corrupt stored values fail closed (duration-sweep): an
    # unparseable seen_at keeps the dedupe block, a bad ttl falls
    # back to the default window instead of crashing / replaying /
    # pinning forever (inf). ttl-check-c: future/huge/container
    # seen_at is bounded to now (dedupe_seen_at), so the block
    # lasts at most one TTL; _prune_dedupe normalizes the row.
    # 结辩：True 在此是「去重条目仍活、继续拦重放」，seen_at 畸形
    # 按仍活处理是 fail-closed 防重放，不是谎报成功。
    from src.common.ttl_value import dedupe_seen_at

    seen_at = dedupe_seen_at(entry.get("seen_at"), now)
    ttl = duration_or_default(
        entry.get("ttl"), DEDUPE_DEFAULT_TTL_SECONDS,
        low=1.0, high=DEDUPE_DEFAULT_TTL_SECONDS)
    if entry.get("state") == "committed":
        return now - seen_at <= ttl
    return now - seen_at <= min(ttl, DEDUPE_CLAIM_LEASE_SECONDS)


def _prune_dedupe(entries: List[Dict[str, Any]],
                  now: float) -> List[Dict[str, Any]]:
    from src.common.ttl_value import dedupe_seen_at

    kept = []
    for e in entries:
        if not _entry_live(e, now):
            continue
        # Normalize corrupt/future seen_at so the next writeback
        # bounds the block to one TTL from now (ttl-check-c).
        seen_at = dedupe_seen_at(e.get("seen_at"), now)
        kept.append(e if e.get("seen_at") == seen_at
                    else {**e, "seen_at": seen_at})
    if len(kept) > _MAX_DEDUPE:
        committed = sorted(
            (e for e in kept if e.get("state") == "committed"),
            key=lambda e: dedupe_seen_at(e.get("seen_at"), now))
        claimed = [e for e in kept if e.get("state") != "committed"]
        room = max(0, _MAX_DEDUPE - len(claimed))
        kept = claimed + (committed[-room:] if room else [])
    return kept


def _legacy_hit(messages: List[Dict[str, Any]],
                legacy_ids: Iterable[str], now: float) -> bool:
    """Pre-upgrade inbox ids still block replay inside the TTL window."""
    from src.common.inbox_value import legacy_id_set

    targets = legacy_id_set(legacy_ids)
    if not targets:
        return False
    for item in messages:
        if item.get("id") not in targets:
            continue
        # naive 存量戳按 UTC 读（本仓口径）；不可解析时年龄不可证，
        # 重放拦截保留（fail-closed dedupe, not success）。
        ts = iso_epoch_or_none(str(item.get("created_at")))
        if ts is None or now - ts <= DEDUPE_DEFAULT_TTL_SECONDS:
            return True
    return False


def _claim_in_payload(payload: Dict[str, Any], key: str,
                      ttl_seconds: float, now: float,
                      legacy_ids: Iterable[str]) -> str:
    entries = _prune_dedupe(payload["dedupe"], now)
    payload["dedupe"] = entries
    if any(e.get("key") == key for e in entries):
        return "duplicate"
    if _legacy_hit(payload["messages"], legacy_ids, now):
        return "duplicate"
    entries.append({"key": key, "seen_at": now, "state": "claimed",
                    "ttl": duration_or_default(
                        ttl_seconds, DEDUPE_DEFAULT_TTL_SECONDS,
                        low=1.0, high=DEDUPE_DEFAULT_TTL_SECONDS)})
    return "claimed"


def claim_dedupe(key: str, *,
                 ttl_seconds: float = DEDUPE_DEFAULT_TTL_SECONDS,
                 now: Optional[float] = None,
                 legacy_ids: Iterable[str] = ()) -> str:
    """Claim a dedupe key durably: "claimed" or "duplicate".

    Raises OSError when unwritable -- callers choose fail-closed vs
    degraded; never silently pretend a claim landed.
    """
    from src.common.inbox_value import judged_dedupe_key

    key = judged_dedupe_key(key)
    from src.common.ttl_value import judged_now_or_raise

    at = time.time() if now is None else judged_now_or_raise(now)
    with _lock:
        with _locked():
            payload = _load_payload()
            result = _claim_in_payload(
                payload, key, ttl_seconds, at, legacy_ids)
            _write_payload(payload)
            return result


def commit_dedupe(key: str, *, now: Optional[float] = None) -> bool:
    """Mark claimed key handled; committed blocks replay to TTL."""
    from src.common.ttl_value import judged_now_or_raise

    at = time.time() if now is None else judged_now_or_raise(now)
    with _lock:
        with _locked():
            payload = _load_payload()
            from src.common.inbox_value import inbox_id_or_none

            target = inbox_id_or_none(key)
            if target is None:
                return False
            for entry in payload["dedupe"]:
                if entry.get("key") == target:
                    entry["state"] = "committed"
                    entry["seen_at"] = at
                    _write_payload(payload)
                    return True
    return False


def release_dedupe(key: str) -> bool:
    """Forget a claimed (never committed) key so retry can deliver."""
    with _lock:
        with _locked():
            payload = _load_payload()
            from src.common.inbox_value import inbox_id_or_none

            target = inbox_id_or_none(key)
            if target is None:
                return False
            kept = [e for e in payload["dedupe"]
                    if not (e.get("key") == target
                            and e.get("state") != "committed")]
            if len(kept) == len(payload["dedupe"]):
                return False
            payload["dedupe"] = kept
            _write_payload(payload)
    return True


def dedupe_warmup(
        now: Optional[float] = None) -> List[Tuple[str, float, float]]:
    """Live committed (key, seen_at, ttl) rows for memory warmup."""
    from src.common.ttl_value import judged_now_or_raise

    at = time.time() if now is None else judged_now_or_raise(now)
    from src.common.ttl_value import dedupe_seen_at

    return [
        (e["key"], dedupe_seen_at(e.get("seen_at"), at),
         duration_or_default(e.get("ttl"), DEDUPE_DEFAULT_TTL_SECONDS,
                             low=1.0, high=DEDUPE_DEFAULT_TTL_SECONDS))
        for e in _load_payload()["dedupe"]
        if e.get("state") == "committed" and _entry_live(e, at)
        and isinstance(e.get("key"), str) and e["key"]
    ]


def claim_and_persist(record: Dict[str, Any], *, dedupe_key: str,
                      ttl_seconds: float = DEDUPE_DEFAULT_TTL_SECONDS,
                      now: Optional[float] = None,
                      legacy_ids: Iterable[str] = ()) -> Optional[bool]:
    """Atomically claim dedupe + persist inbox message (one write).

    True = claimed+persisted; False = known duplicate (dedupe table
    or legacy inbox id); raises OSError on unwritable store.
    """
    from src.common.ttl_value import judged_now_or_raise

    at = time.time() if now is None else judged_now_or_raise(now)
    from src.common.inbox_value import (
        judged_dedupe_key, judged_external_record)

    dedupe_key = judged_dedupe_key(dedupe_key)
    entry = judged_external_record(record, synthesize=synthesize_id)
    message_id = entry["id"]
    with _lock:
        with _locked():
            payload = _load_payload()
            if _claim_in_payload(payload, dedupe_key, ttl_seconds, at,
                                 legacy_ids) == "duplicate":
                _write_payload(payload)
                return False
            if any(m.get("id") == message_id for m in payload["messages"]):
                payload["dedupe"] = [
                    e for e in payload["dedupe"]
                    if e.get("key") != dedupe_key]
                _write_payload(payload)
                return False
            payload["messages"] = (
                payload["messages"] + [entry])[-_MAX_MESSAGES:]
            _write_payload(payload)
    record["id"] = message_id
    return True
