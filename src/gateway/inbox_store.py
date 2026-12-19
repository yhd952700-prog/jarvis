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
import os
import threading
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

STORE_ENV = "JARVIS_INBOX_EXTERNAL_FILE"
_DEFAULT_FILENAME = "inbox_external.json"
_MAX_MESSAGES = 2000

_lock = threading.Lock()


def store_path() -> str:
    from src.common.data_paths import resolve_store_path

    return resolve_store_path(
        _DEFAULT_FILENAME,
        os.path.join("data", _DEFAULT_FILENAME),
        env_var=STORE_ENV,
    )


def _default_store() -> Dict[str, Any]:
    return {"messages": []}


def load_external_messages() -> List[Dict[str, Any]]:
    """读全部已持久化的外部入站消息；文件不存在/损坏时返回空列表，不编数据。"""
    from src.common.atomic_write import read_text_with_retry

    try:
        raw = json.loads(read_text_with_retry(store_path()))
    except (OSError, ValueError):
        return []
    if not isinstance(raw, dict):
        return []
    messages = raw.get("messages") or []
    if not isinstance(messages, list):
        return []
    return [item for item in messages if isinstance(item, dict)]


def _save(messages: List[Dict[str, Any]]) -> None:
    from src.common.atomic_write import atomic_write_text, exclusive_file_lock

    path = store_path()
    with _lock:
        with exclusive_file_lock(f"{path}.lock", description="收件箱外部消息"):
            atomic_write_text(
                path,
                json.dumps(
                    {"messages": messages},
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                ),
            )


def synthesize_id(channel: str, sender: str, text: str, created_at: Any) -> str:
    """无外部消息 id 时的合成 id：同一条消息两次投递必得同一 id。"""
    digest = hashlib.sha256(
        "|".join(
            [
                str(channel or ""),
                str(sender or ""),
                str(text or ""),
                str(created_at or ""),
            ]
        ).encode("utf-8")
    ).hexdigest()
    return f"{channel}:synth-{digest[:16]}"


def persist_external_message(record: Dict[str, Any]) -> bool:
    """存一条外部入站消息。已存在同 id 时返回 False（不重复写）。

    ``record`` 至少含 ``channel``；缺 ``id`` 时按内容合成。
    调用方负责把正文、发件人、时间写进 record，本函数不猜、不补假值。
    """
    channel = str(record.get("channel") or "").strip()
    if not channel:
        raise ValueError("外部入站消息必须带 channel")
    message_id = str(record.get("id") or "").strip()
    if not message_id:
        message_id = synthesize_id(
            channel,
            str(record.get("sender") or ""),
            str(record.get("text") or ""),
            record.get("created_at"),
        )
    entry = {
        "id": message_id,
        "channel": channel,
        "source": str(record.get("source") or "inbound"),
        "kind": str(record.get("kind") or "message"),
        "title": str(record.get("title") or ""),
        "sender": str(record.get("sender") or ""),
        "text": str(record.get("text") or ""),
        "created_at": record.get("created_at"),
        "read": bool(record.get("read")),
    }
    # 透传可选字段（目标 Bot / 来源账号），只存调用方给的实值。
    for key in ("bot", "source_account"):
        if record.get(key):
            entry[key] = str(record.get(key))
    messages = load_external_messages()
    if any(str(item.get("id") or "") == message_id for item in messages):
        return False
    messages.append(entry)
    if len(messages) > _MAX_MESSAGES:
        messages = messages[-_MAX_MESSAGES:]
    _save(messages)
    return True


def remove_external_message(message_id: str) -> bool:
    """删一条已持久化的外部消息；不存在返回 False。

    渠道投递失败时撤销落盘去重 claim 用（2026-12-19 OpenClaw
    融合）：失败的消息不能占着去重键，否则渠道重试会被落盘
    去重误吞、消息丢失。只按 id 精确删一条，不动其他条目。
    """
    target = str(message_id or "").strip()
    if not target:
        return False
    messages = load_external_messages()
    kept = [item for item in messages
            if str(item.get("id") or "") != target]
    if len(kept) == len(messages):
        return False
    _save(kept)
    return True


def mark_external_read(message_id: str) -> bool:
    """把一条外部消息标已读；找不到返回 False。"""
    messages = load_external_messages()
    for item in messages:
        if str(item.get("id") or "") == str(message_id):
            if not item.get("read"):
                item["read"] = True
                _save(messages)
            return True
    return False
